# Testability Requirements — u5-reporting-pdf

Grounded in U5 `functional-spec.md`, `rules.md`, `requirements.md` (NFR5), `contract-summary.md` (C-06/C-09/C-10/C-17/C-21), and `tech-stack-decisions.md`.

## Testability Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR5.13 | Deterministic keyless Python tests | U5 report composition, PDF adapter boundary, citation/limitations rules, and deletion tests run deterministically against PostgreSQL with `SBDC_TEST_DATABASE_URL` and deterministic renderer/audit/evidence doubles; no provider keys, live network, or real PDF renderer calls. BDD scenarios use Given/When/Then and are written before implementation. | `pytest` U5 unit/BDD suites pass with no external calls; renderer double records timeout/calls; sentinel tests prove no secret leakage. |
| NFR5.14 | Deterministic TypeScript endpoint/mapper tests | V2 PDF endpoint, V2 Zod mapper, and renderer-reuse tests run under Vitest with deterministic renderer/mocked inputs; cover 401 unauthorized, 400 malformed, 413 body cap, 422 schema, 503 unavailable, V1 regression, and successful V2 bytes without network calls. | `npm --prefix u2-research-api run test:coverage` passes U5 and V1 PDF tests; mapper is a pure transform; no live renderer requests. |
| NFR5.15 | Traceability, reproducibility, and non-weakening | Every U5 BR/NFR/AC maps to concrete workspace-relative test/source targets; tests require no manual setup beyond existing pinned tooling and local PostgreSQL; existing tests/configs/coverage thresholds are preserved (no skips or weakened gates); external boundaries use test doubles only at provider/renderer edges. | `sensor-traceability` passes with zero gaps/orphans; `unit-test-instructions.md` exact commands pass; review confirms no skipped/deleted regression tests or threshold changes. |
