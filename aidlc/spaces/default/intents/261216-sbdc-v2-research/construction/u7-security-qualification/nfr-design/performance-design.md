# Performance Design - u7-security-qualification

Grounded in `nfr-requirements/performance-requirements.md` (NFR4.30), `functional-spec.md` (WF-1 through WF-4), `rules.md` (BR8.1, BR8.3), `contract-summary.md` (C-22), and `nfr-design-questions.md` (Q1 = A).

## Design Summary

U7 adds no runtime request path, cache, index, queue, or performance feature. Performance design for U7 is limited to running deterministic qualification within CI/local bounds, avoiding wall-clock flaky assertions, and preserving existing measured duration behavior. Local qualification uses deterministic `FakeClock` semantics and real local PostgreSQL; no production SLO is claimed.

## Local Qualification Execution Envelope (NFR4.30)

- Qualification tests share the existing session-scoped isolated PostgreSQL schema fixture (`tests/conftest.py`) and per-test truncation; migrations/PostgresSaver setup run once per pytest session, not per test.
- Test operations are bounded: AT-01/AT-06/AT-09 use one run each (AT-09 two sequential runs); AT-02 two rejected runs; AT-05 two sequential completed runs plus one concurrent create denial; no unbounded loops or sleeps/network retries. The full qualification directory completed locally in about 43 seconds on the shared PostgreSQL 17 test instance.
- CI `python-runtime` runs the same suite inside its 20-minute job timeout with the full test suite and coverage measurement; no additional matrix or parallel runners are added.
- AT-04 asserts `completion_duration_ms` is non-negative and includes the deterministic 30-second restart elapsed time without asserting a hosted-service latency target.

## Measurement Discipline, Logging, and SLO Position (NFR4.30)

- U7 does not change runtime timers/metrics; it asserts existing `completion_duration_ms` persistence across restart and uses `FakeClock` for deterministic elapsed time.
- Static checks ensure U7 documentation/artifacts use demo/qualification wording, not uptime/throughput SLA claims. Logs/errors during qualification are checked for allowlisted fields only (see `observability-design.md`).
- No latency threshold is asserted against wall-clock time in U7 tests, preventing flaky failures on busy hosts; local run duration is recorded only as qualification evidence in `code-summary.md`.

## Traceability

- NFR4.30 -> bounded deterministic qualification execution and honest AT-04 duration measurement.
