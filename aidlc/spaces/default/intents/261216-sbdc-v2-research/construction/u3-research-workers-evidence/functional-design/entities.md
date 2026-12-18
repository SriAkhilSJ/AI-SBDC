# Entities — u3-research-workers-evidence

Grounded in `unit-of-work.md` (U3 definition), `unit-of-work-story-map.md` (U3 rows: US2.1, US2.2, US2.3, US3.1, US3.2, US4.1, US4.3, US4.4, US4.6), `stories.md` acceptance criteria, `requirements.md` (FR6–FR10, FR12–FR14, FR16–FR21, NFR1–NFR5, NFR7), `components.md`, `contract-summary.md` (C-02, C-04, C-05, C-06, C-11, C-12, C-15, C-19, S-02), the U1/U2 baseline it deepens, and the answered `functional-design-questions.md` (Q1–Q3 = A).

This file is the data-shape source of truth for `u3-research-workers-evidence` and is confirmed by the consolidated summary decision (Q1–Q3 = A). The YAML block below is authoritative; the human-readable summary follows it. Logical types are technology-agnostic. U3 owns exactly six Domain Design entities: `MarketIntelligenceExecution`, `CompetitorIntelligenceExecution`, `ToolInvocation`, `EvidenceRecord`, `Claim`, and `ClaimEvidenceLink` (C-15). U3 references `ResearchRun`, `PlanTask`, and `RunEvent` owned by U1/U2 without writing them directly; no cross-Unit table writes exist.

