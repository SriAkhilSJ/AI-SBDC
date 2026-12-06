# Stage Re-Baseline — Honest Re-Audit (2026-12-04)

Trigger: the person asked "how did AIDLC pass?" after learning the shipped
research is an SBDC-**style first scan**, not SBDC-level depth. This document
re-audits every stage gate against what was actually built and re-baselines
the stages that must reopen.

## How the pipeline "passed" — the honest mechanism

AIDLC stage gates are **conformance gates**: each stage validates the work
against the artifacts of the stages before it, never against absolute product
quality. That is sound engineering — and it produced real results where the
artifacts were measurable: 198 tests green, NFR budgets met, seq-monotone
validated events, wire-format discipline, error-honesty paths, accessibility
testids. Those passes are genuine.

But substance escaped through two cracks:

1. **Unquantified words.** "deep analysis / pure SBDC quality" never got a
   measurable floor (word counts, required analysis blocks, citations). A
   250-350-word section from ≤6 KB of news snippets formally satisfies a
   requirement that says only "deep analysis".
2. **Proxy verification.** AC4.2.1 requires "a PDF **containing the deep
   analysis and graphs**". The build-and-test traceability marked it `true`
   pointing at download plumbing (`PdfClient.test.ts`, `http/handlers.ts`,
   `schemas/pdf.ts`) — none of which assert PDF *content*. The referenced
   `src/report/pdf.tsx` does not even exist (the real generator is
   `src/report/pdf.ts`, a text-only pdfkit renderer with zero chart code).

## Stage-by-stage verdict

| Stage | Artifact says | Honest verdict |
|---|---|---|
| 1.1 intent-capture | Success metric: "PDF with deep analysis, research, and **graphs** — 'pure SBDC' quality" | Recorded correctly. This is the bar |
| 1.3 feasibility | Sources Q-answer: "government stats, news, trend sites"; R4 mitigation: "**generate charts server-side**" | Plan was right. The build later did neither |
| 1.4 scope-definition | Cuts: paid feeds, accounts/billing, mobile app. **Depth and graphs NOT cut** | Correct pass. The MVP cut did not remove the bar |
| 1.2 market-research | — | **Skipped in the stage plan** — so no TAM/competitor/market-size artifacts ever entered the funnel. The depth vacuum starts here |
| 2.3 requirements | FR4: "PDF with deep analysis **and graphs**"; FR2.1: "free/public sources" | FR4 carried the bar. "Deep analysis" left unquantified — the fatal looseness |
| 2.4 user-stories | AC4.2.1: "a PDF containing the deep analysis **and graphs**" | Correct pass. AC is binary and clear |
| 2.6–2.8 domain/contract | Section/report events; `citations` field exists in sectionEventSchema but unused | Contracts honest but **no chart-data or economics block was ever specified** — design under-specified relative to FR4 |
| 3.5 code-generation | Sections 120–350 words; sources = Google News RSS only; pdf.ts text-only | **Downgrade in build**: source class (gov stats/trend sites → news RSS) and charts silently dropped |
| 3.6 build-and-test | AC4.2.1 → `true` via download-plumbing tests; pdf.tsx path dead | **FAIL by its own criteria.** Proxy verification; false traceability row |
| 3.7 ci-pipeline | Live smoke: pdf 200 `application/pdf` 3038 B | Smoke asserts existence, not content — same proxy gap |

### Hard findings (product fails its own accepted criteria)

- **F1 — AC4.2.1 / FR4 "graphs": NOT MET.** No chart code exists anywhere.
  Feasibility R4's own mitigation was never implemented. Traceability row
  corrected to `false` in `construction/build-and-test/cross-unit-traceability.md`.
- **F2 — "deep analysis": met only in the letter of an unquantified phrase.**
  Real output: ~250-350 words/sector from ≤6 KB of news snippets; no
  competitors table, no unit economics, no sizing, no citations rendered.
- **F3 — source class downgraded:** feasibility answer named government stats
  and trend sites; only Google News RSS shipped. FR2.1's "free/public sources"
  passes literally — substantively weaker than planned.
- **F4 — bookkeeping rot:** traceability cites `report/pdf.tsx` (nonexistent).

## Re-baselined stages (reopen in this order)

| # | Stage to reopen | Must now produce — with quantified exit criteria |
|---|---|---|
| R1 | 1.4 scope-definition (re-cut) | Explicit decision record: keep "graphs + deep analysis" in v1.1 (recommended — feasibility already scoped it free-tier-safe) or formally descope it and amend the intent success metric. No silent middle ground |
| R2 | 2.3 requirements v2 | Quantify depth: Deep = per-sector {demand evidence with sources, named competitor landscape, unit-economics band (capex/margin/break-even), risks, first steps, ≥3 citations}; report contains **≥2 rendered charts** (e.g. demand-signal bar, cost/margin breakdown); new FRs: regulatory checklist (state-scoped), source classes ≥2 of {gov stats, news, trends/places}; `citations` field required non-empty |
| R3 | 2.4 user-stories v2 | Rewrite AC4.2.1 with content assertions: "PDF text extraction contains the sector sections AND ≥2 chart images/paths"; depth ACs get word-floor and block-count floors |
| R4 | 2.6–2.8 design/contracts | Chart-data schema (series/labels), report payload += `economics` + `regulation` + `citations[]`; pdf renderer spec includes server-side chart drawing (feasibility R4 mitigation, pdfkit supports vector primitives) |
| R5 | 3.5 construction | Source adapters: data.gov.in / MSME-Udyam, a trend/places source, keep news RSS; unit-economics template per sector; server-side charts in `report/pdf.ts`; surface citations in StreamView |
| R6 | 3.6 build-and-test v2 | Tests assert CONTENT (pdf text/objects extracted in tests), not just MIME type; every FR/AC row in traceability must point at an assertion that fails when the FR breaks (no proxies); repair dead paths |
| R7 | NFR/perf pass | Re-budget: more sources + charts raise the stream and pdf ceilings (NFR1.2, NFR1.6, pdf cap) — re-measure the 53s/60s numbers |

Until R1–R6 land, the honest product claim stays: **"SBDC-style sector
first-scan on live place-scoped news"** — not "pure SBDC research".
