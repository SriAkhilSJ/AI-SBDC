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

[Answer]:

## Q2. [architect] How should specialist research workers be structured?

A. Separate `MarketIntelligenceWorker` and `CompetitorIntelligenceWorker` components, sharing `ResearchTooling`, `EvidenceRegistry`, and `ProviderGateway`; each owns its own execution entity. (Recommended)
B. One generic `ResearchWorker` component with a capability flag for both mandatory capabilities.
C. Fold research execution into `ResearchOrchestrator`.

[Answer]:

## Q3. [architect] Which component owns each domain entity?

A. `ResearchOrchestrator` owns `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, and `RunEvent`; `ResearchPlanner` owns `ResearchPlan`/`PlanTask`; each worker owns its execution entity; `ResearchTooling` owns `ToolInvocation`; `EvidenceRegistry` owns `EvidenceRecord`, `Claim`, and `ClaimEvidenceLink`; `EvidenceAuditor` owns `AuditFinding`/`ReworkCycle`; `ReportComposer` owns `Report`/`ReportSection`; `PdfExportAdapter` owns `PdfExport`; `ResearchDeskUI`, `RunGateway`, and `ProviderGateway` own no domain entities. (Recommended)
B. Put claims and reports together in `ReportComposer`, leaving `EvidenceRegistry` with evidence records only.
C. Central `RunRepository` owns all persisted entities and other components manipulate it directly.

[Answer]:

## Q4. [architect] How should components interact?

A. Synchronous in-process calls for domain orchestration, with durable ordered `RunEvent` publication through `RunGateway` SSE/replay; external integrations isolated behind `ProviderGateway` and `ResearchTooling` port adapters; dependency graph acyclic. (Recommended)
B. Components query each other's database tables directly for reads/writes.
C. Independent message-broker event choreography between separately deployed components.
D. UI calls external LLM/web providers directly.

[Answer]:

## Q5. [architect] How should the existing frontend and PDF renderer be integrated?

A. Extend preserved `u1-shell` Research Desk UI (logical component `ResearchDeskUI`) to consume the versioned V2 API/SSE through `RunGateway`; `PdfExportAdapter` transforms V2 `Report` to the existing React PDF renderer without depending on V1 template entities. (Recommended)
B. Rewrite frontend and PDF renderer as new components.
C. Keep the V1 `/api/runs`/event contract and force V2 agent events into it.

[Answer]:

## Q6. [architect] How should persistence and checkpoints be owned?

A. Each component with entities persists its own data through repository ports in PostgreSQL; `ResearchOrchestrator` owns the LangGraph thread/checkpoint and durable ordered events per run; no shared mutable tables or cross-component direct writes. (Recommended)
B. Keep an in-memory run store with opportunistic persistence.
C. Use one shared global repository/table layer that every component writes directly.

[Answer]:

## Q7. [architect] What is the brownfield reuse and replacement boundary?

A. Keep the existing `u1-shell` UI and PDF renderer; replace V1 research pipeline, planner, templates, self-describing run IDs, in-memory run store, feed catalogue, and model fallback with V2 components (`ResearchDeskUI` extension + new runtime components + adapter). (Recommended)
B. Wrap and reuse the V1 pipeline/template/report core inside V2.
C. Replace the frontend and PDF renderer too with a greenfield stack.

[Answer]:

## Q8. [architect] Where do access and security boundaries live?

A. `RunGateway` validates requests and opaque bearer run-ID access, `ResearchTooling` enforces safe public-web URL/tool permissions, and `ProviderGateway` isolates credentials/no silent fallback; no raw run IDs, idea content, or secrets in logs; every component validates at its boundary. (Recommended)
B. Each component implements its own independent auth token format.
C. Trust internal components and rely only on frontend validation.

[Answer]:
