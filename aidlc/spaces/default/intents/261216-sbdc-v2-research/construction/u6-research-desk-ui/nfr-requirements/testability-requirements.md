# Deterministic Testability Requirements — u6-research-desk-ui

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (NFR5, FR13, FR17, FR18), `contract-summary.md` (C-01/S-01, C-01/S-02), `technology-stack.md`, and team Testing Posture (BDD scenario-first, Vitest + Testing Library, deterministic/network-free tests with doubles at external boundaries).

## Requirement Summary

All U6 frontend behaviour must be testable deterministically without external API keys or network access. Only external boundaries (browser `fetch` to the runtime and its SSE stream) are replaced by in-memory doubles; reducer, gateway, SSE parser, history index, theme, focus, and DOM integration code run for real.

## Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR5.1 | Deterministic runtime/SSE doubles | Tests inject mock `fetch` implementations and in-memory `ReadableStream` SSE responses reproducing success, 400/401/404/409/422/500/503 envelopes, network rejections, chunked/CRLF frames, duplicates, gaps, foreign run IDs, malformed JSON/schema, and terminal close; no real network calls. | All `tests/v2/*.test.ts(x)` run offline via `npm --prefix u1-shell test -- tests/v2`; `RunGateway.test.ts` and `SseClient.test.ts` exercise every double path. |
| NFR5.2 | No API keys / live providers | No provider credentials, API keys, or live external endpoints are referenced or required by UI source or tests; only non-secret `VITE_SBDC_RUNTIME_BASE_URL` configuration exists; tests use generated test-only capabilities/sentinels. | Source scan in `Security.test.ts`; test runs pass with empty env and no network. |
| NFR5.3 | Full UI workflow coverage AT-01–AT-10 support | UI tests cover S1–S17 states end-to-end through mocked runtime: intake/validation/place/privacy, plan approval/rejection/retry, streaming tools/evidence/Auditor, reconnect/resume, report/limitations/stopped/failed, PDF export success/failure, history/reopen/delete failure/success, theme/shell/focus. Integrated cross-Unit AT-01–AT-10 harness remains U7. | `ResearchDeskUI.test.tsx` 18 scenario/integration tests; `ResearchDeskReducer.test.ts` 19 tests; `Security.test.ts` 6 tests; all green. |
| NFR5.4 | Repeatable, isolated test data | Tests reset `localStorage`, DOM `data-theme`, fetch/stream mocks, and restore global stubs/timers between tests; deterministic event sequences/IDs/timestamps; no reliance on random unseeded data or leftover storage. | `beforeEach`/`afterEach` setup in all V2 test files; repeated full suite runs pass without cross-test dependency. |

## Constraints

- Browser testing uses jsdom with Vitest/Testing Library; DOM/ARIA/focus assertions are automated, while visual contrast/axe/screen-reader/zoom manual checks are recorded as follow-up accessibility verification.
- No new test framework or dependency is added; existing pinned Vitest 5/jsdom 31/Testing Library packages are used.

## Traceability

- NFR5 → NFR5.1, NFR5.2, NFR5.3, NFR5.4.
