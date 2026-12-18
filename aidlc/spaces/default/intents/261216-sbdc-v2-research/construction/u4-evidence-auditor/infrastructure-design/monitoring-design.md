# Monitoring Design — u4-evidence-auditor

Grounded in U4 `nfr-design/observability-design.md`, `reliability-design.md`, U4 NFR requirements (NFR7.14–NFR7.15, NFR1.19, NFR2.16–NFR2.18), U1 monitoring baseline, and `infrastructure-design-questions.md` (Q1 = A).

## Monitoring Approach

U4 adds no independent monitoring stack, external telemetry, dashboards, alerting vendor, or new metrics configuration. Monitoring relies on:
- **Canonical auditor events via U1 EventSink**: `auditor_started` (`cycle`, `max_cycles=2`, `state=checking`, safe summary), `auditor_rework` (`cycle`, `max_cycles=2`, `state=rework`, findings with `finding_id`/`claim_id`/`issue_type`/`required_evidence`), `auditor_completed` (`cycle`, `max_cycles=2`, `state=resolved|stopped`, findings) persisted in ordered `RunEvent`s by U1 and streamable/replayable to U6.
- **U1 lifecycle/outcome logs and metrics**: U1 orchestrator records state transitions auditing/reworking and terminal outcome/error codes with allowlisted fields; U4 contributes no raw claim text, evidence excerpts, prompts, secrets, stack traces, internal paths, or full run capabilities.
- **Durable U4 rows**: `audit_finding` and `rework_cycle` rows are queryable by `run_id` for diagnostics/inspection through U4 read methods and U1 run state; cycle counts are bounded to 1..2 and findings to cycles 0..2.

## Health, Error, and Deletion Signals

| Signal | Source | Operator interpretation |
|---|---|---|
| Audit cycle count / max_cycles | `auditor_*` event payloads and `/runs/state` auditor view (U1) | Cycle never exceeds 2; a third cycle is a defect refused by repository/schema. |
| Finding issue types and statuses | `audit_finding` rows via `list_findings`; event findings | Distinguish unsupported/weak_support/conflicting/provenance_failure; current-cycle unresolved findings signal stopped/limitations outcome. |
| Outcome recommendation and failure metadata | U1 terminal events/state (`outcome`, `failure_code`, `failure_stage`) | `provider_unavailable`/execution = missing mandatory capability; `source_blocked`/auditing = descriptor/integrity/source gaps; `internal_error`/auditing = technical failure -> FAILED. |
| Deletion result | `DeletionResult` returned to U1 deletion coordinator; U1 `deletion_incomplete` error with `remaining_categories` | `audit_findings`/`rework_cycles` remaining means U4 retry needed; fixed safe error only, no stack trace. |

## No New Alerts/SLOs

No uptime, availability, throughput, or paging SLO is promised for the single-owner MVP. Logs/events use existing U1 safe allowlisted shapes; Build and Test/CI verify event payload shapes, redaction sentinels, and deletion behavior deterministically. Local operators inspect structured stdout logs and PostgreSQL rows; no new monitoring service or credentials are required.

## Traceability

- Supports NFR7.14, NFR7.15, NFR1.19, NFR2.16–NFR2.18, NFR4.26; reuses U1 monitoring baseline.
