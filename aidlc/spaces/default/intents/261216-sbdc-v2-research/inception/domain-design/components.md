# Components

Grounded in `requirements.md`, `stories.md`, reverse-engineering `architecture.md`, `component-inventory.md`, and `team-practices.md`. These are **logical software building blocks** (code we will write), not deployment topology or infrastructure. Databases, the public web, LLM APIs, and the existing React PDF renderer are external dependencies, not components. Deployment topology is deferred to Units Generation; tech/NFR implementation choices belong to later stages.

## Part A — Machine-Readable Component Catalogue

```yaml
components:
  - name: ResearchDeskUI
    summary: Chat-first Research Desk interface preserving the existing u1-shell structure while integrating V2 states and events.
    behaviour: >
      Renders full-width left-aligned conversation, minimal sidebar history, inline plan approval/rejection,
      progressive streaming research and tool activity, citations/evidence details, Auditor status, terminal outcomes,
      accessible themes/responsive behavior, deletion/privacy dialogs, and distinct conversation vs history labels.
      Never displays raw bearer run IDs or secrets; enforces one active run per conversation and keyboard/WCAG AA behavior.
    responsibilities:
      - Own the user-facing conversation, composer, history sidebar, plan/report/evidence presentation
      - Maintain local UI state (theme preference, active view, modal/drawer state)
      - Call RunGateway for commands and consume its versioned SSE/replay stream
    depends_on:
      - component: RunGateway
        interaction: Submit/approve/reject/reject-revise/retry/delete requests, fetch run/evidence/report data, and subscribe to/replay ordered run events
        style: sync
    dependents: []
    external_dependencies:
      - name: Browser storage
        kind: other
        purpose: Persist local theme preference and UI-only state (never bearer run IDs or credentials in visible/logged sample data)
    entities: []

  - name: RunGateway
    summary: Versioned V2 HTTP/SSE API boundary for research commands, opaque run-ID access, and durable event replay.
    behaviour: >
      Validates and sanitizes request inputs at the boundary, generates/accepts opaque unguessable run IDs as bearer
      access handles, rejects missing/invalid/non-owning access, delegates lifecycle commands to ResearchOrchestrator,
      serves ordered event replay/SSE from durable RunEvent history, and returns safe error envelopes. It is not a
      second orchestration authority and never logs raw bearer IDs, idea content, or secrets.
    responsibilities:
      - Expose versioned V2 HTTP endpoints and SSE/replay for the Research Desk UI
      - Enforce request validation, opaque run-ID bearer access, single-flight/idempotent request handling
      - Map domain results/errors to safe API responses and run event stream frames
    depends_on:
      - component: ResearchOrchestrator
        interaction: Delegate all run commands, state reads, approval, retry, deletion coordination, and event/report/evidence retrieval
        style: sync
    dependents:
      - component: ResearchDeskUI
        interaction: Sends commands and consumes versioned HTTP/SSE responses
        style: sync
    external_dependencies: []
    entities: []

  - name: ResearchOrchestrator
    summary: LangGraph-driven research lifecycle coordinator owning runs, approvals, checkpoints, ordered events, and terminal routing.
    behaviour: >
      Drives Director planning, awaits explicit persisted approval before execution, assigns approved plan tasks to the
      two mandatory specialist workers, invokes the bounded Auditor, enforces valid lifecycle transitions and terminal-state
      immutability, records planning failures as failed attempts, links retries to new planning attempts, resumes from
      persisted checkpoints without duplicate execution, isolates concurrent runs by run ID, and coordinates deletion.
      Persists durable ordered RunEvents; SSE is transport only. Owns completion/stop/fail outcome gating.
    responsibilities:
      - Own ResearchRun lifecycle state machine, approval decisions, LangGraph thread/checkpoint per run, and durable RunEvent sequence
      - Coordinate planning, mandatory worker execution, Auditor bounded rework, report composition, and PDF export
      - Enforce idempotency, restart resume, run isolation, terminal outcomes, and retention/deletion orchestration
    depends_on:
      - component: ResearchPlanner
        interaction: Request a dynamic research plan for the submitted idea/context
        style: sync
      - component: MarketIntelligenceWorker
        interaction: Dispatch approved Market Intelligence plan tasks
        style: sync
      - component: CompetitorIntelligenceWorker
        interaction: Dispatch approved Competitor Intelligence plan tasks
        style: sync
      - component: EvidenceRegistry
        interaction: Read evidence/claim counts and enforce evidence floors/limitations
        style: sync
      - component: EvidenceAuditor
        interaction: Run claim audit and bounded rework cycles, then determine terminal outcome
        style: sync
      - component: ReportComposer
        interaction: Compose the four-section evidence-backed report
        style: sync
      - component: PdfExportAdapter
        interaction: Produce PDF export for Completed/Completed with limitations outcomes
        style: sync
      - component: ResearchTooling
        interaction: Request deletion of run-scoped ToolInvocation records during run deletion and retention cleanup; ResearchTooling remains their sole owner and performs the deletion
        style: sync
    dependents:
      - component: RunGateway
        interaction: Delegates all run commands/reads and event/report/evidence access
        style: sync
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: Durable persistence of ResearchRun, ApprovalDecision, WorkflowCheckpoint, and RunEvent repositories
    entities:
      - name: ResearchRun
        identifier: runId
        attributes: [ideaText, objectives, constraints, place, lifecycleState, historyStatus, createdAt, updatedAt, completedAt, failureReason, outcome, completionDurationMs, retryOfRunId]
        references:
          - entity: ResearchRun
            owned_by: ResearchOrchestrator
            relationship: nullable retryOfRunId links a new planning attempt to the failed prior research run without mutating it
      - name: ApprovalDecision
        identifier: approvalId
        attributes: [decision, decidedAt, planVersion]
        references:
          - entity: ResearchPlan
            owned_by: ResearchPlanner
            relationship: each approval decision approves or rejects one research plan
      - name: WorkflowCheckpoint
        identifier: checkpointId
        attributes: [runId, threadId, checkpointSequence, step, createdAt]
      - name: RunEvent
        identifier: eventId
        attributes: [runId, sequence, eventType, timestamp, payloadSummary, toolInvocationId]

  - name: ResearchPlanner
    summary: Director component that dynamically converts an idea and context into a non-template research plan and tasks.
    behaviour: >
      Generates a plan from the specific idea, objectives, constraints, and place using ProviderGateway, never from a
      fixed sector catalogue or hardcoded template. Produces plan tasks assignable to the two mandatory capabilities;
      optional P1 capabilities are never automatic dependencies. Persists plans and tasks; does not start execution or
      record approval decisions.
    responsibilities:
      - Generate dynamic plan tasks and evidence-gap areas for a run
      - Persist ResearchPlan and PlanTask records and report failure to ResearchOrchestrator
      - Avoid fixed/template fallbacks and keep optional P1 out of automatic tasks
    depends_on:
      - component: ProviderGateway
        interaction: Request LLM planning output with timeout/bounded retry and no silent provider fallback
        style: sync
    dependents:
      - component: ResearchOrchestrator
        interaction: Requests plan generation and associates the plan with the run
        style: sync
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: Persist ResearchPlan and PlanTask repositories
    entities:
      - name: ResearchPlan
        identifier: planId
        attributes: [runId, status, createdAt]
        references:
          - entity: ResearchRun
            owned_by: ResearchOrchestrator
            relationship: each research plan belongs to one research run
      - name: PlanTask
        identifier: planTaskId
        attributes: [planId, title, description, capability, sequence, status]
        references:
          - entity: ResearchPlan
            owned_by: ResearchPlanner
            relationship: each plan task belongs to one research plan

  - name: MarketIntelligenceWorker
    summary: Mandatory Market Intelligence specialist that executes assigned market research tasks and records market evidence.
    behaviour: >
      Executes approved market-focused plan tasks via safe ResearchTooling and ProviderGateway, registers evidence and
      claim-evidence links through EvidenceRegistry with provenance/dedup/independence/conflict metadata, records explicit
      source failures/limitations, supports bounded retries, and never fabricates evidence or uses unapproved fallback data.
    responsibilities:
      - Execute Market Intelligence tasks and capture market sources/excerpts
      - Register market evidence, claims, and links through EvidenceRegistry
      - Report tool/attempt state and limitations without promoting unsupported claims
    depends_on:
      - component: ResearchTooling
        interaction: Perform safe read-only public-web search/fetch/extraction and record tool invocations
        style: sync
      - component: EvidenceRegistry
        interaction: Register evidence records, claims, and claim-evidence links with provenance
        style: sync
      - component: ProviderGateway
        interaction: Use LLM extraction/synthesis within bounded timeout/retry rules
        style: sync
    dependents:
      - component: ResearchOrchestrator
        interaction: Receives approved Market Intelligence tasks and execution results
        style: sync
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: Persist MarketIntelligenceExecution repository
    entities:
      - name: MarketIntelligenceExecution
        identifier: executionId
        attributes: [runId, planTaskId, status, attempt, error, evidenceRecordIds, retryState, startedAt, finishedAt]
        references:
          - entity: ResearchRun
            owned_by: ResearchOrchestrator
            relationship: each market execution belongs to one research run
          - entity: PlanTask
            owned_by: ResearchPlanner
            relationship: each market execution realizes one approved plan task
          - entity: EvidenceRecord
            owned_by: EvidenceRegistry
            relationship: evidenceRecordIds reference evidence records owned by EvidenceRegistry; workers never duplicate evidence content

  - name: CompetitorIntelligenceWorker
    summary: Mandatory Competitor Intelligence specialist that executes assigned competitor research tasks and records competitor evidence.
    behaviour: >
      Executes approved competitor-focused plan tasks via safe ResearchTooling and ProviderGateway, registers competitor
      products/pricing/positioning evidence and claims through EvidenceRegistry with provenance/dedup/independence/conflict
      metadata, records explicit source failures/limitations, supports bounded retries, and never fabricates evidence or
      silently falls back to an unapproved provider.
    responsibilities:
      - Execute Competitor Intelligence tasks and capture competitor sources/excerpts
      - Register competitor evidence, claims, and links through EvidenceRegistry
      - Report tool/attempt state and limitations without promoting unsupported claims
    depends_on:
      - component: ResearchTooling
        interaction: Perform safe read-only public-web search/fetch/extraction and record tool invocations
        style: sync
      - component: EvidenceRegistry
        interaction: Register evidence records, claims, and claim-evidence links with provenance
        style: sync
      - component: ProviderGateway
        interaction: Use LLM extraction/synthesis within bounded timeout/retry rules
        style: sync
    dependents:
      - component: ResearchOrchestrator
        interaction: Receives approved Competitor Intelligence tasks and execution results
        style: sync
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: Persist CompetitorIntelligenceExecution repository
    entities:
      - name: CompetitorIntelligenceExecution
        identifier: executionId
        attributes: [runId, planTaskId, status, attempt, error, evidenceRecordIds, retryState, startedAt, finishedAt]
        references:
          - entity: ResearchRun
            owned_by: ResearchOrchestrator
            relationship: each competitor execution belongs to one research run
          - entity: PlanTask
            owned_by: ResearchPlanner
            relationship: each competitor execution realizes one approved plan task
          - entity: EvidenceRecord
            owned_by: EvidenceRegistry
            relationship: evidenceRecordIds reference evidence records owned by EvidenceRegistry; workers never duplicate evidence content

  - name: ResearchTooling
    summary: Safe read-only public-web research tool adapter recording tool invocation lifecycle.
    behaviour: >
      Provides search/fetch/extraction operations restricted to safe public-web read-only access; blocks unsafe URL
      schemes and private/local network targets; treats fetched content as untrusted data; enforces timeouts and bounded
      retries; records one ToolInvocation per stable invocation ID with queued/running/completed/error lifecycle.
    responsibilities:
      - Perform allowed public-web fetches/extraction safely and record ToolInvocation state
      - Report blocked/unavailable/rate-limited sources explicitly without inventing evidence
      - Never perform external write-side actions or use credentials beyond allowed configuration
    depends_on:
      - component: ProviderGateway
        interaction: Use LLM extraction/parsing assistance where needed under provider timeout/credential rules
        style: sync
    dependents:
      - component: ResearchOrchestrator
        interaction: Requests deletion of run-scoped ToolInvocation records during run deletion/retention cleanup while ResearchTooling owns and performs deletion
        style: sync
      - component: MarketIntelligenceWorker
        interaction: Uses safe web research tools for market tasks
        style: sync
      - component: CompetitorIntelligenceWorker
        interaction: Uses safe web research tools for competitor tasks
        style: sync
    external_dependencies:
      - name: Public web sources
        kind: third-party-api
        purpose: Read-only public web fetch/search/extraction within safe URL/tool permissions
      - name: PostgreSQL
        kind: database
        purpose: Persist ToolInvocation repository
    entities:
      - name: ToolInvocation
        identifier: invocationId
        attributes: [runId, toolName, status, startedAt, finishedAt, summary, error]
        references:
          - entity: ResearchRun
            owned_by: ResearchOrchestrator
            relationship: each tool invocation belongs to one research run

  - name: EvidenceRegistry
    summary: Durable provenance, claims, evidence-record, and claim-evidence-link registry.
    behaviour: >
      Stores every evidence record with stable ID, source URL, retrieval timestamp, excerpt, deduplication key,
      independence metadata, and conflict/limitation status; stores claims and claim-evidence links; prevents repeated
      copies of one source from counting as independent corroboration; never promotes unsupported claims to verified;
      serves evidence/citations and read-only collected evidence.
    responsibilities:
      - Own EvidenceRecord, Claim, and ClaimEvidenceLink data and provenance rules
      - Deduplicate sources and track independence/conflict/limitation status
      - Provide evidence/claims to workers, Auditor, Orchestrator, ReportComposer, and UI evidence views
    depends_on: []
    dependents:
      - component: ResearchOrchestrator
        interaction: Reads evidence/claim counts and links for outcome gating
        style: sync
      - component: MarketIntelligenceWorker
        interaction: Registers market evidence, claims, and links
        style: sync
      - component: CompetitorIntelligenceWorker
        interaction: Registers competitor evidence, claims, and links
        style: sync
      - component: EvidenceAuditor
        interaction: Reads claims and evidence links for audit
        style: sync
      - component: ReportComposer
        interaction: Reads verified/classified claims and evidence links for report sections
        style: sync
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: Durable persistence of EvidenceRecord, Claim, and ClaimEvidenceLink repositories
    entities:
      - name: EvidenceRecord
        identifier: evidenceId
        attributes: [runId, sourceUrl, sourceTitle, retrievedAt, excerpt, rawExcerpt, metadata, dedupKey, independenceKey, conflictStatus]
        references:
          - entity: ResearchRun
            owned_by: ResearchOrchestrator
            relationship: each evidence record belongs to one research run
      - name: Claim
        identifier: claimId
        attributes: [runId, text, classification, verificationStatus]
        references:
          - entity: ResearchRun
            owned_by: ResearchOrchestrator
            relationship: each claim belongs to one research run
      - name: ClaimEvidenceLink
        identifier: linkId
        attributes: [runId, claimId, evidenceId, relationshipType, independenceAssessment]
        references:
          - entity: Claim
            owned_by: EvidenceRegistry
            relationship: each link connects one claim
          - entity: EvidenceRecord
            owned_by: EvidenceRegistry
            relationship: each link points to one evidence record

  - name: EvidenceAuditor
    summary: Bounded claim auditor that challenges unsupported claims and records findings and rework cycles.
    behaviour: >
      Validates material claims against EvidenceRegistry evidence; flags unsupported, weakly supported, or conflicting
      claims with required evidence; triggers no more than two persisted rework cycles; records AuditFinding and
      ReworkCycle; classifies remaining unsupported claims as estimates/assumptions/unknowns or signals stopped/failed
      outcomes via ResearchOrchestrator; never presents unsupported claims as verified.
    responsibilities:
      - Audit claims against evidence and produce findings
      - Enforce maximum two rework cycles and record cycle/finding history
      - Return bounded outcome recommendation to ResearchOrchestrator using observable criteria
    depends_on:
      - component: EvidenceRegistry
        interaction: Read claims, evidence records, provenance, conflicts, and corroboration status
        style: sync
      - component: ProviderGateway
        interaction: Request claim-validation analysis with timeout/bounded retry and no silent fallback
        style: sync
    dependents:
      - component: ResearchOrchestrator
        interaction: Receives audit findings, bounded rework requests, and outcome assessment
        style: sync
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: Persist AuditFinding and ReworkCycle repositories
    entities:
      - name: AuditFinding
        identifier: findingId
        attributes: [runId, claimId, cycle, issueType, requiredEvidence, status, createdAt]
        references:
          - entity: ResearchRun
            owned_by: ResearchOrchestrator
            relationship: each finding belongs to one research run
          - entity: Claim
            owned_by: EvidenceRegistry
            relationship: each finding challenges one claim
      - name: ReworkCycle
        identifier: reworkId
        attributes: [runId, cycleNumber, startedAt, completedAt, outcome]
        references:
          - entity: ResearchRun
            owned_by: ResearchOrchestrator
            relationship: each rework cycle belongs to one research run

  - name: ReportComposer
    summary: Composes the four-section evidence-backed report from claims, classifications, citations, and limitations.
    behaviour: >
      Builds Report and ReportSection records separating Verified findings, Estimates, Assumptions, and Unknowns &
      limitations, with citations/evidence references and a prominent limitations notice when applicable. Never promotes
      unsupported claims to verified and never falls back to a fabricated/template report.
    responsibilities:
      - Compose report sections and citation references from EvidenceRegistry data
      - Enforce classification/verified-claim presentation rules and limitations notice
      - Persist Report and ReportSection for UI view and PDF export
    depends_on:
      - component: EvidenceRegistry
        interaction: Read claims, evidence links, source metadata, and limitations
        style: sync
      - component: ProviderGateway
        interaction: Request report prose/synthesis where applicable within timeout/no-fallback rules
        style: sync
    dependents:
      - component: ResearchOrchestrator
        interaction: Requests report composition for completed outcomes
        style: sync
      - component: PdfExportAdapter
        interaction: Reads composed report and sections for PDF export
        style: sync
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: Persist Report and ReportSection repositories
    entities:
      - name: Report
        identifier: reportId
        attributes: [runId, outcome, generatedAt, limitationsNotice]
        references:
          - entity: ResearchRun
            owned_by: ResearchOrchestrator
            relationship: each report belongs to one research run
      - name: ReportSection
        identifier: sectionId
        attributes: [reportId, sectionType, content, citationEvidenceIds]
        references:
          - entity: Report
            owned_by: ReportComposer
            relationship: each report section belongs to one report
          - entity: EvidenceRecord
            owned_by: EvidenceRegistry
            relationship: each report section may cite zero or more evidence records

  - name: PdfExportAdapter
    summary: Adapter that maps V2 Report data to the existing React PDF renderer without V1 template dependencies.
    behaviour: >
      Transforms a Completed or Completed with limitations Report and its sections/citations into the existing PDF
      renderer's request shape; records PdfExport status; excludes PDF export for Stopped with limitations/Failed runs;
      fails explicitly on export error without claiming success; preserves existing PDF output content and hosting.
    responsibilities:
      - Own PdfExport lifecycle and V2 report-to-renderer translation
      - Request PDF bytes from the existing React PDF renderer and return them through orchestration/gateway
      - Ensure limitations notice/citations survive export and no template entities are required
    depends_on:
      - component: ReportComposer
        interaction: Read completed Report and ReportSections for export
        style: sync
    dependents:
      - component: ResearchOrchestrator
        interaction: Coordinates PDF export requests for eligible terminal outcomes
        style: sync
    external_dependencies:
      - name: Existing React PDF renderer
        kind: other
        purpose: Preserve existing PDF output generation on the existing Next.js/Vercel deployment
      - name: PostgreSQL
        kind: database
        purpose: Persist PdfExport repository
    entities:
      - name: PdfExport
        identifier: exportId
        attributes: [reportId, filename, status, generatedAt]
        references:
          - entity: Report
            owned_by: ReportComposer
            relationship: each PDF export renders one report

  - name: ProviderGateway
    summary: Port/adapter isolating outbound LLM provider calls, credential handling, timeouts, bounded retries, and no silent fallback.
    behaviour: >
      Sole holder of outbound LLM credentials loaded from environment/secret storage; enforces explicit per-call timeout
      and bounded retry with backoff; surfaces rate limits/provider errors explicitly; never silently falls back to an
      unapproved provider; never returns/logs credentials or raw idea content; supports deterministic test doubles.
    responsibilities:
      - Provide a uniform LLM completion/streaming port for internal components
      - Isolate provider configuration/credentials and enforce timeout/bounded retries
      - Fail explicitly with no unapproved fallback and no secret leakage
    depends_on: []
    dependents:
      - component: ResearchPlanner
        interaction: Planning completions
        style: sync
      - component: MarketIntelligenceWorker
        interaction: Extraction/synthesis completions
        style: sync
      - component: CompetitorIntelligenceWorker
        interaction: Extraction/synthesis completions
        style: sync
      - component: ResearchTooling
        interaction: Extraction/parsing completions where needed
        style: sync
      - component: EvidenceAuditor
        interaction: Claim validation completions
        style: sync
      - component: ReportComposer
        interaction: Report synthesis completions where applicable
        style: sync
    external_dependencies:
      - name: LLM provider API
        kind: third-party-api
        purpose: Approved configured model provider calls
      - name: Environment secret store
        kind: other
        purpose: Runtime loading of provider credentials and configuration without client/log exposure
    entities: []
```

