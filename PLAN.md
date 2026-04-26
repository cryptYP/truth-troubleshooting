# Truth — Hackathon Plan (HBSA × Anthropic)

## 1. Context

Truth is a multi-agent venture evaluation engine built for the HBSA × Anthropic hackathon. Pre-seed and seed VC analysts currently juggle decks, transcripts, OSINT, GitHub audits, and market research across a dozen disconnected tools, and the resulting IC memos carry no traceability and no institutional memory. Truth collapses that workflow into a six-agent swarm orchestrated by the Claude Agent SDK: an analyst uploads a deck and a call transcript, agents research and cross-reference in parallel against a KuzuDB Deal Graph, and the output is a cited Bull/Bear IC memo where every claim links back to the exact source quote. The human story — borrowed directly from PRD §8 — is Maya, a first-gen founder in Fresno with a genuinely great idea and no warm intro to a Felicis partner. Truth means her deck gets a real evaluation, her claims get checked fairly, her follow-up gets prepared properly. We are not replacing the VC; we are giving 10x more founders a seat at the table.

---

## 2. Hackathon Goal & Demo Moment

**Single win condition: Phase 2 — contradiction detection.** That is the demo we are optimizing for. Phases 1 and 3 exist as the surrounding scaffolding, but the judge-facing moment is Phase 2 working live on a laptop.

The demo moment, walked through as it will land on stage:

1. The analyst uploads a pitch deck. Within a few seconds the intake view shows extracted claims, including a prominent traction line: **"$10k MRR."**
2. The analyst then uploads a founder interview transcript from the first meeting.
3. The Transcript Agent ingests the transcript, cross-references every extracted claim against the existing Deal Graph, and notices the founder casually said the $10k figure was *projected*, not realized.
4. A **`CounterSignal` card** slides into the live trace stream with red/yellow styling, quoting both the deck page and the transcript timestamp side by side, and updates the company risk profile.
5. A sharper follow-up question ("What is your current realized MRR, and when did you close the last paying customer?") regenerates automatically for round two.

That is the whole demo. Everything else in this plan exists to make that moment feel inevitable.

---

## 3. Locked Decisions

| Decision                  | Choice                                                                                 |
| ------------------------- | -------------------------------------------------------------------------------------- |
| Backend language          | Python 3.12                                                                            |
| API framework             | FastAPI                                                                                |
| Multi-agent orchestration | **Claude Agent SDK** (sub-agents + tool registries + persistent memory)                |
| Primary LLM               | Claude Sonnet 4.6                                                                      |
| Fallback LLM              | Claude Haiku 4.5 (cheap extraction, classification, reasoning-search fallback)         |
| Graph store               | **KuzuDB embedded**, single file at `storage/deal_graph.kuzu`                          |
| Embeddings                | OpenAI `text-embedding-3-small` (1536-dim)                                             |
| Embedding store           | Sidecar `.npz` file at `storage/embeddings.npz` (KuzuDB has no native vector type yet) |
| Web search                | Tavily API                                                                             |
| GitHub data               | `PyGithub` (public API + optional PAT)                                                 |
| PDF ingestion             | `pypdf`                                                                                |
| Object / file storage     | Local filesystem (`./storage/`)                                                        |
| Frontend                  | Next.js 15 App Router + Tailwind 4 + shadcn/ui, TypeScript strict                      |
| Streaming                 | Server-Sent Events (SSE) from FastAPI → Next.js `EventSource`                          |
| Local boot                | `make dev` — runs backend + frontend natively. No Docker.                              |

**Not in stack:** Postgres, pgvector, Redis, arq, alembic, docker-compose, Neo4j, LangGraph.

---

## 4. Explicit Non-Goals

We will reject PRs or scope creep that adds any of the following during the hackathon:

- LangGraph or any orchestration framework other than the Claude Agent SDK.
- Postgres, pgvector, or any relational DB.
- Neo4j or any non-Kuzu graph DB.
- Redis, arq, or any background-worker queue.
- Alembic or any migration system (Kuzu schema is code-declared at boot).
- docker-compose, Dockerfiles, Kubernetes, any container setup.
- CI / GitHub Actions / remote test runners. `make check` runs locally.
- Auth, logins, API keys, multi-tenancy. Single user on `localhost`.
- Remote deployment of any kind.
- Mobile or responsive design beyond basic desktop layout.
- LinkedIn or Twitter scraping (ToS risk).
- CVE scans, dependency vulnerability databases, code execution on cloned repos.
- Paid market-intel APIs (CB Insights, PitchBook, Crunchbase paid tier).
- **Debate loop between agents.** Removed from the old plan. Not in the PRD, too heavy for hackathon timeline.
- Learned agent weights or any RL. Weights are static YAML.
- Streaming graph updates / webhooks. New evidence arrives when the user uploads a file; ingestion is synchronous; the next agent run sees the new graph state.

