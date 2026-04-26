from __future__ import annotations

import re

import httpx
import structlog

from app.agent.tools import register

log = structlog.get_logger(__name__)

_SCRIPT_STYLE_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.DOTALL | re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s{3,}")

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; Truth-VC-Bot/1.0)"}
_TIMEOUT = 15.0
_MAX_CHARS = 8000


def _strip_html(html: str) -> str:
    text = _SCRIPT_STYLE_RE.sub(" ", html)
    text = _TAG_RE.sub(" ", text)
    text = _WHITESPACE_RE.sub("\n\n", text)
    return text.strip()


@register("fetch_url")
async def fetch_url(url: str) -> dict:
    try:
        async with httpx.AsyncClient(
            headers=_HEADERS,
            timeout=_TIMEOUT,
            follow_redirects=True,
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            if "text" not in content_type and "html" not in content_type:
                return {
                    "url": url,
                    "text": f"[non-text response: {content_type}]",
                    "source_id": f"url:{url}",
                }
            raw = response.text
            text = _strip_html(raw)[:_MAX_CHARS]
            log.info("fetch_url.done", url=url, chars=len(text))
            return {"url": url, "text": text, "source_id": f"url:{url}"}
    except Exception as exc:
        log.warning("fetch_url.error", url=url, error=str(exc))
        return {"error": str(exc), "url": url, "text": "", "source_id": f"url:{url}"}