## Part B — Human-Readable View

### Component Diagram

```mermaid
flowchart LR
  UI["ResearchDeskUI"] -->|sync commands + SSE| GW["RunGateway"]
  GW -->|delegates run/commands/events| ORCH["ResearchOrchestrator"]
  ORCH -->|requests plan| PLAN["ResearchPlanner"]
  ORCH -->|assigns approved tasks| MI["MarketIntelligenceWorker"]
  ORCH -->|assigns approved tasks| CI["CompetitorIntelligenceWorker"]
  ORCH -->|reads evidence/claims| ER["EvidenceRegistry"]
  ORCH -->|requests audit/rework| AUD["EvidenceAuditor"]
  ORCH -->|requests report| RC["ReportComposer"]
  ORCH -->|requests PDF export| PDF["PdfExportAdapter"]
  ORCH -->|requests run-scoped tool data deletion| RT
  PLAN -->|completions| PG["ProviderGateway"]
  MI -->|web tools| RT["ResearchTooling"]
  MI -->|register evidence/claims| ER
  MI -->|completions| PG
  CI -->|web tools| RT
  CI -->|register evidence/claims| ER
  CI -->|completions| PG
  RT -->|extraction completions| PG
  AUD -->|reads claims/evidence| ER
  AUD -->|validation completions| PG
  RC -->|reads claims/evidence| ER
  RC -->|synthesis completions| PG
  PDF -->|reads report| RC
```

