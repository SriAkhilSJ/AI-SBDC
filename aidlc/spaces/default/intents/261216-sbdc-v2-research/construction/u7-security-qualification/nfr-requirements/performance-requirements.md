# Performance Requirements - u7-security-qualification

Grounded in `functional-spec.md` (WF-1 through WF-4), `requirements.md` (NFR4, NFR5, NFR8), `contract-summary.md` (C-22), and `nfr-requirements-questions.md` (Q1 = A). U7 adds no product request path and claims no uptime/throughput SLA; its performance obligation is bounded deterministic qualification execution and honest reporting of existing runtime measurements.

## Requirement Summary

U7 qualification runs the real deterministic runtime/PostgreSQL suite within CI timeout budgets, asserts the existing AT-04 completion-duration behavior across restart, and never converts local test durations into production SLO claims. No new runtime caching, batching, or performance feature is added.

## Performance Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.30 | Bounded deterministic qualification run with honest measurement | The U7 qualification directory executes within the CI `python-runtime` job timeout (20 minutes; local target under 5 minutes on the shared PostgreSQL test instance) with no sleeps/live network; AT-04 asserts `completion_duration_ms` is non-negative and includes pre-restart elapsed time without claiming a production SLO; logs/metrics contain only allowlisted duration fields and no raw data. | `python -m pytest ... tests/qualification -q` exits 0 with all tests executed; AT-04 restart test checks completion duration; static checks confirm no SLO wording/claims in runtime changes and no new performance feature in U7 source-manifest. |

## Measurement Method and Constraints

- Timing uses the existing `FakeClock` deterministic clock for restart/duration assertions; no wall-clock latency thresholds are asserted in U7 tests to avoid flakiness.
- U7 adds no production performance feature, cache, index, migration, or queue; it only runs existing runtime code and tests.
- Local duration observations are qualification evidence, not production SLIs/SLOs.

## Traceability

- NFR4 -> NFR4.30 (U7 performance row).
