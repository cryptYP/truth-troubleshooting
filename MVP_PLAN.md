# Truth — MVP Plan

A barebones, demo-able subset of `PLAN.md`. One agent, no graph DB, no SSE, no multi-page UI. The goal is a working laptop demo, not a production system.

---

## 1. What the MVP does

1. Analyst opens a single web page.
2. Uploads a pitch deck (PDF) + a transcript (plain text / `.txt` / `.md` / `.vtt`) + optional URLs (company site, GitHub repo, etc.).
3. Clicks **Analyze**. Backend kicks off a single Claude Sonnet 4.6 agent loop.
4. After ~1–3 minutes, the page renders a cited Bull/Bear IC memo.

That's it. No live trace, no graph viewer, no multi-company dashboard.

---

## 2. Stack (subset of PLAN.md §3)

| Layer             | Choice                                                                                                                                       |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| Backend           | Python 3.12 + FastAPI                                                                                                                        |
| Agent runtime     | Claude Agent SDK, **one** agent, single system prompt                                                                                        |
| LLM               | Claude Sonnet 4.6                                                                                                                            |
| Web search        | Tavily                                                                                                                                       |
| PDF parsing       | `pypdf`                                                                                                                                      |
| GitHub (optional) | `PyGithub`                                                                                                                                   |
| Storage           | Local FS only — `storage/uploads/` for files, `storage/reports/{id}.json` for memos. **In-memory dict** keyed by `company_id` for run state. |
| Frontend          | Next.js 15 + Tailwind + shadcn. **One page.** No routing, no SSE.                                                                            |
| Boot              | `make dev` — FastAPI :8000, Next :3000                                                                                                       |

**Dropped from PLAN.md:** KuzuDB, embeddings/`.npz`, OpenAI embeddings, SSE/tracing emitter, multi-page web app, contradiction-as-graph-edge, scoring profiles YAML, weighted numerical score.

---

## 3. The single agent

One Claude Sonnet 4.6 agent with one system prompt that lays out three internal jobs. The agent decides tool calls; we do not orchestrate sub-agents.

### Internal jobs (all done by the same agent in one loop)

1. **Insight extraction** — read deck + transcript + provided URLs; surface:
   - contradictions between sources,
   - hidden relations (founder ↔ company ↔ investor ↔ market),
   - value proposition,
   - value-degradation indicators (red flags, missing evidence, hand-wavy claims).
2. **Market research** — identify the company's market niche and the key players in that niche (Tavily searches + URL fetches).
3. **Devil's advocate** — produce ≥3 risks. If genuine risks < 3, fill with literal `"data insufficient"` placeholders. **No fabrication.**
4. **IC memo synthesis** — Bull case, Bear case, one-line recommendation (`Strong Pursue` | `Pursue` | `Pass`). No numerical score.

### Tool registry (the only tools the agent can call)

- `pdf_parse(path)` → page-anchored text chunks
- `read_text_file(path)` → returns text + a stable source id
- `web_search(query)` → Tavily
- `fetch_url(url)` → readable text
- `github_repo_metrics(url)` → optional, only if a GitHub URL was provided

Calling an unregistered tool raises. No `graph_write`, no `counter_signal_emit`, no embeddings tool.

### Citation rule (kept from PLAN.md)

Every item in `insights`, `market.key_players`, `bull`, `bear`, and `risks` must carry ≥1 citation pointing to a `source_id` (uploaded file or fetched URL) with a quoted snippet. Empty citations = validation failure.

---

## 4. API

Two endpoints. That's the entire backend surface.

```
POST /analyze
  multipart/form-data:
    deck:        file (PDF)
    transcript:  file (.txt | .md | .vtt)
    urls:        string[] (optional, repeated form key `urls`)
  → 202 { "job_id": "..." }

GET /report/{job_id}
  → 200 { "status": "running" }            while in progress
  → 200 { "status": "done", "report": ... } when complete
  → 200 { "status": "error", "message": ... } on failure
```

Job runs via `asyncio.create_task`. State lives in `app.state.jobs: dict[str, JobState]`. No DB, no queue, no Redis.

---

## 5. Report schema (Pydantic)

