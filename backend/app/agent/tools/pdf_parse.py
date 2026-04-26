from __future__ import annotations

import structlog

from app.agent.tools import register
from app.ingestion.pdf import parse_pdf

log = structlog.get_logger(__name__)


@register("pdf_parse")
async def pdf_parse(path: str) -> dict:
    result = await parse_pdf(path)
    if result["error"] is None:
        log.info("pdf_parse.done", path=path, pages=len(result["chunks"]))
    else:
        log.warning("pdf_parse.error", path=path, error=result["error"])
    return {
        "chunks": result["chunks"],
        "source_ids": result["source_ids"],
        "full_text": result["full_text"],
        **({"error": result["error"]} if result["error"] else {}),
    }