---

## 5. Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                   Next.js 15 (App Router, Tailwind 4)              │
│  /companies/new   /companies/[id]   /companies/[id]/trace  /memo   │
└─────────────┬──────────────────────────────────┬───────────────────┘
              │ REST (JSON)                      │ SSE (trace events)
┌─────────────▼──────────────────────────────────▼───────────────────┐
│                        FastAPI  (backend/app)                      │
│  POST /companies   POST /companies/{id}/documents                  │
│  POST /companies/{id}/runs   GET  /runs/{id}/stream  (SSE)         │
│  GET  /companies/{id}/memo   GET  /companies/{id}/graph            │
└────────┬───────────────────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────┐       ┌──────────────────────────┐
│  Claude Agent SDK Orchestrator │──────▶│  Tracing Emitter         │
│  (intake → fan-out → DA →      │       │  (in-proc pub/sub → SSE) │
│   scoring → IC Memo)           │       └──────────────────────────┘
└──┬────┬────┬────┬────┬────┬────┘
   │    │    │    │    │    │
   ▼    ▼    ▼    ▼    ▼    ▼
┌────┐┌────┐┌────┐┌────┐┌────┐┌────────┐
│Trn ││OS  ││Tech││Mkt ││DA  ││IC Memo │   each agent = sub-agent
│scr ││INT ││Aud ││    ││    ││        │   + allowlisted tool set
└─┬──┘└─┬──┘└─┬──┘└─┬──┘└─┬──┘└───┬────┘
  └─────┴─────┴─────┴─────┴───────┘
                 │
                 ▼
    ┌─────────────────────────────┐
    │  Storage                    │
    │   storage/deal_graph.kuzu   │  ← KuzuDB embedded
    │   storage/embeddings.npz    │  ← vector sidecar
    │   storage/uploads/          │  ← raw decks, transcripts, PDFs
    └─────────────────────────────┘
