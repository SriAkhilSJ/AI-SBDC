# Unit of Work Dependency

Grounded in `unit-of-work.md`, `components.md`, `decisions.md`, `requirements.md`, `stories.md`, and `team-practices.md`. This file records **topology only** (directed dependencies between Units). It does not choose an economic build sequence or critical path; Delivery Planning owns sequencing.

## Unit Dependency Edge Block

```yaml
units:
  - name: u1-research-skeleton
    kind: service
    depends_on: []
  - name: u2-director-approval
    kind: service
    depends_on: [u1-research-skeleton]
  - name: u3-research-workers-evidence
    kind: service
    depends_on: [u1-research-skeleton, u2-director-approval]
  - name: u4-evidence-auditor
    kind: service
    depends_on: [u3-research-workers-evidence]
  - name: u5-reporting-pdf
    kind: service
    depends_on: [u3-research-workers-evidence, u4-evidence-auditor]
  - name: u6-research-desk-ui
    kind: ui
    depends_on: [u1-research-skeleton, u2-director-approval, u3-research-workers-evidence, u4-evidence-auditor, u5-reporting-pdf]
  - name: u7-security-qualification
    kind: packaging
    depends_on: [u1-research-skeleton, u2-director-approval, u3-research-workers-evidence, u4-evidence-auditor, u5-reporting-pdf, u6-research-desk-ui]
```

The block lists all seven Units exactly once, every dependency target is declared, no Unit depends on itself, and the graph is acyclic.

## Directed Dependency DAG (A depends on B)

- `u2-director-approval` **depends on** `u1-research-skeleton`.
- `u3-research-workers-evidence` **depends on** `u1-research-skeleton` and `u2-director-approval`.
- `u4-evidence-auditor` **depends on** `u3-research-workers-evidence`.
- `u5-reporting-pdf` **depends on** `u3-research-workers-evidence` and `u4-evidence-auditor`.
- `u6-research-desk-ui` **depends on** `u1-research-skeleton`, `u2-director-approval`, `u3-research-workers-evidence`, `u4-evidence-auditor`, and `u5-reporting-pdf`.
- `u7-security-qualification` **depends on** `u1-research-skeleton`, `u2-director-approval`, `u3-research-workers-evidence`, `u4-evidence-auditor`, `u5-reporting-pdf`, and `u6-research-desk-ui`.
- `u1-research-skeleton` has no prerequisites.

```mermaid
flowchart LR
  U1["u1-research-skeleton"] --> U2["u2-director-approval"]
  U1 --> U3["u3-research-workers-evidence"]
  U2 --> U3
  U3 --> U4["u4-evidence-auditor"]
  U3 --> U5["u5-reporting-pdf"]
  U4 --> U5
  U1 --> U6["u6-research-desk-ui"]
  U2 --> U6
  U3 --> U6
  U4 --> U6
  U5 --> U6
  U1 --> U7["u7-security-qualification"]
  U2 --> U7
  U3 --> U7
  U4 --> U7
  U5 --> U7
  U6 --> U7
```

<!-- Text fallback: U1 has no dependencies. U2 depends on U1. U3 depends on U1 and U2. U4 depends on U3. U5 depends on U3 and U4. U6 depends on U1, U2, U3, U4, and U5. U7 depends on U1, U2, U3, U4, U5, and U6. No cycles exist. -->

## Integration Points Between Units

