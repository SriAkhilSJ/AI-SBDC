# Unit of Work

Grounded in `components.md`, `decisions.md`, `requirements.md`, `stories.md`, `mockups.md`, `interaction-spec.md`, `intent-backlog.md`, and `team-practices.md`. This artifact defines implementation units and their responsibilities; it does not pick an economic build order or critical path (Delivery Planning owns that).

## Unit Summary

> **Kind classification note:** U2–U5 are embedded runtime modules inside the single Python FastAPI/LangGraph modular-monolith runtime (not independently deployed services). Their `kind: service` is a **design classification only** so they receive the full service design-artifact matrix; it does not imply separate deployables. U1 is the standalone runtime process, U6 is the existing Vercel frontend extension, and U7 is shared packaging/qualification.

| Unit ID | Unit Name / Directory | Kind | Deployment Model | Relative Complexity | Depends On |
|---|---|---|---|---|---|
| U1 | `u1-research-skeleton` | service | standalone Python FastAPI/LangGraph runtime process | L | — |
| U2 | `u2-director-approval` | service | embedded module in the Python runtime service | M | U1 |
| U3 | `u3-research-workers-evidence` | service | embedded module in the Python runtime service | L | U1, U2 |
| U4 | `u4-evidence-auditor` | service | embedded module in the Python runtime service | M | U3 |
| U5 | `u5-reporting-pdf` | service | embedded module in the Python runtime service, calling existing React PDF renderer | M | U3, U4 |
| U6 | `u6-research-desk-ui` | ui | standalone existing Vercel Next.js frontend extension | L | U1, U2, U3, U4, U5 |
| U7 | `u7-security-qualification` | packaging | shared packaging, config, CI, and qualification across the runtime/frontend | M | U1–U6 |

## Unit Definitions

### U1 — `u1-research-skeleton` (service)

- **Responsibility:** Establish the minimal working vertical slice and runtime foundation across the V2 stack: FastAPI application skeleton, versioned V2 HTTP/SSE contract surface through `RunGateway`, opaque unguessable bearer run IDs, `ResearchOrchestrator` core lifecycle and single active-run-per-conversation rule, one unique LangGraph thread/checkpoint per run in PostgreSQL, durable ordered `RunEvent` records, `ProviderGateway` port with deterministic test doubles at external boundaries only, and an end-to-end path through minimal Director planning → approval interrupt/resume → mandatory Market/Competitor execution → real evidence registration → bounded Auditor pass → report composition → minimal PDF adapter/stub boundary where needed. All lifecycle/persistence/approval/evidence-linking/Auditor logic in U1 is real, not a mocked demo. U1 also owns `ResearchOrchestrator`, lifecycle transitions, and the single `ApprovalDecision` persistence repository/port; it coordinates user-requested run deletion and retention cleanup by invoking U2, U3, U4, and U5 run-scoped deletion ports, reports partial failure explicitly, and never writes another Unit's entities directly.
- **Boundaries:** Owns the runnable runtime skeleton, repository/port foundations, `RunEvent` ordering and replay contract, `ResearchRun`/`ApprovalDecision`/`WorkflowCheckpoint`/`RunEvent` persistence, input validation/bearer access admission, and the recorded end-to-end verification command before later Units begin. Does not finalize the full Director/approval edge matrix, deep source-quality/Auditor/outcome rules, full reporting templates/PDF mapping, full UI, or qualification packaging—later Units deepen those.
- **Implementation notes / constraints:** No in-memory-only production state; no base64/self-describing run IDs; no silent provider fallback; deterministic doubles replace only external provider/web boundaries; no `Completed`/`Completed with limitations` without report criteria; every Unit also owns its own tests.
- **End-to-end verification:** U1's recorded Construction Verification Command must exercise the real runnable slice (with deterministic external doubles) and its passing result must be recorded before later Units start; exact command is recorded at U1 Code Generation Plan Approval.

### U2 — `u2-director-approval` (service)

- **Responsibility:** Complete Director dynamic research planning and human approval workflow: `ResearchPlanner` generates idea/context-specific plans and tasks (never fixed sector catalogue/templates), persists `ResearchPlan`/`PlanTask`, and avoids optional P1 automatic tasks. Complete approval interrupt/resume behavior: execution cannot begin before explicit persisted approval; reject sets `Rejected` with no research and returns to new-run flow; planning failure records terminal `failed` with planning-failure reason and `retryOfRunId` linked retry using preserved inputs; pending/awaiting-approval/executing/rejected/failed lifecycle mapping consistent with `ResearchRun`/`ApprovalDecision`. U2 owns deletion of its run-scoped `ResearchPlan` and `PlanTask` records through its repository port for user-requested deletion and retention cleanup, including explicit partial/failure handling.
- **Boundaries:** Owns planning domain logic and the approval/rejection use-case implementation files within the U1-owned `ResearchOrchestrator` module; it writes `ApprovalDecision` only through U1's single `ApprovalDecisionRepository` port (U1 is the sole persistence/write owner and lifecycle authority; no second ApprovalDecision repository exists). U2 does not implement the specialist workers/evidence registry beyond U1's minimal slice, Auditor rules, reporting, UI, or packaging. U2 performs no direct cross-Unit table writes and reports its deletion outcome/failures to U1.
- **Implementation notes:** No same-run automatic re-planning; no mid-execution cancellation UI; duplicate approvals idempotent; all planning/approval state survives restart through PostgreSQL checkpoints/records; tests cover happy path, failure, restart, duplicate request, invalid transition, and run-scoped deletion/partial failure.