```python
class Source(BaseModel):
    source_id: str  # "deck:p4" | "transcript:t-00:12:30" | "url:https://..."
    title: str
    kind: Literal["deck", "transcript", "url"]

class Citation(BaseModel):
    source_id: str
    quote: str

class Insight(BaseModel):
    kind: Literal["contradiction", "hidden_relation", "value_prop", "value_degradation"]
    summary: str
    citations: list[Citation] = Field(min_length=1)  # enforced: >=1 citation required

class MarketPlayer(BaseModel):
    name: str
    note: str
    citations: list[Citation] = Field(min_length=1)  # enforced: >=1 citation required

class Market(BaseModel):
    niche: str
    key_players: list[MarketPlayer]
    citations: list[Citation] = Field(min_length=1)  # enforced: >=1 citation required

class Risk(BaseModel):
    summary: str                # may be literal "data insufficient"
    citations: list[Citation]   # may be empty ONLY if summary == "data insufficient"
    # model_validator enforces: non-placeholder risks must have >=1 citation

class Report(BaseModel):
    company_name: str
    insights: list[Insight] = Field(min_length=1)   # enforced: at least one insight
    market: Market
    risks: list[Risk] = Field(min_length=3)          # enforced: at least three risks
    bull: list[str]             # each item must contain >=1 [source_id] reference
    bear: list[str]             # e.g. "... [deck:p7] [url:https://...]"
    recommendation: Literal["Strong Pursue", "Pursue", "Pass"]
    sources: list[Source] = Field(min_length=1)      # registry of every source_id used
    # model_validator `validate_source_references` cross-checks all citation source_ids
    # against `sources`, and verifies every bull/bear entry contains a [source_id] ref
```

Note: `BullBearPoint` does not exist — bull and bear are `list[str]` directly. The
`validate_source_references` model validator on `Report` enforces that every `source_id`
appearing in any citation (insights, market players, market-level, risks) is registered
in `sources`, and that every bull/bear string contains at least one `[source_id]` bracket
reference pointing to a known source.

---

## 6. Frontend

A **single page** at `/`:

- `UploadForm` — file inputs for deck + transcript, textarea for URLs (one per line), Analyze button.
- After submit: poll `GET /report/{id}` every 2s. Show a spinner + the elapsed time.
- When `status == "done"`: render `ReportView` — sections for Insights, Market, Risks, Bull, Bear, Recommendation, Sources. Each citation is a small badge that expands to show the quote.

No live trace, no SSE, no Playwright suite, no second page.

---

## 7. Repo layout (delta from PLAN.md §10)

```
truth/
├── MVP_PLAN.md
├── Makefile                 # install, dev, check
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   │   └── analyze.py           # POST /analyze, GET /report/{id}
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   └── llm.py               # the only file that imports anthropic
│   │   ├── schemas/
│   │   │   └── report.py            # Citation, Insight, Market, Risk, Report
│   │   ├── ingestion/
│   │   │   ├── pdf.py               # pypdf
│   │   │   └── text.py              # .txt / .md / .vtt
│   │   ├── agent/
│   │   │   ├── runner.py            # single Agent SDK loop
│   │   │   ├── prompt.md            # the one system prompt
│   │   │   └── tools/
│   │   │       ├── pdf_parse.py
│   │   │       ├── read_text_file.py
│   │   │       ├── web_search.py
│   │   │       ├── fetch_url.py
│   │   │       └── github.py
│   │   └── jobs.py                  # in-memory JobState dict
│   └── tests/
│       └── unit/                    # tools + schema validation, LLM stubbed
└── web/
    ├── package.json
    └── app/
        ├── page.tsx                 # the only page
        └── components/
            ├── UploadForm.tsx
            ├── ReportView.tsx
            └── CitationBadge.tsx
```

Dropped vs `PLAN.md`: `graph/`, `tracing/`, `orchestrator/`, `scoring_profiles/`, all per-agent files except the one runner, all `/companies/...` routes, SSE endpoint.

---

## 8. Parallel implementation plan

The MVP collapses into **one shared contract step (S0)**, **four parallel tracks (A–D)**, and **one integration step (S1)**. A cohort of 4 engineers can hit the demo in two working sessions.

### S0 — Contracts & skeleton (collective, ~1 sitting, blocks everything else)

Done together at the kickoff. Once merged, all four tracks unblock simultaneously.

- Repo tree per §7, `Makefile`, `pyproject.toml`, `web/package.json`, `.env.example`, `make dev` boots both servers, `/healthz` returns 200.
- **`backend/app/schemas/report.py`** — every Pydantic model in §5, frozen.
- **`backend/app/agent/tools/__init__.py`** — tool registry interface + stub implementations of all 5 tools (real signatures, return canned data). This is the seam every track stubs against.
- **`backend/app/core/llm.py`** — empty wrapper exposing `async def complete(...)` and a `StubLLM` switch toggled by `TRUTH_LLM=stub` env var.
- **`backend/app/api/analyze.py`** — `POST /analyze` + `GET /report/{id}` returning a hardcoded fixture `Report`. Frontend can build against this immediately.
- **`backend/tests/fixtures/`** — sample deck PDF, sample transcript `.txt`, sample expected `Report` JSON.