```

There is no worker queue. The FastAPI request that starts a run kicks off the Claude Agent SDK orchestrator in a background task (`asyncio.create_task`) and returns a `run_id`; the client subscribes to the SSE stream for trace events.

---

## 6. Deal Graph Schema (KuzuDB)

Declared in `backend/app/graph/schema.py` and applied on boot. No migrations — the schema is reset only when we bump a schema version constant.

### Nodes

| Node         | Key properties                                                                                                                         |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| `Company`    | id, name, stage, sector, website, created_at                                                                                           |
| `Person`     | id, full_name, role, linkedin_url, bio                                                                                                 |
| `Market`     | id, name, parent_id, notes                                                                                                             |
| `Source`     | id, type (deck\|transcript\|url\|github_repo\|market_report\|note), url, storage_key, title, content_hash, ingested_at                 |
| `Claim`      | id, subject_type, subject_id, predicate, object_value, confidence, llm_estimate                                                        |
| `Signal`     | id, company_id, kind, direction, strength, summary, created_at                                                                         |
| `Competitor` | id, name, url, notes                                                                                                                   |
| `Run`        | id, company_id, status, profile_id, started_at, finished_at                                                                            |
| `AgentStep`  | id, run_id, agent_name, step_type, parent_step_id, input, thought, tool_name, tool_input, tool_output, output, started_at, finished_at |
| `Memo`       | id, run_id, company_id, bull_case, bear_case, recommendation, score, rendered_html                                                     |
| `Citation`   | id, claim_id, signal_id, source_id, quote, page, locator                                                                               |
| `Chunk`      | id, source_id, text, chunk_index, embedding_key, metadata                                                                              |

### Relations

`FOUNDED`, `WORKS_AT`, `COMPETES_WITH`, `IN_MARKET`, `CITES`, `CONTRADICTS`, `SUPPORTS`, `DERIVED_FROM`, `HAS_CITATION`, `PART_OF_RUN`, `PRODUCED_MEMO`.

`Chunk` nodes hold an `embedding_key` (stable string ID); the actual 1536-dim float vectors live in `storage/embeddings.npz` keyed by that same ID. We reload the npz into a numpy matrix at boot and do cosine-similarity search in-process. **Kuzu has no native vector type yet**, so this sidecar is the pragmatic workaround for the hackathon. Swap to Kuzu vectors (or pgvector) post-hackathon with no change to agent interfaces.

---

## 7. The Six Agents

All agents share an `Agent` base in `backend/app/agents/base.py` that enforces:

- a system prompt loaded from `backend/app/agents/prompts/<name>.md`,
- an allowlisted tool registry (calling an unregistered tool raises),
- a Pydantic output schema from `backend/app/schemas/agent_outputs.py`,
- citation enforcement (every outgoing claim/signal/risk has ≥1 `source_id`),
- a `thought` string emitted before every tool call, fed to the tracing emitter.

| #   | Agent                  | Role                                     | Input                                     | Tools (registry)                                                                             | Output schema                        | Demo contribution                                                                                                                                                                                                                                                    |
| --- | ---------------------- | ---------------------------------------- | ----------------------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Transcript Agent**   | Extracts claims + detects contradictions | Deck PDF, transcript file, URLs           | `pdf_parse`, `transcript_chunker`, `graph_read`, `graph_write`, `counter_signal_emit`        | `ExtractedThesis`, `CounterSignal[]` | **This is the wow agent.** Runs first on the deck; reruns on every new transcript; compares every new claim to existing Claims in the Deal Graph; emits `CounterSignal` events straight to the SSE stream when the predicate matches and the object_value disagrees. |
| 2   | OSINT Agent            | Founder history, network mapping         | `ExtractedThesis`, founder names          | `web_search` (Tavily), `fetch_url`, `graph_read`, `graph_write`                              | `OSINTReport`                        | Adds public-signal Citations to the graph. A founder with zero public record is itself a logged signal.                                                                                                                                                              |
| 3   | Tech Audit Agent       | GitHub health + architecture sanity      | `ExtractedThesis`, repo URLs              | `github_repo_metrics` (PyGithub), `fetch_url` (README only), `graph_read`, `graph_write`     | `TechAuditReport`                    | Grounds deck architecture claims against actual commit history and language mix. No CVE scanning. Private repo → "no public signal."                                                                                                                                 |
| 4   | Market Agent           | Competitors, regulatory, TAM             | `ExtractedThesis`, sector, product        | `web_search` (Tavily), `fetch_url`, `graph_read`, `graph_write`                              | `MarketReport`                       | Surfaces 5–10 Competitor nodes + regulatory flags. TAM/SAM/SOM without an uploaded market PDF source is tagged `llm_estimate: true` and badged in UI.                                                                                                                |
| 5   | Devil's Advocate Agent | Tears down the thesis                    | Outputs of agents 1–4 + full citation set | `web_search`, `graph_read` (read-only on claims; may write Signals of kind `counter_signal`) | `DevilsAdvocateReport`               | Must emit **≥3 risks**. If it finds fewer than 3 genuine risks, it fills remaining slots with a literal `"data insufficient"` placeholder — never fabricates. Prevents sycophancy.                                                                                   |
| 6   | IC Memo Agent          | Synthesizes final memo                   | All above + weighted score                | `graph_read`, `render_memo_html`                                                             | `ICMemo`                             | Produces Bull/Bear cases, Recommendation (`Pass                                                                                                                                                                                                                      |

### Transcript Agent — extra detail (demo-critical)

The Transcript Agent is the only agent that runs twice in a typical session: once at deck ingest (extraction only) and again whenever a new transcript-type Source is added (extraction + contradiction check). Contradiction logic in `backend/app/agents/transcript.py`:

```
for every new Claim c_new extracted from the transcript:
    for every existing Claim c_old where c_old.subject == c_new.subject
                                     and c_old.predicate == c_new.predicate:
        if disagrees(c_old.object_value, c_new.object_value):
            emit CounterSignal{
                deck_claim: c_old,
                transcript_claim: c_new,
                severity: score(disagreement),
                follow_up_question: llm_generate(c_old, c_new)
            }
            write relation CONTRADICTS(c_new → c_old) into Kuzu
            publish SSE event "counter_signal" on this run's channel
            upsert Signal{ kind: "counter_signal", direction: "bear" } on Company
```

