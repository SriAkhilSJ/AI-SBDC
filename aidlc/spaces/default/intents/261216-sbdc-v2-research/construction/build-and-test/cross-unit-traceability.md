# Cross-Unit Traceability — AI-SBDC V2

Shared contracts: `inception/contract-design/contract-summary.md` (C-01/S-02 event payloads, C-03/C-05/C-06/C-07/C-08/C-09/C-10/C-13/C-14/C-16/C-17/C-18/C-20/C-21/C-22); `inception/units-generation/unit-of-work.md` and `unit-of-work-story-map.md`.

## Unit coverage summary

| Unit | Kind | Functional design | NFR req/design | Infra design | Code generation | Tests/evidence | Gate |
|---|---|---|---|---|---|---|---|
| U1 `u1-research-skeleton` | service | approved | approved | approved | approved | approved | approved |
| U2 `u2-director-approval` | service | approved | approved | approved | approved | 19 tests pass | approved |
| U3 `u3-research-workers-evidence` | service | approved | approved | approved | approved | 93 tests pass | approved |
| U4 `u4-evidence-auditor` | service | approved | approved | approved | approved | 12 tests pass | approved |
| U5 `u5-reporting-pdf` | service | approved | approved | approved | approved | 30 Python + 20 TS tests pass | approved |
| U6 `u6-research-desk-ui` | ui | approved | approved | approved | approved | 158 frontend tests pass; typecheck clean; bundle 84,414 B gzip | approved |
| U7 `u7-security-qualification` | packaging | approved | approved | approved | approved | 29 qualification tests pass; CI YAML valid | approved |

## Requirement-to-unit map (high level)

- FR1/FR5/FR12–FR22: U1 skeleton + U6 UI + U4/U5 evidence/report flow.
- FR2/FR3/FR4/FR6/FR7/FR8/FR9/FR10/FR11: U1/U2/U3/U4/U5 backend research lifecycle.
- FR13/FR14/FR15/FR16/FR17/FR18/FR19/FR20/FR21/FR22: U3 evidence, U4 audit, U5 report/PDF, U6 UI states, U7 qualification.
- NFR1 security: all units; U6 browser-storage/CSP/XSS; U7 CI/static security tests.
- NFR2 reliability: U1–U5 transactional persistence/restart; U6 reconnect/replay; U7 restart/deletion qualification.
- NFR3 performance: U3/U5/U6 local targets; U7 qualification asserts AT-01..AT-10 deterministic.
- NFR4 scalability: U1 single-host, U3 bounded workers, U5 bounded report/PDF, U6 bundle budget.
- NFR5 testability: U1–U7 deterministic keyless/network-free tests.
- NFR6 accessibility: U6 owns WCAG/keyboard/focus/theme/responsive.
- NFR7 observability: U1–U5 safe allowlisted events/logs; U6 no third-party telemetry; U7 CI/static.
- NFR8 quality gates: U1–U7 coverage floors, typecheck, lint/format, bundle budget, CI.

## Shared contract verification

- C-01/S-02 event payloads: verified in U2 planning events, U3 research/tool/evidence events, U4 auditor events, U5 report section deltas/report_completed.
- C-03 run lifecycle and idempotency: verified across U1/U2/U3/U5.
- C-06 evidence read port: U5 consumes U3 read-only evidence; no U3 table writes from U5.
- C-07 U4 audit interface: U4 reads U3 C-05/C-04 only; max two rework cycles enforced by repository + schema.
- C-08 outcome classification: U4 returns read-only `{outcome, classifications, findings}` and never promotes unsupported claims.
- C-09 report composition: U5 produces exactly four ordered sections with citations/evidence references and limitations notice.
- C-10 PDF export: U5 validates eligibility/ownership and calls V2 endpoint through existing React PDF renderer; 120s timeout; no false success.
- C-16/C-20 deletion ports: U4/U5 delete only owned categories with honest partial failure/retry.
- C-17 U5 entities: Report/ReportSection/PdfExport ownership and cardinality.
- C-18/U6 CTA/status labels and FR22 history statuses: implemented in `u1-shell/src/v2/ResearchDeskUI.tsx` and reducer.
- C-22 U7 packaging/qualification: CI workflow + qualification tests + caveats.

## Quality gate status

- Python full suite: 328 passed, 91.81% line coverage (>=80%).
- U2 tests: 19 passed.
- U3 tests: 93 passed.
- U4 tests: 12 passed.
- U5 tests: 30 Python + 20 TypeScript passed.
- U6 tests: 158 passed (77 V2), typecheck clean, bundle 84,414 B gzip <= 153,600.
- U7 tests: 29 passed with shared PostgreSQL 55432 and env; CI YAML valid.
- TypeScript API: 105 passed, 90.81% lines, typecheck clean.
- Ruff/Black/mypy strict: pass on changed Python files (Black `--fast` due host Python 3.11).
- No test thresholds, configs, or gates weakened; no skipped tests added to make gates pass.
