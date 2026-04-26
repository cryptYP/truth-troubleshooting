from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TypedDict


class PdfChunk(TypedDict):
    page: int
    text: str
    source_id: str


class PdfParseResult(TypedDict):
    chunks: list[PdfChunk]
    source_ids: list[str]
    full_text: str
    path: str
    error: str | None


def deck_page_source_id(page: int) -> str:
    return f"deck:p{page}"


def _parse_pdf_sync(path: str) -> PdfParseResult:
    from pypdf import PdfReader

    pdf_path = Path(path)
    if not pdf_path.exists():
        return {
            "chunks": [],
            "source_ids": [],
            "full_text": "",
            "path": path,
            "error": f"file not found: {path}",
        }

    try:
        reader = PdfReader(str(pdf_path))
        chunks: list[PdfChunk] = []
        full_text_parts: list[str] = []
        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            source_id = deck_page_source_id(page_number)
            chunks.append({"page": page_number, "text": text, "source_id": source_id})
            full_text_parts.append(f"[Page {page_number}]\n{text}")

        return {
            "chunks": chunks,
            "source_ids": [chunk["source_id"] for chunk in chunks],
            "full_text": "\n\n".join(full_text_parts),
            "path": path,
            "error": None,
        }
    except Exception as exc:
        return {
            "chunks": [],
            "source_ids": [],
            "full_text": "",
            "path": path,
            "error": str(exc),
        }


async def parse_pdf(path: str) -> PdfParseResult:
    return await asyncio.to_thread(_parse_pdf_sync, path)
