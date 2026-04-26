from __future__ import annotations

from pathlib import Path

from app.agent.tools import pdf_parse as pdf_tool
from app.agent.tools import read_text_file as text_tool
from app.ingestion.pdf import parse_pdf
from app.ingestion.text import read_text


async def test_read_text_parses_vtt_and_uses_deterministic_source_id(tmp_path: Path) -> None:
    transcript = tmp_path / "call.vtt"
    transcript.write_text(
        "\n".join(
            [
                "WEBVTT",
                "",
                "NOTE speaker labels are unreliable",
                "ignore this note block line",
                "",
                "1",
                "00:00:05.000 --> 00:00:06.000",
                "First cue",
                "",
                "2",
                "00:01:10.200 --> 00:01:12.000 align:start",
                "Second cue",
                "continues",
            ]
        )
    )

    result = await read_text(str(transcript))
    assert result["error"] is None
    assert result["source_id"] == "transcript:t-00:00:05"
    assert result["text"] == "First cue\nSecond cue\ncontinues"


async def test_read_text_supports_mm_ss_vtt_timestamps(tmp_path: Path) -> None:
    transcript = tmp_path / "call-short.vtt"
    transcript.write_text("\n".join(["WEBVTT", "", "00:05.100 --> 00:06.000", "Quick cue"]))

    result = await read_text(str(transcript))
    assert result["error"] is None
    assert result["source_id"] == "transcript:t-00:00:05"
    assert result["text"] == "Quick cue"


async def test_parse_pdf_returns_page_anchored_chunks(monkeypatch, tmp_path: Path) -> None:
    class _FakePage:
        def __init__(self, text: str | None) -> None:
            self._text = text

        def extract_text(self) -> str | None:
            return self._text

    class _FakeReader:
        def __init__(self, _: str) -> None:
            self.pages = [_FakePage("Page one"), _FakePage(None)]

    fake_pdf = tmp_path / "deck.pdf"
    fake_pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr("pypdf.PdfReader", _FakeReader)

    result = await parse_pdf(str(fake_pdf))
    assert result["error"] is None
    assert result["source_ids"] == ["deck:p1", "deck:p2"]
    assert result["chunks"] == [
        {"page": 1, "text": "Page one", "source_id": "deck:p1"},
        {"page": 2, "text": "", "source_id": "deck:p2"},
    ]
    assert result["full_text"] == "[Page 1]\nPage one\n\n[Page 2]\n"


async def test_read_text_tool_reuses_ingestion_helper(monkeypatch) -> None:
    async def _fake_read_text(path: str) -> dict:
        return {"text": "hello", "source_id": "transcript:t-00:00:00", "path": path, "error": None}

    monkeypatch.setattr(text_tool, "read_text", _fake_read_text)
    result = await text_tool.read_text_file("/abs/transcript.txt")
    assert result == {
        "text": "hello",
        "source_id": "transcript:t-00:00:00",
        "path": "/abs/transcript.txt",
    }


async def test_pdf_tool_reuses_ingestion_helper(monkeypatch) -> None:
    async def _fake_parse_pdf(path: str) -> dict:
        return {
            "chunks": [{"page": 1, "text": "deck", "source_id": "deck:p1"}],
            "source_ids": ["deck:p1"],
            "full_text": "[Page 1]\ndeck",
            "path": path,
            "error": None,
        }

    monkeypatch.setattr(pdf_tool, "parse_pdf", _fake_parse_pdf)
    result = await pdf_tool.pdf_parse("/abs/deck.pdf")
    assert result == {
        "chunks": [{"page": 1, "text": "deck", "source_id": "deck:p1"}],
        "source_ids": ["deck:p1"],
        "full_text": "[Page 1]\ndeck",
    }
