from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from app.agent import runner
from app.core import llm
from app.jobs import JobState

_FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures"


def _load_fixture_report_json() -> str:
    return (_FIXTURES / "sample_report.json").read_text()


def _make_end_turn(text: str) -> dict[str, Any]:
    return {
        "role": "assistant",
        "content": [{"type": "text", "text": text}],
        "stop_reason": "end_turn",
        "model": "stub",
        "usage": {"input_tokens": 0, "output_tokens": 0},
    }


def _make_tool_use_then_end(tool_name: str, tool_input: dict, final_text: str) -> list[dict]:
    """Two-response sequence: one tool call, then final JSON."""
    return [
        {
            "role": "assistant",
            "content": [
                {
                    "type": "tool_use",
                    "id": "tu_001",
                    "name": tool_name,
                    "input": tool_input,
                }
            ],
            "stop_reason": "tool_use",
            "model": "stub",
            "usage": {"input_tokens": 0, "output_tokens": 0},
        },
        _make_end_turn(final_text),
    ]


def _stub_complete(responses: list[dict[str, Any]]):
    """Return an async complete() that yields responses in order."""
    queue = list(responses)

    async def _complete(**kwargs: Any) -> dict[str, Any]:
        if not queue:
            pytest.fail("stub_complete called more times than expected")
        return queue.pop(0)

    return _complete


@pytest.fixture()
def valid_report_json() -> str:
    return _load_fixture_report_json()


@pytest.fixture()
def tmp_deck(tmp_path: Path) -> Path:
    f = tmp_path / "deck.pdf"
    f.write_bytes(b"%PDF fake")
    return f


@pytest.fixture()
def tmp_transcript(tmp_path: Path) -> Path:
    f = tmp_path / "transcript.txt"
    f.write_text("Founder: we have 12 pilot customers.")
    return f


# ---------------------------------------------------------------------------
# Core happy path
# ---------------------------------------------------------------------------


async def test_run_produces_valid_report_from_single_response(
    tmp_deck: Path,
    tmp_transcript: Path,
    valid_report_json: str,
) -> None:
    """Runner parses a Report when the model returns valid JSON in one turn."""
    jobs: dict[str, JobState] = {}
    stub = _stub_complete([_make_end_turn(valid_report_json)])

    await runner.run(
        "job1",
        str(tmp_deck),
        str(tmp_transcript),
        [],
        jobs,
        _complete=stub,
    )

    assert jobs["job1"].status == "done"
    assert jobs["job1"].report is not None
    assert jobs["job1"].report.company_name == "Synthara"


async def test_run_allows_missing_transcript_path(
    tmp_deck: Path,
    valid_report_json: str,
) -> None:
    jobs: dict[str, JobState] = {}
    stub = _stub_complete([_make_end_turn(valid_report_json)])

    await runner.run(
        "job1b",
        str(tmp_deck),
        None,
        [],
        jobs,
        _complete=stub,
    )

    assert jobs["job1b"].status == "done"
    assert jobs["job1b"].report is not None


async def test_run_handles_tool_call_before_final_json(
    tmp_deck: Path,
    tmp_transcript: Path,
    valid_report_json: str,
) -> None:
    """Runner correctly dispatches a tool call and then parses the final JSON."""
    jobs: dict[str, JobState] = {}
    responses = _make_tool_use_then_end(
        "pdf_parse",
        {"path": str(tmp_deck)},
        valid_report_json,
    )
    stub = _stub_complete(responses)

    await runner.run(
        "job2",
        str(tmp_deck),
        str(tmp_transcript),
        [],
        jobs,
        _complete=stub,
    )

    assert jobs["job2"].status == "done"
    assert jobs["job2"].report is not None


async def test_run_strips_markdown_fences(
    tmp_deck: Path,
    tmp_transcript: Path,
    valid_report_json: str,
) -> None:
    """Runner correctly strips ```json fences before parsing."""
    fenced = f"```json\n{valid_report_json}\n```"
    jobs: dict[str, JobState] = {}
    stub = _stub_complete([_make_end_turn(fenced)])

    await runner.run(
        "job3",
        str(tmp_deck),
        str(tmp_transcript),
        [],
        jobs,
        _complete=stub,
    )

    assert jobs["job3"].status == "done"


async def test_run_extracts_json_after_preamble_text(
    tmp_deck: Path,
    tmp_transcript: Path,
    valid_report_json: str,
) -> None:
    """Runner extracts JSON when model prepends explanatory text."""
    response = f"Here is the final report:\n\n{valid_report_json}\n"
    jobs: dict[str, JobState] = {}
    stub = _stub_complete([_make_end_turn(response)])

    await runner.run(
        "job3b",
        str(tmp_deck),
        str(tmp_transcript),
        [],
        jobs,
        _complete=stub,
    )

    assert jobs["job3b"].status == "done"
    assert jobs["job3b"].report is not None


# ---------------------------------------------------------------------------
# Validation failure → error state
# ---------------------------------------------------------------------------


async def test_run_sets_error_on_empty_response(
    tmp_deck: Path,
    tmp_transcript: Path,
) -> None:
    """Runner sets error state when model returns no JSON text."""
    jobs: dict[str, JobState] = {}
    stub = _stub_complete([_make_end_turn("I cannot analyze this.")])

    await runner.run(
        "job4",
        str(tmp_deck),
        str(tmp_transcript),
        [],
        jobs,
        _complete=stub,
    )

    assert jobs["job4"].status == "error"
    assert "JSON" in jobs["job4"].error or "json" in (jobs["job4"].error or "")