```yaml
entities:
  MarketIntelligenceExecution:
    owner: U3 MarketIntelligenceWorker
    kind: domain
    description: Durable record of one approved market_intelligence plan task execution for a run.
    attributes:
      - name: execution_id
        type: string
        required: true
        unique: true
        constraints:
          - Stable deterministic server-generated ID from (run_id, plan_task_id); never a run capability.
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
        constraints: ["Scoped to one run; unreadable across runs (BR3.1)."]
      - name: plan_task_id
        type: reference
        required: true
        references: PlanTask.plan_task_id
        constraints: ["References an approved PlanTask whose capability is market_intelligence (BR1.1)."]
      - name: status
        type: string
        required: true
        allowed_values: [running, completed, partial, error]
        constraints:
          - Created already running on first attempt (queued exists only on the derived capability summary when no row exists); completed/partial/error are terminal until an orchestrator-resumed or reworked dispatch explicitly continues an error/partial row as running with attempt incremented; completed reused on resume/duplicate dispatch (BR1.1, BR3.2).
      - name: attempt
        type: integer
        required: true
        min: 1
        default: 1
        constraints: ["Incremented only when an unfinished/error execution is re-attempted after restart; completed executions are never re-run (BR1.1, BR3.2)."]
      - name: error
        type: string
        required: false
        max: 500
        constraints: ["Safe deduplicated limitation text only; never raw provider/source content, URLs with private targets, secrets, or stack traces (BR1.5, BR3.3)."]
      - name: evidence_record_ids
        type: array<string>
        required: true
        default: []
        constraints:
          - References EvidenceRegistry-owned EvidenceRecord IDs for the same run only; worker rows never duplicate evidence content (BR1.1, BR3.1).
      - name: retry_state
        type: string
        required: true
        allowed_values: [none, exhausted]
        default: none
        constraints: ["exhausted when status=error after bounded tool/provider retries; no nested retries (BR1.3)."]
      - name: started_at
        type: datetime
        required: true
        constraints: ["UTC timestamp of first attempt start."]
      - name: finished_at
        type: datetime
        required: false
        constraints: ["UTC timestamp when terminal status persisted; null while running."]
    constraints:
      - One execution per (run_id, plan_task_id) per capability table.
      - evidence_record_ids reference only same-run EvidenceRecord rows; no duplicated evidence content.
      - Rows are deleted only through U3 delete_by_run in category worker_executions (BR3.1).
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
      - target: PlanTask
        direction: incoming
        cardinality: "1 -> 0..1"
      - target: EvidenceRecord
        direction: outgoing
        cardinality: "0..* -> 0..*"
        description: evidence_record_ids reference EvidenceRegistry records by ID only.

  CompetitorIntelligenceExecution:
    owner: U3 CompetitorIntelligenceWorker
    kind: domain
    description: Durable record of one approved competitor_intelligence plan task execution for a run.
    attributes:
      - name: execution_id
        type: string
        required: true
        unique: true
        constraints: ["Stable deterministic server-generated ID from (run_id, plan_task_id)."]
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
        constraints: ["Scoped to one run (BR3.1)."]
      - name: plan_task_id
        type: reference
        required: true
        references: PlanTask.plan_task_id
        constraints: ["References an approved PlanTask whose capability is competitor_intelligence (BR1.1)."]
      - name: status
        type: string
        required: true
        allowed_values: [running, completed, partial, error]
        constraints: ["Same lifecycle/reuse semantics as MarketIntelligenceExecution: created running, completed/partial/error terminal until explicit resumed continuation, completed reused (BR1.1, BR3.2)."]
      - name: attempt
        type: integer
        required: true
        min: 1
        default: 1
      - name: error
        type: string
        required: false
        max: 500
        constraints: ["Safe limitation text only (BR1.5, BR3.3)."]
      - name: evidence_record_ids
        type: array<string>
        required: true
        default: []
        constraints: ["Same-run EvidenceRecord IDs only; no duplicated evidence content (BR1.1, BR3.1)."]
      - name: retry_state
        type: string
        required: true
        allowed_values: [none, exhausted]
        default: none
      - name: started_at
        type: datetime
        required: true
      - name: finished_at
        type: datetime
        required: false
    constraints:
      - One execution per (run_id, plan_task_id) per capability table.
      - Rows are deleted only through U3 delete_by_run in category worker_executions (BR3.1).
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
      - target: PlanTask
        direction: incoming
        cardinality: "1 -> 0..1"
      - target: EvidenceRecord
        direction: outgoing
        cardinality: "0..* -> 0..*"

  ToolInvocation:
    owner: U3 ResearchTooling
    kind: domain
    description: Durable lifecycle record for one logical read-only public-web tool invocation (search or fetch/extract).
    attributes:
      - name: invocation_id
        type: string
        required: true
        unique: true
        constraints:
          - Stable deterministic ID from (run_id, plan_task_id, kind[, URL dedup key]); reused for every status update and its tool events (BR1.4).
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
        constraints: ["Scoped to one run (BR3.1)."]
      - name: tool_name
        type: string
        required: true
        allowed_values: [web_search, web_fetch]
        constraints: ["Read-only public-web tools only; no write-side or outreach tools (BR1.2)."]
      - name: status
        type: string
        required: true
        allowed_values: [queued, running, completed, error]
        constraints:
          - queued -> running -> completed | error; updates reuse invocation_id; completed is terminal and reused without re-execution (BR1.4).
      - name: started_at
        type: datetime
        required: false
        constraints: ["Set when transitioned to running."]
      - name: finished_at
        type: datetime
        required: false
        constraints: ["Set on completed or error."]
      - name: summary
        type: string
        required: false
        max: 4000
        constraints:
          - Bounded safe summary; for web_search stores compact result list; for web_fetch stores only evidence_id/final_url pointer, never duplicated evidence content (BR1.1, BR3.3).
      - name: error
        type: string
        required: false
        max: 500
        constraints: ["Safe allowlisted tool error message only (source_blocked/source_timeout/provider_unavailable) (BR1.5)."]
    constraints:
      - One row per stable invocation_id; events carry the same tool_invocation_id.
      - Rows are deleted only through U3 delete_by_run in category tool_invocations (BR3.1).
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
      - target: RunEvent
        direction: outgoing
        cardinality: "1 -> 0..*"
        description: tool_queued/tool_started/tool_output_delta/tool_completed/tool_failed events reference invocation_id; RunEvent rows are U1-owned.

  EvidenceRecord:
    owner: U3 EvidenceRegistry
    kind: domain
    description: Durable provenance record for one distinct source collected for a run.
    attributes:
      - name: evidence_id
        type: string
        required: true
        unique: true
        constraints:
          - Stable deterministic server-generated ID from (run_id, dedup_key); never a run capability (BR2.1).
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
        constraints: ["Scoped to one run (BR3.1)."]
      - name: source_url
        type: string
        required: true
        constraints:
          - Valid http/https URL with host; clickable public source URL (BR2.1).
      - name: source_title
        type: string
        required: true
        max: 300
        constraints: ["Trimmed non-empty; defaults to source_url when title absent (BR2.1)."]
      - name: source_type
        type: string
        required: false
        allowed_values: [primary, authoritative, secondary, web, reference]
        constraints:
          - Determined at registration in order: explicit valid caller value; else deterministic URL/content classification (`primary` for first-party/primary document paths such as /pricing, /about, /products, /press, /newsroom, /investors, /annual-report, /filing, /docs, /documentation or application/pdf content; `authoritative` for .gov/.gov.*/.edu/ac.* hosts; otherwise `web`); invalid values coerce to `web` (BR2.1, BR2.2).
          - Additive contract extension to C-15 EvidenceRecord fields; quality ranking prefers primary (rank 0) then authoritative (1) then secondary/reference (2) then web (3) in evidence read ordering and claim-support link ordering (BR2.2).
      - name: retrieved_at
        type: datetime
        required: true
        constraints: ["UTC retrieval timestamp recorded at fetch or registration (BR2.1)."]
      - name: excerpt
        type: string
        required: true
        max: 500
        constraints: ["Supporting excerpt preview (BR2.1)."]
      - name: raw_excerpt
        type: string
        required: false
        max: 4000
        constraints: ["Full raw excerpt persisted for expanded evidence detail only (BR2.1)."]
      - name: metadata
        type: object
        required: false
        constraints: ["Technical metadata JSON (e.g. publisher, provenance_failure, limitation markers); exposed only in expandable evidence detail (BR2.1, BR2.4)."]
      - name: dedup_key
        type: string
        required: true
        constraints:
          - Canonical URL hash; normalized-equivalent URLs resolve to the same evidence_id and one distinct source (BR2.2).
      - name: independence_key
        type: string
        required: true
        constraints:
          - Resolution order: explicit `independence_key` supplied by caller (or metadata `independence_group`) wins; else if metadata supplies `original_source_url` or `canonical_source_url` (worker passes fetched page `<link rel="canonical">`/`Content-Location` canonical_url as metadata `canonical_source_url`), normalize that URL's publisher host; else normalized publisher hostname of source_url with `www.` stripped. Copies/syndicated versions sharing the key are not independent corroboration (BR2.2).
      - name: conflict_status
        type: string
        required: true
        allowed_values: [none, conflicting, outdated, incomplete, blocked, unavailable, inaccessible]
        default: none
        constraints:
          - Write paths: default none at registration; registration accepts an optional allowed value supplied by caller/metadata flags (`outdated`, `incomplete`, `blocked`, `unavailable`, `inaccessible`; unknown coerces to `none`); worker fetch/extract passes `incomplete` when extraction is partial/truncated and `outdated` when source metadata flags it, while failed fetch creates no evidence row (limitation recorded on execution/tool events); any contradicting claim-evidence link updates involved records to `conflicting` (BR2.3, BR2.4).
          - All non-none values remain visible in evidence views/summary limitations and are never promoted to verified (BR2.3, BR2.4).
    constraints:
      - One row per (run_id, dedup_key); unique evidence_id.
      - Deleted only through U3 delete_by_run in category evidence after claims/links (BR3.1).
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
      - target: ClaimEvidenceLink
        direction: outgoing
        cardinality: "1 -> 0..*"
      - target: MarketIntelligenceExecution
        direction: outgoing
        cardinality: "0..* -> 0..*"
      - target: CompetitorIntelligenceExecution
        direction: outgoing
        cardinality: "0..* -> 0..*"

  Claim:
    owner: U3 EvidenceRegistry
    kind: domain
    description: One research claim synthesized for a run with classification and derived verification status.
    attributes:
      - name: claim_id
        type: string
        required: true
        unique: true
        constraints: ["Stable deterministic ID from (run_id, plan_task_id, claim index) (BR2.3)."]
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
        constraints: ["Scoped to one run; links only to same-run evidence (BR3.1)."]
      - name: text
        type: string
        required: true
        min: 1
        constraints:
          - Trimmed non-empty; non-verified classifications carry explicit `[Basis: ...]` text (BR2.3).
      - name: classification
        type: string
        required: true
        allowed_values: [verified, estimate, assumption, unknown]
        default: unknown
        constraints: ["Unknown/absent classification coerces to unknown; never a client/UI uncertain value (BR2.3)."]
      - name: verification_status
        type: string
        required: true
        allowed_values: [verified, partially_supported, unsupported]
        default: unsupported
        constraints:
          - verified only for classification=verified with >=1 independent supporting link and no contradicting link; otherwise partially_supported/unsupported (BR2.3).
          - Never persisted verified without evidence (BR2.3).
    constraints:
      - Unsupported claims are never persisted with verification_status=verified.
      - Deleted only through U3 delete_by_run in category claims together with dependent links (BR3.1).
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
      - target: ClaimEvidenceLink
        direction: outgoing
        cardinality: "1 -> 0..*"

  ClaimEvidenceLink:
    owner: U3 EvidenceRegistry
    kind: domain
    description: Relationship between a claim and same-run evidence marking support/contradiction and independence assessment.
    attributes:
      - name: link_id
        type: string
        required: true
        unique: true
        constraints: ["Stable deterministic ID from (claim_id, evidence_id, relationship_type)."]
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
        constraints: ["Scoped to one run (BR3.1)."]
      - name: claim_id
        type: reference
        required: true
        references: Claim.claim_id
        constraints: ["Same-run claim (BR2.3)."]
      - name: evidence_id
        type: reference
        required: true
        references: EvidenceRecord.evidence_id
        constraints: ["Same-run evidence only; foreign/unknown IDs ignored never linked (BR2.3, BR3.1)."]
      - name: relationship_type
        type: string
        required: true
        allowed_values: [supports, contradicts]
        constraints: ["Unique (claim_id, evidence_id, relationship_type) (BR2.3)."]
      - name: independence_assessment
        type: string
        required: true
        allowed_values: [independent, corroborating_copy, conflicting]
        constraints:
          - For supports: first source per dedup_key/independence_key is independent; later copies corroborating_copy (BR2.2).
          - For contradicts: conflicting (BR2.3).
    constraints:
      - Foreign-run evidence never linked; cross-run claim/evidence pairs produce no rows.
      - Deleted with claims via U3 delete_by_run category claims (BR3.1).
    relationships:
      - target: Claim
        direction: incoming
        cardinality: "1 -> 0..*"
      - target: EvidenceRecord
        direction: incoming
        cardinality: "1 -> 0..*"
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"

contract_extensions:
  C-02:
    EventSink.append: async method `async def append(run_id: str, event_type: str, payload: dict, tool_invocation_id: str | None = None, conn: AsyncConnection | None = None) -> RunEvent` (existing U1 implementation already accepts conn) using additive optional shared U1-managed PostgreSQL transaction/connection context so RunEvent persistence commits or rolls back atomically with the calling U3 execution/tool/evidence write; U1 remains sole RunEvent writer/transaction coordinator; U2-U5 callers already await it.
  C-15:
    EvidenceRecord.source_type: additive optional field sourced from existing U1 schema projection and used for source-quality ranking (BR2.2); absent values coerce to web.
    Repository shared-transaction context: WorkerExecutionRepository, ToolInvocationRepository and EvidenceRepository methods accept an additive optional `conn`/U1-managed unit-of-work transaction context so U3 status updates and evidence upserts commit or roll back atomically with U1 EventSink appends; ownership unchanged and no cross-Unit SQL.
    EvidenceRecord.conflict_status write paths: registration accepts optional allowed value supplied by caller/metadata flags (`outdated`/`incomplete`/`blocked`/`unavailable`/`inaccessible`, unknown coerced to `none`); contradictions update to `conflicting` (BR2.3, BR2.4).
  C-05:
    EvidenceReadPort.getEvidenceItems: additive read-only method returning EvidenceItem[] for citations and read-only collected-evidence views (also used by C-06/GET /runs/evidence); existing getEvidenceSummary/getClaimsWithEvidence/getReportEvidence unchanged.
  C-12:
    ExtractResult.canonical_url: additive optional field carrying the page-declared canonical original URL (`<link rel="canonical" href>` or `Content-Location` header) when present; workers pass it as metadata `canonical_source_url` for independence_key resolution (BR2.2).
  C-04:
    WorkerDispatch.set_continue_guard: "additive method set_continue_guard(guard: Callable[[str], Awaitable[bool]] | None) -> None; guard is async continue_guard(run_id) -> Awaitable[bool] awaited by U3 (`await continue_guard(run_id)`), supplied/wired by U1 ResearchOrchestrator; default allow when unset in isolated unit tests; awaited false raises WorkerAborted before further writes/events (BR3.2)."
    WorkerDispatch.reworkFindings: "additive U3-owned operation reworkFindings(run_id, findings: AuditFinding[], cycle: int, event_sink: EventSink) -> None called by U1 ResearchOrchestrator when U4 requests bounded rework; raises PlanOutputError on malformed model output, ProviderCallError on provider failure, WorkerAborted on revocation, and updates only same-run Claim/ClaimEvidenceLink rows through EvidenceRegistry.applyReworkDecision (BR2.3, BR2.5, WF-7)."

referenced_u1_u2_owned_entities:
  - name: ResearchRun
    owner: U1
    usage: U3 rows are run-scoped by run_id; U3 never writes ResearchRun or lifecycle state directly; orchestrator coordinates worker dispatch and deletion.
  - name: PlanTask
    owner: U2
    usage: U3 reads approved plan tasks by reference; worker executions reference plan_task_id and accept only market_intelligence/competitor_intelligence tasks.
  - name: RunEvent
    owner: U1
    usage: U3 emits research_activity, tool_*, and evidence_discovered payloads only through U1 EventSink; U3 never writes RunEvent rows directly.
```

