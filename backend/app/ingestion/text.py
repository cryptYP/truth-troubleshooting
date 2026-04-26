from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import TypedDict

DEFAULT_TRANSCRIPT_SOURCE_ID = "transcript:line-1"
_VTT_TIMESTAMP_RANGE_RE = re.compile(
    r"^(?:(\d{2,}):)?(\d{2}):(\d{2})\.\d+\s+-->\s+(?:(\d{2,}):)?(\d{2}):(\d{2})\.\d+(?:\s+.*)?$"
)
_VTT_START_TIMESTAMP_RE = re.compile(r"(?:(\d{2,}):)?(\d{2}):(\d{2})\.\d+")


class TextReadResult(TypedDict):
    text: str
    source_id: str
    path: str
    error: str | None


def transcript_source_id(hours: int, minutes: int, seconds: int) -> str:
    return f"transcript:t-{hours:02d}:{minutes:02d}:{seconds:02d}"


def _extract_vtt_first_source_id(raw: str) -> str:
    match = _VTT_START_TIMESTAMP_RE.search(raw)
    if not match:
        return DEFAULT_TRANSCRIPT_SOURCE_ID

    if match.group(1) is None:
        hours = 0
        minutes = int(match.group(2))
        seconds = int(match.group(3))
    else:
        hours = int(match.group(1))
        minutes = int(match.group(2))
        seconds = int(match.group(3))
    return transcript_source_id(hours, minutes, seconds)


def parse_vtt(raw: str) -> tuple[str, str]:
    source_id = _extract_vtt_first_source_id(raw)
    lines: list[str] = []
    in_note_block = False

    for line in raw.splitlines():
        stripped = line.strip()

        if in_note_block:
            if stripped == "":
                in_note_block = False
            continue
        if stripped.startswith("NOTE"):
            in_note_block = True
            continue

        if stripped in {"WEBVTT", ""}:
            continue
        if stripped.isdigit():
            continue
        if _VTT_TIMESTAMP_RANGE_RE.match(stripped):
            continue
        lines.append(stripped)

    return "\n".join(lines).strip(), source_id


def _read_text_sync(path: str) -> TextReadResult:
    text_path = Path(path)
    if not text_path.exists():
        return {
            "text": "",
            "source_id": DEFAULT_TRANSCRIPT_SOURCE_ID,
            "path": path,
            "error": "file not found",
        }

    try:
        raw = text_path.read_text(encoding="utf-8", errors="replace")
        if text_path.suffix.lower() == ".vtt":
            text, source_id = parse_vtt(raw)
        else:
            text = raw
            lines = raw.splitlines()
            first_line = next((i + 1 for i, line in enumerate(lines) if line.strip()), 1)
            source_id = f"transcript:line-{first_line}"

        return {"text": text, "source_id": source_id, "path": path, "error": None}
    except Exception as exc:
        return {
            "text": "",
            "source_id": DEFAULT_TRANSCRIPT_SOURCE_ID,
            "path": path,
            "error": str(exc),
        }


async def read_text(path: str) -> TextReadResult:
    return await asyncio.to_thread(_read_text_sync, path)
