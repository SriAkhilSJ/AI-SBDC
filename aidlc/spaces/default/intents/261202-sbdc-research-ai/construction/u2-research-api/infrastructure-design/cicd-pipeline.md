# CI/CD Pipeline — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/infrastructure-design/`
Date: 2026-12-03
Stage: Infrastructure Design (stage 16 of 19), unit `u2-research-api` (kind: service), Full mode. Summary confirmed before writing (auth 2a649d90).
Answers: Q1 A (prod + per-PR previews), Q2 A (GitHub Actions CI + Vercel Git integration deploy-on-merge, one-click rollback), Q3 A (key only as Vercel env var; CI never holds it), Q4 A (one project: shell + API).

## Inputs

Grounded in `infrastructure-specification.md` (one Vercel project, serverless, zero storage), `reliability-design.md` (RECOV2 atomic rollback), `security-design.md` (AUTHZ1, SEC5/6), the team.md delivery rules (trunk-based `main`, changes reach main by pull request, deploy-on-merge for startup speed), and the approved verification command (`npx tsc --noEmit && npx vitest run`, build `next build`).

## Pipeline overview (trunk-based, GitHub Actions free runners + Vercel Git integration)

### Stage 1 — PR `verify` (every pull request)

1. Checkout + Node LTS.
2. `npm ci` (npm workspaces: `u3-contracts`, `u2-research-api`, `u1-shell`).
3. **Type gate:** `npx tsc --noEmit` per workspace — `u3-contracts` first (it is the shared contract package), then `u2`, then `u1`.
4. **Test gate:** `npx vitest run` per workspace (u3: contracts suite; u2: pipeline/orchestrator/gateway/feed-client/PDF-route suites with **mocked ModelGateway + mocked feeds**; u1: shell suites). No network calls, no real key.
5. **Build gate:** `npx vite build` (u1) with the **BundleBudget assert** (initial JS ≤ 150 KB gzip, NFR1.2 of u1) + `next build` compile smoke (u2 build graph).
6. **Secret-shape assert:** no secret-shaped env names enter the client build graph (u1 infra rule; u2 contributes none — `VELONA_API_KEY` is read server-side at runtime only).
7. **Preview deploy:** Vercel builds the PR → per-PR preview URL posted on the PR (Q1 A) — that URL is the staging check.

### Stage 2 — Review gate

Human review on the PR + green `verify` required before merge (team.md merge discipline). The pipeline is the mechanical reviewer for types/tests/budget; design review stays human.

### Stage 3 — Merge to `main` → production deploy (deploy-on-merge)

Vercel's Git integration builds and deploys production automatically on merge to `main` (Q2 A): `next build` compiles the API route handlers and exports u1's static shell into the same deployment (Q4 A — one origin). Deploy-on-merge = team.md startup rule ("ship, then measure").

### Stage 4 — Post-deploy smoke (manual checklist on the production URL)

1. Shell loads over HTTPS; static assets served from cache headers as designed.
2. `POST /api/research` with an **invalid** body → 400 `{code:"validation",message,retryable:false}` within ~100 ms (NFR1.6 shape check — no provider call happens).
3. Security headers present (HSTS, nosniff, frame DENY).
4. A real research run streams and completes; a PDF Short downloads.

### Stage 5 — Rollback

One-click Vercel rollback to the previous deployment (instant, atomic — RECOV2: no data to migrate, nothing to reconcile). Triggers: failed smoke, 5xx spike found in logs, or a bad UX report. Rollback is a decision, not a policy loop (no auto-rollback triggers in MVP).

## Stage → Gate

| Stage | Gate |
|---|---|
| PR `verify` (types + tests + builds + BundleBudget + secret-shape) | All checks green — required before review proceeds |
| PR review | Human approves the PR (team.md: changes reach `main` by pull request) |
| Merge → production deploy | Platform build succeeds (`next build` incl. shell export); deploy-on-merge, no manual step |
| Post-deploy smoke | Manual checklist passes (same-origin 200 + validation envelope + headers + one full run) |
| Rollback | Operator decision; restores previous deployment atomically |

## Deployment strategy

**Rolling-by-platform (atomic swap):** the platform builds the new deployment fully, then swaps traffic to it when ready; the previous deployment stays live until then and remains restorable. No blue-green or canary machinery — the platform already gives atomicity and instant rollback at zero cost, and the app holds no server state that would need dual-running (zero-storage mandate).

## Environment promotion

`local dev` → `preview (per-PR)` → `production (main)`. Promotion **is** the merge. There is no staging environment to promote through (Q1 A): the preview URL carries that duty.

## Secrets management in CI/CD

| Concern | Rule |
|---|---|
| Application secrets in CI | **None.** Tests use a mocked `ModelGateway` + mocked feed fixtures; the pipeline never sees `VELONA_API_KEY` (Q3 A) |
| Deploy credentials | **None in Actions.** Vercel's Git integration performs the deploy (no CLI token, no deploy key in GitHub Secrets) |
| GitHub Secrets | Empty for this workflow — a smaller surface than a deploy token (u1's token variant is not needed with Git integration) |
| The model key | Lives only in the Vercel project env (sensitive/secret, production + preview); rotation = dashboard update + redeploy (`infrastructure-specification.md` Secrets) |
| Guardrails | Secret-shape assert in CI; log lines are constructed from allowlisted copy so keys cannot reach logs (security-design) |

## Parity rule

CI runs exactly the documented verification commands (`npx tsc --noEmit && npx vitest run`, `next build`) — the same commands run locally and in `verification-command.txt`; nothing pipeline-only.

## What is explicitly NOT in the pipeline

Paid runners, deploy-from-laptop flows, artifact registries (the deployment IS the artifact), canary percentages, automatic rollback triggers, multi-environment promotion matrices, release branches (trunk-based `main` only), coverage upload services, container builds.
