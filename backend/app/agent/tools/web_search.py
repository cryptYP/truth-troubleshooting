from __future__ import annotations

import asyncio

import structlog

from app.agent.tools import register
from app.core.config import get_settings

log = structlog.get_logger(__name__)


def _search_sync(query: str) -> dict:
    from tavily import TavilyClient

    settings = get_settings()
    api_key = settings.tavily_api_key
    if not api_key:
        return {"error": "TAVILY_API_KEY not configured", "query": query, "results": [], "text": ""}

    try:
        client = TavilyClient(api_key=api_key)
        response = client.search(query, max_results=5)
        results = []
        parts = []
        for r in response.get("results", []):
            url = r.get("url", "")
            title = r.get("title", "")
            content = r.get("content", "")
            results.append(
                {"title": title, "url": url, "content": content, "source_id": f"url:{url}"}
            )
            parts.append(f"{title}\n{content}")
        text = "\n\n".join(parts)
        log.info("web_search.done", query=query, n_results=len(results))
        return {"query": query, "results": results, "text": text}
    except Exception as exc:
        log.warning("web_search.error", query=query, error=str(exc))
        return {"error": str(exc), "query": query, "results": [], "text": ""}


@register("web_search")
async def web_search(query: str) -> dict:
    return await asyncio.to_thread(_search_sync, query)
