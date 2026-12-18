# Observability Requirements — u4-evidence-auditor

Grounded in `functional-spec.md`, `rules.md` (BR1.3, BR3.2), `requirements.md` (NFR7, FR13, FR14), `contract-summary.md` (C-01/S-02 event payloads, C-07, C-16/C-20), and answered `nfr-requirements-questions.md` (Q1–Q2 = A).

## Observability Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR7.14 | Structured allowlisted U4 events and logs | U4 emits only canonical `auditor_started` (`state=checking`), `auditor_rework` (`state=rework`, bounded findings), and `auditor_completed` (`state=resolved|stopped`) payloads via U1 EventSink with fields `cycle`, `max_cycles=2`, `state`, safe `summary`, and findings `[{finding_id, claim_id, issue_type, required_evidence}]`. No raw claim text, evidence excerpts, prompts/completions, credentials, stack traces, internal paths, or full run capabilities appear in payloads/summaries/errors; U4 adds no external telemetry/config. | Event payload assertions in BDD tests; `auditor_payload` unit/review checks assert allowlisted fields; sentinel/redaction review; no new env/config/telemetry dependency. |
| NFR7.15 | Safe error and deletion transparency | Partial/failed U4 deletion returns fixed safe error text, explicit `complete=false` and remaining categories, never false success; technical audit/rework failures propagate to U1 which records plain-language safe failure metadata. No raw exception string, SQL, path, or run ID is returned; recovery is retry via U1 deletion retry or safe new-research flow per FR10/FR22. | Deletion partial-failure tests assert sentinel exception text absent from `DeletionResult.error`; audit technical-failure BDD asserts safe failure envelope/evidence preserved/no report/PDF and no sentinel leak. |

## Traceability

- NFR7 → NFR7.14, NFR7.15.
