# Infrastructure Design Questions — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/infrastructure-design/`
Date: 2026-12-03
Stage: Infrastructure Design (stage 16 of 19), unit `u1-shell` (kind: ui), Full mode.

Inputs read for this stage: `nfr-design/performance-design.md`, `nfr-design/security-design.md`, `nfr-design/logical-components.md`, `inception/domain-design/components.md`, `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md`, plus `nfr-requirements/tech-stack-decisions.md` (static Vite build, no server).

Context: u1-shell is a **static client app** — no servers, no database, no infra to provision. Its infrastructure surface is: build + deploy of `dist/`, environment config (zero client secrets), and observability on a zero paid budget. (u3-contracts has no infrastructure-design stage — this is the first unit to run it.)

Produced design artifacts: `infrastructure-specification.md`, `monitoring-design.md`, `cicd-pipeline.md`, `traceability.json`.

Answer in one line (e.g. "1A 2B"), or say "your recommendation".

## Q1 — Where should the shell deploy?

- **A (Recommended): Vercel static deployment (free tier).** `dist/` deploys as a static site; you already have Vercel connected, it unifies with the u2 API functions later on one platform/preview system, and the free tier covers the MVP. GitHub Pages would also work but keeps the app and API on separate hosting/preview flows.
- **B: GitHub Pages.** Repo-native, zero extra accounts, Actions-native deploys; previews are clunkier and the API would live elsewhere later.
- **C: Cloudflare Pages.** Fast free tier, but a third platform alongside Vercel for the API.

## Q2 — How deep should production monitoring go?

- **A (Recommended): Zero-dependency observability.** Client side: the PerfMarks User Timing marks (dev console) + `window.onerror`/`unhandledrejection` → `console.error` only; server side: the API's own logs (u2) carry run/error facts. No third-party SDK, no data leaving the browser. Named upgrade path: Sentry free tier after MVP if field errors justify it.
- **B: Add the free Sentry browser SDK now.** Real error dashboards + source maps on the free tier (5k errors/mo); costs ~30 KB gzip and a third-party script origin (CSP touchpoint) in exchange.
- **C: Custom beacon.** A tiny first-party `/api/client-errors` endpoint fed by `onerror` — no third-party, but you build/own the storage and dashboard (all against zero budget).

## [Answer]

Q1 A — Vercel static deployment (free tier) for dist/; unifies with u2 API functions on one platform later.
Q2 A — Zero-dependency observability: PerfMarks + console error handlers client-side, API logs server-side; Sentry free tier named as post-MVP upgrade path.

## Consolidated Summary Confirmation

[Answer]: Looks correct
