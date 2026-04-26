from __future__ import annotations

from pathlib import Path

from app.core.config import Settings

_REPO_ROOT = Path(__file__).resolve().parents[3]


def test_env_contract_keys_are_consistent() -> None:
    env_lines = (_REPO_ROOT / ".env.example").read_text().splitlines()
    keys = {
        line.split("=", 1)[0].strip()
        for line in env_lines
        if line.strip() and not line.lstrip().startswith("#") and "=" in line
    }

    assert "NEXT_PUBLIC_API_URL" in keys
    assert "NEXT_PUBLIC_API_BASE" not in keys
    assert "OPENAI_API_KEY" not in keys
    assert "KUZU_DB_PATH" not in keys

    expected_backend_keys = {
        "ANTHROPIC_API_KEY",
        "TAVILY_API_KEY",
        "GITHUB_TOKEN",
        "TRUTH_LLM",
        "API_HOST",
        "API_PORT",
    }
    assert expected_backend_keys.issubset(keys)


def test_settings_fields_match_env_contract() -> None:
    assert "truth_llm" in Settings.model_fields
    assert "anthropic_api_key" in Settings.model_fields
    assert "tavily_api_key" in Settings.model_fields
    assert "github_token" in Settings.model_fields
    assert "api_host" in Settings.model_fields
    assert "api_port" in Settings.model_fields


def test_frontend_reads_next_public_api_url() -> None:
    api_client = (_REPO_ROOT / "web" / "lib" / "api.ts").read_text()
    assert "NEXT_PUBLIC_API_URL" in api_client
    assert "NEXT_PUBLIC_API_BASE" not in api_client


def test_agent_prompt_matches_report_contract_constraints() -> None:
    prompt = (_REPO_ROOT / "backend" / "app" / "agent" / "prompt.md").read_text()

    assert "risks`: at least 3 items" in prompt
    assert 'citations may be empty only when `summary` is exactly `"data insufficient"`' in prompt
    assert "`bull` and `bear`: each item includes one or more `[source_id]` references" in prompt
    assert "`recommendation` must be exactly one of the three allowed values" in prompt
