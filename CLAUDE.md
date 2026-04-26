# CLAUDE.md — Truth repo guardrails

Scope: this repo only. Do **not** inherit from higher-level `CLAUDE.md` files. These rules override any conflicting personal or global preferences.

---

## What we're building

**Truth** is an agentic ATS for pre-seed / seed VC due diligence. An analyst uploads a pitch deck and a founder-call transcript; six Claude-powered agents research and evaluate the company in parallel and produce a cited Bull/Bear IC memo where every claim links back to a source. A live trace viewer shows each agent's reasoning as it runs. This is a hackathon demo build — local-only, `make dev` — not production.

---

## Stack lock

The stack is frozen. Do not swap components, do not "upgrade" to alternatives, do not add parallel paths.

- **Python 3.12** + **FastAPI** (backend)
- **Claude Agent SDK** for all agent orchestration
- **KuzuDB** (embedded graph DB, file in `storage/`)
- **Next.js 15** + **Tailwind** + **shadcn/ui** + **TypeScript strict** (web)
- **Claude Sonnet 4.6** primary LLM; **Claude Haiku 4.5** for cheap extraction + web-search fallback
- **Tavily** for web search
- **PyGithub** for GitHub metrics
- **pypdf** for deck parsing
- **OpenAI `text-embedding-3-small`** for embeddings
- `make` as the only task runner; `uv` for Python deps; `pnpm` for Node

---

## Non-goals (reject PRs that add these)

- LinkedIn / Twitter / X scraping (ToS + signal quality)
- CVE scanning, dependency-vuln scraping, any security auditing of target-company code
- Paid market-intel APIs (CB Insights, PitchBook, Crunchbase paid tier, etc.)
- Neo4j, Postgres, Redis, SQLite — KuzuDB only
- LangGraph, LangChain, LlamaIndex, CrewAI — Agent SDK only
- Docker, Docker Compose, Dockerfiles — local dev only
- Any form of auth (login, API keys on our side, JWT, sessions)
- Remote deploy targets (Vercel, Render, Fly, AWS)
- CI/CD (GitHub Actions, etc.) — `make check` runs locally, that is the bar
- Mobile / responsive design work beyond what Tailwind gives for free
- A debate loop between agents
- Learned / tuned scoring weights — weights live in `backend/scoring_profiles/` as YAML
- Streaming graph mutations to the frontend — the trace viewer is append-only event log

If a ticket requires one of these, escalate — don't just do it.

---

## Coding rules

### Backend (Python)

- **Async everywhere.** Every route, every tool, every service method is `async def`. No sync I/O in request paths. Blocking libs (e.g. `pypdf`, `PyGithub`) go through `asyncio.to_thread`.
- **Thin API handlers.** Route functions in `backend/app/api/` only unpack/validate request, call a service, return a response. No business logic in handlers.
- **Pydantic at every boundary.** Every agent output must validate against a Pydantic schema defined in `backend/app/schemas/`. If it doesn't validate, it's a bug — don't catch-and-ignore.
- **Every agent output contains ≥1 citation.** A `citations: list[Source]` field with at least one entry, or an explicit `llm_estimate: true` tag on the specific field. Empty citations list is a test failure.
- **No `print`.** Use `structlog` via `app/core/logging.py`. Log records are JSON; agent traces go through the tracer, not stdout.
- **LLM calls only via `app/core/llm.py`.** Never `import anthropic` anywhere else in the codebase. The wrapper handles retries, tracing, model selection, and token accounting. `grep -r "import anthropic" backend/app` should return exactly one hit.
- **Tools register themselves** in `backend/app/agents/tools/__init__.py`. An agent can only invoke tools in its declared registry — enforce in the agent constructor.
- **Graph writes only via the `graph_write` tool.** No raw `conn.execute("CREATE ...")` from agent code. Services may write directly; agents may not.

### Frontend (Next.js)

- **Server components by default.** Add `"use client"` only when you need state, effects, or browser APIs — and justify it in the PR description.
- **No direct DB access from the frontend.** Everything goes through the FastAPI backend. No KuzuDB client, no embeddings, no secrets in `web/`.
- **TypeScript strict.** No `any`, no `@ts-ignore`, no `as unknown as X` to silence the checker. If a type is wrong, fix the type.
- **shadcn/ui components** from `web/components/ui/`. Do not install a second UI library.
- **Tailwind only.** No CSS-in-JS, no CSS modules, no styled-components.

---

## Scope discipline

- **One task per commit.** If you're fixing a bug, fix the bug. Don't also rename variables "while you're there." Don't refactor the adjacent file.
- **No opportunistic refactors.** Unrelated code stays untouched. Note it in `PLAN.md` or file an issue instead.
- **No config flags for hypothetical futures.** No `ENABLE_X_FEATURE` env vars for things nobody is using. Add flags when the second caller shows up, not before.
- **No "framework" extraction.** Two call sites do not a framework make. Extract on the third, not the first.
- **Delete dead code in the same PR that made it dead.**

---

## Testing rules

- **Every agent has unit tests** in `backend/tests/unit/agents/` with the LLM stubbed. Stub via the `app/core/llm.py` seam — no real Anthropic calls in unit tests, ever.
- **Service tests** in `backend/tests/unit/services/` run against an ephemeral KuzuDB file under `tmp_path`. No shared DB state between tests.
- **One e2e test** in `backend/tests/e2e/` drives the full upload → memo path with the LLM stubbed and completes in **under 90 seconds** on a laptop. This test is the canary; if it's slow, something regressed.
- **Fixtures** live in `backend/tests/fixtures/`. Do not check real founder PII into fixtures — synthetic data only.
- **Frontend tests** in `web/tests/` use Playwright against the stubbed backend. Hit the critical path (upload → trace → memo); do not chase component-level coverage.

---

## Commit / PR rules

- **One task per commit**, titled with the task ID from `PLAN.md`, e.g. `H3-transcript-agent: extract claims from deck`.
- **`make check` must pass locally** before you push. That runs `ruff`, `mypy`, `pytest`, `tsc --noEmit`, `eslint`. No CI runs this — the only enforcement is you and review.
- **PR descriptions** state: the task ID, what changed, how it was tested, and any non-goal rule it is near (so reviewers can sanity-check).
- **No force-push to `main`.** Rebase your own branch freely.
- **Do not merge your own PR** without at least a self-review pass where you read the diff top to bottom.
- **Secrets never in commits.** `.env` is gitignored; if you leak a key, rotate it *then* tell the team.
