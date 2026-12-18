# Security Requirements - u7-security-qualification

Grounded in `functional-spec.md` (WF-1, WF-2), `rules.md` (BR8.1, BR8.4, BR8.5, BR8.8), `requirements.md` (FR19, NFR1, NFR5, NFR7), `stories.md` (US4.3: AC4.3.1-AC4.3.4), `contract-summary.md` (C-01/S-01, C-10, C-11, C-12, C-22), and `nfr-requirements-questions.md` (Q1 = A). U7 performs integrated security qualification and packaging checks; it does not add authentication or change runtime security behaviour.

## Requirement Summary

U7 proves the integrated system enforces the existing security controls without live credentials: no secrets in CI/tests/templates/tracked files; credentials only from environment/secret store and never logged/returned; uniform bearer authorization; strict input validation; safe read-only public-web tool permissions (blocked unsafe schemes/private targets/redirects); no silent provider fallback or fabricated evidence; and run-scoped repository-port isolation. Any issue found is routed to the owning Unit rather than patched in U7 source.

## Security Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR1.30 | Secret, environment, and packaging hygiene | CI workflows and qualification tests use no provider/application secrets or GitHub secrets expressions; only ephemeral PostgreSQL test credentials and a generated test-only `SBDC_CURSOR_SECRET`. `.env.example` files list names with empty placeholders only (plus reserved `SBDC_WEB_TRANSPORT=unavailable`); `services/research-runtime/.gitignore` ignores `.env`, `.env.*` except `.env.example`, `.venv/`, `__pycache__/`, `coverage/`, `.coverage`; `git check-ignore` passes and no `.env` file is tracked; runtime/CI source contains no hardcoded `sk-`/`AKIA` provider key patterns; no public health/metrics route and no run ID in route paths. | Static qualification tests in `test_security_config_ci_static.py`; CI env hygiene step; manual secret scan recorded in `code-summary.md`. |
| NFR1.31 | Integrated security negative qualification | Every run-scoped endpoint rejects missing/malformed/unknown/foreign/deleted capabilities with uniform 401 `unauthorized_run` and no run data; invalid create payloads (empty idea, missing place -> 422 field `place_required`, unknown field, malformed JSON -> 400, invalid Idempotency-Key -> 400) create no run and echo no raw input/capability/stack trace; logs use allowlisted fields only and contain no capability, cursor, secret, raw input, or traceback; safe tool policy blocks unsafe schemes, userinfo/fragments, non-80/443 ports, localhost/private/link-local/metadata/CGNAT/private-DNS targets, and redirect-to-private before transport; provider unavailability/blocked sources surface explicit limitations/failure with no silent fallback or fabricated evidence. | `test_unauthorized_capabilities_and_negative_validation_are_uniform_and_safe`, `test_safe_tool_permissions_block_*`, AT-10 tests, static source checks, and existing owning-Unit negative suites. |
| NFR1.32 | Run isolation and capability scoping qualification | Concurrent create requests yield exactly one 201 and one 409 `conflict` recovery_action `resume` with one run row (C-01 one-active-run); completed runs expose only their own state/report/evidence/events/plans via their bearer capability; exporting another run's report id returns 404 `not_found`; a claim for run A cannot link evidence from run B through the repository port (verification stays `unsupported`); deleting run A leaves run B accessible and intact. | `test_at05_concurrent_run_creation_and_repository_port_isolation`, `test_deletion_removes_all_run_data_and_revokes_capability_across_restart`, and existing U1 deletion/isolation tests. |

## Observability and Safe Error Requirements (NFR7)

NFR7.30 is defined in `observability-requirements.md`; security verification of log/error redaction is covered there and cross-referenced by NFR1.30/NFR1.31.

## Handoff

- U1/U3 own runtime credential/auth/validation/tooling implementation; U5 owns `SBDC_PDF_ADAPTER_SECRET` and C-10 Vercel endpoint; U6 owns browser-storage/XSS/UI tests for its documented local-history exception. U7 consumes contracts, doubles, and repository ports for qualification only.
- U7 does not modify runtime domain/application source, other Unit design records, `aidlc-state.md`, or git history/remote; any discovered runtime defect is reported to its owning Unit.

## Traceability

- NFR1 -> NFR1.30, NFR1.31, NFR1.32.
- NFR7 -> NFR7.30 (see `observability-requirements.md`).
