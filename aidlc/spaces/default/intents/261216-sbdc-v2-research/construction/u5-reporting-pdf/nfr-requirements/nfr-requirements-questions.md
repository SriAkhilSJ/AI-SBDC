# NFR Requirements Questions — u5-reporting-pdf

## Context and Scope

- **Unit:** `u5-reporting-pdf` (U5; embedded Python module + U5-owned Vercel V2 PDF endpoint/mapper; depends on U3/U4).
- **Inputs:** `functional-design/functional-spec.md`, `rules.md`, `entities.md`, `requirements.md` (NFR1–NFR8), `contract-summary.md` (C-06/C-09/C-10/C-17/C-21), U1/U2 NFR baselines.
- **Purpose:** pin U5-specific measurable NFRs (performance, security, scalability, reliability, observability, tech stack, quality gates) without re-asking settled items: existing Python 3.12+/PostgreSQL stack, existing `@react-pdf/renderer` on Vercel, BDD scenario-first, 80% per-package coverage floor, Ruff/Black/mypy strict, strict TypeScript, deterministic tests, no production SLOs, no second renderer.

## Q1. [architect] What demo-grade performance, timeout, and security targets should U5 commit to?

Context: report composition and PDF export are local PostgreSQL operations around a bounded external Vercel renderer call. U5 needs explicit local latency, 120 s renderer bound, 2 MiB endpoint cap, and no SLO claims.

A. Demo-grade targets only: local `compose_report` and `export_pdf` handling p95 ≤ 500 ms excluding renderer/provider latency over ≥20 runs; renderer HTTP call one attempt with 120 s timeout and no nested retries; 2 MiB strict V2 body cap; stateless internal endpoint authenticated by shared secret in constant time; secret/raw run id never logged or returned; no uptime/throughput SLO promised. (Recommended)
B. Claim production SLOs (99.9% availability, p95 ≤ 100 ms end-to-end PDF).
C. Add retries/timeouts unbounded or allow a second PDF library at the endpoint.
D. Log full run IDs and request payloads for debugging.

[Answer]: A. Demo-grade targets only: local compose_report/export_pdf handling p95 ≤500 ms excluding renderer latency; one renderer attempt with 120 s timeout and no nested retries; 2 MiB strict V2 body cap; stateless internal endpoint with constant-time shared-secret auth; secret/raw run id never logged or returned; no uptime/throughput SLO. [2026-12-17T23:58:00Z, **Mode:** chat]

## Q2. [architect] What reliability, observability, and quality-gate requirements should U5 NFRs pin?

Context: U5 must guarantee durable report/PDF state, explicit failures, partial-deletion honesty, exact C-01/S-02 report events, and preserve the existing renderer/CI gates.

A. Durable atomic report+four sections+events (RPO 0 acknowledged), idempotent recompose, persisted PdfExport pending/in_progress/succeeded/failed, failed renderer -> 503 pdf_unavailable no false success; deleteByRun only U5 rows partial-failure/retry; allowlisted logs + safe V2 error envelopes; deterministic keyless Python BDD/unit + TS Vitest route/mapper/render tests; >=80% coverage floors unchanged; Ruff/Black/mypy strict + strict TS typecheck; existing React PDF renderer reused, V1 `/api/report/pdf` untouched; NFR6 UI N/A for U5/U6-owned. (Recommended)
B. Allow partial non-atomic report writes and silent renderer failure with empty PDF.
C. Lower thresholds or skip tests for U5 paths.
D. Replace the existing renderer with a new library and remove V1 endpoint tests.

[Answer]: A. Durable atomic report+four sections+events, idempotent recompose, persisted PdfExport lifecycle, explicit 503 no false success; deleteByRun only U5 rows partial-failure/retry; allowlisted logs/safe envelopes; deterministic keyless Python+TS tests; >=80% coverage floors and Ruff/Black/mypy strict/strict TS typecheck unchanged; existing React PDF renderer reused with V1 `/api/report/pdf` untouched; NFR6 UI N/A (U6-owned). [2026-12-17T23:58:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
