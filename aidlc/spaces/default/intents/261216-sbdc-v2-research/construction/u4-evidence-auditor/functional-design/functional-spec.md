# Functional Specification — u4-evidence-auditor

Grounded in `rules.md` (BR1.1–BR3.3), `entities.md`, `requirements.md` (FR8–FR10, FR16, FR20, FR22), `stories.md` (US2.1, US2.3, US3.2, US3.3, US3.4, US3.5, US4.1, US4.4, US4.6), `components.md` (`EvidenceAuditor`), `contract-summary.md` (C-05, C-07, C-08, C-16, C-20), `unit-of-work.md`, and answered `functional-design-questions.md` (Q1–Q2 = A). `rules.md` is authoritative for decision logic; `entities.md` is authoritative for data shape.

## 1. Scope and Actors

- **Actor:** the single project owner, represented at runtime by U1's orchestrator/deletion coordinator calling U4's in-process ports.
- **System actors:** `EvidenceAuditor` (U4 embedded module in the U1 Python runtime) validates claims against evidence, records `AuditFinding`/`ReworkCycle`, and recommends outcomes; U3 supplies evidence/claims/worker summaries through read-only C-05/C-04 ports and applies bounded rework to claims; U1 owns lifecycle transitions, EventSink, and failure mapping; U5 consumes C-08 read data to compose the report.
- **External boundaries:** none directly. U4 makes no network calls, holds no credentials, and reads/writes only PostgreSQL through `AuditRepository` and `EventSink` plus U3 read ports. Deterministic rule-based claim validation supersedes the `components.md` `EvidenceAuditor` → `ProviderGateway` dependency edge; U4 uses only the C-05/C-04 read ports, `AuditRepository`, and `EventSink`.

## 2. Workflows

### WF-1 Claim audit pass and findings (US3.2, US3.3, BR1.1–BR1.3)
1. U1 invokes `audit(run_id, event_sink)` while the run is `auditing`. U4 reads `{claims, evidence, links}` through C-05, existing findings/cycles through `AuditRepository`, and emits `auditor_started` (`cycle`, `max_cycles=2`, `state="checking"`, safe summary).
2. For each material claim U4 validates links/evidence provenance, support independence, contradictions, and persisted verification consistency. It creates or reuses deterministic `AuditFinding` rows with issue type, fixed safe `required_evidence`, cycle 0..2, severity material, and open status.
3. Historical open findings are closed `resolved`/`unresolved` against the current pass; current findings drive rework or finalization.

### WF-2 Bounded rework cycles (US3.3, BR1.4)
1. Current audit cycle = number of persisted rework cycles capped at 2. If issues exist and current cycle < 2: close any previous open cycle (`stopped` if any critical issue, else `unresolved`), create/reuse cycle `current_cycle + 1` (1 or 2), emit `auditor_rework` with the current findings, and return `AuditResult(needs_rework=true, outcome_recommendation=stopped_with_limitations if critical else completed_with_limitations)`.
2. U1 transitions `auditing -> reworking`, invokes U3 `reworkFindings`, transitions back to `auditing`; no U4 claim writes occur.
3. On the next audit pass the same rules apply. After cycle 2 exists, no third cycle is requested: the latest open cycle is closed, current-cycle findings are marked `unresolved`, outcome is computed, and `auditor_completed` is emitted.

### WF-3 Outcome recommendation and classification read (US3.4, US3.5, BR2.1–BR2.3)
1. At finalization U4 reads worker capability summaries (both mandatory capabilities need usable evidence), counts distinct traceable sources from evidence rows (valid http/https URL, dedup/independence keys, no provenance_failure marker), and inspects limitations/conflicts and findings.
2. It applies fixed precedence `Failed > missing capability (provider_unavailable/execution) > critical integrity/provenance failure (source_blocked/auditing) > <10 traceable sources (source_blocked/auditing) > non-classifiable gaps (source_blocked/auditing) > report criteria fail (source_blocked/reporting) > Completed > Completed with limitations`.
3. `get_outcome_classification(run_id)` returns `{outcome, classifications, findings}` read-only; classifications never mark an unsupported/conflicting/provenance-failed/inconsistent claim verified (downgraded to unknown/unsupported). U5 uses this to group sections and limitations.

