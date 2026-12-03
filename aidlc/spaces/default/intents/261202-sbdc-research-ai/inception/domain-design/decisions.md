# Architecture Decision Records

Durable ADR log for Domain Design (Inception phase rules: Context, Decision, Consequences, Alternatives Rejected; trade-off analysis with at least two alternatives considered). Component-boundary option ADRs reflect choices confirmed at the design-plan summary gate.

## ADR-001: Workflow-slice component boundaries

- **Context** — Greenfield MVP with 17 workflow-shaped stories (input → research → result → PDF → history → shell), a solo maintainer, and free-tooling practices. The catalogue needed a top-level decomposition.
- **Decision** — Decompose by workflow slice: AppShell, PlaceResolver, ResearchOrchestrator, ModelGateway, ReportBuilder, HistoryStore.
- **Consequences** — (+) Each story's code lives in one place; onboarding and review are cheap; slice boundaries match the story map and mockups. (−) Cross-cutting technical concerns must be deliberately routed (they are: a11y/focus in AppShell, key custody in ModelGateway) to avoid duplication.
- **Alternatives Rejected** — Layer split (API/domain/storage): spreads every slice across three layers, over-structures a small codebase, and hides the streaming lifecycle inside an "API layer". Rejected for change-rate alignment: UI and research rules change at different rates than storage.

## ADR-002: Single ResearchOrchestrator owns the run lifecycle

- **Context** — A research run has one state machine (streaming, interrupted, partial, complete, failed) with single-flight enforcement, retry semantics, and a completion handshake. It could be one component or split by phase.
- **Decision** — One ResearchOrchestrator component owns the whole lifecycle end to end.
- **Consequences** — (+) One place for interruption/retry/no-half-result rules (US2.3) and the no-save-on-failure rule (AC5.2.2); simple test surface. (−) The component is the largest in the catalogue; growth would eventually pressure a split.
- **Alternatives Rejected** — Split into shortlist builder + stream runner: two components must agree on run state, doubling the state-machine surface and risking inconsistent "is it complete?" answers — exactly the bug class FR2.3/FR2.4 guard against.

## ADR-003: ModelGateway as the single key choke point

- **Context** — NFR3 requires the OpenAI-compatible key to be loaded at runtime and never logged or shown; NFR4/NFR5 require clear unavailable/retryable mapping. The key could live where the calls are made, or behind one component.
- **Decision** — A dedicated ModelGateway component is the only place the key exists; ResearchOrchestrator calls it.
- **Consequences** — (+) One audit point for key custody; provider error mapping (unavailable vs retryable) centralized; orchestrator stays provider-agnostic. (−) One extra hop per call (negligible against network latency).
- **Alternatives Rejected** — Key read directly inside ResearchOrchestrator: custody rules would live inside the largest component and any second caller (future stages) would duplicate them; a leak here would also break the "never in report" guarantee.

## ADR-004: HistoryStore owns the Report entity

- **Context** — Reports are created at run completion (via ReportBuilder) and consumed by the sidebar (AppShell). Exactly one component must own the Report entity — ambiguous ownership is a design smell.
- **Decision** — HistoryStore owns Report (persistence, list, open, empty-state data); ResearchOrchestrator persists through it; AppShell reads through it.
- **Consequences** — (+) Single write path enforces "failed runs never saved"; device-local/no-accounts rule (FR5.1) isolated; sidebar is a pure reader. (−) ReportBuilder produces content it does not own — the handshake is explicit (orchestrator coordinates), which is intended.
- **Alternatives Rejected** — Shell-owned history: UI would mix persistence with rendering and break the no-accounts rule testing. ReportBuilder owning Report: couples saved-state storage to PDF generation and would make "reopen past report" depend on the PDF path.

## ADR-005: Two-entity model (ResearchRun, Report)

- **Context** — Entity granularity for the catalogue; step 4 captures ownership + shape only (full schema belongs to Functional Design).
- **Decision** — Exactly two entities: ResearchRun (owned by ResearchOrchestrator) and Report (owned by HistoryStore), cross-referenced in both directions.
- **Consequences** — (+) Minimal ownership surface; the run/report pair mirrors the user's mental model and the history UI. (−) Sector candidates and source results are not first-class here — they are nested inside run content until Functional Design decides otherwise.
- **Alternatives Rejected** — Finer set (SectorCandidate, SourceResult as entities): premature before Functional Design; adds ownership edges with no current behavioral payoff and risks inventing structure the stories do not require.

## ADR-006: Interaction styles — sync for UI paths, async streaming for research

- **Context** — Cross-component interaction styles had to be fixed for the catalogue: the shell reads/writes synchronously, while research output arrives incrementally (project rule: streams like an AI chat, NFR1 no time cap).
- **Decision** — AppShell → PlaceResolver/HistoryStore/ReportBuilder are sync calls; AppShell ⇄ ResearchOrchestrator and ResearchOrchestrator → ModelGateway are async stream interactions; completion handshakes (build, persist) are sync.
- **Consequences** — (+) Streaming stays end-to-end without polling; sync paths stay trivial to test. (−) The async edge needs interruption handling — owned entirely by ResearchOrchestrator (ADR-002).
- **Alternatives Rejected** — Fully sync request/response: would impose a fixed wait, contradicting FR2.2/NFR1. Fully event-driven including UI reads: overkill for local, single-user reads with no queue.