<!-- Text fallback: ResearchDeskUI calls RunGateway (commands + SSE). RunGateway delegates to ResearchOrchestrator. ResearchOrchestrator calls ResearchPlanner, MarketIntelligenceWorker, CompetitorIntelligenceWorker, EvidenceRegistry, EvidenceAuditor, ReportComposer, PdfExportAdapter, and ResearchTooling (run-scoped ToolInvocation deletion). Both worker components depend on ResearchTooling, EvidenceRegistry, and ProviderGateway. ResearchTooling depends on ProviderGateway. EvidenceAuditor and ReportComposer depend on EvidenceRegistry and ProviderGateway. PdfExportAdapter depends on ReportComposer. ResearchPlanner depends on ProviderGateway. ProviderGateway has no component dependencies. -->

### Component Summary

| Component | Purpose | Depends On | Dependents | Entities Owned |
|---|---|---|---|---|
| ResearchDeskUI | Chat-first Research Desk UI state/rendering | RunGateway | — | None |
| RunGateway | Validated V2 HTTP/SSE boundary with opaque run-ID access and replay | ResearchOrchestrator | ResearchDeskUI | None |
| ResearchOrchestrator | LangGraph lifecycle, approval, checkpoints, durable ordered events, outcome routing | ResearchPlanner, MarketIntelligenceWorker, CompetitorIntelligenceWorker, EvidenceRegistry, EvidenceAuditor, ReportComposer, PdfExportAdapter, ResearchTooling | RunGateway | ResearchRun, ApprovalDecision, WorkflowCheckpoint, RunEvent |
| ResearchPlanner | Dynamic Director plan/task generation | ProviderGateway | ResearchOrchestrator | ResearchPlan, PlanTask |
| MarketIntelligenceWorker | Mandatory market specialist execution | ResearchTooling, EvidenceRegistry, ProviderGateway | ResearchOrchestrator | MarketIntelligenceExecution |
| CompetitorIntelligenceWorker | Mandatory competitor specialist execution | ResearchTooling, EvidenceRegistry, ProviderGateway | ResearchOrchestrator | CompetitorIntelligenceExecution |
| ResearchTooling | Safe read-only public-web tools + tool invocation lifecycle | ProviderGateway | ResearchOrchestrator, MarketIntelligenceWorker, CompetitorIntelligenceWorker | ToolInvocation |
| EvidenceRegistry | Evidence provenance, claim and claim-evidence-link registry | — | ResearchOrchestrator, MarketIntelligenceWorker, CompetitorIntelligenceWorker, EvidenceAuditor, ReportComposer | EvidenceRecord, Claim, ClaimEvidenceLink |
| EvidenceAuditor | Bounded claim audit and max-two rework cycles | EvidenceRegistry, ProviderGateway | ResearchOrchestrator | AuditFinding, ReworkCycle |
| ReportComposer | Four-section evidence-backed report composition | EvidenceRegistry, ProviderGateway | ResearchOrchestrator, PdfExportAdapter | Report, ReportSection |
| PdfExportAdapter | V2 Report-to-existing-PDF-renderer adapter | ReportComposer | ResearchOrchestrator | PdfExport |
| ProviderGateway | LLM credentials/timeout/bounded-retry/no-fallback port | — | ResearchPlanner, MarketIntelligenceWorker, CompetitorIntelligenceWorker, ResearchTooling, EvidenceAuditor, ReportComposer | None |

