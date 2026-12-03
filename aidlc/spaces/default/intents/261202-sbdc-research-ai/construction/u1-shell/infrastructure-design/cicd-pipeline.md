# CI/CD Pipeline — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/infrastructure-design/`
Date: 2026-12-03
Stage: Infrastructure Design (stage 16 of 19), unit `u1-shell` (kind: ui), Full mode. Summary confirmed before writing (auth 0508c8fb).
Answers: Q1 A (Vercel static), Q2 A (zero-dependency observability).

## Inputs

Consumes for this stage: `performance-design.md`, `security-design.md`, `logical-components.md`, `components.md`, `functional-spec.md`, `contract-summary.md`, and `rules.md` (u3 contract rules honored by the shell).

## Pipelines (GitHub Actions, free runners, trunk-based on `main`)

### PR workflow — `verify` (every pull request)

1. Checkout + setup Node (LTS)
2. `npm ci`
3. **Type gate:** `npx tsc --noEmit`
4. **Test gate:** `npx vitest run` (coverage thresholds as configured)
5. **Build gate:** `npx vite build` → **BundleBudget assert** (initial JS ≤ 150 KB gzip, NFR1.2)
6. **Secret-shape assert:** no secret-shaped env names enter the client build (NFR3.1 infra rule)
7. **Preview deploy:** Vercel preview for the PR (per-PR URL posted on the PR)

All gates must pass before review — the pipeline is the mechanical reviewer for types/tests/budget (design reviews remain the human-facing gate, per the walk so far).

### main workflow — `deploy` (merge to main)

1. The same steps 1–6 (never deploy an unverified build)
2. **Production deploy:** Vercel static production deployment (Q1 A)
3. Record: deployment URL + git SHA linked in the run log (supports instant rollback)

## Secrets & credentials

- GitHub Secrets: only the Vercel deploy token (CI identity) — no application secrets; the client build requires **zero** env vars (infrastructure-specification).
- The model key (u2, later) lives only in Vercel server-side env — never in Actions, never in the client job.

## Parity rule

CI runs exactly the unit's verify gates (`tsc --noEmit`, `vitest run`, `vite build`) — the same commands a human runs locally; the verification-command pattern recorded for construction stays the source of truth.

## What is explicitly NOT in the pipeline

Paid runners, deployment from local machines, multi-region promotion, canary percentages, automatic rollback triggers (rollback is manual via Vercel's one-click restore for the MVP).
