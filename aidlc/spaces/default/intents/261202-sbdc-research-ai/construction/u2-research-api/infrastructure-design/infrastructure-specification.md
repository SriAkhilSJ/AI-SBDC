# Infrastructure Specification — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/infrastructure-design/`
Date: 2026-12-03
Stage: Infrastructure Design (stage 16 of 19), unit `u2-research-api` (kind: service), Full mode. Summary confirmed before writing (auth 2a649d90).
Answers: Q1 A (prod + per-PR previews), Q2 A (GitHub Actions CI + Vercel Git deploy-on-merge), Q3 A (`VELONA_API_KEY` as Vercel secret env var), Q4 A (one Vercel project serving shell + API same-origin).

## Inputs

Consumes for this stage: `nfr-design/performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`, `inception/domain-design/components.md`, `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md`. Stack fixed by tech-stack decisions (Next.js App Router route handlers, Vercel free tier, TS strict, `@sbdc/contracts`, zod, direct-fetch OpenAI-compatible provider, `@react-pdf/renderer`); u1's hosting answers (Vercel static free tier) are honored, not re-decided.

## Deployment

| Facet | Choice | Rationale |
|---|---|---|
| Compute model | **Serverless** — Vercel Functions via Next.js App Router route handlers (`POST /api/runs`, `GET /api/runs/{runId}/stream` SSE, `POST /api/runs/{runId}/pdf`); no containers, no VMs | Zero-ops free tier; per-request scale-out matches the stateless design (SCALE5 — scale-out only, no scaling config to run); streaming responses supported (NFR1.3); one deploy covers API + PDF (tech-stack) |
| Networking topology | Platform-managed HTTPS ingress + CDN edge; **egress = outbound `fetch` only** to the fixed sector→feed catalogue and the model provider endpoint; no VPC/subnet/peering | Same-origin shell⇄API (contract-summary) — the shell and API live under one origin, no CORS surface; fixed catalogue makes SSRF impossible (security-design); no private networking exists to misconfigure |
| Storage strategy | **None** — no database, queue, cache, search index, or object bucket; only in-memory per-instance state (rate-limiter counters) | Zero-persistence mandate (SEC2/SCALE7): nothing to leak, breach, migrate, back up, or pay for; report history is client-side by design (FD W7) |
| Environments | **production** (`main`) + **preview** (every PR gets a free Vercel preview deployment = the staging check) + **local dev** (`npm run dev`) (Q1 A) | Solo zero-budget MVP: the preview URL *is* staging; no second project to drift; no promotion machinery |
| IaC approach | **None** — `vercel.json` + workflow files live in the repo (code-reviewed); project settings are the platform dashboard | Startup team.md: no Terraform/CDK ceremony; the whole surface is two config files a PR can review |
| Resource sizing | Platform defaults: standard function memory, default region (`iad1` as provisioned), duration within the free-tier function envelope; streaming enabled on the research route | RES2: the idle-window → `retryable` mapping is the in-code safety valve, not a timeout knob; free-tier limits are the budget (Performance "cost = 0") |
| Rollback | **One-click platform rollback** to any previous deployment (instant, atomic) | RECOV2: atomic pushes, no data to migrate, nothing to reconcile — old deployment serves again in seconds |
| Domains & TLS | Default `*.vercel.app` domain; platform-automatic TLS (SEC6); custom domain post-MVP | Zero cost, zero DNS work; HSTS/headers per u3 security-header answer at the edge (u1 infra spec) |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---|---|---|---|
| Vercel Functions (`/api/runs` family: POST start, GET stream, POST pdf) | compute | Standard memory, default region, free-tier duration envelope, response streaming enabled on `GET /api/runs/{runId}/stream` | Route handlers run the RouteEdge → ResearchOrchestrator → ModelGateway → ReportBuilder chain (logical-components); PDF renders in-process and streams bytes back |
| Vercel CDN / Edge Network | cdn | Hashed static assets `public, max-age=31536000, immutable`; `index.html` `no-cache`; **`/api/*` never cached** (dynamic passthrough so SSE first bytes flush immediately, NFR1.3) | Serves u1's shell from the same project (Q4 A); edge cache is the only "cache" in the system |
| Vercel DNS | dns | Platform-managed `*.vercel.app` | Custom domain = post-MVP, free-tier compatible |
| Vercel Environment Variables | secrets (config) | `VELONA_API_KEY` — type **sensitive/secret**, targets **production + preview** (already provisioned on project `ai-sbdc`) | The only secret in the system; read at call time by `ModelGateway` only (AUTHZ1); rotation = update value + redeploy |
| GitHub + GitHub Actions | ci/cd | Free runners; PR `verify` workflow + deploy-on-merge via Vercel Git integration | See `cicd-pipeline.md`; **no application secrets in CI** (mocked gateway/feeds in tests) |
| Database | database | **None — by design** | SEC2 zero-storage mandate |
| Cache (Redis/managed) | cache | **None — by design** | In-memory per-instance state only (SEC5/6 rate-limiter counters) |
| Queue / worker | queue | **None — by design** | The pipeline runs inside the one research invocation (async-at-POST within the function); SCALE7 |
| Search index | search | **None — by design** | Sector→feed catalogue is a fixed in-repo map |