### U3 — `u3-research-workers-evidence` (service)

- **Responsibility:** Complete mandatory `MarketIntelligenceWorker` and `CompetitorIntelligenceWorker` execution with `ResearchTooling` and `EvidenceRegistry`: safe read-only public-web search/fetch/extraction, URL/tool-permission restrictions, timeout/bounded retry, `ToolInvocation` lifecycle with stable `invocationId` (and `queued/running/completed/error` events), source capture and provenance registration (`EvidenceRecord` URL, title, retrieval timestamp, excerpt, raw excerpt, metadata, dedupKey, independenceKey, conflictStatus), `Claim`/`ClaimEvidenceLink` ownership, source quality preference, deduplication/independence, and explicit blocked/unavailable/conflicting limitations. Worker executions carry `evidenceRecordIds` referencing `EvidenceRegistry`-owned records only.
- **Boundaries:** Owns workers, safe tools, and evidence/claims registry; does not own run lifecycle/events, Auditor rework decisions, report output, UI, or CI packaging.
- **Implementation notes:** No hardcoded sector fallback; no invented evidence; no worker duplicate copies of evidence content; no direct cross-Unit table writes; tests cover mandatory capability assignment, source failures/partial evidence, dedup/independence/conflicts, URL safety, and deterministic provider/tool doubles.

### U4 — `u4-evidence-auditor` (service)

- **Responsibility:** Complete Evidence Auditor: validate material claims against `EvidenceRegistry`, create `AuditFinding`/`ReworkCycle`, issue findings with required evidence, enforce maximum two rework cycles, classify remaining unsupported claims as estimates/assumptions/unknowns, determine observable outcome inputs (`Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`) using both-mandatory-capabilities and ≥10 distinct traceable source criteria, detect critical evidence-integrity failures (fabricated/untraceable evidence, unsupportable material claim, corrupted/misattributed provenance), and never label unsupported claims verified. U4 owns deletion of its run-scoped `AuditFinding` and `ReworkCycle` records through its repository port for user-requested deletion and retention cleanup, with explicit partial/failure handling.
- **Boundaries:** Owns auditing/findings/rework cycle state and outcome recommendation plus run-scoped deletion of its own entities; does not own run lifecycle/events, evidence persistence, report formatting/PDF, UI, or packaging; never writes another Unit's tables.
- **Implementation notes:** No unbounded auditor→worker→auditor loop; no third rework cycle; no critical failure hidden in a completed report; deletion is reported to U1 and failure leaves remaining records for retry/cleanup; tests cover max-two cycles, every terminal outcome criteria, classification, failure/restart, and deletion/partial failure.

### U5 — `u5-reporting-pdf` (service)

- **Responsibility:** Complete `ReportComposer` and `PdfExportAdapter`: compose `Report`/`ReportSection` with four separated sections (`Verified findings`, `Estimates`, `Assumptions`, `Unknowns & limitations`), citations/evidence references, prominent limitations notice for `Completed with limitations`, no verified unsupported claims, no fabricated/template report fallback; implement V2 report-to-PDF adapter for existing React PDF renderer and `PdfExport` lifecycle, preserving PDF output and excluding PDF for `Stopped with limitations`/`Failed`. The existing Vercel `/api/report/pdf` endpoint/template payload cannot accept the V2 report payload unchanged, so U5 owns the Next.js/Vercel-side V2 renderer endpoint/schema adapter that maps V2 `Report` payloads to the existing React PDF renderer; no second renderer is introduced. U5 also owns deletion of its run-scoped `Report`, `ReportSection`, and `PdfExport` records through its repository port for user-requested deletion and retention cleanup, with explicit partial/failure handling.
- **Boundaries:** Owns report composition, PDF adapter + Vercel-side V2 renderer endpoint/schema mapper, and run-scoped deletion of its own entities; depends on U3 EvidenceRegistry and U4 outcome/classification results; does not own run lifecycle/events, worker execution, evidence storage, UI, or packaging; never writes another Unit's tables.
- **Implementation notes:** Adapter must not depend on V1 curated template fields; PDF flow is U6 Export PDF → U1 RunGateway → U5 PdfExportAdapter/PdfExport → U5 Vercel-side V2 renderer endpoint → existing React PDF renderer → PDF bytes/failure returned to U6; export errors surface explicitly with no false success; tests cover four sections/citations/limitations, completed vs stopped/failed eligibility, adapter mapping, upload/download error handling, and deletion/partial failure.

### U6 — `u6-research-desk-ui` (ui)