`disagrees()` understands three cases the demo needs to nail: numeric-with-qualifier (e.g. "$10k MRR" vs "projected $10k MRR"), tense/realization mismatch ("have" vs "will have"), and explicit negation. LLM-Sonnet is the tiebreaker when string comparison is ambiguous.

---

## 8. Orchestration Flow (Claude Agent SDK, no debate)

```
         ┌──────────────────────┐
         │  Transcript Agent    │   ← runs first on deck;
         │  (intake + extract)  │     reruns on each new source
         └──────────┬───────────┘
                    │   writes Claims, Citations, Sources
                    │   emits CounterSignal events if the graph
                    │   already contains contradicting Claims
                    ▼
    ┌───────────────┼───────────────┐
    │               │               │           parallel fan-out
    ▼               ▼               ▼           (asyncio.gather)
┌──────┐      ┌────────┐      ┌────────┐
│OSINT │      │Tech    │      │Market  │
└──┬───┘      └───┬────┘      └───┬────┘
   └──────────────┼───────────────┘
                  ▼
          ┌───────────────┐
          │ Devil's Adv.  │        reads ALL prior outputs;
          │  (read-only)  │        emits ≥3 Risks with citations
          └───────┬───────┘
                  ▼
          ┌───────────────┐
          │   Scoring     │        weighted combine per
          │               │        scoring_profiles/default_preseed.yaml
          └───────┬───────┘
                  ▼
          ┌───────────────┐
          │   IC Memo     │        Bull/Bear + Works Cited
          └───────────────┘
```

No debate loop, no rebuttal turns, no convergence check. Research agents produce independent reports; DA tears them apart; the memo synthesizes both sides.

Contradiction detection is not a graph node — it is a Transcript Agent behaviour triggered whenever that agent ingests a new Source into an already-populated Deal Graph. This means the demo's Phase 2 moment happens automatically on the second upload.

---

## 9. Weighted Scoring

`backend/scoring_profiles/default_preseed.yaml`:

```yaml
weights:
  osint: 0.30           # founders matter most pre-seed
  tech_audit: 0.15
  market: 0.25
  devils_advocate: 0.30 # NEGATIVE — subtracted from positive sum
thresholds:
  strong_pursue: 78
  pursue: 60
  pass: 0
```

Formula implemented in `backend/app/orchestrator/scoring.py`:

```
positive = osint.score*0.30 + tech_audit.score*0.15 + market.score*0.25
final    = clamp(positive - devils_advocate.score*0.30, 0, 100)
recommendation =
  "Strong Pursue" if final >= 78
  "Pursue"        if 60 <= final < 78
  "Pass"          if final < 60
```

All four agent scores are 0–100 integers. The IC Memo reports the final number, the weight vector, and every sub-score.

---

## 10. Repo Layout

