# Tech Stack Decisions — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u2-research-api` (kind: service). Summary confirmation OFF; the web-framework decision was already taken at u3 NFR Requirements (Next.js on Vercel free tier) — this file records the service's full stack against that decision and the zero-paid-budget mandate.

## Inputs

Consumes for this stage: `functional-design/functional-spec.md`, `rules.md`, `requirements.md`, `contract-summary.md`, `construction/u3-contracts/nfr-requirements/tech-stack-decisions.md` (parent decision), `construction/u1-shell/nfr-requirements/tech-stack-decisions.md` (peer stack — same language/test posture).

## Technology Selections

| Area | Choice | Rationale |
|------|--------|-----------|
| Runtime/framework | **Next.js (App Router route handlers) on Vercel free tier** | The u3 parent decision: free hosting mandate; route handlers stream SSE (`text/event-stream`) natively via `ReadableStream` responses; one deploy covers API + PDF function. |
| Language | TypeScript (strict) | One language across u3 contracts, u2 services, u1 shell; `tsc --noEmit` is a hard gate everywhere. |
| Contract types | `@sbdc/contracts` via `file:../u3-contracts` | Single source of truth: u2 validates inbound bodies with the same zod schemas u3 ships; no re-declared interfaces (atomic-change rule). |
| Input validation | zod at every route boundary | construction Security (validate at boundaries); invalid → `400 validation` before any provider work (NFR1.6). |
| Model access | Direct `fetch` to the OpenAI-compatible endpoint (chat-completions-style streaming) | Contract decision: conform to the external standard; no SDK dependency; `ModelGateway` owns the only fetch that carries the key (AUTHZ1). |
| Research feeds | Server-side `fetch` against a **fixed sector→endpoints catalogue** with short timeouts | FD Q1/Q2 A (A/A): catalogue is code-reviewed data, not user input (SSRF impossible — see security threats); all-fail → `partial` sections. |
| PDF | `@react-pdf/renderer` inside the `generate PDF` route handler | u3 parent decision (Q3 A): consistent, testable, server-side; bytes streamed back, nothing stored (SEC2). |
| Rate limiting | In-memory per-instance counters (SEC5/SEC6) | Free tier has no shared store; honest best-effort control; no Redis/paid KV (zero budget). |
| Persistence | **None** (no DB, no ORM, no queue, no object storage) | FD Q2 A + project.md: history is browser localStorage only; SEC2 is a hard requirement, not a default. |
| State | Per-request only (run state lives inside its own SSE response lifecycle) | Enables config-free scale-out (SCALE4) and crash-clean semantics (RECOV1). |
| Testing | vitest (node environment) + supertest-style route invocation via `next` test helpers as needed | Mirrors u1/u3 minimal tooling; happy path + ≥2 edge cases per behaviour; mocked gateway/feeds (no live key in CI). |
| Lint/format | None (no ESLint/Prettier) | Same posture as u1/u3: `tsc --noEmit` + tests are the gates. |

## Compatibility (NFR2)

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| NFR2.1 | **N/A for this unit**: accessibility is a shell concern (u1-shell owns NFR2). u2 emits only JSON and SSE byte streams — no markup, no interactive controls, nothing to make accessible server-side; the privacy notice and hints it enables are rendered by u1. | NFR2, story-map (u1 owns shell rows) |

## Cold-start & retry posture (NFR5)

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| NFR5.1 | Free-tier cold starts are tolerated end-to-end: any request exceeding the hosting idle window maps to `503 code: retryable` (retryable: true) with capped jittered backoff ≤ 3 client-side, then the shell's manual Retry — never an error page (reliability-requirements FAULT rows operationalise this). | NFR5, contract error table, u3 NFR5.1 |

## Maintainability

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| MT1 | Routes are thin handlers over named service modules (`ResearchOrchestrator`, `ModelGateway`, `ReportBuilder` — FD entities) so tests target services directly; contract types flow only from `@sbdc/contracts`; every behaviour ships with happy path + ≥2 edge-case tests (construction Testing Standards). | FD entities, construction standards, u1/u3 posture |

## Build & run commands (recorded for the plan)

- Dev: `npm run dev` (Next.js)
- Verify (unit): `npx tsc --noEmit && npx vitest run`
- Build: `next build` (platform deploy builds this; local build is the gate)

## Rejected Alternatives

- **Hosted database (e.g. Supabase free)**: rejected — violates the no-persistence/no-accounts decisions (SEC2, project.md Mandated); the connected Supabase app is intentionally unused.
- **Redis/KV for rate limits**: rejected — account-bearing and beyond best-effort needs (SEC6).
- **Provider SDK (`openai` package)**: rejected — direct fetch keeps the dependency surface at zero and matches the contract's "conform, don't re-specify" stance.
- **WebSocket transport**: rejected at Contract Design (SSE chosen) — poor fit for free-tier serverless.
- **External APM/tracing vendor**: rejected — paid; OBS7 covers the MVP.
- **Express/Fastify standalone server**: rejected — would need its own hosting (paid or account-bearing); Next.js route handlers ride the already-chosen free tier.
