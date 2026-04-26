from __future__ import annotations

import anthropic

from app.core.config import get_settings

_STUB_RESPONSE: dict = {
    "role": "assistant",
    "content": [{"type": "text", "text": "stub response"}],
    "model": "stub",
    "stop_reason": "end_turn",
    "usage": {"input_tokens": 0, "output_tokens": 0},
}


async def complete(
    messages: list[dict],
    model: str,
    tools: list[dict] | None = None,
    system: str | None = None,
) -> dict:
    settings = get_settings()

    if settings.truth_llm == "stub":
        return _STUB_RESPONSE

    kwargs: dict = {
        "model": model,
        "max_tokens": 8192,
        "messages": messages,
    }
    if tools:
        kwargs["tools"] = tools
    if system:
        kwargs["system"] = system

    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    response = await client.messages.create(**kwargs)

    return {
        "role": response.role,
        "content": [
            (
                block.model_dump()
                if hasattr(block, "model_dump")
                else {"type": "text", "text": str(block)}
            )
            for block in response.content
        ],
        "model": response.model,
        "stop_reason": response.stop_reason,
        "usage": {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
        },
    }
