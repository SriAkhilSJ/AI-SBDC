# Domain Design Decisions

Grounded in `requirements.md`, `stories.md`, `components.md`, reverse-engineering `architecture.md`/`component-inventory.md`, and `team-practices.md`. All ADRs are `Proposed` pending the Domain Design gate.

# ADR-001: Modular monolith with bounded logical components and ports/adapters

## Status
Proposed

## Date
2026-12-17

## Context
AI-SBDC V2 replaces a V1 hardcoded/template research core with a genuine evidence-driven workflow while keeping the existing Next.js Research Desk and PDF renderer. The delivery team is a single project owner with AI agents in a 12-hour MVP window; the stack is fixed as LangGraph/Python/FastAPI/PostgreSQL with the frontend/PDF on the existing Vercel deployment. The domain spans research planning, two mandatory specialist workers, evidence provenance, bounded auditing, reporting/PDF, provider access, and run access/lifecycle. The design needs clear internal boundaries without distributed-systems overhead. Deployment topology is deliberately not decided at this stage; Units Generation owns grouping components into deployable units.

## Decision
Adopt a **modular monolith** decomposed into 12 logical bounded-context components (`ResearchDeskUI`, `RunGateway`, `ResearchOrchestrator`, `ResearchPlanner`, `MarketIntelligenceWorker`, `CompetitorIntelligenceWorker`, `ResearchTooling`, `EvidenceRegistry`, `EvidenceAuditor`, `ReportComposer`, `PdfExportAdapter`, `ProviderGateway`) with ports/adapters at external boundaries (provider, web tooling, persistence, existing PDF renderer). Components communicate through explicit in-process interfaces with an acyclic dependency graph; infrastructure and third-party services are external dependencies, not components.

## Consequences
### Positive
- Keeps deployment and operations simple for a single-owner MVP while giving each bounded concern an explicit owner and entity boundary.
- Testable via deterministic doubles at `ProviderGateway`, `ResearchTooling`, and repository ports without network/API keys.
- Logical boundaries can later be grouped into deployment units or extracted if scaling requires without rewriting domain concepts.

### Negative
- Must enforce module boundaries and repository ownership in code review/lint discipline; in-process calls can blur boundaries if not guarded.
- Single deployable runtime scaling is all-or-nothing at this stage.

### Neutral
- Units Generation will decide deployable grouping for the Python runtime, frontend/PDF, and PostgreSQL.
- Shared Postgres infrastructure is used through per-component repository ownership, not shared mutable tables.

## Alternatives Rejected
- **Microservices per bounded context now:** adds network, deployment, observability, and distributed-transaction overhead unjustified for a single-owner 12-hour MVP.
- **Single coarse monolithic layer:** hides ownership and couples planning, research, evidence, auditing, reporting, and provider/security concerns.
- **Event-sourced microservices with CQRS everywhere:** excessive complexity and eventual-consistency cost without an independent scaling need.

## References
- `requirements.md` constraints, `stories.md`, `team-practices.md`, `.aidlc/knowledge/aidlc-architect-agent/architecture-patterns.md`.

# ADR-002: Separate mandatory Market Intelligence and Competitor Intelligence workers

## Status
Proposed

## Date
2026-12-17

## Context
Scope mandates two P0 specialist capabilities (Market Intelligence and Competitor Intelligence) while requiring shared web research/extraction tools, evidence registry, and explicit provider safety. The two capabilities have different task intents, prompts, and evidence domains, but share the same evidence provenance rules and provider/tool adapters. Optional P1 capabilities must not become hidden dependencies.

## Decision
Define **separate `MarketIntelligenceWorker` and `CompetitorIntelligenceWorker` components**, each owning its own execution entity (`MarketIntelligenceExecution` and `CompetitorIntelligenceExecution`) with status/attempt/error/evidence/retry state. Both depend on shared `ResearchTooling`, `EvidenceRegistry`, and `ProviderGateway`.

## Consequences
### Positive
- Makes the two mandatory capabilities explicit in the component graph and story traceability.
- Keeps capability-specific prompts/task logic isolated while sharing safe tools, provenance rules, and provider boundaries.
- Clear place for bounded retries and capability-specific execution state.

### Negative
- More named modules and shared dependency edges to maintain.

### Neutral
- Both workers write evidence through the single owning `EvidenceRegistry`, avoiding shared mutable tables.

## Alternatives Rejected
- **One generic `ResearchWorker` with a capability flag:** fewer modules, but blurs distinct mandated capabilities and risks capability-specific behavior leaking together.
- **Fold research execution into `ResearchOrchestrator`:** couples lifecycle coordination with worker research logic and makes testability/ownership worse.

## References
- `requirements.md` FR6, FR7, FR8, FR9, FR18; `stories.md` US2.1–US2.3, US3.1–US3.3; `components.md`.

# ADR-003: Explicit component entity ownership with repository ports

## Status
Proposed

## Date
2026-12-17

