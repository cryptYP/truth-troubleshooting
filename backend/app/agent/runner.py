from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import structlog
from pydantic import ValidationError

from app.agent.tools import REGISTRY, ToolNotAllowed, call_tool
from app.jobs import JobState
from app.schemas.report import Report

log = structlog.get_logger(__name__)

_PROMPT = Path(__file__).with_name("prompt.md")
_MAX_TURNS = 25
_MAX_TOKENS = 8192
_MODEL = "claude-sonnet-4-6"

_TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "name": "pdf_parse",
        "description": (
            "Parse a PDF file at the given path into page-anchored text chunks. "
            "Returns a dict with 'chunks' (list of {page, text, source_id}) and 'source_ids'. "
            "source_ids follow the pattern 'deck:p1', 'deck:p2', etc."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Absolute filesystem path to the PDF file.",
                }
            },
            "required": ["path"],
        },
    },
    {
        "name": "read_text_file",
        "description": (
            "Read a plain-text file (.txt, .md, .vtt) at the given path. "
            "Returns a dict with 'text' and 'source_id'. "
            "For .vtt files, source_ids follow 'transcript:t-HH:MM:SS' format. "
            "For .txt/.md files, source_ids follow 'transcript:line-N' format."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Absolute filesystem path to the text file.",
                }
            },
            "required": ["path"],
        },
    },
    {
        "name": "web_search",
        "description": (
            "Search the web via Tavily. Use for market research, competitor information, "
            "funding news, and recent developments about the company or its sector."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query string.",
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "fetch_url",
        "description": (
            "Fetch and extract readable text from a URL. Use for company websites, "
            "blog posts, press releases, and news articles. "
            "source_id will be 'url:<url>'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The URL to fetch.",
                }
            },
            "required": ["url"],
        },
    },
    {
        "name": "github_repo_metrics",
        "description": (
            "Fetch GitHub repository metrics: stars, forks, commit frequency, "
            "top contributors, and open issues. Only call this if a GitHub URL was provided."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "GitHub repository URL, e.g. https://github.com/owner/repo.",
                }
            },
            "required": ["url"],
        },
    },
]


def _build_user_message(deck_path: str, transcript_path: str | None, urls: list[str]) -> str:
    lines = [
        "Analyze this startup. The following files have been uploaded:",
        f"  Pitch deck (PDF): {deck_path}",
    ]
    if transcript_path:
        lines.append(f"  Founder call transcript: {transcript_path}")
    else:
        lines.append("  Founder call transcript: not provided")
    if urls:
        lines.append("Additional URLs to research:")
        for url in urls:
            lines.append(f"  {url}")
    lines += [
        "",
        "Use the available tools to read all files and research the company.",
        "When you have gathered sufficient evidence, output your complete analysis",
        "as a single valid JSON object matching the Report schema in the system prompt.",
        "Output ONLY the JSON object — no preamble, no markdown fences, no trailing text.",
    ]
    return "\n".join(lines)


def _extract_json(content: list[dict[str, Any]]) -> str:
    for block in content:
        if block.get("type") == "text":
            text = block["text"].strip()
            # Strip ```json ... ``` or ``` ... ``` fences
            fenced = re.search(r"```(?:json)?\s*(\{.*})\s*```", text, re.DOTALL)
            if fenced:
                return fenced.group(1).strip()
            if text.startswith("{"):
                return text
            decoder = json.JSONDecoder()
            for idx, char in enumerate(text):
                if char != "{":
                    continue
                try:
                    _, end = decoder.raw_decode(text[idx:])
                    return text[idx : idx + end].strip()
                except ValueError:
                    continue
    return ""


async def _dispatch_tool(name: str, tool_input: dict[str, Any]) -> str:
    try:
        result = await call_tool(name, **tool_input)
        return json.dumps(result)
    except ToolNotAllowed as exc:
        log.warning("runner.tool_not_allowed", tool=name, error=str(exc))
        return json.dumps({"error": f"Tool '{name}' is not registered."})
    except Exception as exc:
        log.warning("runner.tool_error", tool=name, error=str(exc))
        return json.dumps({"error": str(exc)})