### Parallel tracks (A, B, C, D run simultaneously after S0)

| Track                       | Owner | Scope                                                                                                                                                                             | Stubbed against                                                               | Definition of done                                                                                                             |
| --------------------------- | ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| **A — Ingestion & tools**   | Eng 1 | Real `pdf_parse`, `read_text_file`, `web_search` (Tavily), `fetch_url`, `github_repo_metrics`. Stable `source_id` strings.                                                        | n/a — pure functions                                                          | Each tool has a unit test. Tool registry swap from stubs → real implementations is a one-line change.                          |
| **B — Agent loop & prompt** | Eng 2 | `agent/runner.py` (Agent SDK loop), `agent/prompt.md` covering all four internal jobs, citation enforcement, schema validation.                                                   | Stubbed tools from S0, `StubLLM` for tests                                    | With `TRUTH_LLM=stub` returning a canned tool-use trace, runner produces a valid `Report`. Citation-missing case raises.       |
| **C — API & jobs**          | Eng 3 | Real `POST /analyze` (multipart save to `storage/uploads/`), `asyncio.create_task` job runner, `GET /report/{id}` polling, `storage/reports/{id}.json` persistence, error states. | Calls `runner.run(...)` which Eng 2 stubs to return the fixture report.       | Curl flow: upload → poll → done. Job state survives in-process. Errors surface as `status: "error"`.                           |
| **D — Frontend**            | Eng 4 | One-page UI: `UploadForm`, polling hook, `ReportView`, `CitationBadge` expandable quotes, loading + error states.                                                                 | Hardcoded `Report` endpoint from S0, then real `/analyze` once Track C lands. | Manual demo path works end-to-end against the S0 fixture endpoint. Switching to the real backend is zero-code on the frontend. |

All four tracks live on separate branches, merge independently into `main`, and never touch each other's files.

### S1 — Integration & real-API smoke (collective, ~1 short sitting)

After A–D merge:

1. Track B swaps stub tools → Track A's real tools (one-line registry change).
2. Track C wires `runner.run(...)` to Track B's real runner (replace stub).
3. Set `TRUTH_LLM=anthropic`, run the demo script in §10 against `fixtures/`.
4. Tighten the system prompt based on what the live model actually emits.

### Dependency DAG

```
                S0 (contracts + stubs)
                       │
        ┌──────┬───────┴───────┬───────┐
        ▼      ▼               ▼       ▼
        A      B               C       D
        │      │               │       │
        └──────┴──────┬────────┴───────┘
                      ▼
                     S1 (integrate + live smoke)
```

Critical path is **S0 → (longest of A/B/C/D) → S1** — three sequential steps instead of seven. The previous M1–M6 chain is gone.

### Why this works

- **Pydantic schema is the contract.** Once `Report` is frozen in S0, Track B can produce one and Track D can render one without ever talking.
- **Tool registry is the seam.** Track B writes against stub tools; Track A swaps in real ones at integration with no agent-code change.
- **`StubLLM` is the seam for the API.** Track C never needs a real Claude key during development.
- **Fixture endpoint is the seam for the UI.** Track D never needs a working agent during development.

---

## 9. Explicit non-goals for the MVP

In addition to everything in `PLAN.md` §4, the MVP also drops:

- KuzuDB and any graph storage.
- Embeddings, vector search, semantic chunk retrieval.
- SSE / live trace viewer / `AgentStep` logging.
- Multi-agent orchestration, fan-out, sub-agents.
- Per-agent prompts (there is one prompt).
- Scoring profile YAML and weighted numerical score.
- Multi-page web app and company list.
- Playwright suite.
- The `CONTRADICTS` graph edge (contradictions are just `Insight{kind: "contradiction"}` items in the report).

Anything dropped here can be re-added later by following `PLAN.md` — the MVP is intentionally a strict subset.

---

## 10. Demo script

1. `make dev`, open `localhost:3000`.
2. Upload fixture deck (contains `$10k MRR` claim) + fixture transcript (founder says it's projected) + the company URL.
3. Click **Analyze**. Spinner runs ~1–2 minutes.
4. Report renders. Under **Insights**, a `contradiction` card calls out the MRR mismatch with both quoted sources. **Market** lists the niche + 3–5 key players with citations. **Risks** has ≥3 items. **Bull/Bear/Recommendation** populated.
5. Click any citation badge → the source quote expands inline.

If steps 1–5 work on a laptop, the MVP is done.
