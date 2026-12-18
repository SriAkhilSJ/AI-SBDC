# Performance Test Instructions — AI-SBDC V2

## Scope

Performance validation is demo-grade, not production SLO. Targets are local deterministic checks excluding external provider/web/PDF latency, which is bounded separately by ProviderGateway/ResearchTooling/C-10 timeout.

## Commands and targets

1. Python U2 planning validation/persistence p95:
   `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_u2_planner.py -k p95 -q`
   Target: valid 12-task validation+persistence p95 <=200 ms; 20 invalid provider responses p95 <=200 ms; approve/stale/read/retry/reject handlers p95 <=500 ms.

2. Python U3 mixed persistence/claim link p95:
   `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_u3_deepening.py -k p95 -q`
   Target: NFR4.15/NFR4.16 local round p95 <=200 ms in coverage mode.

3. Python U5 report composition/export:
   `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_report_composer.py services/research-runtime/tests/unit/test_pdf_adapter_boundary.py -q`
   Target: compose_report p95 <=500 ms for up to 12 sources; export payload build + persistence p95 <=500 ms excluding renderer; renderer bounded by single 120s call.

4. V2 PDF endpoint:
   `cd u2-research-api && npx vitest run tests/v2-pdf-route.spec.ts tests/v2-pdf-render.spec.ts`
   Target: valid request returns PDF bytes within test timeout; 401/400/413/422/503 reject before rendering.

5. Frontend bundle budget:
   `npm --prefix u1-shell run build`
   Target: total gzip <=150 KB (measured 84,414 bytes).

## Measurement method

- Use monotonic wall-clock in tests/harness.
- Exclude external LLM/web/PDF renderer latency from local handling targets.
- Bound renderer latency by the 120s server-side timeout within the existing 150s client abort.
- No uptime/availability/throughput SLO claims; single-owner MVP envelope only.
- No new load-testing tooling or cloud resources added.