```
truth/
├── AGENTS.md                  # rules for the 6 product agents
├── CLAUDE.md                  # dev-team rules (scoped to this repo)
├── PLAN.md                    # this document
├── PRD.md                     # product spec
├── README.md
├── Makefile                   # install, dev, check, integration
├── .env.example
├── fixtures/                  # user-supplied sample decks + transcripts
├── storage/                   # runtime artifacts (gitignored)
│   ├── deal_graph.kuzu
│   ├── embeddings.npz
│   └── uploads/
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py                       # FastAPI entrypoint
│   │   ├── api/
│   │   │   ├── companies.py
│   │   │   ├── documents.py
│   │   │   ├── runs.py
│   │   │   └── stream.py                 # SSE
│   │   ├── core/
│   │   │   ├── config.py                 # pydantic-settings
│   │   │   └── deps.py
│   │   ├── schemas/
│   │   │   ├── api.py                    # request/response
│   │   │   └── agent_outputs.py          # ExtractedThesis, CounterSignal,
│   │   │                                 # OSINTReport, TechAuditReport,
│   │   │                                 # MarketReport, DevilsAdvocateReport,
│   │   │                                 # ICMemo
│   │   ├── graph/                        # KuzuDB layer (replaces services/graph.py + alembic)
│   │   │   ├── schema.py                 # node + relation DDL, applied at boot
│   │   │   ├── client.py                 # thread-safe Kuzu connection wrapper
│   │   │   ├── embeddings.py             # npz sidecar read/write + cosine search
│   │   │   └── queries.py                # upsert_company, write_claim_with_citation,
│   │   │                                 # find_contradicting_claims, etc.
│   │   ├── ingestion/                    # PDF + transcript parsing (NEW directory)
│   │   │   ├── pdf.py                    # pypdf → page-anchored chunks
│   │   │   ├── transcript.py             # VTT + JSON (Fathom/Otter) parsers
│   │   │   ├── chunker.py                # ~500-token chunks, 50 overlap
│   │   │   └── embedder.py               # OpenAI text-embedding-3-small client
│   │   ├── agents/
│   │   │   ├── base.py                   # Agent ABC, tool registry, schema+citation enforcement
│   │   │   ├── prompts/                  # one .md per agent
│   │   │   ├── tools/                    # allowlisted tool implementations
│   │   │   │   ├── web_search.py         # Tavily
│   │   │   │   ├── fetch_url.py
│   │   │   │   ├── pdf_parse.py
│   │   │   │   ├── github.py             # PyGithub repo_metrics
│   │   │   │   ├── graph_read.py
│   │   │   │   ├── graph_write.py
│   │   │   │   └── counter_signal_emit.py # Transcript-only
│   │   │   ├── transcript.py
│   │   │   ├── osint.py
│   │   │   ├── tech_audit.py
│   │   │   ├── market.py
│   │   │   ├── devils_advocate.py
│   │   │   └── ic_memo.py
│   │   ├── orchestrator/
│   │   │   ├── runner.py                 # Claude Agent SDK invocation
│   │   │   ├── state.py                  # RunState dataclass
│   │   │   └── scoring.py                # weighted combine
│   │   └── tracing/
│   │       ├── logger.py                 # writes AgentStep nodes to Kuzu
│   │       └── emitter.py                # in-proc pub/sub → SSE
│   ├── scoring_profiles/
│   │   └── default_preseed.yaml
│   └── tests/
│       ├── conftest.py
│       ├── unit/
│       └── e2e/
└── web/
    ├── package.json
    ├── app/
    │   ├── page.tsx                       # company list
    │   ├── companies/new/page.tsx         # intake form
    │   └── companies/[id]/
    │       ├── page.tsx                   # overview
    │       ├── trace/page.tsx             # live trace (SSE)
    │       ├── memo/page.tsx              # IC memo
    │       └── sources/page.tsx           # works cited
    ├── components/
    │   ├── UploadDropzone.tsx
    │   ├── TraceStream.tsx                # EventSource consumer
    │   ├── CounterSignalCard.tsx          # the red/yellow demo card
    │   ├── AgentCard.tsx
    │   ├── CitationBadge.tsx
    │   └── MemoRenderer.tsx
    ├── lib/
    │   ├── api.ts
    │   └── sse.ts
    └── tests/
```

Differences from the previous plan: dropped `alembic/`, dropped `workers/`, dropped `services/graph.py` (moved to `graph/`), added `graph/` and `ingestion/` top-level directories under `backend/app/`.

---

## 11. Milestone Plan (Hackathon — H0 through H8)

Each milestone has **Inputs**, **Outputs** (file paths), and **Acceptance criteria**. Parallel tracks are flagged with `||` on the DAG in §12.

### H0 — Repo skeleton *(in flight)*

- **Inputs:** empty repo.
- **Outputs:** tree per §10; `Makefile` with `install / dev / check / integration`; `pyproject.toml`; Next.js app initialized; `.env.example`; `README.md`; `CLAUDE.md`; `AGENTS.md`.
- **Acceptance:** `make install` succeeds on a clean checkout. `make dev` starts FastAPI on :8000 and Next.js on :3000. `curl localhost:8000/healthz` → 200. `make check` exits 0 on the empty skeleton.

### H1 — KuzuDB schema + graph service *(after H0)*

- **Inputs:** H0.
- **Outputs:** `backend/app/graph/schema.py`, `backend/app/graph/client.py`, `backend/app/graph/queries.py`, `backend/app/graph/embeddings.py`. Schema applied on API boot if `storage/deal_graph.kuzu` is missing.
- **Acceptance:** unit tests in `backend/tests/unit/graph/` — create `Company` → add `FOUNDED` to a `Person` → write a `Claim` with `Citation` → read back the subgraph. Embedding sidecar round-trip: write 10 vectors → top-k cosine search returns the right chunk IDs.

### H2 — Ingestion pipeline *(after H1, parallel with H3)*

