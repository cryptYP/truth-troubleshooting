from __future__ import annotations

from collections.abc import Callable
from typing import Any


class ToolNotAllowed(Exception):
    pass


REGISTRY: dict[str, Callable[..., Any]] = {}


def register(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
        REGISTRY[name] = fn
        return fn

    return decorator


async def call_tool(name: str, **kwargs: Any) -> Any:
    if name not in REGISTRY:
        raise ToolNotAllowed(f"Tool '{name}' is not in the registry")
    return await REGISTRY[name](**kwargs)


def _load_tools() -> None:
    # Import tool modules so they self-register against REGISTRY.
    # Done inside a function to satisfy E402 (module-level import order).
    from app.agent.tools import (
        fetch_url,  # noqa: F401
        github,  # noqa: F401
        pdf_parse,  # noqa: F401
        read_text_file,  # noqa: F401
        web_search,  # noqa: F401
    )


_load_tools()