### Entity Ownership

| Entity | Owning Component | Identifier | Attributes | References |
|---|---|---|---|---|
| ResearchRun | ResearchOrchestrator | runId | ideaText, objectives, constraints, place, lifecycleState, historyStatus, createdAt, updatedAt, completedAt, failureReason, outcome, completionDurationMs, retryOfRunId | ResearchRun (ResearchOrchestrator, retryOfRunId points to failed prior run) |
| ApprovalDecision | ResearchOrchestrator | approvalId | decision, decidedAt, planVersion | ResearchPlan (ResearchPlanner) |
| WorkflowCheckpoint | ResearchOrchestrator | checkpointId | runId, threadId, checkpointSequence, step, createdAt | — |
| RunEvent | ResearchOrchestrator | eventId | runId, sequence, eventType, timestamp, payloadSummary, toolInvocationId | — |
| ResearchPlan | ResearchPlanner | planId | runId, status, createdAt | ResearchRun (ResearchOrchestrator) |
| PlanTask | ResearchPlanner | planTaskId | planId, title, description, capability, sequence, status | ResearchPlan (ResearchPlanner) |
| MarketIntelligenceExecution | MarketIntelligenceWorker | executionId | runId, planTaskId, status, attempt, error, evidenceRecordIds, retryState, startedAt, finishedAt | ResearchRun (ResearchOrchestrator), PlanTask (ResearchPlanner), EvidenceRecord (EvidenceRegistry) |
| CompetitorIntelligenceExecution | CompetitorIntelligenceWorker | executionId | runId, planTaskId, status, attempt, error, evidenceRecordIds, retryState, startedAt, finishedAt | ResearchRun (ResearchOrchestrator), PlanTask (ResearchPlanner), EvidenceRecord (EvidenceRegistry) |
| ToolInvocation | ResearchTooling | invocationId | runId, toolName, status, startedAt, finishedAt, summary, error | ResearchRun (ResearchOrchestrator) |
| EvidenceRecord | EvidenceRegistry | evidenceId | runId, sourceUrl, sourceTitle, retrievedAt, excerpt, rawExcerpt, metadata, dedupKey, independenceKey, conflictStatus | ResearchRun (ResearchOrchestrator) |
| Claim | EvidenceRegistry | claimId | runId, text, classification, verificationStatus | ResearchRun (ResearchOrchestrator) |
| ClaimEvidenceLink | EvidenceRegistry | linkId | runId, claimId, evidenceId, relationshipType, independenceAssessment | Claim (EvidenceRegistry), EvidenceRecord (EvidenceRegistry) |
| AuditFinding | EvidenceAuditor | findingId | runId, claimId, cycle, issueType, requiredEvidence, status, createdAt | ResearchRun (ResearchOrchestrator), Claim (EvidenceRegistry) |
| ReworkCycle | EvidenceAuditor | reworkId | runId, cycleNumber, startedAt, completedAt, outcome | ResearchRun (ResearchOrchestrator) |
| Report | ReportComposer | reportId | runId, outcome, generatedAt, limitationsNotice | ResearchRun (ResearchOrchestrator) |
| ReportSection | ReportComposer | sectionId | reportId, sectionType, content, citationEvidenceIds | Report (ReportComposer), EvidenceRecord (EvidenceRegistry) |
| PdfExport | PdfExportAdapter | exportId | reportId, filename, status, generatedAt | Report (ReportComposer) |

