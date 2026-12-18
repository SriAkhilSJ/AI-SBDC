# NFR Requirements Questions — u4-evidence-auditor

## Context and Scope

- **Unit:** `u4-evidence-auditor` (U4, embedded module in the U1 Python runtime; depends on U3; owns `audit_finding`/`rework_cycle` only).
- **Inputs:** `functional-spec.md`, `rules.md` (BR1.1–BR3.3), `entities.md`, `requirements.md` (NFR1–NFR8), `contract-summary.md` (C-05/C-07/C-08/C-16/C-20), U1/U2/U3 NFR baselines, and `functional-design-questions.md` (Q1–Q2 = A).
- **Purpose:** pin measurable U4 performance, security, scalability, reliability, observability, tech-stack, and quality-gate requirements. Already settled and not re-asked: Python 3.12+ FastAPI/PostgreSQL stack; no new services/caches/queues; psycopg 3 repositories; in-process allowlisted events/logs; no browser storage; ProviderGateway owns external timeout/retry; BDD scenario-first; ≥80% coverage; Ruff/Black/mypy strict; deterministic keyless/network-free tests; no production SLO claims; NFR6 accessibility owned by U6.

## Q1. [architect] What performance, reliability, and bounded-work targets should U4 commit to?

Context: U4 evaluates bounded claims and at most two rework cycles locally; it makes no external calls itself, but must persist findings/cycles durably, enforce max-two-cycle integrity across passes, handle technical failures as FAILED, and own run-scoped deletion with honest retry.

A. Demo-grade local targets (not SLO claims): audit evaluation/finding/cycle/classification handling p95 ≤ 300 ms in the local deterministic PostgreSQL harness excluding provider latency; at most 3 audit passes (cycle 0..2) and 2 rework cycles per run, at most one finding per (claim, cycle, issue_type); RPO 0 for acknowledged findings/cycles persisted before result/events; deterministic finding/cycle IDs reused on re-audit with no duplicates; repository + schema refuse a third cycle; technical audit/rework exceptions propagate to U1 FAILED at auditing while permanent missing-capability yields STOPPED/provider_unavailable; deletion per category in own transaction, honest `complete=false`/remaining/safe error on partial failure, idempotent retry convergence; no uptime/throughput SLO. (Recommended)
B. No local bounds; allow unlimited audit passes and rework cycles; delete best-effort reported complete even on failure.
C. Claim production 99.9% availability/p95 ≤ 50 ms SLOs and add a dedicated telemetry service.
D. Treat all failures as Completed with limitations and hide deletion failures.

[Answer]: A. Local audit evaluation p95 <=300ms excluding provider latency; max 3 audit passes/2 rework cycles and one finding per claim/cycle/issue type; RPO 0 for findings/cycles persisted before result/events; deterministic IDs reused on re-audit; repository+schema refuse third cycle; technical failure -> U1 FAILED at auditing, missing mandatory capability -> STOPPED provider_unavailable; per-category run-scoped deletion with honest partial failure/retry convergence; no production SLO claims.

## Q2. [architect] What security, observability, scalability, quality, and NFR6 scope should U4 NFRs pin?

Context: U4 validates provenance/claim integrity, reads only via U3 ports, emits safe auditor events via U1 EventSink, and has no UI or new infrastructure. Its NFR rows must cover security negative cases, safe observability, bounded storage/deletion, deterministic keyless tests, and existing quality gates.

A. Security: enforce valid traceable provenance/URL/keys and same-run evidence; verified claims need independent support/no contradiction/consistent verification_status; never report unsupported claims verified; >=10 traceable distinct sources only; read-only C-05/C-08 boundaries and no cross-Unit SQL writes; no raw claim text/excerpts/secrets/full run IDs in events/logs/errors; safe deletion error only. Observability: canonical auditor_started/rework/completed payloads via EventSink with allowlisted safe fields and summaries; no new telemetry/config; safe failure metadata through U1. Scalability: bounded findings/cycles, run_id-scoped queries, idempotent run-scoped deletion, single-owner envelope, no throughput/horizontal scaling SLO. Quality: deterministic keyless/network-free unit+BDD tests mapped to rules/ACs covering all issue types, classification, outcomes/precedence, max-two cycles, deletion partial failure/retry; U4 module and package ≥80% line coverage; Ruff/Black/mypy strict; CI + independent Build and Test on Python 3.12+; `u1-shell` 150 KB budget unchanged; NFR6 N/A (owned by U6). (Recommended)
B. Skip provenance/negative security tests, log raw claim text/excerpts for debugging, add paid telemetry SaaS.
C. Allow cross-Unit claim/evidence writes and unbounded finding history; lower coverage/lint thresholds.
D. Assign accessibility/theme responsibility to U4 and add frontend bundle code.

[Answer]: A. Security: provenance/traceability and verification-consistency validation, never-verified classification, >=10 traceable distinct sources, read-only C-05/C-08 boundaries with no cross-Unit SQL, allowlisted safe events/errors with no raw content/secrets/full IDs. Observability: canonical auditor payloads via EventSink, no new telemetry/config, safe failure metadata. Scalability: bounded findings/cycles, run-scoped queries, idempotent deletion, no SLO. Quality: deterministic keyless/network-free tests mapped to rules/ACs, >=80% coverage, Ruff/Black/mypy strict, CI + Build and Test Python 3.12+, u1-shell budget unchanged, NFR6 N/A owned by U6.

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
