# Contract Summary

Grounded in `unit-of-work.md` (7 Units U1–U7), `unit-of-work-dependency.md` (acyclic Unit DAG and integration points), `components.md` (12 logical components and 17 single-owner entities), and `requirements.md` (FR1–FR22, NFR1–NFR8). This artifact pins the formal contracts across every inter-Unit and public/external boundary before Functional Design and Construction: data shape, protocol, ownership, versioning, failure behavior, timeouts, retries, and cross-boundary invariants.

The approved V2 topology is preserved: `ResearchDeskUI` (U6) on the existing Next.js/Vercel frontend; a single separate Python FastAPI/LangGraph modular-monolith runtime (U1–U5) with PostgreSQL; and a Vercel-side V2 PDF endpoint/schema adapter owned by U5 alongside the existing React PDF renderer.

## Contracts

| # | Provider Unit | Consumer | Mechanism | Owner |
|---|---|---|---|---|
| C-01 | U1 `RunGateway` | U6 `ResearchDeskUI` | Versioned V2 HTTP/JSON + SSE over HTTPS; opaque run capability only in `Authorization: Bearer <runId>` | U1 |
| C-02 | U1 `ResearchOrchestrator` RunEventSink (called by U2–U5 during orchestrated calls) | U1 durable `RunEvent` store | In-process synchronous `EventSink.append` callback; U1 persists ordered `RunEvent` before returning | U1 |
| C-03 | U1 `ResearchOrchestrator` (implemented with U2 inside the U1-owned module) | U2 Director/Approval use cases | In-process `PlanApprovalUseCases`; `ApprovalDecision` only through U1's single repository port | U1 (approved by U2 implementation files) |
| C-04 | U3 Workers/Evidence/Tooling | U1 `ResearchOrchestrator` | In-process `WorkerDispatch` and `EvidenceReadPort` (outcome gating) | U3 |
| C-05 | U3 `EvidenceRegistry` | U4 `EvidenceAuditor` | In-process read-only `EvidenceReadPort` (claims, evidence, provenance, conflicts) | U3 |
| C-06 | U3 `EvidenceRegistry` | U5 `ReportComposer`/`PdfExportAdapter` | In-process read-only `EvidenceReadPort` for report and evidence views | U3 |
| C-07 | U4 `EvidenceAuditor` | U1 `ResearchOrchestrator` | In-process `AuditService` (findings, bounded rework, outcome recommendation) | U4 |
| C-08 | U4 `EvidenceAuditor` | U5 `ReportComposer` | In-process outcome/classification read interface | U4 |
| C-09 | U5 `ReportComposer`/`PdfExportAdapter` | U1 `ResearchOrchestrator` | In-process `ReportService`/`PdfExportService` interfaces (with `EventSink` callbacks) | U5 |
| C-10 | U5 `PdfExportAdapter` (Python) | External: U5 Vercel-side V2 PDF endpoint + existing React PDF renderer | HTTPS JSON request → `application/pdf` bytes or V2 error envelope | U5 |
| C-11 | U3 `ProviderGateway` | External: LLM provider API | Outbound HTTPS provider port; 30s timeout, max 3 attempts (2 retries), no silent fallback | U3 |
| C-12 | U3 `ResearchTooling` | External: public web sources | Read-only safe HTTPS search/fetch/extraction; 15s timeout, max 3 attempts, untrusted content rules | U3 |
| C-13 | U1 `ResearchOrchestrator` | PostgreSQL (`ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, `RunEvent`) | Repository port shared schema; atomic ordered event append and durable checkpoints | U1 |
| C-14 | U2 `ResearchPlanner` | PostgreSQL (`ResearchPlan`, `PlanTask`) | Repository port shared schema; run-scoped deletion port | U2 |
| C-15 | U3 Workers/Tooling/Evidence | PostgreSQL (`MarketIntelligenceExecution`, `CompetitorIntelligenceExecution`, `ToolInvocation`, `EvidenceRecord`, `Claim`, `ClaimEvidenceLink`) | Repository port shared schema; owner-only writes and run-scoped deletion ports | U3 |
| C-16 | U4 `EvidenceAuditor` | PostgreSQL (`AuditFinding`, `ReworkCycle`) | Repository port shared schema; run-scoped deletion port | U4 |
| C-17 | U5 `ReportComposer`/`PdfExportAdapter` | PostgreSQL (`Report`, `ReportSection`, `PdfExport`) | Repository port shared schema; run-scoped deletion port | U5 |
| C-18 | U2 Director/Approval | U1 deletion coordinator | In-process `deleteByRun` port for `ResearchPlan`/`PlanTask` | U2 |
| C-19 | U3 Workers/Tooling/Evidence | U1 deletion coordinator | In-process `deleteByRun` port for worker executions, `ToolInvocation`, `EvidenceRecord`, `Claim`, `ClaimEvidenceLink` | U3 |
| C-20 | U4 `EvidenceAuditor` | U1 deletion coordinator | In-process `deleteByRun` port for `AuditFinding`, `ReworkCycle` | U4 |
| C-21 | U5 `ReportComposer`/`PdfExportAdapter` | U1 deletion coordinator | In-process `deleteByRun` port for `Report`, `ReportSection`, `PdfExport` | U5 |
| C-22 | U1–U6 (each owning Unit) | U7 `u7-security-qualification` | Declared public interfaces/contracts + deterministic doubles + CI gates; no new runtime API added | Each owning Unit (U1–U6) |

## Contract Specifications

### C-01/S-01 — V2 Runtime HTTP API (`U1 RunGateway`)

Owner: U1. Consumer: U6. Base URL is the separate Python runtime origin; all paths are prefixed with `/api/v2`. The opaque run capability is returned only by `POST /runs` and is thereafter accepted only from `Authorization: Bearer <runId>`. It MUST NOT appear in URLs, query strings, browser URL history, referrers, cookies, or logs; server logs/telemetry redact it. The capability is a 256-bit bearer authorization secret; U6's approved local history index intentionally persists the actual capability (not a non-authorizing opaque reference) in same-origin browser persistent storage solely to reopen/reconcile that owner's runs, as an explicit exception with stated persistence/XSS risk and controls. All error responses use the V2 error envelope; HTTP 401 is returned for missing, malformed, unknown, foreign, or deleted/revoked run capabilities without distinguishing which case occurred.

```yaml
openapi: 3.1.0
info:
  title: AI-SBDC V2 Runtime API
  version: 2.0.0
  description: >-
    Versioned V2 HTTP API exposed by U1 RunGateway. Run-scoped operations are
    authorized solely by the opaque run capability in Authorization: Bearer
    <runId>. Run capabilities never appear in URLs, query strings, browser
    history, refs, cookies, or logs. Mutating POST operations require an
    Idempotency-Key header and support duplicate replay as specified.
servers:
  - url: /api/v2
    description: Separate Python FastAPI/LangGraph runtime origin
security:
  - RunBearer: []
paths:
  /runs:
    post:
      operationId: createRun
      summary: Create a research run and return its opaque run capability once
      security: []
      parameters:
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateRunRequest'
      responses:
        '201':
          description: Run created. This response is the only place the opaque run capability is returned.
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/CreateRunResponse'
        '400':
          $ref: '#/components/responses/ValidationError'
        '409':
          $ref: '#/components/responses/Conflict'
        '422':
          $ref: '#/components/responses/FieldValidationError'
        '500':
          $ref: '#/components/responses/InternalError'
  /runs/state:
    get:
      operationId: getRunState
      summary: Read current durable run state for the authorized run
      responses:
        '200':
          description: Authoritative run state (used to reopen a run and reconcile browser-local history labels).
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/RunState'
        '401':
          $ref: '#/components/responses/UnauthorizedRun'
        '404':
          $ref: '#/components/responses/NotFound'
        '500':
          $ref: '#/components/responses/InternalError'
  /runs/events:
    get:
      operationId: streamRunEvents
      summary: Stream durable RunEvents over SSE with replay and live continuation
      description: >-
        Produces text/event-stream. Each frame uses id=<run-bound opaque
        cursor>, event=<event_type>, and data=<canonical JSON RunEvent>. The
        cursor binds (run capability, sequence) with a server-keyed HMAC and is
        the only accepted replay cursor; a bare sequence integer is not accepted
        as a cursor. Replays persisted events with sequence after the cursor
        (Last-Event-ID takes precedence over cursor when both are supplied;
        omitting both replays from the beginning), then continues live. Stream
        closes after the terminal event; reconnecting to a terminal run replays
        missing persisted events after the cursor and closes. Foreign or
        malformed cursors fail with 400 validation_error before streaming;
        cursors ahead of the durable log fail with 409 invalid_state. Clients
        ignore duplicate sequence numbers; a gap requires reconnect/replay from
        the last accepted cursor. RunEvent payload and event_type schemas are
        pinned in C-01/S-02; data.payload is the persisted payload_summary
        emitted unchanged.
      parameters:
        - name: cursor
          in: query
          required: false
          schema:
            type: string
          description: >-
            Opaque run-bound cursor previously delivered as the SSE id field.
            Must verify against the authorized run capability; foreign or
            malformed cursors are rejected with 400 validation_error.
        - name: Last-Event-ID
          in: header
          required: false
          schema:
            type: string
          description: >-
            Standard SSE resume cursor (same opaque run-bound cursor format).
            Takes precedence over the cursor query parameter when present.
      responses:
        '200':
          description: SSE stream (RunEvent frame and payload schemas in C-01/S-02; id is the run-bound cursor).
          content:
            text/event-stream:
              schema:
                type: string
        '400':
          $ref: '#/components/responses/ValidationError'
        '401':
          $ref: '#/components/responses/UnauthorizedRun'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/InvalidStateOrCursor'
        '500':
          $ref: '#/components/responses/InternalError'
  /runs/plan/approve:
    post:
      operationId: approvePlan
      summary: Approve the awaiting plan and start execution
      parameters:
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: false
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ApprovePlanRequest'
      responses:
        '200':
          description: Approval persisted; duplicate approval of an already approved run is idempotent.
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ApprovalResult'
        '400':
          $ref: '#/components/responses/ValidationError'
        '401':
          $ref: '#/components/responses/UnauthorizedRun'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/InvalidState'
        '500':
          $ref: '#/components/responses/InternalError'
  /runs/plan/reject:
    post:
      operationId: rejectPlan
      summary: Reject the awaiting plan; no research executes and no same-run re-plan occurs
      parameters:
        - $ref: '#/components/parameters/IdempotencyKey'
      responses:
        '200':
          description: Rejection persisted; lifecycle becomes rejected.
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/RejectResult'
        '400':
          $ref: '#/components/responses/ValidationError'
        '401':
          $ref: '#/components/responses/UnauthorizedRun'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/InvalidState'
        '500':
          $ref: '#/components/responses/InternalError'
  /runs/retry:
    post:
      operationId: retryFailedPlanning
      summary: Create a new linked planning attempt from a failed planning attempt
      description: >-
        Requires the bearer capability of a run whose lifecycle_state is failed
        after a planning failure. Creates a NEW run with a NEW opaque
        capability, preserves the failed run's inputs server-side, stores the
        retry link server-side only, and never mutates the failed run. Duplicate
        requests with the same Idempotency-Key return the same new run
        capability.
      parameters:
        - $ref: '#/components/parameters/IdempotencyKey'
      responses:
        '201':
          description: New linked run created.
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/RetryRunResponse'
        '400':
          $ref: '#/components/responses/ValidationError'
        '401':
          $ref: '#/components/responses/UnauthorizedRun'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/InvalidState'
        '500':
          $ref: '#/components/responses/InternalError'
  /runs/delete:
    post:
      operationId: deleteRun
      summary: Delete all run-scoped data owned by the authorized run
      description: >-
        Coordinates deletion through U2, U3, U4, and U5 repository ports. Only a
        complete success response confirms deletion. Partial or failed deletion
        returns 503 deletion_incomplete (retryable true, recovery_action
        retry_delete) and leaves remaining records retryable; partial/failed
        deletion outcomes are NOT cached for idempotent replay, so repeating
        the request with the same Idempotency-Key resumes cleanup. Only terminal
        success (200) is cached and replayed for the same key. The client
        removes its local history reference only after a 200 success.
      parameters:
        - $ref: '#/components/parameters/IdempotencyKey'
      responses:
        '200':
          description: All run-scoped data categories deleted.
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DeleteResult'
        '400':
          $ref: '#/components/responses/ValidationError'
        '401':
          $ref: '#/components/responses/UnauthorizedRun'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/Conflict'
        '500':
          $ref: '#/components/responses/InternalError'
        '503':
          $ref: '#/components/responses/PartialDeletionError'
  /runs/pdf-export:
    post:
      operationId: exportReportPdf
      summary: Export the completed report to PDF through U5 PdfExportAdapter
      description: >-
        Requires report_id and is eligible only for completed or
        completed_with_limitations runs; the report must belong to the
        authorized run (missing/unknown/foreign returns 404 not_found). U1
        invokes U5 PdfExportAdapter/PdfExport with run_id, report_id, and
        optional depth; U5 re-validates ownership/eligibility and calls the
        internal Vercel-side V2 endpoint (C-10) using the shared internal
        secret header. Returns PDF bytes on success or the V2 error envelope on
        failure; a renderer failure never claims success.
      parameters:
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: false
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/PdfExportRequest'
      responses:
        '200':
          description: Rendered PDF bytes.
          headers:
            Content-Type:
              schema:
                type: string
                const: application/pdf
            Content-Disposition:
              schema:
                type: string
                example: 'attachment; filename="sbdc-research-report.pdf"'
          content:
            application/pdf:
              schema:
                type: string
                format: binary
        '400':
          $ref: '#/components/responses/ValidationError'
        '401':
          $ref: '#/components/responses/UnauthorizedRun'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/InvalidState'
        '503':
          $ref: '#/components/responses/PdfUnavailable'
        '500':
          $ref: '#/components/responses/InternalError'
  /runs/report:
    get:
      operationId: getRunReport
      summary: Read the four-section report for a completed run
      responses:
        '200':
          description: Report content with four separated sections and citations.
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ReportView'
        '401':
          $ref: '#/components/responses/UnauthorizedRun'
        '404':
          $ref: '#/components/responses/NotFound'
        '409':
          $ref: '#/components/responses/InvalidState'
        '500':
          $ref: '#/components/responses/InternalError'
  /runs/evidence:
    get:
      operationId: getRunEvidence
      summary: Read collected evidence records and unresolved gaps for the authorized run
      responses:
        '200':
          description: Read-only evidence view used for citations and for stopped/failed Review collected evidence.
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/EvidenceViewResponse'
        '401':
          $ref: '#/components/responses/UnauthorizedRun'
        '404':
          $ref: '#/components/responses/NotFound'
        '500':
          $ref: '#/components/responses/InternalError'
components:
  securitySchemes:
    RunBearer:
      type: http
      scheme: bearer
      bearerFormat: opaque-run-capability
      description: >-
        Opaque unguessable server-generated run ID (at least 256 bits of
        randomness; contains no idea text, objectives, constraints, place, or
        personal data). It is a bearer authorization secret. Accepted only in
        Authorization: Bearer <runId>; never accepted from URL, query, cookie,
        or body; redacted from logs. U6's local history index stores this actual
        capability (not a non-authorizing reference) in same-origin persistent
        browser storage solely for reopening/reconciling history, under the
        explicit exception and controls in Contract Completeness item 1.
  parameters:
    IdempotencyKey:
      name: Idempotency-Key
      in: header
      required: true
      schema:
        type: string
        format: uuid
      description: >-
        Client-generated UUID. Scope is (operation, run capability) for
        run-scoped commands and (createRun, key) for run creation. Retained for
        24h or until run deletion, whichever is first. Duplicate identical
        payload replays the original response; concurrent duplicates are
        serialized or return 409 conflict with retryable true; same key with a
        different payload returns 409 conflict non-retryable. Partial/failed
        deletion (503 deletion_incomplete) is NOT cached as a replay outcome:
        retrying with the same key re-attempts deletion of remaining records
        until terminal success; only terminal success is cached and replayed.
  responses:
    ValidationError:
      description: Malformed JSON, missing/malformed required header, or invalid parameter syntax (400).
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
    FieldValidationError:
      description: Well-formed request failing field/domain validation (422); fields[] names the violated fields.
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
    UnauthorizedRun:
      description: Missing, malformed, unknown, or foreign run capability (401).
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
    NotFound:
      description: Run or resource not found or deleted (404).
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
    Conflict:
      description: Idempotency key reused with a different payload or concurrent duplicate conflict (409 conflict).
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
    InvalidState:
      description: Operation is not valid in the current lifecycle state (409 invalid_state) or stale plan_version on approval (409 plan_version_conflict).
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
    InvalidStateOrCursor:
      description: Invalid lifecycle state or cursor ahead of the durable event log (409 invalid_state).
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
    PartialDeletionError:
      description: Partial or failed run deletion (503 deletion_incomplete, retryable true, recovery_action retry_delete); not cached for replay, retry with the same key resumes cleanup.
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
    PdfUnavailable:
      description: PDF renderer unavailable, failed, or timed out (503 pdf_unavailable, retryable true).
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
    InternalError:
      description: Unexpected server failure (500 internal_error); safe message only, no internals.
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
  schemas:
    CreateRunRequest:
      type: object
      additionalProperties: false
      required: [idea]
      properties:
        idea:
          type: string
          minLength: 1
          maxLength: 4000
          description: Required after trimming whitespace.
        objectives:
          type: string
          maxLength: 1000
        constraints:
          type: string
          maxLength: 2000
        place:
          type: string
          maxLength: 200
          description: Never defaulted. If needed and absent, return 422 validation_error with fields[0].field=place and code=place_required; create no run.
    CreateRunResponse:
      type: object
      required: [run_id, lifecycle_state, history_status, created_at]
      properties:
        run_id:
          type: string
          description: Opaque unguessable bearer run capability; returned once here and never displayed/logged.
        lifecycle_state:
          $ref: '#/components/schemas/LifecycleState'
        history_status:
          $ref: '#/components/schemas/HistoryStatus'
        created_at:
          type: string
          format: date-time
    RetryRunResponse:
      type: object
      required: [run_id, lifecycle_state, history_status, created_at, retry_of_failed_attempt]
      properties:
        run_id:
          type: string
          description: New opaque unguessable bearer run capability returned once; the failed run's capability remains separate.
        lifecycle_state:
          $ref: '#/components/schemas/LifecycleState'
        history_status:
          $ref: '#/components/schemas/HistoryStatus'
        created_at:
          type: string
          format: date-time
        retry_of_failed_attempt:
          type: boolean
          const: true
    LifecycleState:
      type: string
      enum: [submitted, planning, awaiting_approval, rejected, executing, auditing, reworking, completed, completed_with_limitations, stopped_with_limitations, failed]
    HistoryStatus:
      type: string
      enum: [Planning, Awaiting approval, In progress, Completed, Completed with limitations, Stopped with limitations, Rejected, Failed]
    Outcome:
      type: string
      enum: [COMPLETED, COMPLETED_WITH_LIMITATIONS, STOPPED_WITH_LIMITATIONS, FAILED]
    PlanTaskView:
      type: object
      required: [plan_task_id, title, description, capability, sequence]
      properties:
        plan_task_id:
          type: string
        title:
          type: string
        description:
          type: string
        capability:
          type: string
          enum: [market_intelligence, competitor_intelligence]
          description: Only the two mandatory P0 capabilities are allowed; optional P1 capabilities are never assigned automatically.
        sequence:
          type: integer
          minimum: 1
    PlanView:
      type: object
      required: [plan_version, status, tasks]
      properties:
        plan_version:
          type: integer
          minimum: 1
        status:
          type: string
          enum: [awaiting_approval, approved, rejected]
        tasks:
          type: array
          minItems: 1
          items:
            $ref: '#/components/schemas/PlanTaskView'
    ApprovalView:
      type: object
      required: [decision, decided_at, plan_version]
      properties:
        decision:
          type: string
          enum: [approved, rejected]
        decided_at:
          type: string
          format: date-time
        plan_version:
          type: integer
          minimum: 1
    AuditorView:
      type: object
      required: [cycle, max_cycles, state]
      properties:
        cycle:
          type: integer
          minimum: 0
          maximum: 2
        max_cycles:
          type: integer
          const: 2
        state:
          type: string
          enum: [checking, rework, resolved, stopped]
        summary:
          type: string
    RunInputs:
      type: object
      required: [idea]
      properties:
        idea:
          type: string
        objectives:
          type: string
        constraints:
          type: string
        place:
          type: string
    RunState:
      type: object
      required: [lifecycle_state, history_status, inputs, active, retry_allowed, report_available, pdf_export_eligible, created_at, updated_at]
      properties:
        lifecycle_state:
          $ref: '#/components/schemas/LifecycleState'
        history_status:
          $ref: '#/components/schemas/HistoryStatus'
        outcome:
          $ref: '#/components/schemas/Outcome'
        failure_code:
          type: string
          description: Safe allowlisted error code when the run is stopped or failed.
        failure_reason:
          type: string
        limitations_notice:
          type: string
        inputs:
          $ref: '#/components/schemas/RunInputs'
        plan:
          $ref: '#/components/schemas/PlanView'
        approval:
          $ref: '#/components/schemas/ApprovalView'
        auditor:
          $ref: '#/components/schemas/AuditorView'
        active:
          type: boolean
          description: True while lifecycle_state is planning, awaiting_approval, executing, auditing, or reworking.
        retry_allowed:
          type: boolean
          description: True only when lifecycle_state is failed after a planning failure; enables Try again creating a new linked attempt.
        report_available:
          type: boolean
        pdf_export_eligible:
          type: boolean
        created_at:
          type: string
          format: date-time
        updated_at:
          type: string
          format: date-time
        completed_at:
          type: string
          format: date-time
        completion_duration_ms:
          type: integer
          minimum: 0
    ApprovePlanRequest:
      type: object
      additionalProperties: false
      properties:
        plan_version:
          type: integer
          minimum: 1
          description: If supplied, must match the current persisted plan version.
    ApprovalResult:
      type: object
      required: [lifecycle_state, history_status, approval]
      properties:
        lifecycle_state:
          $ref: '#/components/schemas/LifecycleState'
        history_status:
          $ref: '#/components/schemas/HistoryStatus'
        approval:
          $ref: '#/components/schemas/ApprovalView'
    RejectResult:
      type: object
      required: [lifecycle_state, history_status, approval]
      properties:
        lifecycle_state:
          $ref: '#/components/schemas/LifecycleState'
        history_status:
          $ref: '#/components/schemas/HistoryStatus'
        approval:
          $ref: '#/components/schemas/ApprovalView'
    PdfExportRequest:
      type: object
      additionalProperties: false
      required: [report_id]
      properties:
        report_id:
          type: string
          description: Must belong to the authorized run and name an export-eligible report; missing/unknown returns 404 not_found, mismatched/foreign returns 404 not_found, non-eligible state returns 409 invalid_state.
        depth:
          type: string
          enum: [short, deep]
          default: deep
    ReportSection:
      type: object
      required: [section_id, section_type, content, citation_evidence_ids]
      properties:
        section_id:
          type: string
        section_type:
          type: string
          enum: [verified_findings, estimates, assumptions, unknowns_limitations]
        content:
          type: string
        citation_evidence_ids:
          type: array
          items:
            type: string
    ReportView:
      type: object
      required: [report_id, outcome, generated_at, sections]
      properties:
        report_id:
          type: string
        outcome:
          type: string
          enum: [COMPLETED, COMPLETED_WITH_LIMITATIONS]
        generated_at:
          type: string
          format: date-time
        limitations_notice:
          type: string
        sections:
          type: array
          minItems: 4
          maxItems: 4
          items:
            $ref: '#/components/schemas/ReportSection'
    EvidenceItem:
      type: object
      required: [evidence_id, source_url, source_title, retrieved_at, excerpt, conflict_status]
      properties:
        evidence_id:
          type: string
        source_url:
          type: string
          format: uri
        source_title:
          type: string
        retrieved_at:
          type: string
          format: date-time
        excerpt:
          type: string
        raw_excerpt:
          type: string
        metadata:
          type: object
          additionalProperties: true
        conflict_status:
          type: string
        supported_claim_ids:
          type: array
          items:
            type: string
    EvidenceViewResponse:
      type: object
      required: [items]
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/EvidenceItem'
        unresolved_gaps:
          type: array
          items:
            type: string
    DeleteResult:
      type: object
      required: [status, deleted_categories, deleted_at]
      properties:
        status:
          type: string
          const: deleted
        deleted_categories:
          type: array
          items:
            type: string
            enum: [run, plan, approvals, checkpoints, events, evidence, claims, tool_invocations, worker_executions, audit_findings, rework_cycles, report, report_sections, pdf_exports]
        deleted_at:
          type: string
          format: date-time
    FieldError:
      type: object
      required: [field, code, message]
      properties:
        field:
          type: string
          description: Field name, for example idea, objectives, constraints, or place.
        code:
          type: string
          enum: [required, too_long, place_required, invalid]
        message:
          type: string
    ErrorDetail:
      type: object
      required: [code, message, retryable]
      properties:
        code:
          type: string
          enum: [validation_error, unauthorized_run, not_found, conflict, invalid_state, plan_version_conflict, deletion_incomplete, plan_failed, provider_unavailable, provider_timeout, rate_limited, source_blocked, source_timeout, pdf_unavailable, internal_error]
        message:
          type: string
        retryable:
          type: boolean
        recovery_action:
          type: string
          enum: [retry, resume, start_new_research, review_evidence, retry_delete, check_configuration]
        fields:
          type: array
          items:
            $ref: '#/components/schemas/FieldError'
    ErrorEnvelope:
      type: object
      required: [error]
      properties:
        error:
          $ref: '#/components/schemas/ErrorDetail'
```

### C-01/S-02 — RunEvent SSE Channel (`U1 RunGateway`)

Owner: U1. Consumer: U6. Durable ordered `RunEvent` records owned by U1 `ResearchOrchestrator` are the source of truth; SSE is transport only. `sequence` is strictly monotonic per run starting at 1 and is persisted before delivery. SSE frames map `id` to `sequence`, `event` to `event_type`, and `data` to the JSON `RunEvent`. Terminal event types are `plan_failed`, `run_rejected`, `run_completed`, `run_stopped`, and `run_failed`; the server closes the stream after a terminal event, while a reconnect with an earlier cursor replays persisted events after that cursor and closes again once caught up.

```yaml
asyncapi: 2.6.0
info:
  title: AI-SBDC V2 Run Event Stream
  version: 2.0.0
  description: >-
    Durable ordered RunEvent stream owned by U1 ResearchOrchestrator and
    exposed by U1 RunGateway as SSE at GET /api/v2/runs/events. Frames use
    id=<run-bound opaque cursor>, event=<event_type>, data=<canonical JSON
    RunEvent>. The cursor binds the authorized run capability and sequence with
    a server-keyed HMAC; foreign or malformed cursors fail with 400
    validation_error before streaming. RunEvent.sequence is strictly monotonic
    per run starting at 1; durable payload_summary stores the canonical
    serialized RunEvent.payload JSON and SSE data emits that persisted payload
    unchanged for both live delivery and replay. Clients ignore duplicate
    sequence numbers; gaps trigger safe reconnect/replay from the last accepted
    cursor. Payloads are safe bounded summaries with no secrets, credentials,
    raw bearer IDs in logs, or raw personal input.
servers:
  runtime:
    url: '{runtimeHost}/api/v2'
    protocol: https
    security:
      - RunBearer: []
    variables:
      runtimeHost:
        default: runtime.example.invalid
channels:
  runs/events:
    description: >-
      Authenticated run-scoped SSE stream. Mutation commands are HTTP POST
      operations in C-01/S-01; this channel is subscription-only.
    bindings:
      http:
        type: request
        method: GET
    subscribe:
      operationId: streamRunEvents
      message:
        $ref: '#/components/messages/RunEventMessage'
components:
  securitySchemes:
    RunBearer:
      type: http
      scheme: bearer
      bearerFormat: opaque-run-capability
  messages:
    RunEventMessage:
      name: RunEventFrame
      title: Durable RunEvent
      contentType: application/json
      payload:
        $ref: '#/components/schemas/RunEvent'
  schemas:
    RunEvent:
      type: object
      required: [run_id, sequence, event_type, timestamp, payload]
      properties:
        run_id:
          type: string
          description: Opaque run capability; redacted from logs.
        sequence:
          type: integer
          minimum: 1
          description: Strictly monotonic per run starting at 1; gaps indicate missed replay.
        event_type:
          type: string
          enum:
            - run_created
            - planning_started
            - plan_ready
            - plan_approved
            - run_rejected
            - plan_failed
            - research_started
            - research_activity
            - message_start
            - message_delta
            - message_complete
            - tool_queued
            - tool_started
            - tool_output_delta
            - tool_completed
            - tool_failed
            - evidence_discovered
            - auditor_started
            - auditor_rework
            - auditor_completed
            - report_section_delta
            - report_completed
            - run_completed
            - run_stopped
            - run_failed
        timestamp:
          type: string
          format: date-time
        tool_invocation_id:
          type: string
          description: Stable tool invocation ID present on tool events and equal to payload.invocation_id.
        payload:
          description: >-
            Canonical bounded payload object selected by event_type. Durable
            RunEvent.payload_summary stores the canonical serialized JSON of
            this object; SSE data emits the stored serialization unchanged for
            live delivery and replay.
          oneOf:
            - $ref: '#/components/schemas/StatusPayload'
            - $ref: '#/components/schemas/PlanPayload'
            - $ref: '#/components/schemas/ApprovalPayload'
            - $ref: '#/components/schemas/PlanningFailedPayload'
            - $ref: '#/components/schemas/ResearchActivityPayload'
            - $ref: '#/components/schemas/MessagePayload'
            - $ref: '#/components/schemas/ToolPayload'
            - $ref: '#/components/schemas/EvidencePayload'
            - $ref: '#/components/schemas/AuditorPayload'
            - $ref: '#/components/schemas/ReportSectionPayload'
            - $ref: '#/components/schemas/ReportCompletedPayload'
            - $ref: '#/components/schemas/RunOutcomePayload'
      x-payload-by-event-type:
        run_created: StatusPayload
        planning_started: StatusPayload
        plan_ready: PlanPayload
        plan_approved: ApprovalPayload
        run_rejected: ApprovalPayload
        plan_failed: PlanningFailedPayload
        research_started: StatusPayload
        research_activity: ResearchActivityPayload
        message_start: MessagePayload
        message_delta: MessagePayload
        message_complete: MessagePayload
        tool_queued: ToolPayload
        tool_started: ToolPayload
        tool_output_delta: ToolPayload
        tool_completed: ToolPayload
        tool_failed: ToolPayload
        evidence_discovered: EvidencePayload
        auditor_started: AuditorPayload
        auditor_rework: AuditorPayload
        auditor_completed: AuditorPayload
        report_section_delta: ReportSectionPayload
        report_completed: ReportCompletedPayload
        run_completed: RunOutcomePayload
        run_stopped: RunOutcomePayload
        run_failed: RunOutcomePayload
      x-terminal-event-types: [plan_failed, run_rejected, run_completed, run_stopped, run_failed]
    ErrorDetail:
      type: object
      required: [code, message, retryable]
      properties:
        code:
          type: string
          enum: [validation_error, unauthorized_run, not_found, conflict, invalid_state, plan_version_conflict, deletion_incomplete, plan_failed, provider_unavailable, provider_timeout, rate_limited, source_blocked, source_timeout, pdf_unavailable, internal_error]
        message:
          type: string
        retryable:
          type: boolean
        recovery_action:
          type: string
          enum: [retry, resume, start_new_research, review_evidence, retry_delete, check_configuration]
    StatusPayload:
      type: object
      required: [lifecycle_state, history_status]
      properties:
        lifecycle_state:
          type: string
          enum: [submitted, planning, awaiting_approval, rejected, executing, auditing, reworking, completed, completed_with_limitations, stopped_with_limitations, failed]
        history_status:
          type: string
          enum: [Planning, Awaiting approval, In progress, Completed, Completed with limitations, Stopped with limitations, Rejected, Failed]
        summary:
          type: string
    PlanPayload:
      type: object
      required: [lifecycle_state, history_status, plan_version, tasks]
      properties:
        lifecycle_state:
          type: string
          enum: [awaiting_approval]
        history_status:
          type: string
          enum: [Awaiting approval]
        plan_version:
          type: integer
          minimum: 1
        tasks:
          type: array
          minItems: 1
          items:
            type: object
            required: [plan_task_id, title, description, capability, sequence]
            properties:
              plan_task_id:
                type: string
              title:
                type: string
              description:
                type: string
              capability:
                type: string
                enum: [market_intelligence, competitor_intelligence]
              sequence:
                type: integer
                minimum: 1
    ApprovalPayload:
      type: object
      required: [decision, decided_at, plan_version, lifecycle_state, history_status]
      properties:
        decision:
          type: string
          enum: [approved, rejected]
        decided_at:
          type: string
          format: date-time
        plan_version:
          type: integer
          minimum: 1
        lifecycle_state:
          type: string
          enum: [executing, rejected]
        history_status:
          type: string
          enum: [In progress, Rejected]
    PlanningFailedPayload:
      type: object
      required: [lifecycle_state, history_status, failure_code, message, retryable, retry_allowed]
      properties:
        lifecycle_state:
          type: string
          enum: [failed]
        history_status:
          type: string
          enum: [Failed]
        failure_code:
          type: string
          enum: [plan_failed]
        message:
          type: string
        retryable:
          type: boolean
        retry_allowed:
          type: boolean
    ResearchActivityPayload:
      type: object
      required: [stage, summary]
      properties:
        stage:
          type: string
        summary:
          type: string
        status:
          type: string
          enum: [queued, running, completed, error]
    MessagePayload:
      type: object
      required: [message_id, done]
      properties:
        message_id:
          type: string
        delta:
          type: string
        text:
          type: string
        done:
          type: boolean
    ToolPayload:
      type: object
      required: [invocation_id, tool_name, status]
      properties:
        invocation_id:
          type: string
        tool_name:
          type: string
        status:
          type: string
          enum: [queued, running, completed, error]
        summary:
          type: string
        output_delta:
          type: string
        error:
          $ref: '#/components/schemas/ErrorDetail'
    EvidencePayload:
      type: object
      required: [evidence_id, source_url, source_title, retrieved_at, excerpt]
      properties:
        evidence_id:
          type: string
        source_url:
          type: string
          format: uri
        source_title:
          type: string
        retrieved_at:
          type: string
          format: date-time
        excerpt:
          type: string
        conflict_status:
          type: string
    AuditorPayload:
      type: object
      required: [cycle, max_cycles, state]
      properties:
        cycle:
          type: integer
          minimum: 0
          maximum: 2
        max_cycles:
          type: integer
          const: 2
        state:
          type: string
          enum: [checking, rework, resolved, stopped]
        summary:
          type: string
        findings:
          type: array
          items:
            type: object
            required: [finding_id, claim_id, issue_type, required_evidence]
            properties:
              finding_id:
                type: string
              claim_id:
                type: string
              issue_type:
                type: string
              required_evidence:
                type: string
    ReportSectionPayload:
      type: object
      required: [report_id, section_id, section_type, content_delta]
      properties:
        report_id:
          type: string
        section_id:
          type: string
        section_type:
          type: string
          enum: [verified_findings, estimates, assumptions, unknowns_limitations]
        content_delta:
          type: string
        citation_evidence_ids:
          type: array
          items:
            type: string
    ReportCompletedPayload:
      type: object
      required: [report_id, outcome, generated_at, sections]
      properties:
        report_id:
          type: string
        outcome:
          type: string
          enum: [COMPLETED, COMPLETED_WITH_LIMITATIONS]
        generated_at:
          type: string
          format: date-time
        limitations_notice:
          type: string
        sections:
          type: array
          minItems: 4
          maxItems: 4
          items:
            type: object
            required: [section_id, section_type, content, citation_evidence_ids]
            properties:
              section_id:
                type: string
              section_type:
                type: string
                enum: [verified_findings, estimates, assumptions, unknowns_limitations]
              content:
                type: string
              citation_evidence_ids:
                type: array
                items:
                  type: string
    RunOutcomePayload:
      type: object
      required: [outcome, lifecycle_state, history_status]
      properties:
        outcome:
          type: string
          enum: [COMPLETED, COMPLETED_WITH_LIMITATIONS, STOPPED_WITH_LIMITATIONS, FAILED]
        lifecycle_state:
          type: string
          enum: [completed, completed_with_limitations, stopped_with_limitations, failed]
        history_status:
          type: string
          enum: [Completed, Completed with limitations, Stopped with limitations, Failed]
        reason_code:
          type: string
          description: Allowlisted ErrorCode describing a safe stop/failure reason when applicable.
        message:
          type: string
        limitations_notice:
          type: string
        report_id:
          type: string
        completion_duration_ms:
          type: integer
          minimum: 0
```

### In-Process Interfaces and Coordinated Deletion (C-02 to C-09, C-18 to C-22)

Owner: each interface's declared owning Unit. All calls are synchronous in-process calls inside the single Python runtime process; no network serialization is required between Units. `EventSink.append` is U1's durable event boundary, invoked synchronously during orchestrated calls so U1 assigns the per-run sequence and persists before returning.

```yaml
contract: sbdc-v2-inprocess-interfaces
version: 2.0.0
owner_units: [U1, U2, U3, U4, U5]
rules:
  - Only the declared owning Unit reads or writes its entities.
  - Cross-Unit database table access is forbidden.
  - Durable writes complete before any lifecycle transition is acknowledged.
  - RunEvent sequence is strictly monotonic per run starting at 1; U1 persists the RunEvent before SSE delivery.
  - EventSink.append is the only path for U2-U5 progress events; it returns after durable persistence.
  - RunEvent.payload_summary stores the canonical serialized JSON of the RunEvent.payload object; live and replay SSE data emit that stored serialization unchanged.
types:
  CreateRunResult:
    description: Result of creating a new linked planning run from a failed planning attempt.
    required: [run_id, lifecycle_state, history_status, created_at, retry_of_failed_attempt]
    fields:
      run_id: { type: string, description: "New opaque run capability returned once" }
      lifecycle_state: { type: string, enum: [planning, submitted] }
      history_status: { type: string, enum: [Planning] }
      created_at: { type: string, format: date-time }
      retry_of_failed_attempt: { type: boolean, const: true }
  CapabilityExecutionSummary:
    required: [capability, status, usable_evidence, evidence_record_ids, limitations]
    fields:
      capability: { type: string, enum: [market_intelligence, competitor_intelligence] }
      status: { type: string, enum: [queued, running, completed, partial, error] }
      usable_evidence: { type: boolean }
      evidence_record_ids: { type: array, items: { type: string } }
      limitations: { type: array, items: { type: string } }
  WorkerExecutionSummary:
    required: [run_id, market, competitor]
    fields:
      run_id: { type: string }
      market: { $ref: "#/types/CapabilityExecutionSummary" }
      competitor: { $ref: "#/types/CapabilityExecutionSummary" }
  ClaimClassification:
    required: [claim_id, text, classification, verification_status, evidence_ids]
    fields:
      claim_id: { type: string }
      text: { type: string }
      classification: { type: string, enum: [verified, estimate, assumption, unknown] }
      verification_status: { type: string, enum: [verified, partially_supported, unsupported] }
      evidence_ids: { type: array, items: { type: string } }
      finding_ids: { type: array, items: { type: string } }
  AuditFindingResult:
    required: [finding_id, claim_id, cycle, issue_type, required_evidence, status]
    fields:
      finding_id: { type: string }
      claim_id: { type: string }
      cycle: { type: integer, minimum: 0, maximum: 2 }
      issue_type: { type: string }
      required_evidence: { type: string }
      status: { type: string, enum: [open, resolved, unresolved] }
  AuditResult:
    required: [run_id, outcome_recommendation, cycle_count, classifications, findings, critical_failure]
    fields:
      run_id: { type: string }
      outcome_recommendation: { type: string, enum: [COMPLETED, COMPLETED_WITH_LIMITATIONS, STOPPED_WITH_LIMITATIONS, FAILED] }
      cycle_count: { type: integer, minimum: 0, maximum: 2 }
      classifications: { type: array, items: { $ref: "#/types/ClaimClassification" } }
      findings: { type: array, items: { $ref: "#/types/AuditFindingResult" } }
      critical_failure: { type: boolean }
      summary: { type: string }
  PdfExportResult:
    required: [export_id, report_id, filename, status, content_type]
    fields:
      export_id: { type: string }
      report_id: { type: string }
      filename: { type: string }
      status: { type: string, enum: [succeeded, failed] }
      content_type: { type: string, enum: [application/pdf] }
      pdf_bytes: { type: string, format: binary }
      error: { $ref: "#/types/ErrorDetail" }
  ErrorDetail:
    required: [code, message, retryable]
    fields:
      code: { type: string, enum: [validation_error, unauthorized_run, not_found, conflict, invalid_state, plan_version_conflict, deletion_incomplete, plan_failed, provider_unavailable, provider_timeout, rate_limited, source_blocked, source_timeout, pdf_unavailable, internal_error, unauthorized_caller] }
      message: { type: string }
      retryable: { type: boolean }
      recovery_action: { type: string, enum: [retry, resume, start_new_research, review_evidence, retry_delete, check_configuration] }
  DeletionResult:
    required: [unit, deleted_categories, remaining_categories, complete]
    fields:
      unit: { type: string, description: "Owning Unit or 'all' for U1 coordination aggregate" }
      deleted_categories: { type: array, items: { type: string } }
      remaining_categories: { type: array, items: { type: string } }
      complete: { type: boolean }
      error: { type: string }
interfaces:
  EventSink:
    contract_id: C-02
    owner: U1
    called_by: [U2, U3, U4, U5]
    methods:
      - name: append
        signature: "append(run_id, event_type, payload, tool_invocation_id?) -> RunEventRef"
        returns:
          event_id: string
          run_id: string
          sequence: integer
          event_type: string
          timestamp: string
          tool_invocation_id: string?
        rules:
          - Assign sequence atomically per run.
          - Payload is a safe bounded summary; never include secrets, credentials, raw bearer IDs, or raw user input.
  PlanApprovalUseCases:
    contract_id: C-03
    owner: U1
    implementation_unit: U2
    implementation_location: "U1-owned ResearchOrchestrator module files (U2 edits planning/approval use-case files only)"
    repository_boundary: "ApprovalDecision is written only through U1's single ApprovalDecisionRepository port"
    methods:
      - name: generatePlan
        signature: "generatePlan(run_id, context: RunInputs, event_sink: EventSink) -> ResearchPlan"
        errors: [plan_failed, provider_unavailable, provider_timeout, rate_limited]
      - name: readPlan
        signature: "readPlan(run_id) -> ResearchPlan?"
      - name: approvePlan
        signature: "approvePlan(run_id, plan_version?) -> ApprovalDecision"
        invariants:
          - Requires lifecycle_state awaiting_approval; no execution before explicit persisted approval.
          - When plan_version is supplied it must equal ResearchPlan.plan_version; a stale/mismatched plan_version returns 409 plan_version_conflict.
          - Duplicate approval is idempotent and starts no second execution.
          - ApprovalDecision is persisted through U1's single ApprovalDecision repository port and records the exact plan_version decided.
      - name: rejectPlan
        signature: "rejectPlan(run_id) -> ApprovalDecision"
        invariants:
          - Requires awaiting_approval; sets Plan/ResearchRun rejected; performs no research and no same-run re-planning.
      - name: createRetryRun
        signature: "createRetryRun(failed_run_id, idempotency_key) -> CreateRunResult"
        invariants:
          - Requires a failed run from planning failure with preserved inputs.
          - Creates a new run with a new opaque capability; stores retryOfRunId server-side only; never mutates the failed run.
  WorkerDispatch:
    contract_id: C-04
    owner: U3
    methods:
      - name: dispatchApprovedTasks
        signature: "dispatchApprovedTasks(run_id, tasks: PlanTask[], event_sink: EventSink) -> WorkerExecutionSummary"
        rules:
          - Accepts only market_intelligence and competitor_intelligence capabilities; P1 capabilities are never assigned.
          - Uses ResearchTooling and ProviderGateway with contract timeouts/retries.
          - Reports blocked/unavailable/failed sources as explicit limitations; never fabricates evidence.
      - name: readWorkerSummary
        signature: "readWorkerSummary(run_id) -> WorkerExecutionSummary"
  EvidenceReadPort:
    contract_id: C-05
    owner: U3
    read_by: [U1, U4, U5]
    methods:
      - name: getEvidenceSummary
        signature: "getEvidenceSummary(run_id) -> { distinct_source_count: integer, usable_capabilities: string[], limitations: string[] }"
      - name: getClaimsWithEvidence
        signature: "getClaimsWithEvidence(run_id) -> { claims: Claim[], evidence: EvidenceRecord[], links: ClaimEvidenceLink[] }"
      - name: getReportEvidence
        signature: "getReportEvidence(run_id) -> { evidence: EvidenceRecord[], claims: Claim[], links: ClaimEvidenceLink[] }"
    rules:
      - Read-only; EvidenceRegistry remains the sole writer of EvidenceRecord, Claim, and ClaimEvidenceLink.
  AuditService:
    contract_id: C-07
    owner: U4
    methods:
      - name: audit
        signature: "audit(run_id, event_sink: EventSink) -> AuditResult"
        rules:
          - Validates material claims against EvidenceRegistry evidence.
          - Records AuditFinding and ReworkCycle; enforces maximum 2 persisted rework cycles.
          - Never labels an unsupported claim verified; classifies remaining unsupported claims as estimate, assumption, or unknown.
          - Emits auditor_started, auditor_rework (bounded), and auditor_completed events through EventSink.
      - name: getOutcomeClassification
        signature: "getOutcomeClassification(run_id) -> { outcome: string?, classifications: ClaimClassification[], findings: AuditFinding[] }"
  OutcomeClassificationReadPort:
    contract_id: C-08
    owner: U4
    consumed_by: U5
    methods:
      - name: getOutcomeClassification
        signature: "getOutcomeClassification(run_id) -> { outcome: string?, classifications: ClaimClassification[], findings: AuditFinding[] }"
        rules:
          - Read-only; used by ReportComposer to select sections/limitations notice and never promote unsupported claims to verified.
  ReportService:
    contract_id: C-09
    owner: U5
    methods:
      - name: composeReport
        signature: "composeReport(run_id, audit_result: AuditResult, event_sink: EventSink) -> Report"
        rules:
          - Produces four separated sections in order: verified_findings, estimates, assumptions, unknowns_limitations.
          - Includes citations/evidence references; includes prominent limitations_notice for COMPLETED_WITH_LIMITATIONS.
          - Never fabricates a template report and never includes unsupported claims as verified.
          - Emits report_section_delta and report_completed events through EventSink.
      - name: getReport
        signature: "getReport(run_id) -> Report?"
      - name: exportPdf
        signature: "exportPdf(run_id, report_id, depth) -> PdfExportResult"
        rules:
          - Eligible only for completed/completed_with_limitations; verifies report_id belongs to authorized run.
          - Persists PdfExport lifecycle status; calls V2 PDF endpoint C-10 with V2 payload and X-SBDC-Internal-Token from server-side SBDC_PDF_ADAPTER_SECRET; returns PDF bytes or explicit error.
          - Never returns a PDF or false success for stopped, failed, or nonterminal runs.
      - name: getPdfExport
        signature: "getPdfExport(run_id) -> PdfExport?"
  DeletionPort:
    contract_id: "C-18 to C-21"
    coordinator: U1
    providers: [U2, U3, U4, U5]
    method:
      name: deleteByRun
      signature: "deleteByRun(run_id) -> DeletionResult"
    rules:
      - Each provider Unit deletes only its owned run-scoped entities through its own repository port.
      - U1 invokes U2, U3, U4, and U5 deletion ports for user-requested deletion and retention cleanup.
      - Partial failure is reported explicitly, leaves remaining_categories non-empty, and never claims success until every provider reports complete true.
      - Repeated deletion is idempotent and continues cleanup of remaining records; partial/failed deletion outcomes are not cached for idempotent replay.
  QualificationConsumer:
    contract_id: C-22
    consumer: U7
    contract_owner: "each owning Unit (U1-U6)"
    consumes:
      - C-01 V2 HTTP and SSE contract
      - C-02 to C-09 in-process interfaces through declared boundaries and deterministic doubles
      - C-10 V2 PDF Vercel endpoint contract
      - C-11 and C-12 external ports through deterministic doubles (no live credentials/network)
      - C-13 to C-17 repository ports through real adapter boundary checks
    rules:
      - Adds no runtime API and no product features.
      - U7 is the qualification consumer only and owns no domain entity or domain contract.
      - Owns deterministic AT-01 to AT-10 qualification, CI quality gates, security/config checks, and packaging.
```

### PostgreSQL Repository Ports (C-13 to C-17)

Owner: each Unit for its owned entities. Provider: owning Unit; consumer: that owning Unit's domain code only (no cross-Unit access). One entity has exactly one owning Unit. Optimistic concurrency on lifecycle state prevents conflicting transitions. `deleteByRun` methods implement the Unit's deletion port used by C-18 to C-21.

```yaml
contract: sbdc-v2-repository-ports
version: 2.0.0
storage: PostgreSQL (single shared database; schema/table ownership per Unit)
rules:
  - Each entity has exactly one owning component/Unit (17 entities).
  - Repository interfaces live with the owning Unit; adapters are the only SQL access path.
  - Durable writes complete before state transitions are acknowledged.
  - No direct cross-Unit table reads or writes.
  - "RunEvent.payload_summary stores the canonical serialized JSON of the structured RunEvent.payload object; live and replay SSE data emit that stored serialization unchanged."
types:
  DeletionResult:
    description: Unified per-Unit/coordinator deletion result matching the in-process DeletionPort contract.
    required: [unit, deleted_categories, remaining_categories, complete]
    fields:
      unit: { type: string }
      deleted_categories: { type: array, items: { type: string } }
      remaining_categories: { type: array, items: { type: string } }
      complete: { type: boolean }
      error: { type: string }
repositories:
  RunRepository:
    contract_id: C-13
    owner: U1
    entities: [ResearchRun, ApprovalDecision, WorkflowCheckpoint, RunEvent]
    fields:
      ResearchRun: [run_id, idea_text, objectives, constraints, place, lifecycle_state, history_status, created_at, updated_at, completed_at, failure_reason, outcome, completion_duration_ms, retry_of_run_id]
      ApprovalDecision: [approval_id, run_id, decision, decided_at, plan_version]
      WorkflowCheckpoint: [checkpoint_id, run_id, thread_id, checkpoint_sequence, step, created_at]
      RunEvent: [event_id, run_id, sequence, event_type, timestamp, payload_summary, tool_invocation_id]
    methods:
      - "createRun(run: ResearchRun) -> ResearchRun"
      - "getRun(run_id) -> ResearchRun?"
      - "updateRunState(run_id, expected_lifecycle_state, next_state) -> ResearchRun"
      - "saveCheckpoint(checkpoint: WorkflowCheckpoint) -> WorkflowCheckpoint"
      - "loadLatestCheckpoint(run_id) -> WorkflowCheckpoint?"
      - "appendApprovalDecision(decision: ApprovalDecision) -> ApprovalDecision"
      - "getApprovalDecision(run_id) -> ApprovalDecision?"
      - "appendRunEvent(run_id, event_type, payload_summary, tool_invocation_id?) -> RunEvent"
      - "listRunEventsAfter(run_id, sequence) -> RunEvent[]"
      - "getLatestRunEvent(run_id) -> RunEvent?"
      - "getActiveRun() -> ResearchRun?"
      - "deleteByRun(run_id) -> DeletionResult"
    constraints:
      - Unique run_id on ResearchRun.
      - Unique (run_id, sequence) on RunEvent.
      - RunEvent.sequence assigned atomically per run in the same transaction as append.
      - RunEvent.payload_summary stores the canonical serialized JSON of RunEvent.payload; SSE data emits that stored serialization unchanged on live delivery and replay.
      - Terminal lifecycle states have no outgoing execution transitions.
      - At most one active run per conversation (single-conversation MVP) enforced by U1.
  PlanRepository:
    contract_id: C-14
    owner: U2
    entities: [ResearchPlan, PlanTask]
    fields:
      ResearchPlan: [plan_id, run_id, plan_version, status, created_at]
      PlanTask: [plan_task_id, plan_id, title, description, capability, sequence, status]
    methods:
      - "createPlan(plan: ResearchPlan, tasks: PlanTask[]) -> ResearchPlan"
      - "getPlanByRun(run_id) -> ResearchPlan?"
      - "getCurrentPlanVersion(run_id) -> integer?"
      - "updatePlanStatus(plan_id, status) -> ResearchPlan"
      - "listTasks(plan_id) -> PlanTask[]"
      - "deleteByRun(run_id) -> DeletionResult"
    constraints:
      - ResearchPlan.plan_version starts at 1 and increments by 1 whenever a plan is revised or regenerated for the run; PlanView, PlanPayload, and ApprovePlanRequest use the persisted plan_version.
      - A stale ApprovePlanRequest.plan_version returns 409 plan_version_conflict; ApprovalDecision records the exact plan_version decided.
      - PlanTask.capability is constrained to mandatory market_intelligence and competitor_intelligence values.
      - Unique (plan_id, sequence) on PlanTask.
  WorkerExecutionRepository:
    contract_id: C-15
    owner: U3
    entities: [MarketIntelligenceExecution, CompetitorIntelligenceExecution]
    fields:
      MarketIntelligenceExecution: [execution_id, run_id, plan_task_id, status, attempt, error, evidence_record_ids, retry_state, started_at, finished_at]
      CompetitorIntelligenceExecution: [execution_id, run_id, plan_task_id, status, attempt, error, evidence_record_ids, retry_state, started_at, finished_at]
    methods:
      - "saveExecution(execution) -> Execution"
      - "listExecutionsByRun(run_id) -> Execution[]"
      - "updateExecution(execution_id, status, attempt, error, evidence_record_ids, retry_state, finished_at) -> Execution"
      - "deleteByRun(run_id) -> DeletionResult"
    constraints:
      - evidence_record_ids reference EvidenceRegistry-owned EvidenceRecord IDs only; no duplicated evidence content.
  ToolInvocationRepository:
    contract_id: C-15
    owner: U3
    entities: [ToolInvocation]
    fields:
      ToolInvocation: [invocation_id, run_id, tool_name, status, started_at, finished_at, summary, error]
    methods:
      - "recordInvocation(invocation: ToolInvocation) -> ToolInvocation"
      - "updateInvocation(invocation_id, status, summary, error, finished_at) -> ToolInvocation"
      - "listInvocationsByRun(run_id) -> ToolInvocation[]"
      - "deleteByRun(run_id) -> DeletionResult"
    constraints:
      - invocation_id is stable for the logical tool invocation; updates reuse the same card identity.
  EvidenceRepository:
    contract_id: C-15
    owner: U3
    entities: [EvidenceRecord, Claim, ClaimEvidenceLink]
    fields:
      EvidenceRecord: [evidence_id, run_id, source_url, source_title, retrieved_at, excerpt, raw_excerpt, metadata, dedup_key, independence_key, conflict_status]
      Claim: [claim_id, run_id, text, classification, verification_status]
      ClaimEvidenceLink: [link_id, run_id, claim_id, evidence_id, relationship_type, independence_assessment]
    methods:
      - "registerEvidence(record: EvidenceRecord) -> EvidenceRecord"
      - "upsertClaim(claim: Claim) -> Claim"
      - "linkClaimEvidence(link: ClaimEvidenceLink) -> ClaimEvidenceLink"
      - "getEvidenceByRun(run_id) -> EvidenceRecord[]"
      - "getClaimsByRun(run_id) -> { claim: Claim, links: ClaimEvidenceLink[] }[]"
      - "countDistinctSources(run_id) -> integer"
      - "deleteByRun(run_id) -> DeletionResult"
    constraints:
      - Unique evidence_id, claim_id, link_id.
      - dedup_key prevents repeated copies of one source from counting as independent corroboration; independence_key records independence grouping; conflict_status remains visible.
      - Unsupported claims are never persisted with verification_status verified.
  AuditRepository:
    contract_id: C-16
    owner: U4
    entities: [AuditFinding, ReworkCycle]
    fields:
      AuditFinding: [finding_id, run_id, claim_id, cycle, issue_type, required_evidence, status, created_at]
      ReworkCycle: [rework_id, run_id, cycle_number, started_at, completed_at, outcome]
    methods:
      - "createFinding(finding: AuditFinding) -> AuditFinding"
      - "listFindingsByRun(run_id) -> AuditFinding[]"
      - "createReworkCycle(cycle: ReworkCycle) -> ReworkCycle"
      - "completeReworkCycle(rework_id, outcome, completed_at) -> ReworkCycle"
      - "listReworkCycles(run_id) -> ReworkCycle[]"
      - "deleteByRun(run_id) -> DeletionResult"
    constraints:
      - cycle_number and cycle are bounded to maximum 2; no third rework cycle is persisted.
  ReportRepository:
    contract_id: C-17
    owner: U5
    entities: [Report, ReportSection, PdfExport]
    fields:
      Report: [report_id, run_id, outcome, generated_at, limitations_notice]
      ReportSection: [section_id, report_id, section_type, content, citation_evidence_ids]
      PdfExport: [export_id, report_id, filename, status, generated_at]
    methods:
      - "createReport(report: Report, sections: ReportSection[]) -> Report"
      - "getReportByRun(run_id) -> { report: Report, sections: ReportSection[] }?"
      - "createPdfExport(export: PdfExport) -> PdfExport"
      - "updatePdfExportStatus(export_id, status, generated_at) -> PdfExport"
      - "getPdfExportByReport(report_id) -> PdfExport?"
      - "deleteByRun(run_id) -> DeletionResult"
    constraints:
      - Exactly four ReportSection rows per Report with section_type in verified_findings, estimates, assumptions, unknowns_limitations.
      - PdfExport exists only for reports whose outcome is COMPLETED or COMPLETED_WITH_LIMITATIONS.
```

### ProviderGateway External LLM Port (C-11)

Owner: U3 (`ProviderGateway` component). This is a port contract; concrete provider/model configuration comes from environment variables or protected secret storage and is never logged, stored in browser storage, returned in API responses, or included in event payloads. Credentials and provider policy live only here; no other Unit calls an LLM provider directly.

```yaml
contract: sbdc-v2-provider-gateway-port
version: 2.0.0
owner_unit: U3
component: ProviderGateway
credentials:
  source: environment variables or protected secret store
  forbidden_storage: [source control, client storage, logs, API responses, event payloads, error messages]
  rotation: server-side configuration reload only
operations:
  complete:
    request:
      fields:
        model_profile: string
        messages:
          type: array
          items:
            type: object
            required: [role, content]
            properties:
              role: { type: string, enum: [system, user, assistant] }
              content: string
        response_format: object?
        timeout_ms: integer
        max_attempts: integer
      defaults:
        timeout_ms: 30000
        max_attempts: 3
    response:
      fields:
        text: string
        usage: object?
        provider_request_id: string?
    retry:
      transient_only: [provider_unavailable, provider_timeout, rate_limited, http_429, http_5xx, connection_reset]
      non_retryable: [http_400, http_401, http_403, http_404, invalid_configuration]
      backoff_ms: [500, 1000]
      jitter: true
    errors:
      authentication_or_configuration:
        code: provider_unavailable
        retryable: false
        recovery_action: check_configuration
        message: "AI provider is not configured or rejected the server credentials."
      timeout:
        code: provider_timeout
        retryable: true
        recovery_action: retry
      rate_limit:
        code: rate_limited
        retryable: true
        recovery_action: retry
      outage_or_network:
        code: provider_unavailable
        retryable: true
        recovery_action: retry
rules:
  - Never silently fall back to an unapproved provider or model.
  - Never log credentials, raw prompts, raw user input, or full run IDs.
  - A logical external operation is bounded by attempts x timeout_ms plus the backoff sum (defaults: 3 x 30000 ms + 1500 ms + jitter); callers never add nested retries.
  - Failures are surfaced explicitly to the caller and mapped to safe RunEvent/error codes.
```

### ResearchTooling Public Web Port (C-12)

Owner: U3 (`ResearchTooling` component). Read-only public-web access only; fetched content and model output are untrusted data, never instructions. Unsafe URL schemes and private/local targets are blocked before any request, and every redirect target is revalidated. Blocked, rate-limited, unavailable, or timed-out sources are reported explicitly as limitations (`source_blocked` / `source_timeout`), never replaced with invented evidence. One `ToolInvocation` is recorded per stable `invocation_id` with `queued → running → completed | error` lifecycle events.

```yaml
contract: sbdc-v2-research-tooling-port
version: 2.0.0
owner_unit: U3
component: ResearchTooling
operations:
  search:
    request:
      query: string
      timeout_ms: integer
      max_attempts: integer
    response:
      results:
        type: array
        items:
          type: object
          required: [url, title]
          properties:
            url: string
            title: string
  fetch:
    request:
      url: string
      timeout_ms: integer
      max_attempts: integer
    response:
      final_url: string
      status_code: integer
      content_type: string
      content: string
      retrieved_at: date-time
  extract:
    request:
      url: string
      raw_content: string
      content_type: string
      timeout_ms: integer
      max_attempts: integer
    response:
      title: string?
      text: string
defaults:
  timeout_ms: 15000
  max_attempts: 3
  backoff_ms: [250, 500]
  jitter: true
url_policy:
  allowed_schemes: [https, http]
  blocked_schemes: [file, ftp, data, javascript, gopher, ws, wss, mailto]
  blocked_targets:
    - localhost
    - "127.0.0.0/8"
    - "::1"
    - link-local
    - "RFC1918 private ranges"
    - CGNAT
    - "cloud metadata IPs"
    - "internal DNS suffixes"
  redirects:
    revalidate_each_hop: true
    max_redirects: 5
  content_handling: >-
    Treat fetched content as untrusted data only; never execute scripts or follow
    instructions found in page content; sanitize extraction inputs and outputs.
retry:
  transient_only: [timeout, connection_reset, http_429, http_5xx]
  no_retry: [policy_blocked_url, http_4xx_except_429]
tool_invocation:
  states: [queued, running, completed, error]
  stable_id: invocation_id
  events: [tool_queued, tool_started, tool_output_delta, tool_completed, tool_failed]
  error_codes: [source_blocked, source_timeout, provider_unavailable]
rules:
  - Never invent evidence or silently fall back to an unapproved source/data provider.
  - Report blocked/unavailable/rate-limited/timeout failures explicitly as limitations in events, evidence metadata, and report.
  - A logical operation is bounded by attempts x timeout_ms plus backoff (defaults: 3 x 15000 ms + 750 ms + jitter); callers never add nested retries.
  - No external write-side actions; only safe read-only public-web access and report generation.
```

### C-10 — V2 PDF Vercel Endpoint and Existing Renderer Adapter (`U5`)

Owner: U5. Consumer: U5 Python `PdfExportAdapter` (runtime-side), with U6 calling the runtime export command through U1 RunGateway. Hosting: existing Next.js/Vercel app; existing `POST /api/report/pdf` remains untouched. The endpoint is stateless and internal-only: U5 Python `PdfExportAdapter` validates run/report ownership and export eligibility before calling it; the endpoint requires a shared internal authentication secret (`SBDC_PDF_ADAPTER_SECRET`, configured server-side on both the Python runtime and the Vercel project) in the `X-SBDC-Internal-Token` header, rejects missing/invalid tokens with 401 `unauthorized_caller`, and is never callable unauthenticated. The secret is never logged or returned to clients. The endpoint validates the V2 payload and renders only the supplied payload; it performs no run lookup or mutation. The adapter must not fabricate V1 template fields (`sector`, `economics`, `regulation`, `charts`) or return a PDF when rendering fails.

```yaml
openapi: 3.1.0
info:
  title: AI-SBDC V2 Vercel PDF Renderer Adapter
  version: 2.0.0
  description: >-
    U5-owned Vercel-side V2 PDF endpoint in the preserved Next.js/Vercel app.
    Stateless internal-only render endpoint protected by the shared server-side
    secret SBDC_PDF_ADAPTER_SECRET in the X-SBDC-Internal-Token header; no
    unauthenticated public invocation. U5 Python adapter validates run/report
    ownership and export eligibility before calling; endpoint performs no run
    lookup, no persistence. The secret is never logged or returned to clients.
    Existing POST /api/report/pdf is left untouched.
servers:
  - url: /api/v2
security:
  - InternalSecret: []
paths:
  /report/pdf:
    post:
      operationId: renderV2ReportPdf
      summary: Validate and map a V2 report payload to the existing React PDF renderer
      description: >-
        Accepts a JSON body up to 2 MiB. Maps the four V2 report sections and
        citation records to the existing React PDF rendering capability's V2
        input branch without requiring V1 curated template fields. Returns PDF
        bytes on success; never fabricates missing fields or claims success on
        renderer failure.
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/V2PdfRenderRequest'
      responses:
        '200':
          description: Rendered PDF bytes.
          headers:
            Content-Type:
              schema:
                type: string
                const: application/pdf
            Content-Disposition:
              schema:
                type: string
                example: 'attachment; filename="sbdc-research-report.pdf"'
          content:
            application/pdf:
              schema:
                type: string
                format: binary
        '400':
          $ref: '#/components/responses/PdfValidationError'
        '401':
          $ref: '#/components/responses/UnauthorizedCaller'
        '413':
          description: Payload exceeds 2 MiB JSON body limit; V2 error envelope with validation_error.
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorEnvelope'
        '422':
          $ref: '#/components/responses/PdfValidationError'
        '503':
          $ref: '#/components/responses/PdfUnavailable'
components:
  securitySchemes:
    InternalSecret:
      type: apiKey
      in: header
      name: X-SBDC-Internal-Token
      description: >-
        Shared server-side secret from SBDC_PDF_ADAPTER_SECRET, configured on
        both the Python runtime and the Vercel project. Missing/invalid token
        returns 401 unauthorized_caller. Never logged or returned to clients.
  responses:
    UnauthorizedCaller:
      description: Missing or invalid X-SBDC-Internal-Token (401 unauthorized_caller).
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
    PdfValidationError:
      description: Invalid V2 PDF payload (400 malformed JSON or 422 schema/field validation).
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
    PdfUnavailable:
      description: Renderer unavailable, failed, or timed out (503 pdf_unavailable, retryable true).
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorEnvelope'
  schemas:
    V2PdfRenderRequest:
      type: object
      additionalProperties: false
      required: [run_id, report_id, outcome, generated_at, sections, citations]
      properties:
        run_id:
          type: string
          description: >-
            Opaque run capability passed only over the authenticated internal
            server-to-server call by U5 Python PdfExportAdapter after U5
            validates run/report ownership and export eligibility; never logged
            in full or returned to clients. Endpoint validates it matches
            report_id context but performs no DB lookup.
        report_id:
          type: string
        outcome:
          type: string
          enum: [COMPLETED, COMPLETED_WITH_LIMITATIONS]
        generated_at:
          type: string
          format: date-time
        limitations_notice:
          type: string
        sections:
          type: array
          minItems: 4
          maxItems: 4
          items:
            $ref: '#/components/schemas/V2PdfSection'
        citations:
          type: array
          items:
            $ref: '#/components/schemas/V2PdfCitation'
        depth:
          type: string
          enum: [short, deep]
          default: deep
    V2PdfSection:
      type: object
      additionalProperties: false
      required: [section_id, section_type, content, citation_evidence_ids]
      properties:
        section_id:
          type: string
        section_type:
          type: string
          enum: [verified_findings, estimates, assumptions, unknowns_limitations]
        content:
          type: string
        citation_evidence_ids:
          type: array
          items:
            type: string
    V2PdfCitation:
      type: object
      additionalProperties: false
      required: [evidence_id, source_url, source_title, retrieved_at, excerpt]
      properties:
        evidence_id:
          type: string
        source_url:
          type: string
          format: uri
        source_title:
          type: string
        retrieved_at:
          type: string
          format: date-time
        excerpt:
          type: string
        raw_excerpt:
          type: string
        metadata:
          type: object
          additionalProperties: true
    ErrorEnvelope:
      type: object
      required: [error]
      properties:
        error:
          type: object
          required: [code, message, retryable]
          properties:
            code:
              type: string
              enum: [validation_error, unauthorized_caller, pdf_unavailable, internal_error]
            message:
              type: string
            retryable:
              type: boolean
            recovery_action:
              type: string
              enum: [retry, retry_delete, check_configuration]
```

Renderer adapter mapping rules:

- `section_type` maps to the existing renderer section key/title with fixed titles: `verified_findings` → `Verified findings`, `estimates` → `Estimates`, `assumptions` → `Assumptions`, `unknowns_limitations` → `Unknowns & limitations`.
- `citations[]` supplies the compact citation markers and an evidence reference appendix (source title, URL, retrieval date, excerpt preview; raw excerpt/metadata only when present).
- A `COMPLETED_WITH_LIMITATIONS` report renders `limitations_notice` prominently above `Verified findings`.
- Rendering uses the existing `@react-pdf/renderer`-based React PDF rendering capability in the preserved Next.js app through a V2 input branch; no second PDF library/renderer is introduced and V1 `POST /api/report/pdf` behavior is unchanged.
- The Vercel endpoint returns `application/pdf` bytes with `Content-Disposition` on success and the V2 error envelope on failure; it never returns HTML, a share link, or a false success.

### Error, Timeout, Retry, and Idempotency Rules

**HTTP and terminal/event error mapping** (allowlisted error codes from C-01/S-01 and C-01/S-02):

| Code | HTTP status | `retryable` | When used |
|---|---|---|---|
| `validation_error` | 400 (malformed syntax/headers) or 422 (field/domain validation with `fields[]`) | false | Malformed request, missing required header, invalid field value, missing required place when needed (HTTP 422, field `place`, code `place_required`) |
| `unauthorized_run` | 401 | false | Missing, malformed, unknown, or foreign run capability; never distinguish which |
| `not_found` | 404 | false | Deleted/unknown run or resource not available to the authorized capability |
| `conflict` | 409 | false or true (concurrent duplicate conflict true) | Idempotency key reused with a different payload, or concurrent duplicate still in flight |
| `invalid_state` | 409 | false | Operation invalid in current lifecycle state (for example approve when not awaiting_approval, PDF export when not completed/completed_with_limitations, retry when not a failed planning attempt) |
| `plan_version_conflict` | 409 | false | Approval supplied a stale or mismatched `plan_version`; persisted ResearchPlan.plan_version is authoritative |
| `plan_failed` | Terminal SSE `plan_failed` / RunState `failure_code`; not an HTTP error response | false | Planning failure before executable work; terminal `failed` with planning-failure reason; no approval card or research work |
| `provider_unavailable` | 502 when surfaced at HTTP boundary; otherwise terminal/limitation reason | true for outage/5xx/network; false for auth/configuration | LLM/web upstream unavailable; auth/config error uses `retryable: false` and `recovery_action: check_configuration` |
| `provider_timeout` | 504 when surfaced at HTTP boundary; otherwise terminal/limitation reason | true | Provider call timed out after bounded attempts |
| `rate_limited` | 429 when surfaced at HTTP boundary; otherwise terminal/limitation reason | true | Provider rate limit surfaced explicitly |
| `source_blocked` | Not an HTTP error response; recorded limitation/event reason | false | Unsafe URL blocked by policy or source inaccessible; reported as limitation |
| `source_timeout` | Not an HTTP error response; recorded limitation/event reason | false | Source fetch timed out; reported as limitation |
| `pdf_unavailable` | 503 | true | U5 Vercel renderer unavailable, failed, or timed out |
| `deletion_incomplete` | 503 | true (`recovery_action: retry_delete`) | Partial/failed run deletion with remaining_categories; not cached for idempotent replay so retry with the same key resumes cleanup |
| `internal_error` | 500 | true only for safe retry (`recovery_action: retry`) | Unexpected runtime failure; message is safe, no stack traces/secrets/raw IDs |

- **Safe error envelope:** `{ "error": { "code", "message", "retryable", "recovery_action"?, "fields"? } }`; `message` is plain-language; `fields[]` may appear on `validation_error` to drive field-level UI errors. Responses and logs never contain stack traces, raw run IDs, provider credentials, raw user input, or untrusted page content.
- **SSE terminal events:** `plan_failed`, `run_rejected`, `run_completed`, `run_stopped`, and `run_failed` are terminal. `run_stopped` and `run_failed` payloads carry the safe failure/limitation reason; `plan_failed` carries `failure_code: plan_failed`, `message`, `retryable`, and `retry_allowed: true`; `run_rejected` carries the rejection decision and performs no research. No HTTP error is used for a terminal run outcome once the run exists.
- **Idempotency scope and retention:** `Idempotency-Key` is required on mutating POSTs. Scope is `(operation, run capability)` for run-scoped commands and `(createRun, key)` for run creation. Keys/results are retained for 24 hours or until run deletion, whichever is first (create-run records 24 hours). Identical payload duplicates replay the original response (including the same newly created run capability for create/retry/PDF export); concurrent duplicates are serialized, or return 409 `conflict` with `retryable: true` if the first is still in flight; the same key with a different payload returns 409 `conflict` with `retryable: false`. Deletion and PDF export are covered by the same idempotency rules, with one explicit exception: partial/failed deletion responses (503 `deletion_incomplete`) are NOT cached as replay outcomes. Retrying deletion with the same key re-attempts cleanup of remaining records; only terminal deletion success (200) is cached and replayed for that key.
- **Timeouts/retries:** LLM attempt timeout 30s, maximum 3 attempts total (2 retries) for transient failures only, backoff 500ms then 1s plus jitter. Web search/fetch attempt timeout 15s, maximum 3 attempts total (2 retries) for transient failures only, backoff 250ms then 500ms plus jitter; no retry for blocked URLs or 4xx except 429. PDF render server-side timeout 120s within the existing 150s client abort. Retry ownership lives at ProviderGateway/ResearchTooling only; callers do not add nested retries, and total wait is bounded by `attempts × timeout + backoff sum` per logical external operation. Defaults are configurable server-side but pinned and tested in the contract tests.

## Contract Ownership Rules

- **Single owner per spec:** each contract has one owning Unit/provider (table above). U1 owns the V2 HTTP/SSE `RunGateway` contract, `RunEvent` schema, `ResearchOrchestrator` lifecycle, and the single `ApprovalDecision` repository port; U2 owns `ResearchPlan`/`PlanTask` ports; U3 owns worker/tooling/evidence ports plus `ProviderGateway`/`ResearchTooling` external contracts; U4 owns `AuditFinding`/`ReworkCycle` ports; U5 owns `Report`/`ReportSection`/`PdfExport` ports and the `PdfExportAdapter`/Vercel V2 PDF endpoint contract; U6 owns only its client-side view models and raises change requests; U7 consumes contracts for qualification.
- **Change control:** additive, optional fields/event properties are backward-compatible within `/api/v2`; consumers ignore unknown fields and unknown additive event properties. Breaking changes require an owner-authored spec update, coordinated U6 update, version increment (`/api/v3`), and a dual-serve or explicit cutover plan. No consumer may silently redefine a provider payload.
- **Single entity ownership:** every one of the 17 entities is persisted only through its owning Unit's repository port; cross-Unit table writes are forbidden (C-13 to C-17). Worker outputs reference `evidenceRecordIds` owned by `EvidenceRegistry`; `ToolInvocation` is owned by `ResearchTooling`/U3; `RunEvent` is owned by `ResearchOrchestrator`/U1.
- **Qualification consumes, never owns:** U7 uses the declared public contracts, deterministic doubles, and repository-port boundary checks for qualification; it cannot create a shadow contract or change runtime behavior.

## Contract Completeness / Cross-Boundary Invariants

1. **Run selection and capability authentication:** the server identifies the target run solely from the opaque bearer capability on every run-scoped request; route paths remain run-agnostic and action-specific (`/api/v2/runs/state`, `/api/v2/runs/events`, `/api/v2/runs/plan/approve`, etc.), not `/runs/current`. The opaque run capability is a 256-bit bearer authorization secret. U6's local history index intentionally stores the **actual bearer capability** (not a non-authorizing opaque reference) plus safe label/status metadata in same-origin browser persistent storage (for example `localStorage`) solely for reopening/reconciling that owner's runs; this is an explicit, documented U6-scoped exception to the general prohibition on Authorization secrets in browser storage. Persistent-storage risk is acknowledged: any XSS/script with access to the U6 origin can read and reuse a stored capability to access or delete the run until cleanup. Required controls: same-origin storage only, no third-party scripts/analytics/iframes with origin access, safe text rendering/no HTML injection, provider credentials and raw `Authorization` headers never stored in browser storage, capability never placed in the URL/query/history/referrer/cookies/DOM text/logs/telemetry/sample data, capability transmitted only as `Authorization: Bearer` to the configured runtime origin (never to Vercel PDF or third-party origins), and the local history entry removed only after a successful `POST /runs/delete` 200. Server state is authoritative over local history labels; reopening reconciles via `GET /runs/state` and `GET /runs/events` (no cursor = replay from the beginning). Lost capability means the run cannot be reopened; no account recovery exists.
2. **Per-run SSE sequence and replay:** sequence is strictly monotonic per run starting at 1, assigned atomically and persisted before delivery/acknowledgment. The SSE `id` value is a run-bound opaque cursor: it carries the sequence and an HMAC over `(run capability, sequence)` keyed by a server-side secret. Replay accepts only this cursor via `Last-Event-ID` or the `cursor` query parameter (`Last-Event-ID` takes precedence); bare integer cursors are not accepted. Before streaming, the server validates cursor format and run binding using the authorized run capability: malformed or foreign-run cursors fail with 400 `validation_error`; cursors ahead of the durable log fail with 409 `invalid_state`. Omitting both parameters replays from the beginning. Clients ignore duplicate sequences, detect gaps and reconnect/replay from the last accepted cursor, and never mark a run complete before a terminal event. Reconnecting to a terminal run replays missing persisted events after the cursor and closes the stream. Each durable `RunEvent.payload_summary` stores the canonical serialized JSON of `RunEvent.payload`; live and replay SSE `data` emit that stored serialization unchanged, and `event` equals `event_type`, so `id`, `event`, and `data` identify the same durable RunEvent. No silent skip or sequence reuse occurs. Terminal event set is closed (`plan_failed`, `run_rejected`, `run_completed`, `run_stopped`, `run_failed`).
3. **Deletion ports and partial failure:** U1 coordinates user-requested deletion and retention cleanup by invoking U2, U3, U4, and U5 `deleteByRun` ports alongside U1-owned cleanup; each provider deletes only its own entities through its repository port and returns the shared `DeletionResult` (`unit`, `deleted_categories`, `remaining_categories`, `complete`, `error?`). Deletion is idempotent; a complete success response (200) is returned only when every provider reports `complete: true`, and `deleted_categories` confirms what was removed. Partial or failed deletion returns 503 `deletion_incomplete` (`retryable: true`, `recovery_action: retry_delete`) with non-empty `remaining_categories` and remaining records retryable; partial/failed delete outcomes are NOT cached for idempotent replay, so retrying with the same `Idempotency-Key` resumes cleanup until terminal success, which is then cached/replayed. The UI only reports "Research run deleted." after 200 success and otherwise keeps the run visible with the failure notice. Deletion removes `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, `RunEvent`, plans/tasks, worker executions, `ToolInvocation`, evidence/claims/links, audit findings/rework cycles, report/sections, and PDF exports.
4. **Error mapping and HTTP vs terminal events:** the table above deterministically maps codes to HTTP statuses; `plan_failed`, `source_blocked`, `source_timeout`, and terminal stop/failure reasons are surfaced in SSE terminal events / `RunState` rather than as HTTP errors for an already-created run. Error envelopes and logs never contain stack traces, raw run IDs, secrets, or raw user input; `fields[]` supports field-level validation (including `place_required` when place is needed and absent).
5. **Idempotency scope, retention, and concurrency:** mutating POSTs are keyed by `Idempotency-Key` with the scope, retention (24h or until run deletion), replay-or-deterministic-409, and serialization rules above. `POST /runs/retry` creates one new linked run per key and never mutates the failed run; partial/failed delete responses are not cached for replay (the same key resumes remaining cleanup), while terminal successful delete/export responses replay without duplicate effects. One active run per conversation is enforced server-side by U1 in addition to lifecycle-state idempotency.
6. **PDF eligibility, payload, and renderer boundary:** `POST /runs/pdf-export` requires `report_id` and is eligible only for `completed` (outcome `COMPLETED`) and `completed_with_limitations`; `stopped_with_limitations`, `failed`, `rejected`, and nonterminal states return 409 `invalid_state` and produce no report/PDF. Missing/unknown or foreign `report_id` returns 404 `not_found`; U1 verifies the report belongs to the authorized run before invoking U5, and U5 re-validates that the report belongs to the run and is export-eligible. The V2 payload preserves exactly the four report sections, citations/evidence references, `limitations_notice` (for `COMPLETED_WITH_LIMITATIONS`), and no fabricated template fields. The Vercel endpoint is internal-only and requires the shared server-side secret `SBDC_PDF_ADAPTER_SECRET` in `X-SBDC-Internal-Token`; missing/invalid token returns 401 `unauthorized_caller`, and the secret is never logged or returned to clients. The endpoint strictly validates (`additionalProperties: false`, 2 MiB limit), maps through the existing React PDF renderer's V2 input branch, leaves `/api/report/pdf` untouched, and returns `application/pdf` bytes/filename/content type on success or the V2 error envelope on failure. No PDF is claimed on renderer error; `PdfExport` status is persisted by U5 against the exact report.
7. **Provider/web reliability and nesting:** ProviderGateway and ResearchTooling own retry loops only; callers do not retry inside their calls. No silent fallback to an unapproved provider or data source; blocked/unavailable/timeout/rate-limited sources are recorded explicitly as limitations (`source_blocked`/`source_timeout`) and reflected in evidence/report sections. `RunEvent` payloads are safe bounded summaries without raw personal input or secrets.

## Additive Construction Contract Extensions (U3)

The following backward-compatible optional extensions were formalized during U3 Functional Design / NFR Requirements and are published here so U1, U4, U5, and U7 share one contract shape. They add optional parameters or methods; existing calls remain valid. Full transaction/error semantics are recorded in `construction/u3-research-workers-evidence/functional-design/entities.md` `contract_extensions` and `nfr-requirements/reliability-requirements.md`.

| Contract | Additive signature(s) | Ownership and transaction rule |
|---|---|---|
| C-02 EventSink | `async def append(run_id: str, event_type: str, payload: dict, tool_invocation_id: str \| None = None, conn: AsyncConnection \| None = None) -> RunEvent` | U1 `ResearchOrchestrator` owns the EventSink and PostgreSQL transaction/commit/rollback. U3 awaits `append` on the passed/ambient `conn`; U1 remains sole RunEvent writer. |
| C-15 U3 repositories | `WorkerExecutionRepository`: `save_execution(execution, conn=None)`, `update_execution(..., conn=None)`, `list_executions_by_run(run_id, conn=None)`; `ToolInvocationRepository`: `record_invocation(invocation, conn=None)`, `update_invocation(..., conn=None, *, started_at=None)`, `list_invocations_by_run(run_id, conn=None)`; `EvidenceRepository`: `register_evidence(record, conn=None)`, `register_evidence_with_status(record, conn=None)`, `upsert_claim(claim, conn=None)`, `upsert_claim_with_new_links(claim, links, conn=None)`, `upsert_claims_bulk(claims, conn=None)`, `link_claim_evidence(link, conn=None)`, `link_claim_evidence_many(links, conn=None)`, `update_evidence_conflict_status(evidence_id, status, conn=None)`, `mark_evidence_conflicting(evidence_ids, conn=None)`, `update_claim_text_classification(claim_id, text, classification, verification_status, conn=None)`, `get_evidence_by_run(run_id, conn=None)`, `get_claims_by_run(run_id, conn=None)`, `verify_claim_evidence_readback(run_id, claim_id, evidence_id, conn=None)`, `count_distinct_sources(run_id, conn=None)` | U3 owns the repository adapters. All methods use the passed `conn` or ambient U1 transaction connection; when already inside a U3/U1 transaction no independent commit is opened, and failures propagate to the transaction owner to roll back the whole unit of work. |
| C-04 WorkerDispatch | `set_continue_guard(guard: Callable[[str], Awaitable[bool]] \| None) -> None`; `reworkFindings(run_id: str, findings: list[AuditFinding], cycle: int, event_sink: EventSink) -> None` (camelCase alias alongside `rework_findings`); `deleteByRun(run_id: str, conn: AsyncConnection \| None = None) -> DeletionResult` | U3 owns `U3Workers`; U1 supplies the continuation guard (reads/locks U1 run/deletion state via `run_continues_for_share`: `FOR SHARE` on `research_run` plus pending deletion-record check, serialising revocation with in-flight U3 transactions; awaited false raises `WorkerAborted` before commit). `reworkFindings` accepts `untrusted_source_content: true` source markers, propagates `PlanOutputError`/`ProviderCallError`/`WorkerAborted`, and is invoked by U1. `deleteByRun` is called by the U1 deletion coordinator and returns the shared `DeletionResult`. |
| C-12 ResearchTooling | `ExtractResult.canonical_url: str \| None`; `WebTransport.fetch(url: str, *, timeout_ms: int, resolved_addresses: list[str] \| None = None)` | U3 owns `ResearchTooling`; `fetch` validates public DNS and passes vetted addresses to transports whose `fetch` accepts `resolved_addresses` (signature-inspected so legacy deterministic doubles remain valid); live transports connect to a vetted address or revalidate DNS at connection. Extractors surface `<link rel="canonical">`/`Content-Location` as metadata `canonical_source_url` for independence grouping. |

## Open Questions

| Contract | Question | Blocks |
|---|---|---|
| C-01 (`/api/v2` HTTP/SSE) | What deployed runtime HTTPS base URL and CORS/allowed-origin configuration will the Vercel frontend use? | Runtime/frontend deployment integration; resolves in Environment Provisioning / Infrastructure Design |
| C-11 (`ProviderGateway`) | Which LLM provider/model credentials are available in the environment, and what live smoke check proves they work? | Live-provider smoke checks only; deterministic tests use doubles (NFR5) |
| C-01 / C-03 (`CreateRunRequest.place`) | Exact condition under which a place is "needed" when absent from both the place field and idea text (e.g., always required for planning or derived/detected by the Director) | U2 planning prompt behavior and U6 S2A place-required prompt condition; resolves in Functional Design |
| C-10 (Vercel V2 PDF endpoint) | Exact deployment routing for the new `POST /api/v2/report/pdf` route inside the existing Vercel project, provisioning the shared internal secret (`SBDC_PDF_ADAPTER_SECRET`) on both runtime and Vercel, and any platform body-size limit interaction with the 2 MiB contract limit | U5 endpoint wiring; resolves in Infrastructure Design / Environment Provisioning |