- **Inputs:** H1's graph client.
- **Outputs:** `backend/app/ingestion/pdf.py`, `backend/app/ingestion/transcript.py`, `backend/app/ingestion/chunker.py`, `backend/app/ingestion/embedder.py`. `POST /companies/{id}/documents` multipart endpoint in `backend/app/api/documents.py` that writes `Source` + `Chunk` nodes and `Claim` extractions for the deck.
- **Acceptance:** fixture deck PDF ingests to N `Chunk` nodes + a `Source` with page-anchored locators. Fathom VTT and Otter JSON both parse into speaker-labeled `Chunk` nodes. Embeddings land in `storage/embeddings.npz`.

### H3 — Agent base + tool registry + tracing *(after H1, parallel with H2)*

- **Inputs:** H1.
- **Outputs:** `backend/app/agents/base.py` (Agent ABC, Claude Agent SDK sub-agent wrapper, allowlist enforcement, Pydantic validation, citation enforcement), all shared tools in `backend/app/agents/tools/`, `backend/app/tracing/logger.py` (writes `AgentStep` nodes), `backend/app/tracing/emitter.py` (in-proc pub/sub → SSE), `backend/app/api/stream.py` (SSE endpoint).
- **Acceptance:** a `TestAgent` using one canned tool produces the expected `AgentStep` chain in Kuzu. An SSE client connects to `/runs/{id}/stream` and receives the same events in order. An agent calling an unregistered tool raises `ToolNotAllowed`.

### H4 — Transcript Agent + CounterSignal detector *(after H2 and H3)* — **DEMO-CRITICAL**

- **Inputs:** H2 (ingestion), H3 (agent base + SSE emitter).
- **Outputs:** `backend/app/agents/transcript.py`, `backend/app/agents/prompts/transcript.md`, `ExtractedThesis` + `CounterSignal` schemas in `backend/app/schemas/agent_outputs.py`, `backend/app/agents/tools/counter_signal_emit.py`. `CONTRADICTS` relation writes in Kuzu. SSE event type `counter_signal` with deck and transcript quotes + severity + generated follow-up question.
- **Acceptance:** fixture test — ingest a deck with a `$10k MRR` claim, then ingest a transcript saying "it's projected." The agent:
  1. Extracts both claims.
  2. Writes a `CONTRADICTS` edge.
  3. Publishes a `counter_signal` SSE event carrying both quoted sources.
  4. Produces a non-empty `follow_up_question`.
     Snapshot-tested against a canned fixture.

### H5 — OSINT + Market agents *(after H3, parallel with H4 and H6)*

- **Inputs:** H3, Tavily API key in `.env`.
- **Outputs:** `backend/app/agents/osint.py`, `backend/app/agents/market.py`, their prompts, `OSINTReport` + `MarketReport` schemas, `backend/app/agents/tools/web_search.py` (Tavily client).
- **Acceptance:** each agent unit-tested with a stubbed LLM + stubbed Tavily; emits valid schema; all writes land in Kuzu with citations. OSINT caps at 15 searches/run. Market tags unsourced TAM numbers `llm_estimate: true`.

### H6 — Tech Audit Agent *(after H3, parallel with H4 and H5)*

- **Inputs:** H3, optional `GITHUB_TOKEN`.
- **Outputs:** `backend/app/agents/tech_audit.py`, its prompt, `TechAuditReport` schema, `backend/app/agents/tools/github.py` (PyGithub — stars, forks, contributors, commit_cadence_30d, primary_language, last_commit_age, open_issues, has_tests, has_ci).
- **Acceptance:** unit test against a public fixture repo returns the expected metric shape; private repo URL returns `"no public signal"` and writes no false claims.

### H7 — Devil's Advocate + IC Memo + scoring + orchestrator wiring *(after H4, H5, H6)*

- **Inputs:** H4–H6.
- **Outputs:** `backend/app/agents/devils_advocate.py` (read-only on Claims; may write `counter_signal` Signals; ≥3 risks or `"data insufficient"` placeholders), `backend/app/agents/ic_memo.py` (Bull/Bear, Recommendation, Works Cited), `backend/app/orchestrator/runner.py` (Claude Agent SDK invocation: Transcript → fan-out → DA → scoring → IC Memo), `backend/app/orchestrator/scoring.py`, `backend/scoring_profiles/default_preseed.yaml`.
- **Acceptance:** e2e test with all agents stubbed runs the full pipeline in <10s against a fixture, produces a validated `ICMemo` with a numeric score, ≥1 Bull, ≥1 Bear, and a populated Works Cited.