| From Unit | To Unit | Contract / Interface | Data / Events | Failure behavior |
|---|---|---|---|---|
| U6 UI | U1 RunGateway | Versioned V2 HTTP + SSE contract (RunGateway) | Research request, opaque run capability, plan/approval actions, retry/delete, Export PDF command/download, event stream/replay, report/evidence read views | Validated errors, reconnect/replay, no duplicate run; UI never bypasses runtime |
| U1 Orchestrator | U2/U4/U5 + U3 | Run-scoped deletion ports (in-process declared interfaces + repository ports) | U1 coordinates deletion of run data; U2 deletes ResearchPlan/PlanTask; U3 deletes EvidenceRecord/Claim/ClaimEvidenceLink/ToolInvocation; U4 deletes AuditFinding/ReworkCycle; U5 deletes Report/ReportSection/PdfExport | Partial failure reported explicitly; no cross-Unit table writes; safe retry/cleanup; covers user-requested delete and retention cleanup |
| U6 Export PDF | U1 → U5 → Vercel endpoint | V2 report-to-PDF contract (`PdfExportAdapter` + Vercel-side endpoint/schema adapter owned by U5) | U6 requests export via RunGateway; U1 calls U5 PdfExportAdapter/PdfExport; U5 Vercel-side endpoint maps V2 Report payload to existing React PDF renderer; PDF bytes/failure returned to U6 | No export for stopped/failed; explicit export errors; no second renderer; preserves existing React PDF renderer |
| U1 RunGateway/Orchestrator | U2 Director/Approval | In-process declared interfaces + persisted `ResearchPlan`/`ApprovalDecision` records | Dynamic plan tasks, approval/rejection decisions, planning failure/retry link | Explicit plan failure and linked retry; no execution before approval; duplicate-safe |
| U1/U2 | U3 Workers/Evidence | Declared worker/tool/evidence interfaces + PostgreSQL repository ports | `MarketIntelligenceExecution`/`CompetitorIntelligenceExecution`, `ToolInvocation`, `EvidenceRecord`, `Claim`, `ClaimEvidenceLink` | Bounded timeout/retry; blocked/unavailable sources reported as limitations; no fabricated evidence |
| U3 EvidenceRegistry | U4 Auditor | Read-only evidence/claims/provenance query ports | `EvidenceRecord`, `Claim`, `ClaimEvidenceLink`; `AuditFinding`/`ReworkCycle` written by U4 | Bounded max two cycles; no unsupported claim verified; critical failures route to stopped |
| U4 Auditor | U5 Reporting/PDF | Outcome/classification interface + report read port | Terminal outcome decision, findings/classifications, `Report`, `ReportSection`, `PdfExport` | No report/PDF for stopped/failed; limitations notice for completed-with-limitations; adapter errors explicit |
| U3/U4/U5 | U1 Orchestrator | In-process interfaces + durable `RunEvent` append | Durable ordered `RunEvent` with runId/sequence/eventType/timestamp/payloadSummary/toolInvocationId | Orchestrator remains event source of truth; SSE is transport only |
| U1–U6 | U7 Qualification/Packaging | Declared public interfaces/contracts + repository ports | Deterministic test harness, security/config checks, CI gate runs | Qualification failures block completion; no feature bypass |
| U1–U3 (persistence) | PostgreSQL | Repository ports per owning component/Unit | Separate entity/repository ownership (ResearchRun/Approval/Checkpoint/Event, ResearchPlan/PlanTask, worker executions, ToolInvocation, Evidence/Claim/link, Audit/rework, Report/section, PdfExport) | No direct cross-Unit table writes; restart/resume from durable checkpoints |

## Parallel Development Opportunities

- **Strict dependency chain:** every Unit after U1 has at least one prerequisite edge; no pair of distinct Units has zero dependency between them in this proposed five-feature-Unit plus UI/packaging decomposition. The only full topological ordering is `u1-research-skeleton` first, followed by `u2-director-approval`, `u3-research-workers-evidence`, `u4-evidence-auditor`, `u5-reporting-pdf`, `u6-research-desk-ui`, `u7-security-qualification` for dependency purposes.
- **Within-Unit parallelism:** implementation tasks inside each Unit may proceed in parallel where their internal seams allow; cross-Unit waits remain as declared.
- **No economic sequence decision:** Delivery Planning chooses the Bolt order and any demonstrated parallel batch permitted by the same DAG; Units Generation does not recommend an order or critical path.

## Walking-Skeleton Unit

When skeleton-on applies (MVP scope `skeleton: on`), the first resolved DAG Unit is **U1 `u1-research-skeleton`**. It has no prerequisites and is shaped as the smallest working integrated slice: real lifecycle, persistence, approval, evidence linking, bounded audit, and report composition across the V2 runtime, using deterministic test doubles only at external provider/web boundaries. Its recorded Construction Verification Command (set at U1 Code Generation Plan Approval) must pass before later Units start. Later Units deepen the feature capabilities (`U2`–`U5`), integrate the full UI (`U6`), and add qualification/packaging (`U7`).
