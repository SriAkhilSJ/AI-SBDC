# Infrastructure Design Questions — u6-research-desk-ui

## Context and Scope

- **Unit:** `u6-research-desk-ui` (U6, kind `ui`, existing Vercel-hosted Vite/Next.js frontend extension).
- **Inputs:** `nfr-design/` (`performance-design.md`, `security-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`, `scalability-design.md` N/A for this UI unit), `nfr-requirements/` (tech-stack-decisions and UI NFRs), `functional-design/functional-spec.md`, `inception/domain-design/components.md`, `contract-summary.md` (C-01/S-01, C-01/S-02, C-10 PDF flow), and existing `u1-shell` build/scripts.
- **Purpose:** decide hosting/deployment configuration, static asset/CSP delivery, runtime endpoint configuration, monitoring/verification, and CI pipeline treatment for U6. Already settled: Vercel frontend/PDF renderer preserved; Python runtime/PostgreSQL separate and owned by U1–U5; no paid infrastructure/AWS; no new backend service or database; 150 KB gzip bundle budget gate remains; no live provider keys in UI/CI.

## Q1. [architect] What deployment/hosting and runtime-origin configuration should U6 use?

Context: `u1-shell` is an existing static Vite/React frontend on Vercel; the V2 runtime is a separate Python/FastAPI origin exposing `/api/v2`. U6 must not add servers, containers, IaC, or cloud services and must not embed runtime URLs or capabilities in source.

A. Keep the existing `u1-shell` static build on Vercel with unchanged deployment model; add no new infrastructure, function, database, CDN, or cloud resource. Configure the runtime origin through the non-secret build-time environment variable `VITE_SBDC_RUNTIME_BASE_URL` (default relative `/api/v2` for same-origin proxy/local dev; production points to the separate runtime HTTPS `/api/v2` origin). Serve static assets with `index.html` strict CSP meta and no third-party scripts/fonts/analytics/iframes; PDF export continues through the runtime `POST /runs/pdf-export` and U5's existing Vercel-side V2 PDF adapter/renderer, not a new UI endpoint. `localStorage` keys (`sbdc.v2.history`, `sbdc.theme`, `sbdc.v2.privacy.ack`) are origin-scoped browser state, not infrastructure. (Recommended)
B. Add a new Node/Express backend proxy service and container deployment for the UI.
C. Hardcode the runtime URL/API keys into frontend source and add a new database for UI state.
D. Move the frontend to AWS ECS/CloudFront with paid services.

[Answer]: A. Preserve existing Vercel static `u1-shell` hosting; add no infrastructure; configure runtime base URL via non-secret `VITE_SBDC_RUNTIME_BASE_URL` (default `/api/v2`); serve `index.html` with strict CSP/no third-party assets; route PDF export through runtime/U5; browser localStorage handled as origin-scoped client state. [2026-12-17T23:55:00Z, **Mode:** chat]

## Q2. [operations] What monitoring/observability surface should U6 provide without paid telemetry?

Context: NFR7/FR12 require user-facing statuses, polite live announcements, safe errors, and no sensitive logging; paid telemetry/analytics are out of budget and forbidden by CSP/no-third-party-scripts requirement.

A. Provide no third-party telemetry, analytics SDK, public metrics endpoint, or log shipping from the browser. In-app observability is limited to status pills (text+icon), one polite live region for meaningful transitions, collapsed completion duration/report metadata when provided by runtime, explicit alert/banner recovery states, and safe error copy. Build/CI telemetry is local build output (Vite bundle sizes + `assert-bundle-budget.mjs` gzip totals) and Vitest/tsc results. Operational gaps (no hosted RUM/alerting/error tracking) are documented demo limitations; server-side JSON logs/metrics remain U1–U5-owned. (Recommended)
B. Add Google Analytics/Sentry and third-party fonts/scripts to monitor UI usage.
C. Collect and log raw prompts/evidence/capabilities in client console and localStorage for debugging.
D. Add a custom metrics backend/dashboard for the frontend.

[Answer]: A. No third-party telemetry/analytics/metrics endpoint/log shipping; rely on in-app status/live-region/alert/error observability plus local build/test/budget output; document missing hosted monitoring as demo limitation; server logs remain U1–U5-owned. [2026-12-17T23:56:00Z, **Mode:** chat]

## Q3. [pipeline-deploy] What CI checks and release/rollback procedure apply to U6?

Context: U6 changes `u1-shell/**` frontend; existing package has `typecheck`, `test`, `build` (Vite + 150 KB gzip budget script); Prettier/ESLint and `test:coverage` script/installed coverage binary are absent in current environment; U1/U7 own CI `ci.yml` baseline per artifacts; no deployment is executed in this workflow.

A. Keep existing gates and run on every change: `npm --prefix u1-shell run typecheck`, `npm --prefix u1-shell test` (full suite; unit-scoped U6 command `npm --prefix u1-shell test -- tests/v2`), and `npm --prefix u1-shell run build` which executes `assert-bundle-budget.mjs` (153,600-byte gzip limit, never weakened; Windows path fix only). Keep legacy V1 tests green and preserve package/config files. In CI, U1/U7's `typescript-checks`/`shell-bundle-budget` jobs cover changed `u1-shell` with typecheck, coverage, format/lint, and bundle budget; U6 does not introduce Prettier/ESLint/coverage tooling or add scripts to package.json in this unit, and records the missing-tooling caveat for CI Pipeline/Build-and-Test. Deployment: existing Vercel static deployment of green commit; promote staging → production with manual approval and healthy check per team rule; rollback by redeploying previous green commit/static build; no state migration is introduced by UI (runtime PostgreSQL owned by U1–U5). (Recommended)
B. Skip bundle-budget and typecheck for UI changes and deploy directly to production without review.
C. Add a new CI vendor/pipeline system and paid hosted preview environment.
D. Delete legacy V1 tests and lower the budget to fit new code.

[Answer]: A. Keep and run typecheck, full/unit-scoped Vitest, and build + 150 KB gzip budget gates unchanged; preserve legacy tests/configs; rely on existing/U7 CI jobs for coverage/format/lint with caveat recorded; deploy green static build via existing Vercel flow staging→manual production approval with rollback to prior green commit; no new state/infrastructure. [2026-12-17T23:57:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
