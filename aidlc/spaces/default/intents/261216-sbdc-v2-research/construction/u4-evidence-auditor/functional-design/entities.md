# Entities — u4-evidence-auditor

Grounded in `unit-of-work.md` (U4 definition), `unit-of-work-story-map.md` (U4 rows: US2.1, US2.3, US3.2, US3.3, US3.4, US3.5, US4.1, US4.4, US4.6), `stories.md` acceptance criteria, `requirements.md` (FR8–FR10, FR16, FR20, FR22, NFR1–NFR8), `components.md`, `contract-summary.md` (C-05, C-07, C-08, C-16, C-20, DeletionResult, AuditResult/ClaimClassification), the U1/U2/U3 design baselines, and the answered `functional-design-questions.md` (Q1–Q2 = A).

This file is the data-shape source of truth for `u4-evidence-auditor` and is confirmed by the consolidated summary decision (Q1–Q2 = A). U4 owns exactly two Domain Design entities: `AuditFinding` and `ReworkCycle` (C-16). U4 reads `EvidenceRecord`, `Claim`, and `ClaimEvidenceLink` only through U3's `EvidenceReadPort` (C-05) and never writes them; U4 writes no other Unit's tables.

```yaml
entities:
  AuditFinding:
    owner: U4 EvidenceAuditor
    kind: domain
    description: One material evidence gap raised by the Evidence Auditor for a claim in an audit cycle, with the specific required evidence to address it.
    attributes:
      - name: finding_id
        type: string
        required: true
        unique: true
        constraints:
          - Deterministic server-generated ID from (run_id, claim_id, cycle, issue_type); never a run capability.
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
        constraints: ["Scoped to one run; unreadable and undeletable across runs (BR3.1, AC4.1.3)."]
      - name: claim_id
        type: reference
        required: true
        references: Claim.claim_id
        constraints: ["References the audited material claim; U4 never writes the Claim row (BR3.3)."]
      - name: cycle
        type: integer
        required: true
        min: 0
        max: 2
        constraints:
          - Audit pass index: 0 for the initial audit, 1 after rework cycle 1, 2 after rework cycle 2.
          - Bounded 0..2 by schema CHECK and code; no finding exists for a third rework cycle (BR1.4).
      - name: issue_type
        type: string
        required: true
        allowed_values: [unsupported, weak_support, conflicting, provenance_failure]
        constraints:
          - "unsupported: verified claim without support or a non-verified claim without stated basis; conflicting: verified claim with contradicting evidence or non-classifiable conflict; weak_support: verified claim supported only by corroborating copies; provenance_failure: linked/missing evidence fails traceable provenance (BR1.1)."
      - name: severity
        type: string
        required: true
        default: material
        constraints: ["Always material in the MVP."]
      - name: required_evidence
        type: string
        required: true
        min: 1
        max: 300
        constraints: ["Fixed safe plain-language description of the evidence needed; never raw excerpts, secrets, or provider output (BR1.3, BR3.2)."]
      - name: status
        type: string
        required: true
        default: open
        allowed_values: [open, resolved, unresolved]
        constraints:
          - New findings are created open.
          - A later audit pass closes historical open findings resolved when the claim no longer has an issue, or unresolved when it still has one.
          - Current-cycle findings are marked unresolved on a final pass when no rework cycle remains (BR1.3, BR1.4).
      - name: created_at
        type: datetime
        required: true
        constraints: ["UTC timestamp from the injected runtime clock."]
    constraints:
      - Unique deterministic finding_id; at most one finding per (run_id, claim_id, cycle, issue_type); findings are reused by deterministic ID on idempotent re-audit.
      - Findings exist only for cycles 0..2 and are persisted before audit result/events are emitted (BR3.2, NFR2.16).
      - Deleted only through U4's AuditRepository.deleteByRun port in category audit_findings (BR3.1, C-20).
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
      - target: Claim
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Read-only reference to the U3-owned audited claim.
      - target: ReworkCycle
        direction: outgoing
        cardinality: "0..* -> 0..1"
        description: A finding raised before the rework limit triggers at most one bounded rework cycle.

  ReworkCycle:
    owner: U4 EvidenceAuditor
    kind: domain
    description: One bounded Auditor-requested rework cycle for a run, numbered 1 or 2, with start/completion timestamps and outcome.
    attributes:
      - name: rework_id
        type: string
        required: true
        unique: true
        constraints: ["Deterministic server-generated ID from (run_id, cycle_number)."]
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
        constraints: ["Scoped to one run; unique (run_id, cycle_number)."]
      - name: cycle_number
        type: integer
        required: true
        min: 1
        max: 2
        constraints:
          - Maximum two rework cycles per run; cycle_number 3 is refused by AuditRepository and the schema CHECK (BR1.4, C-16, AC3.3.3).
      - name: started_at
        type: datetime
        required: true
        constraints: ["UTC timestamp when the cycle is created by the audit pass requesting rework."]
      - name: completed_at
        type: datetime
        required: false
        constraints: ["Null while the cycle is open; set when the next audit pass or final audit pass closes it."]
      - name: outcome
        type: string
        required: false
        allowed_values: [resolved, unresolved, stopped]
        constraints:
          - stopped when the audit pass closing the cycle has any critical finding; unresolved when only non-critical findings remain; resolved when no material findings remain.
    constraints:
      - Unique (run_id, cycle_number); cycle_number in 1..2; no third cycle is persisted.
      - At most one open cycle per run in normal orchestration; the next audit pass closes the previous open cycle with its outcome.
      - Deleted only through U4's AuditRepository.deleteByRun port in category rework_cycles (BR3.1, C-20).
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..2"

contract_extensions: {}

referenced_other_unit_entities:
  - name: EvidenceRecord, Claim, ClaimEvidenceLink
    owner: U3
    usage: Read-only through U3 EvidenceReadPort (getClaimsWithEvidence, getEvidenceSummary, readWorkerSummary); U4 never writes these rows and relies on U3 for provenance URL/key validity, dedup/independence assessment, conflicts, and claim verification_status.
  - name: ResearchRun, RunEvent
    owner: U1
    usage: U4 emits auditor_started/auditor_rework/auditor_completed through U1 EventSink only; U1 owns lifecycle transitions auditing/reworking and the technical-failure FAILED path.
  - name: Report, ReportSection
    owner: U5
    usage: U5 consumes C-08 outcome/classification read data; U4 composes no report content.
```

