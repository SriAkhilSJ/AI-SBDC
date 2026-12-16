# AI-SBDC V2 — Architecture Baseline

> Status: **Proposed V2 baseline** (Phase 0 artifact). This document records the architecture direction agreed before writing V2 implementation code.
>
> Mission: build an AI-powered Small Business Development & Research Organization that helps an entrepreneur **investigate, evaluate, validate and develop a business opportunity using real-world evidence** — not a report generator.

## 1. Product philosophy (non-negotiable)

1. **Research before recommendations.** Agents investigate before forming conclusions.
2. **Evidence before confidence.** Every important factual claim is traceable to its source; an LLM confidence score never turns a claim into a fact.
3. **No artificial completion.** If research is incomplete, say so. Never manufacture a complete-looking report from templates or fallbacks.

Every statement is classified as one of:

- **Verified fact** — sourced and checked.
- **Estimate** — derived from verified inputs by deterministic calculation.
- **Assumption** — explicitly labelled, requiring validation.
- **Hypothesis** — requires primary research (surveys/interviews/quotes).
- **Unknown** — not available; recorded as a research gap.

## 2. What V1 is and why it must change

V1 (`u1-shell`, `u2-research-api`, `u3-contracts`) is a working streaming web application but its research core is template-driven:

| V1 defect | Why it is disqualifying |
|---|---|
| Fixed 5-sector catalogue used as planner fallback | A failed planner produces unrelated research (e.g. metal fabrication for a snack idea). |
| Google News RSS headlines + OSM counts as the only sources | Not market research: no article pages, prices, competitors, dates or people. |
| Curated static economics / TAM/SAM/SOM / financial projections / roadmap | Generic or food-specific numbers printed as the idea's own projections. |
| Resilient template report on model failure | A "complete" report can contain no real research. |
| Professional sections optional, never checked | `complete` may lack industry analysis, SWOT, segments, business model. |
| Keyless Pollinations fallback | Founder research may be sent to an unstated third party without consent. |
| Run IDs encode the idea text (base64url) | User idea/location appears in URLs and logs (logged hashed only as a mitigation). |
| In-memory run store on serverless | Dropped connections lose progress; long runs are fragile. |

V2 treats this as a **research-engine rebuild**, not a prompt/patch extension.

## 3. Target product behavior

A founder gives AI-SBDC a business idea, location and context (budget, skills, constraints). The system behaves like a research organization:

1. Understands the idea and missing information.
2. Produces a research plan (questions, scope, target market, assumptions).
3. Requests founder approval of scope/assumptions (controlled autonomy).
4. Runs specialist research agents against real tools/connectors.
5. Registers evidence with provenance.
6. Challenges findings (Evidence Auditor) and raises research gaps.
7. Performs financial calculations in deterministic code, not prompts.
8. Synthesizes an evidence-backed decision package: opportunity assessment, market/competitor/customer/operations dossiers, regulatory checklist, financial feasibility model, risk, evidence register, action plan.
9. Refuses to fill missing data — states insufficient evidence explicitly.

## 4. High-level architecture

```
Entrepreneur Interface (existing Next.js shell, redesigned views)
        │  idea intake · business profile · progress · findings · approvals
        ▼
AI-SBDC Application API (FastAPI; run management · contracts · authz)
        │
        ▼
LangGraph Agent Runtime (Python)
   Research Director (supervisor / planner / router)
     ├── Market Intelligence Agent
     ├── Competitor Intelligence Agent
     ├── Customer Intelligence Agent
     ├── Industry & Operations Agent
     ├── Financial Analyst Agent
     ├── Regulatory Research Agent
     └── Evidence Auditor & Research Reviewer (independent challenge)
        │
        ├── Research Services / Connectors (web search, page extraction, gov data,
        │   business directories, marketplaces, documents, primary research forms,
        │   deterministic calculators)
        │
        ├── Persistent Research Knowledge (PostgreSQL: evidence registry, findings,
        │   contradictions, gaps, tasks, runs, approvals, audit; LangGraph checkpoints;
        │   S3-compatible object storage for documents/artifacts)
        │
        └── Synthesis & Deliverables (opportunity assessment, dossiers, financial model,
            evidence register, research report, action plan)
```

Four responsibilities stay separate:

- **LangGraph** controls the agents.
- **Research services** retrieve information.
- **The evidence system** records what was discovered.
- **The analysis system** turns evidence into decisions.

An LLM is never responsible for pretending it performed research.

## 5. Agent organization

