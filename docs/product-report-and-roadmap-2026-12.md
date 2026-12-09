# SBDC Research Desk — Product Report & Path to Product-Mid

**Date:** 2026-12-06 · **Branch merged:** `arena/021bc91b-ai-sbdc` → `main` (PR #2, merge `68c3bfb`) · **Status:** live on the Vercel alias

---

## Part I — Product report

### 1. What this product is

A small-business research desk for Indian entrepreneurs. You describe a **business idea** and a **place**; the product researches it live — streaming like an AI chat — and hands you a **business case file**: demand signals, local help, regulatory checklist, unit economics, research charts, and an advisor checklist of **your next steps**, downloadable as a research-paper-quality PDF. The research follows **your** idea, not a fixed sector menu.

### 2. Feature inventory — every claim with its evidence

| # | Capability | State | Evidence |
|---|-----------|-------|----------|
| 1 | Idea-following sector planning (FR10): model frames 4–5 candidate sectors from the idea text; fixed catalogue is fallback only | **Shipped** | `src/pipeline/planner.ts`, `tests/planner.spec.ts`, live proof: "Protein-preserved healthy snacks" → *Protein Snack Preservation Technology*, *Clean-Label Protein Snack Brand* (`audit/live-proof.md`) |
| 2 | ChatGPT-style token streaming (deltas) with progress narration | **Shipped** | SSE contract `u3/src/schemas/events.ts`, `tests/streaming.scenarios.spec.ts` |
| 3 | Business case file: brief, charts, economics, regulations, local help | **Shipped** | `u1 ResultView`, live reports in `audit/live-proof.md` |
| 4 | "Your next steps" advisor checklist — always present (model-written or curated baseline) | **Shipped** | `u2 report/templates.ts` `advisorSteps()`, asserted in live-proof workflow |
| 5 | Research-paper PDF — typography, abstract, works cited, vector charts | **Shipped** | `u2 report/pdf.ts`, `sample-research-report.pdf`, `tests/report.depth.spec.ts` |
| 6 | Stateless PDF download (works across serverless restarts) + Print/Save-as-PDF fallback | **Shipped** | `POST /api/report/pdf`, `tests/pdf-route.spec.ts`, `u1 PdfClient` |
| 7 | No-vanish streaming (case file ADDS below the streamed notes; nothing disappears) | **Shipped** | pinned by `u1 tests/App.flow.test.tsx` |
| 8 | Source citations per section + honest "unverified / thin sources" language | **Shipped** | section `citations`, niche-first prompt rule in `builder.ts` |
| 9 | Depth control (short/deep) end-to-end incl. PDF | **Shipped** | contract `StartRunRequestSchema`, `report.depth.spec.ts` |
| 10 | Run history / saved case files | **Shipped (limited)** | `HistoryStore` — **browser-local only**; device-bound, not an account |
| 11 | Live-proof dynamism harness (nonce-stamped proof runs, in-repo evidence) | **Shipped** | `.github/workflows/live-proof.yml`, 6 SUCCESS runs recorded in `audit/live-proof.md` |
| 12 | Trust machinery: every run proves it is generated, never canned | **Shipped** | nonce assertions, runId self-describing decode, raw evidence committed by the runner |

### 3. Architecture snapshot

```
u1-shell (React + Vite)  ──┐  chat-style UI, streaming client, case file
u3-contracts (zod)       ──┤  named re-export contract surface (single source of truth)
u2-research-api (Next)   ──┘  one function: POST /api/runs · GET stream · POST pdf · POST /api/report/pdf (stateless)
     │
     ├─ planner.ts    model frames sectors from the idea (sanitized; URL templates fixed — SSRF rule intact)
     ├─ feeds         Google News RSS + OpenStreetMap Overpass (fixed URL templates, place-bound)
     ├─ orchestrator  fetch → draft sections (model, streamed) → recommendation → validated report
     └─ pdf.ts        research-paper renderer (pdfkit, AFM fonts, h() only)
```

- **Hosting:** Vercel (rootDirectory `u2-research-api`); **model:** velona.in gateway (`z-ai/glm-5.3-flash`); run store is per-instance by design (BR6.5 — the server persists nothing).
- **Bundle budget:** 98,393 B gzip / 153,600 limit — OK (`docs/nfr-budget-report.md`).

### 4. Verification ledger (truth)

| Gate | Result |
|------|--------|
| Tests | **220 green** — u1 79 / u2 92 / u3 49 |
| Type-checks & builds | u1 `tsc` + BundleBudget OK · u2 `next build` green |
| Live proofs | runs 47612288174, 47612878628, 47614530920, 47624750546, 47625307796, 47625544186 — all **SUCCESS**, raw generated responses committed to `audit/live-proof.md` |
| Regression guard | live-proof workflow asserts charts / economics / regulation / checklist / place-binding / nonce-not-leaked on every run |

### 5. Known gaps and risks (stated plainly)

1. **Persistence** — case files live in the browser (localStorage). Clear data / new device = lost. No accounts.
2. **Source thinness** — niche ideas can yield few direct sources; the product says so honestly, but thin is thin. Only two source families (news RSS, OSM).
3. **Single language** — English only. India's entrepreneurs need Kannada/Hindi.
4. **Mobile UI** — functionally correct, but the design pass for "feels like a real service on a phone" is one iteration old (user verdict: "UI not good").
5. **Run continuity** — per-instance run store means a dropped stream is not resumable (delivered reports remain downloadable statelessly).
6. **Model dependency** — one gateway, one model; no fallback model; cost per run not instrumented.
7. **No product analytics** — we cannot yet answer "how many runs complete" or "where users drop off".
8. **Regulation depth** — a generic MSME pack + FSSAI appears in practice; per-category packs are not systematic.

---

## Part II — Timetable: Product-Mid (Beta-1) by 2026-12-31

### What "Product-Mid" means (the sign-off checklist)

> A real entrepreneur, on a phone, can rely on it for one real decision.

| Product-Mid criterion | Today | Target by Dec 31 |
|---|---|---|
| 1. Research follows the idea, honest about evidence | ✅ done | keep |
| 2. Case file + next steps + PDF, every run | ✅ done | keep |
| 3. **Case files survive the device** (export/import + shareable link) | ❌ | ✅ |
| 4. **Source reliability pass** (3rd source family, retry tuning, thin-source rate < 20% of runs) | ❌ | ✅ |
| 5. **Trust layer v1** (evidence meter, per-claim citation coverage in the case file) | partial | ✅ |
| 6. **Mobile design pass** ("feels like my SBDC" on a phone) | ❌ | ✅ |
| 7. **Ops basics** (uptime check, error tracking, run-completion metric) | ❌ | ✅ |
| 8. **Pilot pack ready**: 5 real entrepreneurs recruited, feedback script, metrics sheet | ❌ | ✅ |
| 9. Localization (Kannada/Hindi) | ❌ | ⛔ → Q1 |
| 10. Accounts + cross-device history sync | ❌ | ⛔ → Q1 |

### The schedule (4 weeks, agent-assisted build sessions)

**Week 1 — Mon 7 – Sat 13 Dec · "Keep the data"**
- Case-file export/import (JSON) + **shareable self-contained case-file links** (report encoded in the URL — stateless, keeps BR6.5 "server persists nothing"). *DoD: a case file opened on a second phone via link renders identically; test pinned.*
- Instrumentation: run-completion + failure-code counters to a lightweight log sink. *DoD: one metric query answers "completion rate this week".*
- **Fri 12 Dec checkpoint #1** — demo: export → link → second device.

**Week 2 — Mon 14 – Sat 20 Dec · "Trust the content"**
- Source reliability: add a 3rd source family (e.g., Bing News / local business listings), feed retry & backoff tuning, per-sector source-quality score. *DoD: thin-source rate measured before/after on a 10-run sample; live-proof re-run green.*
- Trust layer v1 in the case file: evidence meter + "what is verified vs model inference" labels per block. *DoD: pinned UI test + one live proof run showing the labels.*
- **Fri 18 Dec checkpoint #2** — demo: same protein-snacks prompt, before/after source scores.

**Week 3 — Mon 21 – Sat 27 Dec · "Feel the service"**
- Mobile design pass: intake, case file, actions (big targets, clean typography, sticky actions), print stylesheet review. *DoD: your verdict on a phone — the acceptance test is literally you saying it feels like an SBDC.*
- Ops: uptime check on the alias + error tracking + alert email. *DoD: a synthetic run fires daily and its result is visible.*
- **Fri 25 Dec checkpoint #3** — demo on a real phone (this is the "UI not good" verdict gate).

**Week 4 — Mon 28 – Fri 31 Dec · "Prepare the pilot"**
- Pilot pack: 5 entrepreneurs identified, consent + feedback script + metrics sheet; run 3 supervised real sessions end-to-end.
- Freeze scope; regression suite (220+) green; live-proof × 3 runs green; write the Beta-1 sign-off against the checklist above.
- **Wed 31 Dec — Product-Mid preparation COMPLETE** (criteria 1–8 signed off; 9–10 explicitly deferred).

### Explicitly OUT by 31 Dec (honest cuts → Q1 2027)

- Kannada/Hindi localization · accounts & cross-device sync · WhatsApp delivery · competitor-mapping module · per-category regulation packs · multi-model fallback · pricing/billing.

### Timetable risks

| Risk | Mitigation |
|------|-----------|
| Source work overruns (external APIs flaky) | 3rd family is additive; Week 2 gate measures the thin-rate either way — evidence, not promises |
| Holiday slowdown (late Dec) | Week 4 is pilot *preparation*, not new build; freeze at Dec 28 |
| "Feels right" is subjective | Checkpoint #3 IS your verdict; if it fails, Week 4 absorbs one more design iteration before pilot prep |
| Model/gateway outage | Live-proof + uptime check detect it within a day; add a queued-retry banner rather than a second model in December |

### Definition of "Product-Mid preparation complete" (Dec 31 sign-off)

- [ ] Criteria 1–8 above checked with artifacts
- [ ] 220+ tests green, builds green, bundle budget OK
- [ ] 3 consecutive live-proof runs SUCCESS on the frozen build
- [ ] Pilot pack delivered (recruits, script, metrics) and 3 supervised sessions logged
- [ ] This document updated with actual vs planned — bluntness preserved

---

*Everything above follows the house rule: proof over claims. Every "done" names its artifact; every "target" names its definition of done. If a date slips, the document gets amended with the reason — not quietly re-dated.*
