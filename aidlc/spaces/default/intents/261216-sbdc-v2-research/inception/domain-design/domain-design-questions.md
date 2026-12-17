# Domain Design Questions

## Design Plan

- **Scope:** logical building blocks (code we will write) and entity ownership only; deployment topology is deferred to Units Generation, and tech/NFR patterns to later stages.
- **Inputs:** approved `requirements.md` (FR1–FR22, NFR1–NFR8), `stories.md` (US1.1–US4.7), reverse-engineering `architecture.md`/`component-inventory.md`, and affirmed `team-practices.md` (LangGraph/Python/FastAPI/PostgreSQL runtime separate from preserved Next.js/Vercel frontend and PDF renderer).
- **Brownfield reuse:** preserve existing `u1-shell` Research Desk structure and PDF renderer; replace V1 hardcoded/template/in-memory research core with V2 components.
- **Output:** `components.md` (fenced YAML catalogue + Mermaid diagram + tables), `decisions.md` (ADRs with Context/Decision/Consequences/Alternatives Rejected), and `traceability.json` mapping every user story to owning components/entities.

## Q1. [architect] Architectural style and component decomposition?

A. Modular monolith with well-defined logical components grouped by bounded context and ports/adapters; one active run per conversation; deployment topology deferred to Units Generation. (Recommended)
B. Independent microservices per bounded context with separate deployables now.
C. Single coarse monolithic layer with fewer components and no bounded internal modules.
D. Event-sourced microservices with CQRS everywhere.

[Answer]: A. Modular monolith with logical components grouped by bounded context and ports/adapters; one active run per conversation; deployment topology deferred to Units Generation. [2026-12-17T07:03:17Z, **Mode:** chat]

## Q2. [architect] How should specialist research workers be structured?

A. Separate `MarketIntelligenceWorker` and `CompetitorIntelligenceWorker` components, sharing `ResearchTooling`, `EvidenceRegistry`, and `ProviderGateway`; each owns its own execution entity. (Recommended)
B. One generic `ResearchWorker` component with a capability flag for both mandatory capabilities.
C. Fold research execution into `ResearchOrchestrator`.

[Answer]: A. Separate `MarketIntelligenceWorker` and `CompetitorIntelligenceWorker` components, sharing `ResearchTooling`, `EvidenceRegistry`, and `ProviderGateway`; each owns its own execution entity. [2026-12-17T07:03:17Z, **Mode:** chat]

## Q3. [architect] Which component owns each domain entity?

A. `ResearchOrchestrator` owns `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, and `RunEvent`; `ResearchPlanner` owns `ResearchPlan`/`PlanTask`; each worker owns its execution entity; `ResearchTooling` owns `ToolInvocation`; `EvidenceRegistry` owns `EvidenceRecord`, `Claim`, and `ClaimEvidenceLink`; `EvidenceAuditor` owns `AuditFinding`/`ReworkCycle`; `ReportComposer` owns `Report`/`ReportSection`; `PdfExportAdapter` owns `PdfExport`; `ResearchDeskUI`, `RunGateway`, and `ProviderGateway` own no domain entities. (Recommended)
B. Put claims and reports together in `ReportComposer`, leaving `EvidenceRegistry` with evidence records only.
C. Central `RunRepository` owns all persisted entities and other components manipulate it directly.

[Answer]: A. `ResearchOrchestrator` owns `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, and `RunEvent`; `ResearchPlanner` owns `ResearchPlan`/`PlanTask`; each worker owns its execution entity; `ResearchTooling` owns `ToolInvocation`; `EvidenceRegistry` owns `EvidenceRecord`, `Claim`, and `ClaimEvidenceLink`; `EvidenceAuditor` owns `AuditFinding`/`ReworkCycle`; `ReportComposer` owns `Report`/`ReportSection`; `PdfExportAdapter` owns `PdfExport`; `ResearchDeskUI`, `RunGateway`, and `ProviderGateway` own no domain entities. [2026-12-17T07:03:17Z, **Mode:** chat]

## Q4. [architect] How should components interact?

A. Synchronous in-process calls for domain orchestration, with durable ordered `RunEvent` publication through `RunGateway` SSE/replay; external integrations isolated behind `ProviderGateway` and `ResearchTooling` port adapters; dependency graph acyclic. (Recommended)
B. Components query each other's database tables directly for reads/writes.
C. Independent message-broker event choreography between separately deployed components.
D. UI calls external LLM/web providers directly.

[Answer]: A. Synchronous in-process calls for domain orchestration, with durable ordered `RunEvent` publication through `RunGateway` SSE/replay; external integrations isolated behind `ProviderGateway` and `ResearchTooling` port adapters; dependency graph acyclic. [2026-12-17T07:03:17Z, **Mode:** chat]

## Q5. [architect] How should the existing frontend and PDF renderer be integrated?

A. Extend preserved `u1-shell` Research Desk UI (logical component `ResearchDeskUI`) to consume the versioned V2 API/SSE through `RunGateway`; `PdfExportAdapter` transforms V2 `Report` to the existing React PDF renderer without depending on V1 template entities. (Recommended)
B. Rewrite frontend and PDF renderer as new components.
C. Keep the V1 `/api/runs`/event contract and force V2 agent events into it.