### H8 — Frontend polish + integration script + demo walkthrough *(after H7)*

- **Inputs:** H7.
- **Outputs:** `web/components/TraceStream.tsx` (EventSource consumer; renders `CounterSignalCard` on red/yellow `counter_signal` events), `web/components/MemoRenderer.tsx`, `web/app/companies/new/page.tsx`, `web/components/UploadDropzone.tsx`, `web/components/CitationBadge.tsx` (click → source quote), `scripts/run_integration.py` (real Tavily + Claude + GitHub against `fixtures/`), Playwright smoke test in `web/tests/`.
- **Acceptance:**
  - `make integration` runs the full pipeline on the user-supplied fixture and produces a memo within ≤5 minutes.
  - Playwright smoke: upload deck → upload transcript → `CounterSignalCard` renders with red/yellow styling and two quoted sources → click "Regenerate follow-up" → the sharper question appears.
  - Manual demo walkthrough from §2 works end-to-end on `localhost`.

---

## 12. Parallelization Graph

```
 H0 (skeleton, 1 dev)
  │
  ▼
 H1 (Kuzu + graph service)
  │
  ├────────────────────────┐
  ▼                        ▼
 H2 (ingestion)        H3 (agent base + tracing)
  │                        │
  └──────────┬─────────────┘
             │
   ┌─────────┼─────────┐
   ▼         ▼         ▼
  H4        H5        H6           ← max 3 devs in parallel
 (Transcript+ (OSINT + (Tech
  CounterSig) Market)  Audit)
   │         │         │
   └─────────┼─────────┘
             ▼
           H7 (DA + IC Memo + scoring + orchestrator)
             │
             ▼
           H8 (frontend + integration + demo)
```

- **Critical path** (governs wall-clock): `H0 → H1 → H2 → H4 → H7 → H8`.
- **Max parallel devs:** 3 (during H4/H5/H6).
- H4 is on the critical path because its acceptance defines the demo.

---

## 13. Verification Plan

**Local dev gates via `make check` (no CI, no remote runners):**

- `ruff check` + `ruff format --check`
- `mypy backend/app/`
- `pytest backend/tests/unit` + `backend/tests/e2e` with the LLM stubbed
- `tsc --noEmit` + `eslint` in `web/`
- `next build` in `web/`
- Playwright smoke for any frontend-touching PR

**Real-API integration via `make integration`:**

- `scripts/run_integration.py` runs the full pipeline with real Claude Sonnet 4.6 + Tavily + PyGithub against whatever the user drops into `fixtures/` (deck PDF + transcript file at minimum).
- Pass criteria: memo produced in ≤5 minutes, score populated, ≥1 Bull, ≥1 Bear, ≥5 Citations, Works Cited non-empty.

**Manual demo acceptance (the true gate):**
Run the §2 walkthrough on `localhost`:

1. `make dev`, open `localhost:3000/companies/new`.
2. Upload fixture deck; confirm "$10k MRR" claim shows in the extracted-claims view.
3. Upload fixture transcript.
4. On the trace page, a red/yellow `CounterSignalCard` appears within seconds, quoting both sources.
5. Click "Regenerate follow-up" → sharper question appears.
6. Open memo page → Bull/Bear + Works Cited populated, final score present.

If steps 1–6 pass, the hackathon build is done.

---

## 14. Critical Files

These are where bugs will hurt the demo most. Extra review rigor, extra tests:

- `backend/app/agents/base.py` — if wrong, all 6 agents are wrong.
- `backend/app/agents/transcript.py` — contradiction detection logic. The demo dies if this misfires.
- `backend/app/graph/schema.py` — wrong schema means no citations can link.
- `backend/app/tracing/emitter.py` — if the SSE pipe drops events, the trace viewer is blind.
- `web/components/TraceStream.tsx` — the on-stage surface. Flicker here is on-stage pain.
- `backend/scoring_profiles/default_preseed.yaml` — the only knob partners will ever want to touch.

---

## 15. Open Items

Exactly one live open item carried over from the prior plan:

- **Scoring profile ownership.** Who maintains `scoring_profiles/default_preseed.yaml` long-term? **Resolution:** TBD with first partner user post-hackathon. For the hackathon, the eng team owns it; the UI surfaces the weights read-only so judges can see the math.

All other prior open items (framework choice, graph store, auth, deployment, debate protocol) are now closed by the locked decisions in §3 and the non-goals in §4.
