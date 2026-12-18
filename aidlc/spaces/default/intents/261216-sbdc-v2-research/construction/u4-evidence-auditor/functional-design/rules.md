# Business Rules — u4-evidence-auditor

Grounded in `unit-of-work.md` (U4 definition), `unit-of-work-story-map.md`, `stories.md` (US2.1, US2.3, US3.2, US3.3, US3.4, US3.5, US4.1, US4.4, US4.6), `requirements.md` (FR8–FR10, FR16, FR20, FR22, NFR1–NFR8), `components.md`, `contract-summary.md` (C-05, C-07, C-08, C-16, C-20), and the U1/U2/U3 design baselines. This file is the decision-logic source of truth for U4 and is confirmed by the consolidated summary decision (Q1–Q2 = A).

```yaml
rules:
  - id: BR1.1
    statement: The Evidence Auditor validates every material claim against EvidenceRegistry evidence and raises a finding when support or provenance is missing, weak, conflicting, or inconsistent.
    category: validation
    applies_to: EvidenceAuditor.audit, _evaluate_claim, AuditFinding
    trigger: An audit pass runs for a run in auditing with claims read through C-05.
    logic: >-
      For each claim, read its links and the run's evidence map. Any linked evidence that is missing from
      the run, has an invalid http/https URL, lacks dedup/independence keys, or carries a provenance_failure
      marker is a critical provenance_failure finding. A verified claim with no supports is a critical
      unsupported finding; with contradicting evidence is a critical conflicting finding; with only
      corroborating-copy supports is a non-critical weak_support finding; with independent support but a
      persisted verification_status other than verified is a critical unsupported finding. A non-verified
      claim with no supports or a conflict raises unsupported/conflicting; it is classifiable only when
      classification is estimate/assumption/unknown, verification_status is not verified, text is non-empty,
      and text states a basis (otherwise critical). Every finding carries a fixed safe required_evidence gap.
    violation_behavior: Never pass a claim with one of these conditions without a finding; never create claims or evidence rows; never suppress critical provenance failures.
    source: [FR8, FR9, FR10]

  - id: BR1.2
    statement: Unsupported claims are never labelled verified; remaining unsupported claims must be classified as estimate, assumption, or unknown with a stated basis or the run must stop with limitations.
    category: policy
    applies_to: ClaimClassification read output, is_classifiable_unsupported, outcome criteria
    trigger: Audit classification read or outcome recommendation evaluates a claim that lacks valid support or has a conflict.
    logic: >-
      Only a claim with classification=verified, verification_status=verified, at least one independent
      supports link, no contradicts link, and valid evidence provenance may be reported as verified. Any
      verified claim with an unresolved issue or inconsistent verification_status is reported as unknown with
      verification_status=unsupported; a non-verified classification is never reported with
      verification_status=verified. Remaining classifiable claims keep estimate/assumption/unknown and must
      state a basis; non-classifiable remaining gaps force STOPPED_WITH_LIMITATIONS. No unsupported claim is
      ever promoted or persisted as verified by U4.
    violation_behavior: Refuse to present an unsupported/conflicting/provenance-failed claim as verified in AuditResult or OutcomeClassification; return stopped outcome when gaps are not safely classifiable.
    source: [FR9, FR10, FR11]

  - id: BR1.3
    statement: Each material gap is persisted as a deterministic AuditFinding with issue type, required evidence, cycle, and status lifecycle.
    category: constraint
    applies_to: AuditFinding, AuditRepository.create_finding/update_finding_status
    trigger: An audit pass identifies one or more claim issues.
    logic: >-
      For each claim issue create or reuse one AuditFinding with deterministic finding_id = stable_id(
      "af", run_id, claim_id, current_cycle, issue_type), cycle=current_cycle (0..2), severity=material,
      status=open, required_evidence describing the specific evidence needed, and created_at from the
      runtime clock. Existing findings for the same deterministic ID are reused (no duplicates on re-audit).
      On later passes, historical open findings with cycle < current_cycle are closed resolved when the claim
      no longer has an issue or unresolved when it still does. On a final pass, current-cycle open findings
      are marked unresolved. Findings are durable before the audit result/events are emitted.
    violation_behavior: Never create duplicate findings for the same (run, claim, cycle, issue_type); never emit findings that were not persisted; never use unbounded/raw claim text in required_evidence.
    source: [FR9, FR16]

  - id: BR1.4
    statement: Bounded rework is limited to a maximum of two persisted ReworkCycle rows (1 and 2); the Auditor never requests a third cycle.
    category: constraint
    applies_to: EvidenceAuditor.audit, AuditRepository.create_rework_cycle, ReworkCycle
    trigger: An audit pass finds material issues and considers requesting rework.
    logic: >-
      Compute current audit cycle from persisted rework cycles capped at 2 (0 initially, 1 after the first
      cycle exists, 2 after the second). Request rework only when issues exist and current_cycle < 2. When
      requesting, complete any previous open cycle with outcome stopped if any issue is critical else
      unresolved, then create the next cycle_number (1 or 2) with deterministic rework_id and null
      completion; reuse an existing cycle with that number rather than duplicating. At current_cycle >= 2
      never create a third cycle; close the latest open cycle with outcome stopped/unresolved/resolved and
      finalize the outcome. AuditRepository refuses cycle_number outside 1..2 and the SQL CHECK reinforces
      the bound. Each requested cycle emits one bounded auditor_rework event carrying the findings.
    violation_behavior: Refuse any third cycle at code, repository, and schema levels; never leave the run in an unbounded audit-rework loop.
    source: [FR9, FR10, FR22]

  - id: BR2.1
    statement: U4 recommends one of the four terminal outcomes using fixed precedence over observable evidence, capability, limitation, and technical-failure criteria.
    category: decision
    applies_to: OutcomeCriteria, evaluate_outcome_criteria, decide_outcome, AuditResult.decision
    trigger: Outcome recommendation is computed from audit results or technical failure handling.
    logic: >-
      Evaluate in fixed order: (1) technical/runtime failure -> FAILED (failure_code safe, failure_stage
      allowlisted, retry_allowed only for planning); (2) one or both mandatory capabilities without usable
      evidence (including permanent provider outage) -> STOPPED_WITH_LIMITATIONS with provider_unavailable
      at execution; (3) critical unsupportable claim or provenance/integrity failure -> STOPPED_WITH_LIMITATIONS
      with source_blocked at auditing; (4) fewer than 10 distinct traceable sources -> STOPPED_WITH_LIMITATIONS
      source_blocked at auditing; (5) unresolved material gaps that are not all classifiable ->
      STOPPED_WITH_LIMITATIONS source_blocked at auditing; (6) report criteria fail (no claims/composable
      report) -> STOPPED_WITH_LIMITATIONS source_blocked at reporting; (7) no unresolved material gaps ->
      COMPLETED; (8) remaining classifiable unsupported gaps, conflicts, or limitations -> 
      COMPLETED_WITH_LIMITATIONS with the limitations notice. A stopped or failed run is never recommended
      completed; a completed outcome is never recommended while a critical integrity failure remains.
    violation_behavior: Never reorder precedence or hide a critical failure in COMPLETED/COMPLETED_WITH_LIMITATIONS; never label stopped/failed as completed.
    source: [FR10, FR22]

  - id: BR2.2
    statement: The >=10 distinct traceable sources criterion counts only distinct dedup keys backed by valid traceable provenance, and remaining conflicts or limitations are material gaps.
    category: decision
    applies_to: traceable_distinct_source_count, _compute_recommendation, evidence summary
    trigger: An audit outcome recommendation counts sources and limitations.
    logic: >-
      Compute distinct traceable sources from the run's EvidenceRecord rows read via C-05: count unique
      non-empty dedup keys only for records whose source_url is valid http/https with a host, whose
      dedup_key and independence_key are present, and whose metadata does not mark provenance_failure.
      Untraceable, corrupted-provenance, duplicate-key, and non-traceable rows never count toward the
      minimum of 10. Any evidence with conflict_status other than none or any explicit limitation text from
      the evidence summary is an unresolved material gap; when both mandatory capabilities are usable, at
      least 10 traceable sources exist, and all remaining issues are classifiable, the recommendation is
      COMPLETED_WITH_LIMITATIONS, never plain COMPLETED.
    violation_behavior: Never count untraceable/duplicate rows toward 10; never return COMPLETED when conflicts or explicit limitations remain.
    source: [FR8, FR10]

  - id: BR2.3
    statement: The C-08 outcome/classification read interface is read-only and returns the computed outcome, never-verified classifications, and persisted findings for U5.
    category: interface
    applies_to: EvidenceAuditor.get_outcome_classification
    trigger: U5 or an inspection caller reads outcome/classification data for a run.
    logic: >-
      Read claims, evidence, and links through C-05 and findings through AuditRepository. Evaluate claim
      issues and compute the outcome via BR2.1/BR2.2. Build ClaimClassification entries with claim_id, text,
      classification, verification_status, evidence_ids, and finding_ids such that BR1.2 never presents an
      unsupported claim as verified. Return {outcome, classifications, findings} without mutating any row or
      emitting events, and without writing report or other Unit tables.
    violation_behavior: Never mutate state in this read; never return verified for an unsupported claim; never fabricate evidence IDs or findings.
    source: [FR9, FR10, FR11]

  - id: BR3.1
    statement: U4 owns run-scoped deletion of only its AuditFinding and ReworkCycle rows through AuditRepository, reporting partial failure honestly and remaining retryable.
    category: constraint
    applies_to: EvidenceAuditor.delete_by_run, AuditRepository.delete_findings/delete_rework_cycles
    trigger: U1 deletion coordinator or retention cleanup invokes U4's deleteByRun(run_id) port (C-20).
    logic: >-
      Delete U4 rows for the given run in categories audit_findings and rework_cycles, each in its own
      transaction/savepoint, idempotently treating missing rows as success. Return DeletionResult with
      unit="U4-EvidenceAuditor", deleted_categories listing only categories actually deleted,
      remaining_categories listing failed categories, complete=true only when no category remains, and a
      safe error string (no raw SQL/exception text/run IDs) when incomplete. A failed category must not block
      attempting the other category; retry continues cleanup of remaining rows and converges; U4 never
      deletes or reports other Units' categories.
    violation_behavior: Never report complete=true while a category failed; never delete other Units' rows; never leak exception details in error.
    source: [FR20, FR16]

  - id: BR3.2
    statement: Audit findings, rework cycles, and Auditor events are durable and use safe canonical payloads; audit/rework technical failures end as FAILED.
    category: constraint
    applies_to: AuditRepository, EventSink auditor events, orchestrator failure boundary
    trigger: An audit pass starts, requests rework, or completes; deletion or audit persistence runs.
    logic: >-
      Persist findings and cycles in PostgreSQL through AuditRepository before returning AuditResult or
      emitting completion events; emit auditor_started (checking), auditor_rework (rework, findings), and
      auditor_completed (resolved/stopped) through U1 EventSink using auditor_payload fields cycle,
      max_cycles=2, state, summary, and findings[{finding_id, claim_id, issue_type, required_evidence}]
      only (no raw claim text, excerpts, prompts, secrets, or run capability). A technical exception during
      audit or rework is caught by U1 orchestrator and recorded as terminal FAILED with safe internal_error/
      auditing (or allowlisted provider error) and no report/PDF, preserving collected evidence.
    violation_behavior: Never emit unpersisted findings/cycles; never include raw content/secrets/full run IDs in U4 payloads or safe errors; never disguise a technical failure as stopped/completed.
    source: [FR10, FR16, FR22, NFR7]

  - id: BR3.3
    statement: U4 is an embedded read/audit module that reads only through U3 EvidenceReadPort and writes only its own tables and U1 EventSink.
    category: boundary
    applies_to: EvidenceAuditor, AuditRepository
    trigger: Any U4 audit, classification read, or deletion operation.
    logic: >-
      Read claims, links, evidence, worker summaries, and evidence summaries only through C-05/C-04 read
      methods; read/write findings and cycles only through AuditRepository (C-16); emit events only via
      EventSink; perform no direct SQL against U1/U2/U3/U5 tables and no report/PDF/UI work. Deletion goes
      through the C-20 port invoked by U1. No new HTTP route, process, network call, secret, or dependency.
    violation_behavior: Refuse cross-Unit direct writes; keep all SQL for audit_finding/rework_cycle inside AuditRepository.
    source: [unit-of-work U4 boundaries, contract C-05/C-07/C-08/C-16/C-20]
```

## Rule Summary

| Rule | Summary |
|---|---|
| BR1.1 | Validate every material claim against evidence/provenance; raise unsupported/weak/conflicting/provenance findings with required evidence |
| BR1.2 | Never label unsupported claims verified; classifiable estimate/assumption/unknown with basis or stop with limitations |
| BR1.3 | Deterministic `AuditFinding` per gap with cycle/status lifecycle; persisted before result/events |
| BR1.4 | Maximum two persisted rework cycles (1, 2); third refused; bounded events |
| BR2.1 | Fixed outcome precedence: Failed > mandatory capability > critical integrity > <10 traceable sources > non-classifiable gaps > report criteria > Completed > Completed with limitations |
| BR2.2 | >=10 distinct traceable sources only (valid provenance/dedup); conflicts/limitations keep CWL |
| BR2.3 | Read-only C-08 outcome/classification interface with never-verified classifications |
| BR3.1 | Run-scoped U4 deletion via port, honest partial failure and retry |
| BR3.2 | Durable safe events and technical failure -> FAILED; no raw content/secrets |
| BR3.3 | Read via C-05, write only U4 tables/EventSink; no cross-Unit SQL |
