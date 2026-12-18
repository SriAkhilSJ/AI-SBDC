# NFR Design Questions — u4-evidence-auditor

## Context and Scope

- **Unit:** `u4-evidence-auditor` (U4, embedded module in the U1 Python runtime; depends on U3; owns `audit_finding`/`rework_cycle` only).
- **Inputs:** U4 NFR requirements (`performance-requirements.md` NFR4.24–25, `security-requirements.md` NFR1.18–19, `scalability-requirements.md` NFR4.26, `reliability-requirements.md` NFR2.16–18/NFR3.11/NFR5.11–12/NFR8.17–20, `observability-requirements.md` NFR7.14–15, `tech-stack-decisions.md`), `functional-spec.md`/`rules.md`/`entities.md`, `contract-summary.md` (C-05/C-07/C-08/C-16/C-20), and U1/U2/U3 NFR design baselines.
- **Purpose:** choose concrete design patterns for audit evaluation, provenance/classification integrity, durable findings/cycles, bounded cycles, outcome precedence, safe events, and run-scoped deletion. Already settled and not re-asked: embedded in U1 process with no new infrastructure; psycopg 3 repositories; existing U4 tables/CHECK constraints; in-process canonical events + allowlisted logs; no browser storage; U6 owns UI/NFR6; ≥80% coverage, BDD scenario-first, Ruff/Black/mypy strict.
- **Open design point:** how U4 enforces provenance/classification honesty, bounded cycles, outcome precedence, and deletion honesty within the existing ports.

## Q1. [architect] Which design patterns should U4 use for evaluation, classification, durable cycles, safe events, and deletion?

Context: U4 is deterministic application logic over U3 evidence/claims. It must persist findings/cycles durably, never request a third cycle, evaluate fixed outcome criteria honestly, never promote unsupported claims to verified, emit canonical safe auditor events, and delete only its own run-scoped rows with honest partial failure/retry.

A. Pure/deterministic U4 helpers over C-05 read data: `_evaluate_claim` validates same-run evidence provenance and support independence/conflicts/verification consistency; `traceable_distinct_source_count` counts only valid-provenance distinct dedup keys; `_build_classifications` downgrades any unsupported/inconsistent verified claim to unknown/unsupported and never reports non-verified claims as verified; `OutcomeCriteria`/`evaluate_outcome_criteria` delegate to fixed `decide_outcome` precedence (technical failure -> FAILED, missing capability -> STOPPED provider_unavailable, critical/provenance -> STOPPED source_blocked, <10 traceable -> STOPPED, non-classifiable gaps -> STOPPED, report criteria -> STOPPED reporting, no gaps -> COMPLETED, remaining classifiable gaps/conflicts/limitations -> COMPLETED_WITH_LIMITATIONS). `AuditRepository` persists deterministic `AuditFinding` rows (reused by ID) and `ReworkCycle` 1..2 only (repository + existing SQL CHECK refuse third); audit closes prior open cycle with stopped/unresolved and emits canonical `auditor_started`/`auditor_rework`/`auditor_completed` via U1 EventSink after persistence. `delete_by_run` deletes only `audit_findings` then `rework_cycles` per-category transaction idempotently, returning honest `DeletionResult(unit="U4-EvidenceAuditor", ...)` with safe error and retry convergence; technical exceptions propagate to U1 FAILED at auditing. (Recommended)
B. Add a new U4 service/database/queue and duplicate evidence storage; use a third rework cycle when needed.
C. Keep audit state in memory, write claims/events directly from U4 SQL, report deletion complete even on failure.
D. Let U5 decide outcomes/classifications and skip provenance validation.

[Answer]: A. Pure deterministic U4 helpers validate provenance/support/conflict/verification consistency, count only traceable distinct sources, never report unsupported claims verified, and apply fixed outcome precedence via OutcomeCriteria/decide_outcome; AuditRepository persists deterministic findings and max-two cycles backed by repository+schema CHECK; canonical safe auditor events emitted via U1 EventSink after persistence; per-category idempotent run-scoped delete_by_run returns honest DeletionResult with safe error/retry; technical exceptions propagate to U1 FAILED at auditing; no new infrastructure, cache, cross-Unit SQL, or duplicate storage.

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