| Agent | Main responsibility | Deliverable |
|---|---|---|
| Research Director | Understands idea, plans, delegates, decides when enough evidence exists | Research plan, task graph, final recommendation |
| Market Intelligence | Demand, market size, trends, geography | Market dossier |
| Competitor Intelligence | Discover competitors, products, prices, positioning | Competitor dossier |
| Customer Intelligence | Customer profiles, pain points, validation needs | Customer dossier |
| Industry & Operations | Suppliers, manufacturing, machinery, distribution | Operations dossier |
| Financial Analyst | Costs, pricing, margins, projections via calculation engine | Financial model |
| Regulatory Research | Licences, registrations, laws, government support | Regulatory dossier |
| Evidence Auditor | Verifies claims, detects contradictions, challenges gaps | Audit findings, gap tasks |

Agents collaborate through shared structured state and evidence — not eight disconnected essays. Agents must be able to **request more research**; the Director assigns follow-up tasks.

## 6. LangGraph orchestration

- Hierarchical supervisor with **independent specialist subgraphs** (each subgraph has steps such as discover → search → verify → collect → compare → gap analysis → dossier).
- Execution state checkpointed durably (PostgreSQL checkpointer) so the graph can **pause, resume, recover, and handle human interrupts**.
- Human approval gates are LangGraph **interrupts**: scope approval, paid/external actions, contacting suppliers/customers, publishing/finalizing recommendation. Approval is recorded as a structured event (approver, timestamp, action, decision, checkpoint).
- Bounded execution: per-agent budgets, retries, timeouts; partial findings preserved when one agent fails; research gaps recorded instead of filling with invented content.

## 7. Shared state and memory

- Typed state (`ResearchState`): run id, business profile, research plan, tasks, evidence ids, findings, contradictions, agent outputs, research gaps, financial model, feasibility assessment, audit result, approval status, execution status.
- **Do not** store large documents/web pages in graph state — keep artifacts in PostgreSQL/object storage and pass stable IDs.
- Three memories: execution state (LangGraph checkpoints), research knowledge (PostgreSQL evidence/findings), document storage (S3-compatible).
- Task lifecycle: `pending → assigned → running → completed|blocked|failed → reviewed`, with objective, research questions, dependencies, input evidence, expected deliverable, budget, status, retries, completion criteria.

## 8. Evidence intelligence system

Core differentiator. Every claim is registered as an `EvidenceRecord` with source URL, title, publisher, published date, retrieved date, geography, extracted data, verification status and type. See `V2-EVIDENCE-STANDARDS.md`.

Key rules:

- **No source, no verified claim.** No supplier quote, no verified supplier cost. No interviews, no proven willingness to pay.
- Verification status is separate from confidence.
- The Auditor evaluates source authority, relevance, freshness, geographic relevance, methodological quality, independent corroboration and whether the evidence actually supports the claim.
- Contradictions retain both sources and trigger investigation; missing data becomes an explicit research gap.

## 9. Research connectors

Modular connector layer (never hardcode industries in connectors; the plan chooses sources):

- Web search + page extraction (real articles/product pages, dates, links).
- Government portals and official statistics.
- Company websites (products, prices, about).
- Business directories / local business data (OpenStreetMap retained as one optional connector).
- Marketplaces (price observations).
- Industry reports/documents (ingestion + citations).
- Primary research (interview/survey templates, supplier RFQ forms, quotations).
- Deterministic calculators.

Each connector returns a standard result with provenance and data-handling policy.

## 10. Financial intelligence engine

Separate deterministic service (no LLM arithmetic):

- Inputs carry source or explicit assumption label.
- Functions: startup capital, capex, monthly operating costs, COGS, pricing/contribution margin, break-even units, cash-flow projections, working capital, scenario and sensitivity analysis.
- Formulas: gross margin = (price − COGS) / price × 100; break-even units = fixed costs / (price per unit − variable cost per unit).
- The system is allowed to say: *"We cannot calculate a reliable break-even because manufacturing/distribution costs are unknown."* That is a successful research outcome.

## 11. Technology stack

