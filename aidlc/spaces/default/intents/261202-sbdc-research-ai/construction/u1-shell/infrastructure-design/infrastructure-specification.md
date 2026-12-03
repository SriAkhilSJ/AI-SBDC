# Infrastructure Specification — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/infrastructure-design/`
Date: 2026-12-03
Stage: Infrastructure Design (stage 16 of 19), unit `u1-shell` (kind: ui), Full mode. Summary confirmed before writing (auth 0508c8fb).
Answers: Q1 A (Vercel static free tier), Q2 A (zero-dependency observability).

## Inputs

Consumes for this stage: `performance-design.md`, `security-design.md`, `logical-components.md`, `components.md`, `functional-spec.md`, `contract-summary.md`, and `rules.md` (u3 contract rules honored by the shell).

## Topology (u1 is a static client — nothing to provision)

```
GitHub repo (main, trunk-based)
   └─ GitHub Actions (free runners) ── verify → build → BundleBudget assert
          └─ Vercel static project (free tier) ── serves dist/ over HTTPS
                 ├─ production:  main → production deployment (default *.vercel.app domain for MVP)
                 └─ preview:     pull request → preview deployment (per-PR URL)
```

- No servers, no database, no containers, no serverless functions **for this unit** — `dist/` is the entire runtime footprint. (The u2 API joins the same Vercel project later as its own serverless functions; Q1 A chose Vercel precisely so that unification has one platform.)
- Local development: Vite dev server; no local production-serve requirement.

## Build & environment (NFR3.1 mechanism at the infra layer)

| Concern | Rule |
|---------|------|
| Client secrets | **None exist.** No `VITE_*` secret variables are ever defined in Vercel or CI; the build must succeed with zero environment variables. A CI step asserts the env namespace is empty of secret-shaped names. |
| Public config | Any future public value (API base path) is first-party `/api/*` relative — no absolute third-party origins baked in (NFR3.5) |
| Secrets storage | Vercel project env + GitHub Secrets hold **server-side only** values (u2's key later) — never in the client build graph |

## Caching & headers (supports NFR1.2, enforces NFR3.5)

| Asset | Cache-Control | Why |
|-------|---------------|-----|
| Hashed assets (`assets/*-[hash].js/css`) | `public, max-age=31536000, immutable` | Free CDN edge cache; repeat loads are instant (NFR1.2 budget) |
| `index.html` | `no-cache` (revalidate every load) | New deploys take effect immediately; entry never serves stale code |
| Everything | HTTPS-only, HSTS enabled (platform default + explicit header), `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-Frame-Options: DENY` | Aligns with u3's security-header answer (A) at the static edge |

SPA behavior: all routes fall back to `index.html` (the app is state-based with no router — fallback exists only so deep paths don't 404).

## Domain & release

- MVP: Vercel's default domain — zero cost, zero DNS work (release-stage concern: custom domain is post-MVP and free-tier compatible).
- Rollback: Vercel instant rollback to any previous deployment (free) — the CI record links each deploy to its git SHA.

## What is explicitly NOT in u1's infrastructure

Containers, IaC/Terraform, CDN contracts, load tests, multi-environment matrix (production + PR previews suffice for the MVP), paid tiers of anything.
