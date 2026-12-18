# Infrastructure Specification — u6-research-desk-ui

Grounded in U6 NFR Design (`performance-design.md`, `security-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`; `scalability-design.md` is service-only and N/A for this UI unit), `functional-design/functional-spec.md`, `inception/domain-design/components.md`, `inception/contract-design/contract-summary.md` (C-01/S-01, C-01/S-02, C-10), `nfr-requirements/tech-stack-decisions.md`, and answered `infrastructure-design-questions.md`. Operation phases are skipped in this workflow; deployment/promotion/rollback below are documented procedures, not provisioned infrastructure.

## Deployment

| Facet | Choice | Rationale |
|---|---|---|
| Compute model | Existing static Vercel deployment for `u1-shell` (Vite build output `dist/index.html` + `/assets/*`); no new servers, containers, serverless functions, edge middleware, databases, queues, or CDNs added by U6 | U6 is a `ui` extension inside the preserved frontend; no backend capability is added. |
| Runtime endpoint configuration | Non-secret build-time env `VITE_SBDC_RUNTIME_BASE_URL` (default `/api/v2`; production value is the separate runtime HTTPS origin + `/api/v2`). No runtime URL or capability embedded in source/sample data | Consumes C-01 runtime origin configuration without hardcoding hosts or secrets. |
| Networking & CSP | Browser calls runtime base over HTTPS (or local loopback dev); `index.html` meta CSP: `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self' https: http://127.0.0.1:8000 http://localhost:8000; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'`. No cookies, no wildcard CORS, no third-party scripts/fonts/analytics/iframes | FR2/FR19/NFR1; capability never in URL; strict CSP mitigates stored-capability XSS risk. |
| PDF boundary | `Export PDF` posts to runtime `POST {runtime}/runs/pdf-export` with Bearer + Idempotency-Key + `report_id`; U1 invokes U5 `PdfExportAdapter` → U5's existing Vercel-side V2 PDF adapter/endpoint → existing React PDF renderer. U6 hosts no renderer/endpoint | Preserves U5 ownership and existing renderer (US3.6/FR15). |
| Browser storage | Origin-scoped `localStorage`: `sbdc.v2.history` (contract-approved actual capability + whitelisted safe label/status/timestamps only; removed only after delete 200), `sbdc.theme` (`light`/`dark`), `sbdc.v2.privacy.ack` (`1`). No provider credentials/raw Authorization headers/request bodies/cookies | Contract browser-storage exception + theme/privacy requirements; risk documented in `security-design.md`. |
| Environments | `local/dev-demo` + CI build/test; existing Vercel staging/preview and production deployment flow retained. No new staging/production infrastructure is provisioned by U6 | Team deployment rule (stage first, promote on manual approval + healthy check). |
| IaC approach | No IaC/Dockerfile/Terraform/CDK added. Repo-carried changes: `u1-shell/src/v2/**`, `src/styles/v2.css`, `main.tsx`, `index.html` CSP, `scripts/assert-bundle-budget.mjs` Windows path fix, `tests/v2/**`. Build config/package files unchanged | Static frontend only; existing build pipeline reused. |
| Resource sizing / cost | Static assets only; measured build total 84,414 bytes gzip (JS 78,792 + CSS 5,622) under 150 KB budget; zero paid infrastructure/AWS/telemetry | No paid budget constraint; bundle gate keeps payload bounded. |
| Rollback | Redeploy previous green Vercel commit/static build; no UI state migration required. Browser localStorage schema is versioned (`version: 2`); unknown/corrupt versions are discarded/unavailable without breaking composer | Safe rollback with no durable server schema owned by U6. |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---|---|---|---|
| Vercel static hosting for `u1-shell` (existing) | Static asset delivery | Existing Vercel project/config untouched; build command `npm run build` in `u1-shell` outputs `dist/`; runtime base URL via `VITE_SBDC_RUNTIME_BASE_URL` | No new hosting/edge functions; CSP meta shipped in `index.html`. |
| U1 RunGateway runtime HTTP/SSE (`/api/v2`) | External backend dependency (not owned by U6) | Separate Python/FastAPI origin per U1 Infrastructure Design; browser uses Bearer header + opaque cursor | U6 only consumes C-01 contract; no runtime files modified by U6. |
| U3/U4/U5 runtime modules + U5 Vercel PDF adapter | Backend orchestration/evidence/Auditor/report/PDF (not owned by U6) | Invoked only through runtime endpoints; PDF through `/runs/pdf-export` | Preserves Unit ownership boundaries. |
| Browser localStorage | Client-side UI state | Keys `sbdc.v2.history`, `sbdc.theme`, `sbdc.v2.privacy.ack`; same-origin only | Capability exception with controls/tests; no secrets. |
| CDN / DNS / Load balancer / WAF / Queue / Cache / Search / Database | none added by U6 | Existing Vercel static delivery and U1–U5 backend infrastructure only | No new infra resource, paid service, or AWS dependency. |