## Context
Durable persistence in PostgreSQL is required for runs, approvals, checkpoints, events, plans, worker executions, tool invocations, evidence/claims/links, audit findings/rework cycles, reports, and PDF exports. Ambiguous ownership or cross-component table writes would create coupling and break isolation/restart guarantees.

## Decision
Every entity has exactly one owning component: `ResearchOrchestrator` owns `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, `RunEvent`; `ResearchPlanner` owns `ResearchPlan`/`PlanTask`; each specialist worker owns its execution entity; `ResearchTooling` owns `ToolInvocation`; `EvidenceRegistry` owns `EvidenceRecord`, `Claim`, `ClaimEvidenceLink`; `EvidenceAuditor` owns `AuditFinding`/`ReworkCycle`; `ReportComposer` owns `Report`/`ReportSection`; `PdfExportAdapter` owns `PdfExport`; `ResearchDeskUI`, `RunGateway`, and `ProviderGateway` own no domain entities. Each owning component persists through PostgreSQL repository ports; no component writes another component's tables.

## Consequences
### Positive
- Single obvious owner for every entity and provenance/classification invariant.
- Enables isolated tests with repository ports and deterministic doubles; supports durable recovery per run.
- Prevents claim/evidence ambiguity and cross-component coupling.

### Negative
- More repository interfaces/classes and explicit mapping across component boundaries.

### Neutral
- Database schema/ownership boundaries will be realized in Functional Design/implementation; this ADR fixes logical ownership only.

## Alternatives Rejected
- **Put claims/reports together in `ReportComposer`:** blurs evidence provenance ownership and lets report formatting affect verification status.
- **One central `RunRepository` owning all entities:** creates a god module and cross-component coupling (and violates module-owned data boundaries).

## References
- `requirements.md` FR7, FR10, FR15, FR16, FR20, NFR2; `stories.md` US3.1, US4.1, US4.4; `components.md` entity ownership table.

# ADR-004: Synchronous in-process orchestration with durable ordered events and SSE transport

## Status
Proposed

## Date
2026-12-17

## Context
The workflow requires persisted progress, restart/resume, reconnect/replay without duplicates, a bounded Auditor loop, and one active run per conversation. The UI integrates over versioned V2 HTTP/SSE. Event ordering/dedupe must survive reconnects, and SSE is only a transport, not a source of truth.

## Decision
Use synchronous in-process domain calls from `ResearchOrchestrator` to `ResearchPlanner`, the two workers, `EvidenceRegistry`, `EvidenceAuditor`, `ReportComposer`, and `PdfExportAdapter`. Persist durable ordered `RunEvent` records owned by `ResearchOrchestrator` (event ID, sequence, type, timestamp, safe payload summary). `RunGateway` streams and replays those durable events over SSE/HTTP and never owns orchestration. External integrations remain behind `ProviderGateway` and `ResearchTooling` adapters. The dependency graph is acyclic.

## Consequences
### Positive
- Event replay/dedup and restart resume are backed by durable storage rather than in-memory queues.
- Keeps orchestration decisions in one component and isolates transport/retry boundaries.
- Avoids message-broker infrastructure not available in the no-paid-budget MVP.

### Negative
- Long-running worker executions require explicit checkpointing/async handling within the runtime; durable event append must stay ordered per run.

### Neutral
- A future extraction to broker-based workers can use the durable event log semantics as a migration path.

## Alternatives Rejected
- **Cross-component DB table reads/writes:** breaks ownership, isolation, and traceability.
- **Message-broker microservice choreography:** unnecessary operational complexity/budget cost for the MVP.
- **UI calls providers directly:** violates credential isolation, security controls, and server-side orchestration/evidence rules.

## References
- `requirements.md` FR13, FR16, FR17, FR22, NFR2, NFR3; `stories.md` US2.1–US2.2, US4.1–US4.2; `components.md`.

# ADR-005: Preserve the existing Research Desk UI and PDF renderer with a V2 adapter

## Status
Proposed

## Date
2026-12-17

## Context
Brownfield constraints preserve the existing Next.js `u1-shell` frontend structure and React PDF renderer on Vercel, while the V2 runtime moves to Python/FastAPI/LangGraph/PostgreSQL and V1's `/api/runs` contract/templates are replaced. The approved refined mockups extend the existing Research Desk in place and prohibit structural UI redesign/new design system.

## Decision
Extend preserved `u1-shell` as the logical `ResearchDeskUI` component consuming a versioned V2 HTTP/SSE contract through `RunGateway`. Create `PdfExportAdapter` to transform V2 `Report` artifacts (with verified/estimate/assumption/unknown limitations) to the existing React PDF renderer, removing dependence on V1 curated template entities. Replace V1 pipeline/planner/templates/self-describing run IDs/in-memory store/feed catalogue/model fallback with V2 components. Keep the existing Next.js/PDF deployment and PDF output behavior.

## Consequences
### Positive
- Preserves existing UI accessibility/style assets and PDF output capability while enabling V2 evidence semantics.
- Keeps UI work within approved styling/dark-light/responsive/interaction refinements.
- Gives a clean boundary for the future Python runtime.

### Negative
- Requires a V2 report-to-PDF adapter and new versioned API/SSE contract work; cannot reuse V1 report payload/template types directly.

### Neutral
- Contract Design will pin exact API/SSE and adapter payload schemas; Functional Design pins full entity schemas.

## Alternatives Rejected
- **Rewrite frontend/PDF greenfield:** violates brownfield preservation/scope and discards existing accessible/PDF work.
- **Keep V1 `/api/runs` and event shapes:** forces V2 agent events/evidence/report classifications into a V1 model built around fixed templates and self-describing IDs.

## References
- `requirements.md` FR12, FR13, FR15 constraints; `stories.md` US3.6, US4.5; reverse-engineering `architecture.md`, `component-inventory.md`; refined mockups.

# ADR-006: Access, security, and provider/tool boundaries

## Status
Proposed

## Date
2026-12-17

## Context
MVP has no user accounts; run IDs are opaque unguessable bearer capabilities. Minimum security controls require input validation, safe tool permissions, credential isolation, run isolation, no raw data/secrets in logs, and no silent fallback to an unapproved provider. Research uses read-only public web and configured LLM providers.

## Decision
`RunGateway` is the single HTTP/SSE admission boundary: validate/sanitize requests, enforce opaque run-ID bearer access and run isolation, never log raw run IDs/idea content/secrets. `ResearchTooling` restricts outbound research to safe read-only public-web access, blocking unsafe URL schemes and private/local network targets, treating fetched content as untrusted data. `ProviderGateway` alone loads provider credentials from environment/secret storage, enforces explicit timeout + bounded retry/backoff, surfaces rate limits/failures, and never silently falls back to an unapproved provider or exposes credentials/client storage. All components validate at their boundary; no component trusts UI-only validation.

## Consequences
### Positive
- Concentrates security-critical boundaries and makes negative tests targeted and auditable.
- Keeps orchestration free of credential/provider policy duplication.
- Supports deterministic test doubles and safe secret handling.

### Negative
- All provider/tool consumers must route through the gateway/tool components, which adds interfaces and requires disciplined review.

### Neutral
- Concrete timeout/retry values remain configuration/contract decisions and must be tested.

## Alternatives Rejected
- **Each component implements its own auth token format:** inconsistent access rules and duplicated security surface.
- **Trust internal components/UI-only validation:** fails minimum security controls and allows bypass/forged run access.

## References
- `requirements.md` FR2, FR19, FR20, NFR1, NFR3, NFR7; `stories.md` US1.2, US2.3, US4.3; `components.md`.

# ADR-007: Orchestrator-owned lifecycle bounds, planning-failure retry, and event integrity

## Status
Proposed

## Date
2026-12-17

## Context
Requirements define explicit lifecycle states, terminal immutability, planning-failure failed entries with linked retry, no duplicate execution, restart-resume from durable checkpoints, one active run per conversation, max two Auditor rework cycles, and no unsupported claim labelled verified. These invariants span multiple components and need one durable authority.

## Decision
`ResearchOrchestrator` owns lifecycle transitions and validates allowed transitions; terminal states allow no further execution; a planning failure records terminal `failed` with a planning-failure reason and `Try again` creates a new linked planning attempt using preserved inputs without mutating the failed run via nullable `ResearchRun.retryOfRunId`; approvals/checkpoints/runs persist durably in PostgreSQL; duplicates/reconnects are idempotent; one active run disables the composer until a terminal outcome. Run deletion coordinates `ResearchTooling` to delete its owned run-scoped `ToolInvocation` records. `EvidenceAuditor` may request at most two persisted rework cycles; `ResearchOrchestrator` enforces the bound and routes to `Completed`, `Completed with limitations`, `Stopped with limitations`, or `Failed` using observable evidence/capability criteria. `EvidenceRegistry` and `ReportComposer` never promote unsupported claims to verified.

## Consequences
### Positive
- Single authority for lifecycle/dedupe/outcomes makes state transitions testable and avoids divergence.
- Guarantees bounded rework and prevents accidental third cycles/unbounded loops.

### Negative
- Orchestrator becomes a central coordination component requiring careful interface/test coverage; all commands must flow through it.

### Neutral
- Detailed state-machine/repository schema is pinned in Functional Design; this ADR fixes ownership and invariants.

## Alternatives Rejected
- **Let each component mutate run status independently:** causes races, duplicate execution, and inconsistent terminal outcomes.
- **UI-driven lifecycle/retry decisions:** violates server-side authority, restart-resume, and security boundaries.

## References
- `requirements.md` FR4, FR5, FR9, FR10, FR16, FR17, FR22, NFR2; `stories.md` US1.4–US1.6, US3.3–US3.4, US4.1–US4.2, US4.7; `components.md`.
