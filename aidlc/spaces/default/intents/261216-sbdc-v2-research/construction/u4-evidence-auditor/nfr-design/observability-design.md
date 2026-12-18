# Observability Design — u4-evidence-auditor

Grounded in `functional-spec.md`, `rules.md` (BR1.3, BR3.2), `nfr-requirements/observability-requirements.md` (NFR7.14, NFR7.15), `nfr-requirements/security-requirements.md` (NFR1.19), `contract-summary.md` (C-01/S-02, C-07, C-16/C-20), and `nfr-design-questions.md` (Q1 = A).

## Canonical Auditor Event Stream

U4 emits through U1 `EventSink` only, using `app.domain.payloads.auditor_payload`:

- `auditor_started`: `{cycle, max_cycles: 2, state: "checking", summary}` emitted before evaluation.
- `auditor_rework`: `{cycle: new_cycle_number, max_cycles: 2, state: "rework", summary, findings: [{finding_id, claim_id, issue_type, required_evidence}]}` emitted once per bounded rework request after cycle persistence.
- `auditor_completed`: `{cycle, max_cycles: 2, state: "resolved"|"stopped", summary, findings}` emitted on finalization after findings/cycle updates.

Payloads contain fixed safe summaries and IDs/issue types/fixed required-evidence text only; never raw claim text, evidence excerpts, prompts/completions, credentials, stack traces, internal paths, or full run capability. U4 writes no RunEvent rows directly and adds no new event types or fields.

## Structured Allowlisted Logging and No New Telemetry

U4 reuses U1 `SafeLogger`/error helpers/MetricsRegistry patterns where the orchestrator logs transitions/outcomes; U4 itself adds no new log fields, env vars, secrets, dashboards, alerts, or telemetry vendor. Deletion and audit failures return/propagate safe messages (no raw exception details); orchestrator logs allowlisted outcome/error codes only. Observability assertions rely on event payloads and safe error envelopes in deterministic tests.

## Safe Failure and Deletion Transparency

Technical exceptions in `audit()`/rework propagate to U1 `_fail_run` which records terminal FAILED (`internal_error` or allowlisted provider code, stage auditing) and a safe reason, preserving safely persisted evidence and generating no report/PDF. Deletion returns `complete=false`, failed category in `remaining_categories`, and fixed safe error text, never false success; U1 maps this to `deletion_incomplete` retryable with `remaining_categories`, and retry converges.

## Traceability

- Implements NFR7.14, NFR7.15 and supports NFR1.19; observed through existing U1 EventSink/error contract only.
