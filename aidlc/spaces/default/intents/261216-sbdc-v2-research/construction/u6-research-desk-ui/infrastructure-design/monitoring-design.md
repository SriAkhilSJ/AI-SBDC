# Monitoring Design — u6-research-desk-ui

Grounded in `nfr-design/observability-design.md`, `nfr-design/performance-design.md`, `nfr-design/reliability-design.md`, `nfr-design/security-design.md`, `nfr-design/logical-components.md`, `infrastructure-design-questions.md`, and U6 NFR requirements. U6 is a static frontend with no hosted monitoring, no production SLO, and no paid telemetry vendor; this document records the concrete in-app and build/test observability surface.

## Metrics & KPIs

| Metric | Source | Threshold / Check | Why it matters |
|---|---|---|---|
| Frontend bundle gzip total | `u1-shell/scripts/assert-bundle-budget.mjs` over Vite `dist/` JS/CSS assets | Must be ≤153,600 bytes (150 KB); U6 measured 84,414 bytes gzip (JS 78,792 + CSS 5,622); fail-closed exit non-zero | NFR4.3/NFR8.5; keeps chat-first UI lightweight; failing CI gate. |
| Strict TypeScript errors | `npm --prefix u1-shell run typecheck` (`tsc --noEmit`) | 0 errors required; U6 passed | NFR8.3; catches contract/prop/state mismatches. |
| Vitest pass count | `npm --prefix u1-shell test` (full) and `npm --prefix u1-shell test -- tests/v2` (unit-scoped) | 0 failures, 0 skipped; U6 full suite 158 passed (18 files), V2 77 passed (7 files); legacy V1 81 passed (11 files) | NFR5/NFR8.1/NFR8.4; deterministic scenario coverage. |
| Coverage floor | `vite.config.ts` v8 provider lines 80 over `src/**`; `@vitest/coverage-v8` | Config unchanged; caveat: coverage binary missing in current `node_modules` and no `test:coverage` script; Build and Test/CI verifies full floor | NFR8.2; recorded honestly, no threshold weakened. |
| Live region announcements | `data-testid="live-region"` content/state.live | Meaningful transitions only; no `message_delta`/`tool_output_delta`/`report_section_delta` announcements; tests assert delete/terminal/plan/tool changes | NFR7.1; accessible status observability. |
| Status/outcome visibility | Status pills/tool statuses/outcome lines with text+icon | Every S1–S13 state includes exact text/outcome; no color-only; tests assert S3–S13/S14 text | NFR7.2/FR12/FR22; truthful user-visible state. |
| Error/recovery exposure | `role="alert"`/`role="status"` blocks with `Try again`/`Resume research`/`Review collected evidence`/`New research` | Present for validation, plan failure, provider error, reconnect, PDF failure, delete failure, evidence failure; tests assert roles/copy/actions | NFR7.5/FR18; safe failure transparency. |
| Completion duration visibility | `RunOutcomePayload.completion_duration_ms` → report collapsed technical metadata `Completion duration: N ms` | Non-negative when provided; no uptime/availability/SLO claims | NFR7.4/FR4 demo performance measurement. |
| Sensitive data leakage count | `Security.test.ts` source scan + `HistoryIndex.test.ts` whitelist/absence checks + UI capability-in-DOM/URL/body assertions | Must be 0: no capability in DOM/URLs/body/filenames/logs, no headers/credentials in storage, no HTML sinks, no third-party scripts/fonts | NFR1/NFR7.3; security gate. |

## Alerts

| Alert | Condition | Severity | Routes to |
|---|---|---|---|
| Bundle budget failure | `assert-bundle-budget.mjs` total gzip >153,600 bytes or missing `/assets/` refs | Blocking build/CI failure (exit non-zero) | Local/CI console log; no pager. |
| Typecheck/test failure | `tsc --noEmit` non-zero or any Vitest failure/skip | Blocking merge in CI | GitHub Actions PR check/logs; local console. |
| Security negative failure | XSS/CSP/capability-leak/storage-whitelist/delete-failure assertion fails | Blocking CI security gate | GitHub Actions log/local console; no SIEM/vendor. |
| Accessibility/state regression | Focus trap/landmark/status/theme/DOM assertion fails | Blocking test failure | CI/local console. |
| Runtime unavailable/reconnect | Runtime fetch/SSE error in app | User-visible inline banner/alert with `Resume research`/`Try again`; no duplicate run | Owner via in-app status; no hosted pager. |
| Delete failure/partial | `POST /runs/delete` returns 503 `deletion_incomplete`/other non-200 | User-visible dialog error `Could not delete this run. Nothing was removed. Try again.`; entry retained for retry | Owner via dialog; server deletion recovery owned by U1–U5. |

No production paging, PagerDuty, Slack, email, SMS, Sentry, analytics, or hosted monitoring is configured for U6. The pass/fail alert surface is local/CI test & build output plus in-app status/alerts.

## SLIs / SLOs

U6 makes no availability/uptime/latency/throughput SLO claims for the frontend or backend. Measurable demo-grade checks are the bundle budget, deterministic test/typecheck pass results, progressive event rendering assertions, theme-before-paint resolution, and reconnect/replay/dedupe tests recorded above. Server-side latency/availability/SLO claims remain U1–U5 territory and likewise disclaim production SLOs in the MVP.

## Logs & Tracing

- **Frontend:** no third-party telemetry, no log shipping, no console logging of RunEvents/inputs/evidence/capability/headers. In-app observability is DOM status/live-region/alerts + reducer `live` messages; test assertions inspect these.
- **Build/CI:** Vite build output lists asset sizes; `assert-bundle-budget.mjs` prints per-asset and total gzip bytes and `BundleBudget: OK` or failure; Vitest prints file/test counts; `tsc` prints errors only. No secrets in build/test logs.
- **Backend:** U1–U5 emit allowlisted structured JSON stdout/stderr logs with hashed run refs and redaction (owned outside U6).

## Verification Plan

1. `npm --prefix u1-shell run typecheck` → exit 0.
2. `npm --prefix u1-shell test -- tests/v2` → 7 files/77 tests pass; `npm --prefix u1-shell test` → 18 files/158 tests pass (legacy V1 11 files/81 tests intact).
3. `npm --prefix u1-shell run build` → Vite build + bundle budget OK (total 84,414 bytes gzip).
4. Record coverage/lint/format caveat honestly (`@vitest/coverage-v8` missing from installed `node_modules`; no `test:coverage` script; no Prettier/ESLint configs/deps/scripts in `u1-shell`); never lower thresholds.
5. Manual accessibility verification follow-up (axe/Lighthouse, screen reader, 200%/400% zoom, measured contrast ratios) tracked for U7/accessibility verification; token pairs from `design-system-mapping.md` are encoded in `v2.css`.