- **Responsibility:** Build the complete chat-first `ResearchDeskUI` inside the preserved `u1-shell` Next.js/Vercel frontend for every approved Screen/State Index state: **S1** empty hero, **S2** validation error, **S2A** place-required prompt, **S3** Director planning/loading, **S4** planning failed, **S5** plan awaiting approval, **S6** plan rejected/returned composer, **S7** streaming research/tool cards/evidence, **S8** provider/network error, blocked sources, reconnect, **S9** Auditor bounded rework, **S10** Completed report, **S11** Completed with limitations, **S12** Stopped with limitations + read-only evidence, **S13** Failed run, **S14** history sidebar/mobile drawer/statuses/delete action, **S15** delete confirmation dialog, **S16** first-run privacy notice modal, and **S17** global header/theme toggle/shell. Implements the V2 API/SSE client through `RunGateway`, old/new status vocabulary, one-active-run composer disabling, reconnect/replay/dedup, mobile drawer focus handling, accessible contrast/themes/responsive/reduced motion, progressive disclosure, citations/evidence details, and all approved controls/commands. U6 must keep the `u1-shell` frontend bundle within the 150 KB gzip budget enforced as a failing CI gate.
- **Boundaries:** Owns the frontend surface and client state; does not run backend orchestration, evidence rules, Auditor logic, report composition, or qualification harness. It invokes PDF export through U1 RunGateway → U5; U6 does not host a second renderer or own the Vercel-side V2 PDF endpoint adapter.
- **Implementation notes:** No structural UI redesign/new design system/framework/dashboard/new capabilities; no full run IDs in labels/logs/samples; all screen/control/command ownership is built here and backed by runtime Units via declared V2 contract; tests cover state rendering, keyboard/focus, theme resolution/persistence, responsive no-overflow, reconnect/error flows, dialog focus, and bundle-budget compliance.

### U7 — `u7-security-qualification` (packaging)

- **Responsibility:** Own integrated qualification and packaging without adding product features: deterministic end-to-end AT-01–AT-10 verification harness (external provider/web doubles, no API keys/network), CI quality gates (typecheck, tests, 80 percent per-package line coverage floor, lint/format defaults, BDD scenario-first, and the failing 150 KB gzip frontend bundle-budget check for `u1-shell`), Python runtime/FastAPI packaging and environment configuration (non-secret), security qualification checks (run isolation, secret/no-log/raw-data checks, safe tool permissions, restart/recovery, request validation, no silent provider fallback, negative validation/authorization/tool-permission tests), and release-readiness evidence for the MVP demo. Every Unit also owns its own tests; U7 verifies integration across Units.
- **Boundaries:** Shared packaging/qualification across U1–U6; owns no product features and no new P1 scope.
- **Implementation notes:** No live credentials in CI; no public deployment requirement beyond demo environment constraints; record deterministic test evidence; quality targets may not be weakened to pass.

## Screen / Control / Command Ownership (from Refined Mockups)

| Mockup screen/state or command | Owning UI Unit | Backing runtime Unit(s) |
|---|---|---|
| S1 New research hero/composer, Send, theme toggle header | U6 | U1 (validation/run creation), U2 (plan context) |
| S2 validation error, S2A place-required prompt | U6 | U1, U2 |
| S3 planning loading; S4 planning failed + Try again | U6 | U2, U1 |
| S5 plan awaiting approval; Approve plan; Reject plan / Revise idea | U6 | U2, U1 |
| S6 rejected plan/returned composer; S7 streaming research, tool cards, citations | U6 | U1 (events), U3 (workers/tooling/evidence), U4, U5 |
| S8 provider/network error, blocked sources, reconnect/Resume research | U6 | U1 (events/gateway), U3 (tooling/evidence failures), U4 |
| S9 Auditor bounded rework | U6 | U4, U3 |
| S10 Completed report; S11 Completed with limitations; Export PDF | U6 | U5, U4, U3, U1 |
| S12 Stopped with limitations + Review collected evidence; S13 Failed run | U6 | U4, U1, U3 |
| S14 history sidebar/mobile drawer/New research/status labels/Delete action; S15 delete dialog | U6 | U1 (run records/deletion coordination), U2 (plans/approval deletion/status), U3 (ToolInvocation/evidence deletion), U4 (AuditFinding/ReworkCycle deletion), U5 (Report/ReportSection/PdfExport deletion) |
| S16 privacy notice and acknowledgment | U6 | U1 (server persistence/access boundary) |
| S17 global header/theme/shell responsive/accessibility | U6 | — |

All approved mockup screens S1–S17 including S2A are owned by `u6-research-desk-ui`; backend commands/events are owned by U1–U5 as listed. No screen is unassigned.

## Capture Scope and Constraints

- All seven Units implement **P0 only**; P1 capabilities are excluded.
- Core components and entities remain owned per `components.md`/`decisions.md`; Units group work, not duplicate entity ownership.
- Preserve existing Next.js/Vercel frontend and PDF renderer; V2 Python runtime separate with PostgreSQL.
- No deployment order or critical path is prescribed here; see `unit-of-work-dependency.md` for topology only.