### External Dependencies

| Component | Dependency | Kind | Purpose |
|---|---|---|---|
| ResearchDeskUI | Browser storage | other | Local theme preference and UI-only state |
| ResearchOrchestrator | PostgreSQL | database | ResearchRun, ApprovalDecision, WorkflowCheckpoint, RunEvent repositories |
| ResearchPlanner | PostgreSQL | database | ResearchPlan, PlanTask repositories |
| MarketIntelligenceWorker | PostgreSQL | database | MarketIntelligenceExecution repository |
| CompetitorIntelligenceWorker | PostgreSQL | database | CompetitorIntelligenceExecution repository |
| ResearchTooling | Public web sources | third-party-api | Safe read-only public web search/fetch/extraction |
| ResearchTooling | PostgreSQL | database | ToolInvocation repository |
| EvidenceRegistry | PostgreSQL | database | EvidenceRecord, Claim, ClaimEvidenceLink repositories |
| EvidenceAuditor | PostgreSQL | database | AuditFinding, ReworkCycle repositories |
| ReportComposer | PostgreSQL | database | Report, ReportSection repositories |
| PdfExportAdapter | Existing React PDF renderer | other | Preserve existing PDF output on Next.js/Vercel |
| PdfExportAdapter | PostgreSQL | database | PdfExport repository |
| ProviderGateway | LLM provider API | third-party-api | Approved configured LLM calls |
| ProviderGateway | Environment secret store | other | Runtime credential/configuration loading |

