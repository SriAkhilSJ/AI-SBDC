# Security Design — u4-evidence-auditor

Grounded in `functional-spec.md`, `rules.md` (BR1.1–BR2.3, BR3.2–BR3.3), `nfr-requirements/security-requirements.md` (NFR1.18, NFR1.19), `contract-summary.md` (C-05/C-07/C-08/C-16/C-20), `nfr-design-questions.md` (Q1 = A), and `app/adapters/u4_skeleton.py`.

## Evidence Provenance and Claim-Integrity Validation

`_evaluate_claim` treats any linked evidence missing from the same-run evidence map, with non-http/https or hostless URL, missing dedup/independence key, or `metadata.provenance_failure=true` as a critical `provenance_failure` finding regardless of claim classification. A verified claim requires at least one `supports` link assessed `independent`, zero `contradicts` links, and persisted `verification_status=verified`; zero support is critical unsupported, only corroborating copies is non-critical `weak_support`, contradiction is critical conflicting, and inconsistent verification_status is critical unsupported. Non-verified claims are classifiable only as estimate/assumption/unknown with non-verified status and a stated basis; otherwise critical.

`traceable_distinct_source_count` counts unique non-empty `dedup_key` values only for records passing `_provenance_ok` (valid URL + keys + no provenance_failure), so untraceable/duplicate rows never satisfy the >=10-source criterion. `_build_classifications` never reports a verified claim as verified unless it has no issue and `verification_status=verified`; unresolved verified claims are downgraded to `unknown`/`unsupported`, and non-verified classifications are never given `verified` status.

## Read-Only Boundaries and Cross-Run Isolation

U4 reads claims/links/evidence/summaries only through C-05/C-04 methods and writes only `audit_finding`/`rework_cycle` through `AuditRepository`; no cross-Unit SQL writes exist. All queries and deletes are `run_id`-scoped; another run's findings/cycles/evidence cannot be read or deleted. Deletion uses the C-20 port invoked by U1.

## Safe Events, Errors, and Redaction

Canonical auditor payloads built by `auditor_payload` expose only `cycle`, `max_cycles`, `state`, safe `summary`, and findings `{finding_id, claim_id, issue_type, required_evidence}` with fixed safe required-evidence strings. No raw claim text (only claim ID), evidence excerpts, prompts/completions, credentials, stack traces, internal paths, or full run capabilities are emitted. `delete_by_run` returns fixed safe error text and never surfaces exception messages; technical audit/rework exceptions propagate to U1's safe failure envelope. No browser storage, no new secret/config/env var, no new endpoint.

## Security Negative Test Design

Unit/BDD tests cover missing/invalid/provenance-failed linked evidence, corroborating-copy support, conflicting verified vs classified claims, verification-status mismatch, never-verified classification output, untraceable/duplicate source counting, run-scoped deletion isolation, deletion sentinel redaction, and audit technical-failure safety (evidence preserved, no sentinel leak). Seeded sentinels assert absence from events, errors, and responses.

## Traceability

- Implements NFR1.18, NFR1.19 and direct support for NFR3.11/NFR5.12 test coverage.