## Shared Infrastructure

Multiple units share resources, so this section applies (Q4 A made sharing deliberate):

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|---|---|---|---|
| Vercel project `ai-sbdc` (framework: Next.js hosting API functions + built u1 static shell) | u2-research-api (owns deploy config + API functions) | u1-shell (its Vite `dist/` is exported into the project's static surface at build time) | One HTTPS origin; shell calls `/api/*` relative (same-origin contract); each unit keeps its own package/tests (u3 atomic-change rule) — only the deploy step joins |
| Env var `VELONA_API_KEY` | u2-research-api | u2 only (`ModelGateway`) | Server-side runtime read at call time; never in u1's build graph (u1 CI asserts zero `VITE_*` secret names); never in GitHub Actions; never in logs (constructed errors, security-design) |
| GitHub repo `SriAkhilSJ/AI-SBDC` + Actions workflows | all units (u1, u2, u3) | u1-shell, u2-research-api, u3-contracts | Workflow/config changes by PR review; repo holds zero secrets (deploy flows through Vercel's Git integration, not a token) |

## Secrets Management

| Concern | Rule |
|---|---|
| Storage | Vercel project env var `VELONA_API_KEY` (sensitive/secret, production + preview) — exists already; value never leaves the platform |
| Access | `ModelGateway` is the sole principal (AUTHZ1): env read at call time, attached to outbound provider requests only; errors built from the fixed copy table so the key cannot ride out through `JSON.stringify` (security-design) |
| Rotation | Update the value in the Vercel dashboard + redeploy; frequency: on suspicion or provider-side expiry only (nothing else touches it) |
| CI/CD | **Zero secrets in CI** — tests run against a mocked `ModelGateway` and mocked feeds; no deploy token (Git integration deploys); a secret-shape assert guards the client build graph (u1 rule) |
| Leakage channels closed | Never in code/git/logs/client bundle; no `/proc`-style introspection route exists; constructed-error envelope (NFR4.2) |

## Scaling Policy

| Trigger | Response | Limit / Note |
|---|---|---|
| Request volume up | Platform scale-out: more function instances automatically (fluid concurrency) | Free-tier envelope; nothing to configure (SCALE5) |
| Per-IP burst | In-memory rate limiter: 30 req/min general + 3 runs/min research (SEC5/6) | Best-effort per instance by design (no shared state); over-limit → 429 `{code:"rate_limited",retryable:true}` |
| Per-run burst (research storms) | 3-runs/min cap per IP; provider retries ≤ 3 jittered in-run (Q2 A) | No cross-run breaker (SCALE3/4) — the run dies with the invocation |
| Idle / cold | RES2: idle window is the safety valve → 503 `retryable`, client backs off ≤ 3 then manual Retry | Never an error page or hung socket (NFR5.1) |
| Cost ceiling | 0 (free tier): no paid tiers of anything, ever (MVP mandate) | Post-MVP needs are named in design docs, never pre-authorized |

## What is explicitly NOT in this infrastructure

Containers, Kubernetes, IaC/Terraform, VPC, managed database/cache/queue/search/object-storage, CDN contracts, load-test rigs, multi-region or multi-environment matrices (production + PR previews suffice), custom domains, paid tiers, cross-region replication, health-check routes (health is the route set itself — no dedicated route per functional spec).
