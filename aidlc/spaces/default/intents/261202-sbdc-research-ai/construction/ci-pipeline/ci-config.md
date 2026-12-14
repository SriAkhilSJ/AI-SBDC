# CI Pipeline Configuration — AI-SBDC

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/ci-pipeline/`
Date: 2026-12-06 · Tool: GitHub Actions · Branch strategy: trunk-based on `main` with short-lived feature branches and PR review before merge.

## Trigger policy

- `pull_request` to `main`: run the full CI pipeline (build + test + gates).
- `push` to `main`: run the full CI pipeline (post-merge verification; Vercel Git deploy-on-merge handles deployment).
- `workflow_dispatch`: manual re-run (used by the existing live-smoke/live-proof harness).
- No scheduled runs for MVP.

## Job graph (sequential where dependent, parallel where independent)

```
install  ->  build-contracts (u3)  ->  build-shell (u1)  ->  build-api (u2, syncs u1's dist into public/shell)
                                      \->  test-contracts (u3)
                                      \->  test-shell (u1)
                                      \->  test-api (u2)
```

1. **install** — `npm ci` in each package (u3, u1, u2). Cache `~/.npm` keyed on each `package-lock.json`.
2. **build-contracts** — `cd u3-contracts && npx tsc --noEmit` (type-only; u3 ships types, no emit). Must pass before u1/u2 tests (file: dependency).
3. **build-shell** — `cd u1-shell && npm run build` (vite build + bundle-budget assertion). Depends on u3 built (file: link).
4. **build-api** — `cd u2-research-api && npm run build` (prebuild runs `scripts/sync-shell.mjs` to copy `u1-shell/dist` → `public/shell`; then `next build`). Depends on u1 built.
5. **test-contracts** — `cd u3-contracts && npx vitest run --coverage` (floor 80% lines; actual 100%).
6. **test-shell** — `cd u1-shell && npx tsc --noEmit && npx vitest run --coverage` (floor 80%; actual 83.04%).
7. **test-api** — `cd u2-research-api && npx tsc --noEmit && npx vitest run --coverage` (floor 80%; actual 95.01%).

## Concurrency & caching

- `concurrency: group: ci-${{ github.ref }}, cancel-in-progress: true` on PRs to save runner minutes.
- npm cache per package lockfile; vite/next build caches where the tools support them.
- No artifact upload for MVP (Vercel builds from Git; u3 consumed via file: dependency at build time).

## Environment / secrets

- `VELONA_API_KEY` is NOT needed for CI (tests never call the live provider; build/test use fixtures and mocked gateways).
- Vercel project env holds `VELONA_API_KEY`, `MODEL_NAME`, `MODEL_BASE_URL` for runtime; CI never touches them.
- No secrets in the workflow file.

## Deployment

- Deployment is owned by Vercel Git integration: merge to `main` triggers a production deploy of u2 (which serves the built u1 shell at `/`).
- CI does not deploy; it gates the merge. PR preview deployments are provided by Vercel automatically.

## Notes

- `scripts/sync-shell.mjs` (u2) fails the build if `u1-shell/dist` is missing — CI ordering above guarantees u1 builds first.
- Live-provider / browser-engine evidence is out of CI scope (recorded as known limitations in build-and-test-summary.md); CI proves the server-side and jsdom evidence only.
- The existing `.github/workflows/live-smoke.yml` and `live-proof.yml` remain separate, manual/triggered harnesses and are not part of this gate.