def _normalize_content(content: list[Any]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for block in content:
        if isinstance(block, dict):
            normalized.append(block)
            continue
        if hasattr(block, "model_dump"):
            dumped = block.model_dump()
            if isinstance(dumped, dict):
                normalized.append(dumped)
                continue
        normalized.append({"type": "text", "text": str(block)})
    return normalized


def _build_sdk_tools(llm_module: Any, tool_not_allowed_errors: list[str]) -> list[Any]:
    missing_tools = [tool["name"] for tool in _TOOL_SCHEMAS if tool["name"] not in REGISTRY]
    if missing_tools:
        raise ToolNotAllowed(
            f"Tool schema contains unregistered tools: {', '.join(sorted(missing_tools))}"
        )

    sdk_tools: list[Any] = []
    beta_async_tool = llm_module.anthropic.lib.tools.beta_async_tool

    for schema in _TOOL_SCHEMAS:
        tool_name = schema["name"]

        async def _tool_fn(__tool_name: str = tool_name, **kwargs: Any) -> str:
            try:
                result = await call_tool(__tool_name, **kwargs)
                return json.dumps(result)
            except ToolNotAllowed as exc:
                tool_not_allowed_errors.append(str(exc))
                raise RuntimeError(str(exc)) from exc
            except Exception as exc:
                log.warning("runner.tool_error", tool=__tool_name, error=str(exc))
                raise RuntimeError(str(exc)) from exc

        sdk_tools.append(
            beta_async_tool(
                _tool_fn,
                name=schema["name"],
                description=schema["description"],
                input_schema=schema["input_schema"],
            )
        )

    return sdk_tools


async def _run_custom_loop(
    *,
    complete: Callable[..., Any],
    messages: list[dict[str, Any]],
    system: str,
) -> list[dict[str, Any]]:
    last_content: list[dict[str, Any]] = []

    for _ in range(_MAX_TURNS):
        response = await complete(
            messages=messages,
            model=_MODEL,
            tools=_TOOL_SCHEMAS,
            system=system,
        )

        content: list[dict[str, Any]] = response.get("content", [])
        messages.append({"role": "assistant", "content": content})
        last_content = content

        stop_reason = response.get("stop_reason")
        if stop_reason == "end_turn":
            return last_content

        if stop_reason == "tool_use":
            tool_results = []
            for block in content:
                if block.get("type") == "tool_use":
                    result_str = await _dispatch_tool(block["name"], block.get("input", {}))
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block["id"],
                            "content": result_str,
                        }
                    )
            if tool_results:
                messages.append({"role": "user", "content": tool_results})
            continue

        return last_content

    raise ValueError(f"Agent exceeded {_MAX_TURNS} turns without finishing.")


async def _run_agent_sdk_loop(
    *,
    messages: list[dict[str, Any]],
    system: str,
) -> list[dict[str, Any]]:
    from app.core import llm  # keep anthropic import in llm.py only

    settings = llm.get_settings()
    if settings.truth_llm == "stub":
        response = await llm.complete(
            messages=messages,
            model=_MODEL,
            tools=_TOOL_SCHEMAS,
            system=system,
        )
        return response.get("content", [])

    tool_not_allowed_errors: list[str] = []
    sdk_tools = _build_sdk_tools(llm, tool_not_allowed_errors)
    client = llm.anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    runner = client.beta.messages.tool_runner(
        max_tokens=_MAX_TOKENS,
        messages=messages,
        model=_MODEL,
        system=system,
        tools=sdk_tools,
        max_iterations=_MAX_TURNS,
    )
    final_message = await runner.until_done()

    if tool_not_allowed_errors:
        raise ToolNotAllowed(tool_not_allowed_errors[0])

    return _normalize_content(list(final_message.content))


async def _parse_report(
    raw_json: str,
    complete: Callable[..., Any],
    messages: list[dict[str, Any]],
    system: str,
) -> Report:
    """Parse and validate raw_json as a Report, with one retry on failure."""
    try:
        report = Report.model_validate_json(raw_json)
    except (ValidationError, ValueError) as first_err:
        log.warning("runner.validation_retry", error=str(first_err))
        fix_resp = await complete(
            messages=messages
            + [
                {
                    "role": "user",
                    "content": (
                        f"Your JSON output failed schema validation:\n{first_err}\n\n"
                        "Fix it and output ONLY the corrected JSON object."
                    ),
                }
            ],
            model=_MODEL,
            system=system,
        )
        raw_json = _extract_json(fix_resp.get("content", []))
        report = Report.model_validate_json(raw_json)

    return report


async def run(
    job_id: str,
    deck_path: str,
    transcript_path: str | None,
    urls: list[str],
    jobs_dict: dict[str, JobState],
    *,
    _complete: Callable[..., Any] | None = None,
) -> None:
    from app.core import llm  # keep anthropic import in llm.py only

    complete = _complete if _complete is not None else llm.complete
    log.info("runner.start", job_id=job_id)

    try:
        system = _PROMPT.read_text()
        user_msg = _build_user_message(deck_path, transcript_path, urls)
        messages: list[dict[str, Any]] = [{"role": "user", "content": user_msg}]
        if _complete is not None:
            last_content = await _run_custom_loop(
                complete=complete,
                messages=messages,
                system=system,
            )
        else:
            last_content = await _run_agent_sdk_loop(messages=messages, system=system)

        raw_json = _extract_json(last_content)
        if not raw_json:
            raise ValueError("Agent did not produce a JSON report in its final message.")

        report = await _parse_report(raw_json, complete, messages, system)
        jobs_dict[job_id] = JobState(status="done", report=report)
        log.info("runner.done", job_id=job_id)

    except Exception as exc:
        log.error("runner.error", job_id=job_id, error=str(exc))
        jobs_dict[job_id] = JobState(status="error", error=str(exc))
