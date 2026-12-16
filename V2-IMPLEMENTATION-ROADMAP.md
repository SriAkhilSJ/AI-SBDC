# AI-SBDC V2 — Implementation Roadmap

> Phase 0 baseline. Decisions frozen: **LangGraph** (Python), rebuild research engine, **controlled autonomy**, modular monolith; preserve existing Next.js frontend interface and PDF renderer (content model redesigned).

## Guiding discipline

Every phase has: requirements, architecture decisions, implementation plan, code generation, unit tests, integration tests, acceptance tests, independent code review, evidence of completion. **A phase is not complete because code exists** — its exit criteria and acceptance tests must pass.

## Phase 0 — Repository audit and V2 foundation

- Audit V1 repository and identify reusable components (streaming shell UI, PDF renderer layout, model-gateway abstraction, test infrastructure).
- Establish V2 architecture decision records (`V2-ARCHITECTURE.md`, this roadmap, etc.).
- Define migration boundaries; freeze provider/security/data-handling policies; decide no silent third-party fallback and opaque run IDs.
- Create the separate Python runtime service (FastAPI + LangGraph skeleton).
- **Exit:** architecture and interfaces approved; V2 docs merged baseline.

## Phase 1 — LangGraph runtime

- Install/configure LangGraph and FastAPI runtime service.
- Implement typed shared `ResearchState` (Pydantic/TypedDict).
- Durable checkpointer (PostgreSQL) for pause/resume/recover and interrupts.
- Graph execution with event streaming to the application API (task/agent/evidence events).
- Execution recovery and cancellation; opaque run IDs + server-side request storage.
- **Exit:** a basic graph can pause, resume, recover after process restart and complete.

## Phase 2 — Agent framework

- Research Director supervisor.
- Specialist agent contracts and independent subgraphs.
- Task delegation with lifecycle (`pending → assigned → running → completed|blocked|failed → reviewed`), budgets, retries.
- Shared research state + evidence-ID passing (no large blobs in graph state).
- Bounded execution and failure isolation.
- **Exit:** multiple agents execute independently, share structured findings, request additional work.

## Phase 3 — Research tool ecosystem

- Web search and page extraction connector (real articles/product pages with dates/links; multiple queries per sector).
- Government data connectors.
- Competitor discovery connectors (company sites, directories, marketplaces).
- Document ingestion + citations.
- Business directory connector (OSM retained as one optional local connector).
- Tool permission system per agent.
- **Exit:** agents retrieve real, relevant information through tools; no duplicate single-query issue from V1.

## Phase 4 — Evidence intelligence

- Evidence registry (PostgreSQL), provenance fields, source-quality rubric.
- Claim verification workflow; verification statuses vs confidence.
- Contradiction detection and retention.
- Research gap identification and rework tasks.
- **Exit:** important findings are traceable to evidence; auditor can reject and trigger rework.

## Phase 5 — Business analysis

- Market sizing with method and sources (TAM/SAM/SOM or "insufficient data").
- Competitor benchmarking and comparisons.
- Customer segmentation + validation plan.
- Operations/supplier analysis.
- Deterministic financial calculation engine (startup capital, capex, opex, COGS, pricing, margins, break-even, cash-flow, working capital, scenarios, sensitivity) with every input labelled verified/estimate/assumption.
- Feasibility assessment.
- **Exit:** research outputs support a structured, evidence-backed business evaluation; calculations reproducible.

## Phase 6 — Controlled autonomy

- Human approval gates as LangGraph interrupts: research scope approval, paid services, contacting suppliers/customers, surveys, purchases, publishing, final recommendation.
- Interrupt/resume with persisted checkpoints; structured approval event records.
- Tool permission enforcement; consequential-action restrictions.
- **Exit:** research is autonomous within approved boundaries; approvals auditable.

## Phase 7 — Research deliverables and frontend

- Live run view, research task board, evidence explorer, approval interface, financial model view (reuse existing Next.js shell, redesigned views).
- Deliverables: business opportunity assessment, market/competitor/customer/operations dossiers, regulatory checklist, financial feasibility model, risk, evidence register, founder action plan; PDF renderer rebuilt around evidence-backed artifacts.
- **Exit:** founder can run the complete research workflow and inspect evidence/gaps behind every claim.

## Phase 8 — Qualification and production readiness

- Multi-industry evaluation (fixed independent test ideas; see `V2-ACCEPTANCE-TESTS.md`).
- Research accuracy tests, failure/recovery tests, security audit (privacy, data handling, opaque IDs), cost and performance tests, deployment qualification.
- **Exit:** release only when all production gates pass and quality metrics are within targets.

## First implementation milestone (vertical skeleton before all agents)

Build only:

1. Research Director
2. Market Intelligence Agent
3. Competitor Intelligence Agent
4. Evidence Auditor

with: real web research tools, persistent state (PostgreSQL checkpointer + evidence registry), structured task delegation, one approval interrupt. Prove the complete cycle on one business idea, then test unrelated industries; then add remaining specialist agents.

## Retain / replace boundaries

- **Retain:** Next.js interface, PDF renderer (redesign content), useful tests, OpenStreetMap connector idea.
- **Replace:** in-memory run store + stateless encoded run ids (→ opaque ids + DB); curated economics/TAM/projection/roadmap templates (→ deterministic engine + evidence); fixed sector catalogue fallback (→ fail/retry); RSS headlines only (→ real source connectors); resilient template-report fallback (→ incomplete status + gaps); silent keyless provider fallback (→ explicit data policy).

## Definition of V2 completion

A founder submits an arbitrary business idea → system generates a relevant research plan → founder can approve/modify → specialist agents execute real research → agents delegate/request further work → evidence stored with provenance → auditor challenges/rejects findings → financial calculations reproducible → pause/resume/recover works → final report distinguishes facts/estimates/assumptions and refuses to manufacture missing information → full multi-industry evaluation passes.
