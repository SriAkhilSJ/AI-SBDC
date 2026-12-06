# Logical Components — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u2-research-api` (kind: service), Full mode. Summary confirmation OFF for this stage.
Answers: Q1 A, Q2 A, Q3 A, Q4 A (`FeedClient` named as a logical boundary).

## Inputs

Consumes for this stage: all five nfr-requirements artifacts, `tech-stack-decisions.md` (MT1: thin routes over named modules), `functional-design/functional-spec.md` (entities: ResearchOrchestrator, ModelGateway, ReportBuilder; run state machine), `inception/contract-design/contract-summary.md` (boundaries: shell⇄API, API→model provider), `nfr-requirements/security-requirements.md` (threat table's two trust boundaries).

## Purpose of this view

This is the component-level map of **where the NFR patterns apply** — service boundaries, failure domains, blast radius, isolation strategy, shared resources — bridging the NFR designs above with Infrastructure Design. It is one deployable service; these are logical seams inside it (plus its external counterparts), not separately deployed units.

## Component inventory

```yaml
unit: u2-research-api
kind: service
components:
  - name: RouteEdge
    owns: [zod validation, per-IP rate buckets, envelope mapping, request-id minting]
    nfr_patterns: [NFR1.6, SEC5, SEC6, NFR4.2, OBS1]
  - name: ResearchOrchestrator
    owns: [run state machine, pipeline scheduling, progress narration, terminal-event gating]
    nfr_patterns: [NFR1.1, NFR1.2, NFR5.1, FAULT2, FAULT3, DEGR2, OBS2]
  - name: ModelGateway
    owns: [provider streaming, key custody, in-run retry <=3 jittered, delta flushing]
    nfr_patterns: [AUTHZ1, NFR3.1, NFR1.5, NFR4.1, Q2 A]
  - name: FeedClient
    owns: [fixed-catalogue validation, per-feed 5s timeout, parallel fetch, untrusted-content hand-off]
    nfr_patterns: [Q1 A, Q4 A, SEC-SSRF, SEC-poisoned-content, DEGR1]
  - name: ReportBuilder
    owns: [report assembly, payload validation, 32KB chunking, PDF byte production]
    nfr_patterns: [NFR1.3, NFR1.4, RES1, FAULT4]
external:
  - name: Model provider (OpenAI-compatible)
  - name: Public feed sources (fixed catalogue)
  - name: Platform edge + function runtime (Vercel free tier)
  - name: Browser shell (u1-shell, consumer)
```

Notes:
- `ResearchRun` is the entity flowing through these components (FD `entities.md`), not a component itself.
- `FeedClient` (Q4 A) may live inside the orchestrator's code — the boundary is named so the threat mitigations (catalogue SSRF guard, poisoned-content labelling) have a testable seam; its interface returns *labelled untrusted source material*, never raw fetch output.

## Service boundaries & interaction patterns

| Boundary | Mechanism | Failure behaviour |
|----------|-----------|-------------------|
| Shell ⇄ RouteEdge | SSE + REST/JSON over same-origin HTTPS (Contract 1) | Standard envelope; `retryable`/`unavailable`/`429` per the contract error table |
| ResearchOrchestrator ⇄ ModelGateway | In-process call (same runtime) | Dropped streams retried ≤ 3 jittered (Q2 A) then `error retryable` |
| ResearchOrchestrator ⇄ FeedClient | In-process call | Single attempt, 5 s timeout; failure → `partial` section (DEGR1) |
| ModelGateway ⇄ Model provider | HTTPS streaming (Contract 2, external standard) | `unavailable` (key) / `retryable` (idle/cold) / `interrupted` (mid-run) |
| FeedClient ⇄ Public feeds | HTTPS GET (fixed catalogue only) | Per-feed timeout → partial |
| ReportBuilder ⇄ Platform runtime | In-process render (`@react-pdf/renderer`) | `retryable` envelope (FAULT4) |

## Failure domains & blast radius

| Failure | Domain | Blast radius | User-visible effect |
|---------|--------|--------------|---------------------|
| One dead feed | one section of one run | 1 section ⚠ `partial` | Report completes with a labelled gap |
| Provider stream drop | one run | that run only (retries ≤ 3, then terminal `error`) | `interrupted`/`retryable` + manual Retry |
| Key missing/exhausted | **global** (env config) | all new runs on all instances | `503 unavailable` with defined copy |
| Instance death | one instance | its in-flight runs only (≤ ~5) | `interrupted`/`retryable`; Retry restarts fresh (RECOV1) |
| Feed catalog error | all runs' source stage | sections degrade to `partial` everywhere | Runs still complete (DEGR2) |
| Renderer OOM | one PDF request | that request | `retryable` envelope; research intact |

The two **trust boundaries** are exactly the two choke points in the inventory: `ModelGateway` (the only key holder — AUTHZ1) and `FeedClient` (the only untrusted-content entry — Q4 A). A compromise of any other component cannot exfiltrate the key or fetch outside the catalogue.

## Component isolation strategy

- **No cross-request state anywhere** except `RouteEdge`'s per-IP counters (the one documented exception, SCALE3/SEC6). Every other component is pure-per-request, which is what makes instances interchangeable (SCALE4).
- `ModelGateway`'s interface returns streams/results — configuration (the key) never crosses its boundary.
- `FeedClient`'s interface returns labelled untrusted content — nothing downstream treats feed text as trusted (BR6.3); rendering-side sanitization is u1's boundary (NFR3.2 there).
- `ReportBuilder` is pure: run draft in, payload/PDF bytes out — trivially testable (MT1) and its 512 KB ceiling (RES1) is enforced at its boundary.

## Shared resource identification

| Resource | Shared by | Shape | Risk control |
|----------|-----------|-------|--------------|
| Provider key (env) | all instances | read-only secret | single-reader choke point (AUTHZ1), scrubbed errors (NFR3.1) |
| Per-IP counters | requests on one instance | in-memory map | best-effort only (SEC6); documented loosening under scale-out (SCALE6) |
| Sector catalogue | all runs | code constant, read-only | code-reviewed data, not user input (SSRF structurally impossible) |
| Platform log store | all instances | external (platform) | metadata-only lines (OBS3) |
| Platform function runtime | all instances | external | quotas surface as `retryable`/`429` (SCALE8) |
