from __future__ import annotations

import structlog

from app.agent.tools import register
from app.ingestion.text import read_text

log = structlog.get_logger(__name__)


@register("read_text_file")
async def read_text_file(path: str) -> dict:
    result = await read_text(path)
    if result["error"] is None:
        log.info("read_text_file.done", path=path, chars=len(result["text"]))
    else:
        log.warning("read_text_file.error", path=path, error=result["error"])
    return {
        "text": result["text"],
        "source_id": result["source_id"],
        "path": result["path"],
        **({"error": result["error"]} if result["error"] else {}),
    }