## Shared Infrastructure

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|---|---|---|---|
| Existing `u1-shell` Vercel frontend/PDF deployment | Existing V1 platform / U6 (UI code extension) / U5 (V2 PDF adapter later) | U6 builds UI source; U5 owns V2 PDF endpoint adapter; no other Unit edits `u1-shell` UI | Static build; CSP; no backend secrets in frontend. |
| Runtime C-01 API/SSE | U1 `RunGateway` | U6 `RunGateway`/`SseClient` | `Authorization: Bearer` on runtime base only; Idempotency-Key on POSTs; opaque cursor replay. |
| Browser origin storage | U6 UI | `ResearchDeskUI`/`HistoryIndex`/`theme`/`privacy` | Same-origin; whitelisted fields; no credentials/raw headers; delete-200-only removal. |
| Existing CI baseline `.github/workflows/ci.yml` | U1/U7 pipeline baseline (not modified by U6) | U6 frontend changes verified by `u1-shell` typecheck/test/build-budget jobs | U6 adds no workflow/package scripts or tooling; caveats recorded. |

## Environment and Configuration Contract

| Variable / Constant | Scope | Secret? | Purpose |
|---|---|---|---|
| `VITE_SBDC_RUNTIME_BASE_URL` | Build-time frontend env (optional, default `/api/v2`) | No | Runtime API/SSE base URL prefix; must be HTTPS runtime origin in production (local loopback allowed for dev). |
| `sbdc.v2.history` | Browser localStorage key | Contains contract-approved capability (bearer secret exception) | Local history index for owner reopen/reconcile; whitelisted fields; removed after delete 200. |
| `sbdc.theme` | Browser localStorage key | No | Saved theme preference `light`/`dark`. |
| `sbdc.v2.privacy.ack` | Browser localStorage key | No | Explicit first-run privacy acknowledgment `1`. |
| `PRIVACY_ACK_KEY` etc. | Source constants in `src/v2/` | No | Tests import constants; no production secrets. |

No provider credentials, API keys, server secrets, cookies, or raw Authorization headers are configured in or accessible to the frontend.

## Operational Notes and Limitations

- No hosted frontend RUM/Sentry/analytics/alerting; user-facing status/errors and local build/test/budget output are the only observability. Server logs/metrics owned by U1–U5.
- Existing `u1-shell` lacks Prettier/ESLint configs/deps/scripts and installed `@vitest/coverage-v8` / `test:coverage` script; U6 records this caveat rather than adding tooling outside approved package. Full CI coverage/format/lint gating is owned by U1/U7 pipeline baseline and Build and Test.
- Browser compatibility relies on native `fetch` streaming (`ReadableStream`/`TextDecoder`), `<details>`, `localStorage`; jsdom tests cover logic but not real-browser rendering/contrast/axe/screen-reader/zoom manual checks.
- Public runtime deployment host/TLS remains U1/U7/Environment Provisioning; U6 adds no host.
