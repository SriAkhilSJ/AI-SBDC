# NFR & Verification Budget Report — AI-SBDC live battery

Scope: the Build-and-Test loop-back on `arena/021bc91b-ai-sbdc`, final state
`b019338` (clean build, diagnostic header retired).

## 1. Acceptance status

| Suite | Result |
|---|---|
| u1-shell (vitest) | 70/70, coverage 83.04% |
| u2-research-api (vitest) | 79/79 (incl. 6 PDF-render regression tests) |
| u3-contracts (vitest) | 44/44, coverage 100% |
| **Local total** | **193/193** |
| **Live battery (live-smoke.yml, 16 checks)** | **16/16 — twice consecutive** (runs 47276651878, 47277708635) |

Live checks cover: shell hosting (200 + doctype + sync'd ~9 KB shell), auth
guard (2× 401 `invalid_api_key` envelope), POST /api/runs (5 run-ids, all
parseable), invalid-request 400 + Problem envelope, validation latency,
streaming run (12 progress / 5 sections / 1 complete / 0 error), and the
report PDF download (200 `application/pdf`, `%PDF-` magic, ~2.9 KB).

## 2. NFR findings

| NFR | Bound | Live measurement | Verdict |
|---|---|---|---|
| Validation latency (POST /api/runs) | 1.5 s battery bound (100 ms local handler budget) | 0.67–0.90 s best-of-3 (one 0.2 s warm sample) | PASS |
| Stream first byte | — | 0.62–1.01 s | PASS |
| Stream to completion | function budget 240 s | 31–53 s (model-dominated) | PASS |
| PDF render | function budget 120 s | 32–60 s incl. cross-instance rebuild | PASS |
| Error envelope (W4) | Problem JSON, never HTML | 400/401/404/503 all `application/json` Problem shapes | PASS |
| Key custody (SEC3) | never in logs/URLs/responses | log allowlist scalar-only; guard responses clean | PASS |

The ~0.7–0.9 s validation latency is platform overhead (Fluid wake + HTTPS +
edge routing), not handler work — the local handler budget is 100 ms. The
battery bound of 1.5 s accommodates it; a truly warm sample hit 0.2 s.

## 3. Debug-loop budget (PDF pipeline)

The PDF check drove the loop. Four distinct root causes, each proven and
fixed in order:

1. **JSX symbol mismatch** — Next's vendored React 19 jsx-runtime produced a
   symbol shape the renderer reconciler rejected (`#31`). Fixed with a local
   JSX-free `h()` factory (`ed2b201`).
2. **pdfkit standard fonts invisible to the bundler** — pdfkit loads AFM data
   via a dynamic `require('./standard-fonts/<Name>')`; NFT tracing cannot see
   it and `serverExternalPackages`/`outputFileTracingIncludes` cannot fix it
   (three deployments proved this). Fixed by statically importing the 14 AFM
   modules and `registerStdFonts()` on both pdfkit entries
   (`57a31b7`, `9ddc7a7`).
3. **FontStore eager-init leaves `data` null** — `@react-pdf/font` loads the
   standard variants through pdfkit at import time and swallows the
   bundled-mode failure; layout then dies in textkit on `null.unitsPerEm`.
   Fixed by warming all 12 standard variants via `Font.load()` after
   registration (`e62b6f4`) — proven against a faithful hidden-directory
   repro before shipping.
4. **Cross-instance rebuild flake** — the PDF endpoint re-executes the run on
   a cold instance; one all-feeds-failed pass (AC2.4.2) 404'd a healthy run.
   Fixed with a bounded 3-pass rebuild retry (`c664ab5`).

Sunk cost: 13 deploy+smoke verification rounds (~20 min wall each), 2 failed
approaches (externals, tracing includes) worth ~6 rounds. The remaining
rounds were mechanical verification.

## 4. Rollback (RECOV2)

One click: Vercel → project `ai-sbdc` → Deployments → promote any previous
READY deployment. All deployments from `ed2b201` onward are green builds.

## 5. Deferred

- `ci-pipeline` construction stage (loaded, deferred) — produces
  `ci-config.md`, `quality-gates.md`, `ci-pipeline-questions.md` from
  `code-summary.md`; awaiting go-ahead.

## Re-baseline R7 (2026-12-04, 8e43849)
Depth features added (2 SVG charts, economics band, checklist, citations, OSM source
class). Live smoke 47415327022 = 16/0 within existing caps: stream ≤53s and pdf ≤110s
budgets unchanged (charts render as vector primitives — negligible PDF cost; OSM runs
in the existing 5s per-feed envelope, parallel). No budget revision required; numbers
re-validated live.