[Answer]: A. Extend preserved `u1-shell` as `ResearchDeskUI` consuming V2 API/SSE through `RunGateway`; `PdfExportAdapter` transforms V2 `Report` to existing React PDF renderer without V1 template entities. [2026-12-17T07:03:17Z, **Mode:** chat]

## Q6. [architect] How should persistence and checkpoints be owned?

A. Each component with entities persists its own data through repository ports in PostgreSQL; `ResearchOrchestrator` owns the LangGraph thread/checkpoint and durable ordered events per run; no shared mutable tables or cross-component direct writes. (Recommended)
B. Keep an in-memory run store with opportunistic persistence.
C. Use one shared global repository/table layer that every component writes directly.

[Answer]: A. Each component with entities persists its own data through repository ports in PostgreSQL; `ResearchOrchestrator` owns the LangGraph thread/checkpoint and durable ordered events per run; no shared mutable tables or cross-component direct writes. [2026-12-17T07:03:17Z, **Mode:** chat]

## Q7. [architect] What is the brownfield reuse and replacement boundary?

A. Keep the existing `u1-shell` UI and PDF renderer; replace V1 research pipeline, planner, templates, self-describing run IDs, in-memory run store, feed catalogue, and model fallback with V2 components (`ResearchDeskUI` extension + new runtime components + adapter). (Recommended)
B. Wrap and reuse the V1 pipeline/template/report core inside V2.
C. Replace the frontend and PDF renderer too with a greenfield stack.

[Answer]: A. Keep existing `u1-shell` UI and PDF renderer; replace V1 research pipeline, planner, templates, self-describing run IDs, in-memory run store, feed catalogue, and model fallback with V2 components and adapter. [2026-12-17T07:03:17Z, **Mode:** chat]

## Q8. [architect] Where do access and security boundaries live?

A. `RunGateway` validates requests and opaque bearer run-ID access, `ResearchTooling` enforces safe public-web URL/tool permissions, and `ProviderGateway` isolates credentials/no silent fallback; no raw run IDs, idea content, or secrets in logs; every component validates at its boundary. (Recommended)
B. Each component implements its own independent auth token format.
C. Trust internal components and rely only on frontend validation.

[Answer]: A. `RunGateway` validates requests and opaque bearer run-ID access, `ResearchTooling` enforces safe public-web URL/tool permissions, and `ProviderGateway` isolates credentials/no silent fallback; no raw run IDs, idea content, or secrets in logs; every component validates at its boundary. [2026-12-17T07:03:17Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Q1 Architecture — Modular monolith with logical components grouped by bounded context and ports/adapters; one active run per conversation; deployment topology deferred to Units Generation.
- Q2 Specialist workers — Separate `MarketIntelligenceWorker` and `CompetitorIntelligenceWorker`, sharing `ResearchTooling`, `EvidenceRegistry`, and `ProviderGateway`; each owns its execution entity.
- Q3 Entity ownership — `ResearchOrchestrator` owns `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, `RunEvent`; `ResearchPlanner` owns `ResearchPlan`/`PlanTask`; workers own execution entities; `ResearchTooling` owns `ToolInvocation`; `EvidenceRegistry` owns `EvidenceRecord`, `Claim`, `ClaimEvidenceLink`; `EvidenceAuditor` owns `AuditFinding`/`ReworkCycle`; `ReportComposer` owns `Report`/`ReportSection`; `PdfExportAdapter` owns `PdfExport`; `ResearchDeskUI`, `RunGateway`, `ProviderGateway` own no domain entities.
- Q4 Interaction — Synchronous in-process orchestration with durable ordered `RunEvent` publication through `RunGateway` SSE/replay; external integrations behind `ProviderGateway`/`ResearchTooling`; acyclic dependencies.
- Q5 Frontend/PDF — Extend preserved `u1-shell` as `ResearchDeskUI` consuming V2 API/SSE through `RunGateway`; `PdfExportAdapter` transforms V2 `Report` to existing React PDF renderer without V1 template entities.
- Q6 Persistence — Each component owns its entities through PostgreSQL repository ports; `ResearchOrchestrator` owns LangGraph thread/checkpoint and durable ordered events per run; no shared mutable tables or cross-component writes.
- Q7 Brownfield boundary — Keep `u1-shell` UI and PDF renderer; replace V1 pipeline, planner, templates, self-describing run IDs, in-memory store, feed catalogue, and model fallback with V2 components/adapter.
- Q8 Security boundary — `RunGateway` validates requests and opaque bearer run-ID access; `ResearchTooling` enforces safe public-web URL/tool permissions; `ProviderGateway` isolates credentials/no silent fallback; no raw run IDs, idea content, or secrets in logs; each component validates at boundary.
- Guardrails — Worker execution entities explicitly named with status/task/run/evidence/error/retry state; Auditor bounded max two rework cycles with no unbounded loop; Orchestrator owns valid transitions, terminal immutability, planning-failure failed state, linked retry, resume without duplicate execution; durable ordered events with IDs/timestamps/replay/dedup/safe payloads (SSE is transport); claims preserve evidence traces and unsupported claims are never verified; RunGateway is API/SSE boundary only; traceability maps every US1.1–US4.7 to components and relevant entities with no orphans/conflicts.

- Looks correct
- Request changes

[Answer]: Looks correct
