# Infrastructure Design Questions — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/infrastructure-design/`
Date: 2026-12-03
Stage: Infrastructure Design (stage 16 of 19), unit `u2-research-api` (kind: service), Full mode. **Summary confirmation is ON for this stage** (engine run-stage: `summary_confirmation: required`) — after these answers you get one Consolidated Summary Confirmation below.

Inputs read for this stage: `nfr-design/performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`, `inception/domain-design/components.md`, `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md`.

Already decided — not re-asked: Next.js route handlers on **Vercel free tier** (tech-stack); zero storage/no DB/no queue (SEC2/SCALE7 — the infrastructure-services table will be mostly "none by design"); platform-automatic scale-out only (SCALE5); env-var secrets rotated by update+redeploy (security-design); JSON logs on platform stdout with grep-recipe dashboards and no automated alerting (OBS6–OBS8); same-origin HTTPS shell⇄API (contract); idle-window → `retryable` mapping (RECOV2/RES2); u1's shell deploys as static on Vercel free (u1 infra-design Q1 A).

Produced design artifacts after your answers: `infrastructure-specification.md`, `monitoring-design.md`, `cicd-pipeline.md`, `traceability.json`.

Answer all in one line (e.g. "1A 2B"), or say "your recommendation".

## Questions

### Q1: Environment layout & preview flow

The stage expects an environment story (dev/staging/prod). Zero budget, solo builder.

- **A (Recommended): Prod + per-PR previews.** One production environment; every pull request gets a free Vercel preview deployment (that IS the staging check — you click the preview URL before merging); local dev = `npm run dev`. Zero extra projects, zero promotion machinery.
- **B: Prod + staging project.** Two free projects with manual promotion; closer to enterprise shape but doubles config and drifts for a solo zero-budget MVP.
- **C: Prod only, no previews.** Simplest; every mistake is a production mistake.

[Answer]: A (on-instruction, message 4e312b60 — "okk continue")

### Q2: CI/CD pipeline shape

- **A (Recommended): GitHub Actions CI + Vercel Git integration deploy.** Actions runs `tsc --noEmit` + vitest for u3/u2 (+ u1's suite) and the bundle-budget assert on every PR; merge to `main` = the platform builds and deploys production automatically (deploy-on-merge, matching team.md); **rollback = one click to the previous platform deployment** (RECOV2: atomic pushes, no data to migrate). No deploy tokens to manage.
- **B: Fully manual deploy** from a laptop (`vercel deploy`). No CI cost/complexity; no safety net, no deploy-on-merge.
- **C: Actions-driven deploy via Vercel CLI token.** Pipeline owns deploys end-to-end; a deploy token now lives in CI secrets (more secret surface for no MVP gain).

[Answer]: A (on-instruction, message 4e312b60)

### Q3: Provider key management

The key is the only secret in the system (AUTHZ1 — ModelGateway is the sole reader).

- **A (Recommended): Vercel environment variable.** Set in the project dashboard (server-side only), read at call time by ModelGateway, rotated by updating the value + redeploying. CI runs with a mocked gateway so **no key exists in CI at all**; never in code/logs/git.
- **B: External vault** (e.g. a secrets manager fetched at runtime). Centralised rotation story; needs another account/service — breaks the zero-paid-budget mandate.
- **C: Per-deployment key minting.** Ideal rotation hygiene; not a real feature of the provider's free tier.

[Answer]: A (on-instruction, message 4e312b60) — already provisioned on Vercel project `ai-sbdc` as `VELONA_API_KEY` (sensitive/secret, production + preview); the code reads exactly this name at runtime.

### Q4: Shell + API hosting topology

The contract requires **same-origin** shell⇄API (contract-summary), and u1 is a Vite static app while u2 is Next.js route handlers.

- **A (Recommended): One Vercel project.** u2's Next.js app serves the API routes **and** hosts u1's built static shell (the Vite `dist/` is exported into the Next app's static/public surface at build time). Same-origin by construction, one preview/deploy system, one config surface. u1 stays its own package with its own tests (u3 atomic-change rule intact) — only the deploy step joins.
- **B: Two projects + rewrite proxy.** u1 static project rewrites `/api/*` to the u2 project; same-origin preserved at the edge, but two projects, two preview systems, and the rewrite is one more thing to break.
- **C: Separate API origin (subdomain).** Breaks the same-origin contract — rejected unless the contract itself is revisited.

[Answer]: A (on-instruction, message 4e312b60)

## Consolidated Summary Confirmation

What the Infrastructure Design artifacts will lock in (all grounded in the nfr-design outputs + functional spec; nothing above is re-decided):

- **Topology:** one Vercel project — Next.js App Router route handlers serve `/api/*` (research SSE + PDF) and host u1's built static shell; same-origin by construction; production on `main` + free per-PR preview deployments as the staging check; one-click rollback to the previous platform deployment (no data to migrate — RECOV2).
- **Compute/storage/networking:** serverless functions on the free tier (default memory/region, streaming enabled, RES2 idle-window → `retryable` mapping); **no database, queue, cache, or bucket** (zero-storage mandate SEC2/SCALE7); platform TLS + CDN for static assets; in-memory per-instance rate limits only (SEC5/6, best-effort).
- **Secrets:** `VELONA_API_KEY` lives only as a Vercel sensitive/secret env var (production + preview), read at runtime by `ModelGateway` alone (AUTHZ1); rotated by updating the value + redeploying; **CI never holds a key** (tests run against a mocked gateway).
- **CI/CD:** GitHub Actions runs `tsc --noEmit` + vitest (u3/u2/u1) + the bundle-budget assert per PR; merge to `main` triggers the platform build+deploy (`next build` exporting u1's shell); post-deploy smoke = shell loads + error-envelope shape; rollback = one click.
- **Monitoring:** metrics derived from the run log families (`source_stage`/`model_stream`/`report_assembly` durations, partials, retries, rate-limits, PDF timing) against the NFR thresholds; 5 SLIs with SLO targets; **no automated alerting or tracing vendor** (OBS6–8) — grep-recipe dashboards over platform logs, request-id/run-id correlation only.
- **Artifacts produced next:** `infrastructure-specification.md`, `monitoring-design.md`, `cicd-pipeline.md`, `traceability.json` (mapping the 10 NFRx.y ids to concrete resources/config), then `memory.md` diary.

Does this all look correct?

(Answered by the person in message f58317ff.)

[Answer]: Looks correct