### WF-4 Run-scoped deletion (US4.4, BR3.1)
1. U1's deletion coordinator calls `delete_by_run(run_id)` (C-20).
2. U4 deletes `audit_findings` and `rework_cycles` for that run only, each in its own transaction/savepoint, idempotently. It returns `DeletionResult(unit="U4-EvidenceAuditor", deleted_categories, remaining_categories, complete, error)`; partial failures report the failed category and safe error so U1 returns `deletion_incomplete`, retry continues cleanup and converges, and other runs' rows are untouched.

## 3. Outcome Criteria Table

| Condition (evaluated in order) | Recommendation | Lifecycle / failure metadata |
|---|---|---|
| Technical/runtime failure | `FAILED` | `failed`; safe failure code/stage; retry only planning |
| One/both mandatory capabilities lack usable evidence | `STOPPED_WITH_LIMITATIONS` | `provider_unavailable`, stage `execution` |
| Critical unsupportable claim or provenance/integrity failure | `STOPPED_WITH_LIMITATIONS` | `source_blocked`, stage `auditing` |
| <10 distinct traceable sources | `STOPPED_WITH_LIMITATIONS` | `source_blocked`, stage `auditing` |
| Unresolved gaps not classifiable | `STOPPED_WITH_LIMITATIONS` | `source_blocked`, stage `auditing` |
| Report criteria fail (no composable claims) | `STOPPED_WITH_LIMITATIONS` | `source_blocked`, stage `reporting` |
| Both capabilities, >=10 traceable, no unresolved gaps | `COMPLETED` | `completed` |
| Both capabilities, >=10 traceable, remaining classifiable claims/conflicts/limitations | `COMPLETED_WITH_LIMITATIONS` | `completed_with_limitations`, limitations notice |

## 4. State Machines

### 4.1 Rework cycle
```mermaid
stateDiagram-v2
  [*] --> cycle1_open: audit pass 0 finds issues (request rework)
  cycle1_open --> cycle1_closed: audit pass 1 closes (resolved/unresolved/stopped)
  cycle1_closed --> cycle2_open: issues remain and cycle < 2
  cycle2_open --> cycle2_closed: final audit pass closes (resolved/unresolved/stopped)
  cycle2_closed --> [*]
```

### 4.2 AuditFinding.status
```mermaid
stateDiagram-v2
  [*] --> open: created by current audit pass
  open --> resolved: later pass finds claim no longer has issue
  open --> unresolved: later pass still finds issue or final pass leaves gap
  resolved --> [*]
  unresolved --> [*]
```

## 5. Edge Cases

| Condition | Expected behaviour |
|---|---|
| Verified claim with no supporting link | Critical `unsupported` finding; after cycles stopped with limitations; never verified in read output |
| Verified claim supported only by repeated copies | Non-critical `weak_support` finding; not classifiable |
| Verified claim with contradicting evidence | Critical `conflicting` finding |
| Non-verified claim without basis | Critical unsupported/conflicting; stopped if it remains |
| Estimate/assumption/unknown with stated basis and no support | Classifiable; after cycles -> completed with limitations, retains classification |
| Linked evidence missing/invalid URL/provenance_failure metadata | Critical `provenance_failure` regardless of classification |
| Duplicate dedup keys or untraceable evidence present | Not counted toward >=10 distinct traceable sources |
| Evidence conflict_status or blocked-source limitation remains | Completed with limitations (not Completed) when capabilities/sources pass |
| No claims / report criteria fail | Stopped with limitations at reporting; no completed report |
| Third rework cycle attempted | Repository/schema refuse; audit never requests more than 2 |
| Deletion fails for one category | `complete=false`, failed category remains, other category attempted, retry converges; safe error only |
| Audit/rework technical exception | U1 records `failed`/`internal_error` at auditing; collected evidence preserved; no report/PDF |

## 6. Traceability Handoffs

`traceability.json` covers all 44 acceptance criteria of stories mapped to U4. U4 owns claim-gap findings, bounded rework, classification honesty, outcome criteria/precedence, and run-scoped deletion of findings/cycles. UI presentation of cycle count/reasoning (US3.3 AC3.3.5, US2.1 UI criteria), worker/tool execution (US2.1/US2.3/US3.2), report composition/citations (US3.5), lifecycle/checkpoint/event transport and deletion coordination (US4.1/US4.4), and deterministic AT-01–AT-10 qualification (US4.6) are handed to U1/U3/U5/U6/U7 as marked in `traceability.json`.