## Human-Readable Entity Summary

| Entity | Owner | Purpose | Key Constraints |
|---|---|---|---|
| `AuditFinding` | U4 | One material evidence gap with required evidence | Deterministic ID; cycle 0–2; issue types unsupported/weak_support/conflicting/provenance_failure; status open→resolved/unresolved; material severity |
| `ReworkCycle` | U4 | One bounded rework cycle (1 or 2) | Unique `(run_id, cycle_number)`; max two cycles; outcome stopped/unresolved/resolved; refused third cycle |

## Key Structural Invariants

- **Single owner and boundary:** U4 owns only `audit_finding` and `rework_cycle`, written only through `AuditRepository` (C-16). Evidence/claims are read via C-05; `RunEvent` writes go through U1 `EventSink`; no cross-Unit table writes.
- **Bounded rework:** Findings carry cycle 0..2 and cycles are numbered 1..2; both repository validation and SQL CHECK constraints refuse a third cycle. The auditor never loops unboundedly.
- **Honest classification:** U4 read classifications never present an unsupported, conflicting, weakly supported, provenance-failed, or inconsistent claim as `verified`; unsupported verified claims are reported as `unknown`/`unsupported` while findings remain unresolved.
- **Deletion contract:** `AuditRepository.deleteByRun(run_id)` / `EvidenceAuditor.delete_by_run(run_id)` delete only U4 rows per category idempotently and return shared `DeletionResult(unit="U4-EvidenceAuditor", ...)`; partial failure reports `complete=false` with the failed category remaining and a safe error, retryable without affecting other Units.
