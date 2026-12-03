# Build Instructions — Build and Test (AI-SBDC)

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/build-and-test/`
Date: 2026-12-03 · Multi-package intent: `u3-contracts` (library), `u1-shell` (Vite app), `u2-research-api` (Next.js app). No root package.json — every command runs inside its package.

Inputs consumed: `code-generation-plan.md` (approved build steps + Testing Contract), `unit-test-instructions.md` (per-unit run commands), `code-summary.md` (what was built and how to run).

## Dependency installation

```bash
cd u3-contracts && npm ci
cd ../u1-shell && npm ci
cd ../u2-research-api && npm install
```

(`u1-shell` gained one planned dev dependency this stage: `@vitest/coverage-v8@5.1.2`, matching its vitest 5 — its Testing Contract names coverage v8 and the floor run needs the provider.)

## Environment setup

- No secrets required for builds/tests (tests use a fake key via `tests/setup.ts`; the suite never touches the network).
- `u2-research-api/.env.example` documents `VELONA_API_KEY` (live runs only; added by the person in the Vercel dashboard — never in chat or CI logs).
- Optional for a live smoke: `VELONA_API_KEY` + outbound access to the model endpoint and Google News RSS.

## Build commands

```bash
cd u1-shell && npm run build          # vite build; BundleBudget must pass (≤150 KB gzip)
cd ../u2-research-api && npm run build # prebuild sync-shell copies u1-shell/dist → public/shell, then next build
```

Order matters: **u1 before u2** (u2's prebuild syncs u1's `dist` into `public/shell` so one origin serves shell + API).

## Build verification

- `u1-shell`: `BundleBudget: OK` line in output (total gzip < 153,600 B).
- `u2-research-api`: `sync-shell: copied u1-shell/dist -> public/shell`, `✓ Compiled successfully`, all 4 routes listed dynamic.
- `u3-contracts`: `npx tsc --noEmit` clean (library has no bundle step).

## Troubleshooting

- `MISSING DEPENDENCY: @vitest/coverage-v8` in u1 → `npm install -D @vitest/coverage-v8@5.1.2` (must match the vitest major).
- `u2` build serves fallback text instead of the shell at runtime → `public/shell` is populated at PREBUILD; a stale `.next` may predate the sync — rebuild u1 then u2.
- Google News unreachable (sandboxed runs) → runs degrade to `error: retryable` (whole-source failure path, AC2.4.2) — expected offline behaviour, not a bug.