## Human-Readable Entity Summary

| Entity | Owner | Purpose | Key Constraints |
|---|---|---|---|
| `MarketIntelligenceExecution` | U3 | Durable result of one approved market task | One per `(run_id, plan_task_id)`; stable `execution_id`; row status `running/completed/partial/error` (derived summary uses `queued` only when no row exists); `evidence_record_ids` reference same-run evidence IDs only; completed reused on resume |
| `CompetitorIntelligenceExecution` | U3 | Durable result of one approved competitor task | Same constraints as Market execution for `competitor_intelligence` tasks |
| `ToolInvocation` | U3 | Durable lifecycle of one read-only web tool call | Stable `invocation_id`; `queued -> running -> completed \| error`; `web_search`/`web_fetch` only; completed reused without re-execution or new card |
| `EvidenceRecord` | U3 | Provenance record for one distinct source | Stable `evidence_id` from `(run_id, dedup_key)` where `dedup_key` is the canonical post-redirect final URL; valid http/https URL; excerpt ≤500, raw excerpt ≤4,000, metadata; `source_type` classified/validated and ranked primary>authoritative>secondary/reference>web; `independence_key` explicit/group or normalized publisher host; `conflict_status` includes `none/conflicting/outdated/incomplete/blocked/unavailable/inaccessible` and is visible |
| `Claim` | U3 | Synthesized claim with classification and verification | `verified` only with ≥1 independent same-run support and no contradiction; non-verified carries `[Basis: ...]`; never verified without evidence |
| `ClaimEvidenceLink` | U3 | Claim–evidence relationship | `supports`/`contradicts`; same-run evidence only; first support independent, later copies `corroborating_copy`, contradictions `conflicting`; unique `(claim_id, evidence_id, relationship_type)` |