async def test_run_sets_error_on_missing_citation(
    tmp_deck: Path,
    tmp_transcript: Path,
    valid_report_json: str,
) -> None:
    """Runner sets error state when a citation source_id is not in sources."""
    report_data = json.loads(valid_report_json)
    # Inject a citation with an unregistered source_id
    report_data["insights"][0]["citations"].append(
        {"source_id": "deck:p999", "quote": "ghost citation"}
    )
    # Remove deck:p999 from sources to trigger the cross-reference check
    report_data["sources"] = [s for s in report_data["sources"] if s["source_id"] != "deck:p999"]
    bad_json = json.dumps(report_data)

    jobs: dict[str, JobState] = {}
    # Both attempts (original + retry) return the bad JSON
    stub = _stub_complete(
        [
            _make_end_turn(bad_json),
            _make_end_turn(bad_json),
        ]
    )

    await runner.run(
        "job5",
        str(tmp_deck),
        str(tmp_transcript),
        [],
        jobs,
        _complete=stub,
    )

    assert jobs["job5"].status == "error"


async def test_run_sets_error_on_fewer_than_three_risks(
    tmp_deck: Path,
    tmp_transcript: Path,
    valid_report_json: str,
) -> None:
    """Pydantic validator catches <3 risks; runner surfaces as error."""
    report_data = json.loads(valid_report_json)
    report_data["risks"] = report_data["risks"][:1]  # only 1 risk
    bad_json = json.dumps(report_data)

    jobs: dict[str, JobState] = {}
    stub = _stub_complete(
        [
            _make_end_turn(bad_json),
            _make_end_turn(bad_json),
        ]
    )

    await runner.run(
        "job6",
        str(tmp_deck),
        str(tmp_transcript),
        [],
        jobs,
        _complete=stub,
    )

    assert jobs["job6"].status == "error"


# ---------------------------------------------------------------------------
# Max-turns guard
# ---------------------------------------------------------------------------


async def test_run_errors_after_max_turns(
    tmp_deck: Path,
    tmp_transcript: Path,
) -> None:
    """Runner surfaces error after _MAX_TURNS consecutive tool_use responses."""
    # Return tool_use forever (one more than the limit to ensure the guard fires)
    responses = [
        {
            "role": "assistant",
            "content": [
                {
                    "type": "tool_use",
                    "id": f"tu_{i}",
                    "name": "web_search",
                    "input": {"query": "x"},
                }
            ],
            "stop_reason": "tool_use",
            "model": "stub",
            "usage": {"input_tokens": 0, "output_tokens": 0},
        }
        for i in range(runner._MAX_TURNS + 1)
    ]
    jobs: dict[str, JobState] = {}
    stub = _stub_complete(responses)

    await runner.run(
        "job7",
        str(tmp_deck),
        str(tmp_transcript),
        [],
        jobs,
        _complete=stub,
    )

    assert jobs["job7"].status == "error"
    assert "turns" in (jobs["job7"].error or "").lower()


async def test_run_uses_agent_sdk_runner_path_when_not_stubbed(
    tmp_deck: Path,
    tmp_transcript: Path,
    valid_report_json: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeToolRunner:
        async def until_done(self) -> Any:
            return SimpleNamespace(content=[{"type": "text", "text": valid_report_json}])

    class _FakeMessages:
        def tool_runner(self, **kwargs: Any) -> _FakeToolRunner:
            assert kwargs["model"] == runner._MODEL
            assert kwargs["max_iterations"] == runner._MAX_TURNS
            assert kwargs["max_tokens"] == runner._MAX_TOKENS
            assert kwargs["tools"]
            return _FakeToolRunner()

    class _FakeClient:
        def __init__(self, *, api_key: str) -> None:
            assert api_key == "test-key"
            self.beta = SimpleNamespace(messages=_FakeMessages())

    monkeypatch.setattr(
        runner,
        "_build_sdk_tools",
        lambda llm_module, tool_not_allowed_errors: [object()],
    )
    monkeypatch.setattr(
        llm,
        "get_settings",
        lambda: SimpleNamespace(
            truth_llm="anthropic",
            anthropic_api_key="test-key",
        ),
    )
    monkeypatch.setattr(llm.anthropic, "AsyncAnthropic", _FakeClient)

    jobs: dict[str, JobState] = {}
    await runner.run("job8", str(tmp_deck), str(tmp_transcript), [], jobs)

    assert jobs["job8"].status == "done"
    assert jobs["job8"].report is not None


async def test_run_sets_error_when_sdk_tool_allowlist_mismatch(
    tmp_deck: Path,
    tmp_transcript: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bad_tools = runner._TOOL_SCHEMAS + [
        {
            "name": "not_registered_tool",
            "description": "not allowed",
            "input_schema": {"type": "object", "properties": {}, "required": []},
        }
    ]
    monkeypatch.setattr(runner, "_TOOL_SCHEMAS", bad_tools)
    monkeypatch.setattr(
        llm,
        "get_settings",
        lambda: SimpleNamespace(
            truth_llm="anthropic",
            anthropic_api_key="test-key",
        ),
    )

    jobs: dict[str, JobState] = {}
    await runner.run("job9", str(tmp_deck), str(tmp_transcript), [], jobs)

    assert jobs["job9"].status == "error"
    assert "unregistered" in (jobs["job9"].error or "").lower()