| Layer | Technology |
|---|---|
| Frontend | Existing Next.js app (`u1-shell`/`u2` shell hosting) — retain interface, redesign views for research progress, tasks, evidence, approvals |
| Agent runtime | Python + **LangGraph** |
| Runtime API | **FastAPI** |
| Database | **PostgreSQL** (research data + LangGraph checkpointer) + SQLAlchemy |
| Contracts | Pydantic (agent/task/evidence schemas) |
| Jobs / queues | Redis + worker orchestration (background runs; durable) |
| Document storage | S3-compatible object storage |
| Retrieval | PostgreSQL full-text + pgvector |
| Model access | Provider-agnostic OpenAI-compatible gateway (configurable providers, task-based model selection, structured output validation, timeouts/retries, cost accounting, explicit fallback and data-handling policy — no silent third-party fallback) |
| PDF | Keep existing renderer, rebuild content around evidence-backed artifacts |
| Observability | OpenTelemetry + LangSmith (trace agents/tasks/costs) |
| Deployment shape | Modular monolith initially; clear domain boundaries, not microservices |

LangGraph owns orchestration; FastAPI exposes the runtime; the Next.js app remains the user-facing product.

## 12. Target repository structure (modular monolith)

```
AI-SBDC/
├── apps/
│   ├── web/                    # existing frontend (u1-shell)
│   └── api/                    # existing API compatibility (u2-research-api)
├── services/
│   └── research-runtime/       # Python + LangGraph + FastAPI
│       ├── app/
│       │   ├── main.py
│       │   ├── api/            # runs, approvals, research, artifacts
│       │   ├── agents/         # director, market, competitor, customer,
│       │   │                   # industry, finance, regulatory, auditor
│       │   ├── graphs/         # research_graph, state, routing, checkpoints
│       │   ├── tools/          # web_search, extraction, government,
│       │   │                   # business_directory, documents, calculators
│       │   ├── evidence/       # registry, verification, provenance, quality
│       │   ├── research/       # planner, task_manager, gap_analysis, synthesis
│       │   ├── finance/        # economics, projections, scenarios
│       │   ├── storage/, models/, schemas/, security/, observability/
│       │   └── ...
│       └── tests/
├── packages/                   # contracts, shared-types, report-components
├── migrations/
├── docs/                       # architecture, agent-specs, methodology, decisions
└── infrastructure/             # docker, deployment
```

(The structure is a target; it is not an instruction to create every directory immediately.)

## 13. Initial database entities

`users`, `businesses` (survive multiple runs), `research_runs`, `research_plans`, `research_tasks`, `agent_executions`, `evidence`, `findings`, `contradictions`, `research_gaps`, `approvals`, `financial_models`, `artifacts`, `audit_events`. Details in `V2-EVIDENCE-STANDARDS.md`.

## 14. What to retain / replace from V1

| V1 component | V2 decision |
|---|---|
| Next.js interface & streaming UX | Retain, redesign views; streaming events replaced by durable run/task/event feed |
| PDF renderer (`u2-research-api/src/report/pdf.ts`, research-paper layout) | Retain renderer; rebuild content model around evidence-backed artifacts |
| In-memory run store + stateless run IDs | Replace with durable runs + opaque IDs; request stored server-side |
| Model gateway | Rework into provider-agnostic gateway; remove silent keyless fallback |
| Fixed sector catalogue fallback | Remove as a decision-making fallback |
| Google News RSS-only + OSM counts | Replace with extensible connectors; OSM retained as one optional local connector |
| Curated generic economics/TAM/projections/roadmap templates | Replace with deterministic calculation engine and research-derived inputs |
| Report builder requiring only optional professional sections | Rebuild around evidence, verification and completeness rules |
| Existing tests | Preserve useful ones; rewrite expectations that encode template fallbacks |

## 15. Controlled autonomy

- **Autonomous:** public search, evidence extraction/classification, task assignment, calculations, competitor comparison, contradiction detection, re-requesting research.
- **Requires human approval (LangGraph interrupt):** research scope/plan changes, paid data/services, sending emails or contacting suppliers/customers, surveys/interviews, purchases, external publishing, finalizing the recommendation as an approved decision.

## 16. Definition of done (architecture level)

V2 is not complete because eight agents exist. It is complete when an arbitrary idea passes the full cycle: relevant research plan → founder approval → real specialist research → traceable evidence → auditor challenge (can reject findings) → deterministic financial calculations → pause/resume/recovery → report that distinguishes facts/estimates/assumptions and refuses to invent missing information → multi-industry evaluation. See `V2-ACCEPTANCE-TESTS.md`.

## 17. Immediate next step

First implementation milestone is an **agentic skeleton**, not all eight agents: Research Director + Market Intelligence + Competitor Intelligence + Evidence Auditor, with real web-research tools, persistent state, structured task delegation and one approval interrupt. Prove the full cycle on one idea, then test unrelated industries before adding the remaining specialists.
