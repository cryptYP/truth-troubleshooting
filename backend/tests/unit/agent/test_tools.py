from __future__ import annotations

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.agent.tools.fetch_url import fetch_url
from app.agent.tools.github import github_repo_metrics
from app.agent.tools.pdf_parse import pdf_parse
from app.agent.tools.read_text_file import read_text_file
from app.agent.tools.web_search import web_search

_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


async def test_pdf_parse_reads_sample_fixture() -> None:
    result = await pdf_parse(str(_FIXTURES / "sample_deck.pdf"))

    assert "error" not in result
    assert result["source_ids"] == ["deck:p1"]
    assert len(result["chunks"]) == 1
    assert result["chunks"][0]["source_id"] == "deck:p1"
    assert result["full_text"].startswith("[Page 1]")


async def test_pdf_parse_missing_file() -> None:
    result = await pdf_parse("tests/fixtures/does-not-exist.pdf")

    assert result["error"].startswith("file not found")
    assert result["chunks"] == []


async def test_read_text_file_reads_vtt_and_source_id(tmp_path: Path) -> None:
    transcript = tmp_path / "sample.vtt"
    transcript.write_text(
        "WEBVTT\n\n"
        "1\n"
        "00:00:05.000 --> 00:00:07.000\n"
        "Hello founders\n\n"
        "2\n"
        "00:00:08.000 --> 00:00:10.000\n"
        "We have 10 pilots\n"
    )

    result = await read_text_file(str(transcript))

    assert result["source_id"] == "transcript:t-00:00:05"
    assert result["text"] == "Hello founders\nWe have 10 pilots"


async def test_read_text_file_missing_file() -> None:
    result = await read_text_file("tests/fixtures/missing-transcript.txt")

    assert result["error"] == "file not found"
    assert result["text"] == ""


async def test_web_search_uses_mocked_tavily(monkeypatch: pytest.MonkeyPatch) -> None:
    import tavily

    class _FakeTavilyClient:
        def __init__(self, api_key: str) -> None:
            assert api_key == "test-tavily"

        def search(self, query: str, max_results: int) -> dict:
            assert query == "truth vc"
            assert max_results == 5
            return {
                "results": [
                    {
                        "title": "Truth VC",
                        "url": "https://example.com/truth",
                        "content": "A pre-seed investor.",
                    }
                ]
            }

    monkeypatch.setattr(
        "app.agent.tools.web_search.get_settings",
        lambda: SimpleNamespace(tavily_api_key="test-tavily"),
    )
    monkeypatch.setattr(tavily, "TavilyClient", _FakeTavilyClient)

    result = await web_search("truth vc")

    assert result["query"] == "truth vc"
    assert result["results"][0]["source_id"] == "url:https://example.com/truth"
    assert "pre-seed investor" in result["text"]


async def test_fetch_url_uses_mocked_http_client(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeResponse:
        def __init__(self) -> None:
            self.headers = {"content-type": "text/html; charset=utf-8"}
            self.text = (
                "<html><head><style>.x{}</style></head>"
                "<body><script>alert(1)</script><h1>Title</h1><p>Signal</p></body></html>"
            )

        def raise_for_status(self) -> None:
            return None

    class _FakeClient:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

        async def __aenter__(self) -> "_FakeClient":
            return self

        async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
            return None

        async def get(self, url: str) -> _FakeResponse:
            assert url == "https://example.com"
            return _FakeResponse()

    monkeypatch.setattr("app.agent.tools.fetch_url.httpx.AsyncClient", _FakeClient)

    result = await fetch_url("https://example.com")

    assert result["source_id"] == "url:https://example.com"
    assert "Title" in result["text"]
    assert "Signal" in result["text"]
    assert "alert(1)" not in result["text"]


async def test_github_repo_metrics_uses_mocked_client(monkeypatch: pytest.MonkeyPatch) -> None:
    import github as pygithub

    class _FakeContributor:
        def __init__(self, login: str, contributions: int) -> None:
            self.login = login
            self.contributions = contributions

    class _FakeRepo:
        stargazers_count = 42
        forks_count = 7
        open_issues_count = 3
        description = "Demo repo"
        language = "Python"
        pushed_at = datetime(2025, 1, 15)

        def get_contributors(self) -> list[_FakeContributor]:
            return [_FakeContributor("alice", 11), _FakeContributor("bob", 5)]

    class _FakeGithub:
        def __init__(self, token: str | None = None) -> None:
            assert token == "test-token"

        def get_repo(self, full_name: str) -> _FakeRepo:
            assert full_name == "octo/demo"
            return _FakeRepo()

    monkeypatch.setattr(
        "app.agent.tools.github.get_settings",
        lambda: SimpleNamespace(github_token="test-token"),
    )
    monkeypatch.setattr(pygithub, "Github", _FakeGithub)

    result = await github_repo_metrics("https://github.com/octo/demo")

    assert result["stars"] == 42
    assert result["forks"] == 7
    assert result["source_id"] == "url:https://github.com/octo/demo"
    assert result["top_contributors"][0]["login"] == "alice"


async def test_github_repo_metrics_rejects_non_github_url() -> None:
    result = await github_repo_metrics("https://example.com/not-github")

    assert "cannot parse GitHub URL" in result["error"]