### Rationale

| Component | Why it is a separate building block |
|---|---|
| ResearchDeskUI | UI rendering/state changes for accessibility/themes/responsive interactions and consumes the V2 API boundary; distinct from backend domain logic |
| RunGateway | API/SSE boundary is the sole public transport/admission boundary; isolating validation, bearer run-ID access, replay, and safe error mapping keeps orchestration pure |
| ResearchOrchestrator | Owns the central run lifecycle, approvals, checkpoints, durable event ordering, and terminal gating; coordinates but does not embed research execution, evidence rules, or report formatting |
| ResearchPlanner | Dynamic plan generation changes at model/prompt cadence and has a distinct lifecycle (`ResearchPlan`/`PlanTask`); keeping it separate avoids fixed-catalogue coupling |
| MarketIntelligenceWorker | Mandatory capability with distinct market research tasks, prompts, and `MarketIntelligenceExecution` lifecycle |
| CompetitorIntelligenceWorker | Mandatory capability with distinct competitor tasks, prompts, and `CompetitorIntelligenceExecution` lifecycle |
| ResearchTooling | Safe tool-permission/URL/network boundary and `ToolInvocation` lifecycle shared by both workers; isolates web access from specialist logic |
| EvidenceRegistry | Single source of truth for provenance, claims, evidence records, deduplication, independence, and conflicts; every other component references it without owning its data |
| EvidenceAuditor | Bounded audit/rework policy and audit finding/rework lifecycle are distinct from evidence storage and execution |
| ReportComposer | Owns report structure/classification presentation and `Report`/`ReportSection`; separate from evidence storage and PDF rendering |
| PdfExportAdapter | Isolates the preserved existing React PDF renderer behind a V2 payload adapter, preventing V1 template entities from leaking into V2 domain code |
| ProviderGateway | Isolates LLM provider protocols, credential handling, timeout/bounded retries, and no-silent-fallback policy for all model consumers |