## Key Structural Invariants

- **Single owner and boundary:** U3 owns only the six entities above and writes them only through U3-owned repositories (`WorkerExecutionRepository`, `ToolInvocationRepository`, `EvidenceRepository`). No direct cross-Unit table SQL exists.
- **Evidence IDs are references:** worker execution `evidence_record_ids` reference `EvidenceRegistry` records only; evidence content is never duplicated into worker rows or `ToolInvocation.summary`.
- **Stable identities:** `execution_id`, `invocation_id`, `evidence_id`, `claim_id`, and `link_id` are deterministic server-generated IDs so resume/duplicate dispatch and repeated tool events update the same records/cards.
- **Dedup and independence:** duplicate or canonical-equivalent URLs collapse to one `EvidenceRecord` and one `dedup_key`; same-publisher pages share `independence_key` and are never counted as independent corroboration.
- **Verification honesty:** no claim is persisted `verified` without an independent supporting link and no contradiction; conflicts mark evidence `conflicting` and links `conflicting`; unsupported claims stay `unsupported` or `partially_supported`.
- **Durable run-scoped deletion:** all rows are PostgreSQL-durable and deleted only through `U3Workers.delete_by_run(run_id)` categories `worker_executions`, `tool_invocations`, `claims` (including links), `evidence`, returning the shared `DeletionResult` with honest partial failure and idempotent retry.