### Component-Boundary Options and Alternatives Rejected

- **Option A (chosen): Bounded-context modular components with separate Market and Competitor specialists.** Pros: explicit mandatory capability ownership, clear entity ownership, acyclic dependencies, testable substitutions via ProviderGateway/ResearchTooling. Cons: more named modules and shared tool/evidence coupling; requires consistent interfaces. Reversibility: high (logical boundaries can be grouped into deployment units later).
- **Option B rejected: One generic `ResearchWorker` with capability flag.** Pros: fewer components. Cons: blurs distinct mandates/lifecycles and risks capability-specific rules leaking into one another; less clear traceability for mandatory capabilities. Reversibility: medium.
- **Option C rejected: Fold research into `ResearchOrchestrator` or microservices/CQRS now.** Pros: fewer modules (folded) or independent scaling (microservices). Cons: couples orchestration with research/tool/evidence logic or adds unjustified distributed-system cost for a single-owner 12-hour MVP. Reversibility: low for microservices/CQRS at this stage.

### Scope and Dependency-Safety Notes

- **No deployment topology decided here:** all 12 components are logical modules that Units Generation may group into deployable units; the Python runtime is separate from Vercel frontend/PDF per constraints.
- **No cycles:** dependency graph is acyclic; `EvidenceRegistry` and `ProviderGateway` are leaves with no component dependencies.
- **Bounded rework:** `EvidenceAuditor` can request at most two cycles; `ResearchOrchestrator` enforces the bound and no unbounded Auditor→Worker loop exists in the dependency graph.
- **Event durability:** `RunEvent` records are owned/persisted by `ResearchOrchestrator`; `RunGateway` streams/replays them but is not the event source of truth.
- **Security/privacy:** `RunGateway` owns access validation by opaque bearer run ID and input checks; `ResearchTooling` restricts URLs/tools; `ProviderGateway` isolates credentials and prohibits silent fallback; UI never displays full run IDs.
