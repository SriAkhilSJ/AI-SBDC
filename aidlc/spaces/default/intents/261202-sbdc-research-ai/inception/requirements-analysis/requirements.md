# Requirements Analysis

Sources: intent statement (`ideation/intent-capture/intent-statement.md`), scope document (`ideation/scope-definition/scope-document.md`), team practices (`inception/practices-discovery/team-practices.md`), the confirmed answers in `requirements-analysis-questions.md` (Q1–Q5), and the verbatim initial project description (Undercover Billionaire / SBDC-style free research AI).

## Intent Analysis

The person wants a free, SBDC-style research AI for India: an aspiring entrepreneur types what they feel or want — including the place they care about — and the AI researches a shortlist of business sectors near that place, then tells them which sector to choose, with a trending-sector signal, a written problem statement, and contacts of recent startups, delivered as a downloadable deep-analysis PDF with graphs. The experience should feel like a chat: the research streams back live, and past reports sit in a left sidebar like ChatGPT. Success = the person can decide their sector from the report alone.

## Functional Requirements

### Input Capture

- **FR1** — The product accepts free text describing what the user feels or wants to build.
  - **FR1.1** — The input accepts emoji, unicode, and long text (up to a few thousand characters) without breaking.
  - **FR1.2** — The target place is read from the user's input text; when no place is specified, the product asks for the place before researching and never assumes a default market. [project rule]
  - **FR1.3** — Empty or whitespace-only input is blocked with an inline hint, and a double submit never starts two runs.

### Sector Research

- **FR2** — The product researches a fixed shortlist of 3–5 candidate sectors near the specified locality. [Q1]
  - **FR2.1** — Research uses free/public sources plus the AI model reached through the founder-provided OpenAI-compatible key; no live paid market-data feeds. [Q2 scope, feasibility]
  - **FR2.2** — The research streams back like an AI chat while it runs, with progress shown inline on the start screen. [project rule]
  - **FR2.3** — If the stream is interrupted, a plain-language error with Retry is shown; no half-written result is presented as complete.
  - **FR2.4** — When some sources fail but others succeed, the result labels which parts are incomplete.

### Recommendation Output

- **FR3** — The result recommends which sector to choose, including a trending-sector signal ("what's hot right now"). [intent, Q2 scope]
  - **FR3.1** — The result includes a written problem statement for the chosen sector. [Q2 scope]
  - **FR3.2** — The result includes contacts of recent startups, scoped to the place from the user's input text (their note: the text may specify the place, or else it depends). [Q2 feedback, Q4]

### Report

- **FR4** — The user can download a PDF report with deep analysis and graphs.
  - **FR4.1** — The user chooses report depth: Short or Deep. [Q2]
  - **FR4.2** — The PDF is downloaded to the device; there is no shareable link. [Q2 scope]

### History

- **FR5** — Past reports are saved and listed in a left sidebar like ChatGPT, reachable from every screen. [project rule, Q1 scope]
  - **FR5.1** — History is stored on the user's own device (no accounts exist in v1), with an empty state guiding the user to start their first research.

### Site Shell

- **FR6** — The product is a website that works in desktop and mobile browsers.
  - **FR6.1** — The start view uses a clean default look (brand not yet defined).

## Non-Functional Requirements

- **NFR1** — Research output streams incrementally for runs of any duration; no fixed time cap applies while streaming is active. [Q3]
- **NFR2** — The site meets sensible accessibility defaults: keyboard-operable controls, labeled inputs, readable contrast, and no color-only indicators. (Accessibility level not yet defined by the person — see Assumptions.)
- **NFR3** — The OpenAI-compatible key is loaded at runtime, never logged or shown in the interface or report; a basic privacy notice covers what users type.
- **NFR4** — When the model key is missing or exhausted, the product shows a clear "Research is temporarily unavailable" message and never renders a partial result as finished.
- **NFR5** — On free-tier hosting, cold starts are tolerated: requests that exceed the hosting idle window surface a retryable message rather than an error page.

## Constraints

- Website only — no mobile app; no accounts or billing; no live paid market-data feeds. [scope document]
- Zero paid budget for v1 — free hosting (Vercel, Render, Supabase style) and the founder-provided OpenAI-compatible key. [feasibility]
- Research is always scoped to the place from the user's input — never whole-world analysis. [project correction]
- Report history renders in a left sidebar like ChatGPT; the research response streams like an AI chat. [project Mandated]
- Reports are written in English. [Q5]
- Delivery practices: changes land via pull requests to `main`; thin end-to-end slice first; BDD (scenarios first) with an 80% line-coverage floor; standard language tooling for style. [team-practices]

## Assumptions

- **A1** — Device-local history is acceptable because v1 has no accounts; rationale: storage without identity must live on the device.
- **A2** — Accessibility stays on sensible defaults until the person defines a level (their answer: not yet defined).
- **A3** — "Sectors" means business categories comparable to cafe, brewery, and metal at that granularity; rationale: those are the person's own examples.
- **A4** — Startup contacts for a given place are obtainable from free/public sources; feasibility risk R3 covers shortfall.
- **A5** — A clean default visual style is acceptable while brand is undefined (rough-mockups: not yet defined).
- **A6** — Deployment follows the retained default (test version on merge, manual approval for production) until the free-hosting choice is made. [team-practices]

## Out of Scope

- Live paid market-data feeds; accounts or billing; a mobile app; shareable report links; a follow-up conversation about the same research; whole-world analysis. [scope document]

## Open Questions

- Deployment cadence and hosting tooling are not yet defined; revisit when the free-hosting choice is made. [team-practices]
- Regulatory floor: the "not yet defined" regulatory answer may still surface a specific requirement beyond the assumed privacy notice. [feasibility]

## Re-baseline R2 (2026-12-04) — quantified depth

"Deep analysis" (FR4) is now measurable. In Deep mode, each sector section MUST contain:
demand evidence with time signals, a named competitor landscape (names only when
sources name them), an unit-economics band, risks, and first steps; the section
carries ≥3 citations (source URLs actually used). Short mode stays a concise scan
but keeps citations. The report contains ≥2 rendered charts.

- **FR6** — The result includes an unit-economics band for the chosen sector:
  capex range, monthly cost range, margin range, break-even note, and a typical
  cost-structure breakdown (curated benchmark data, labeled as such — never
  model-invented numbers).
- **FR7** — The result includes a regulatory checklist for the chosen sector and
  country (India v1): licence/registration items with the issuing authority.
- **FR8** — Sections carry citations (URLs of sources actually used); the UI
  renders them and the PDF lists them.
- **FR9** — Research draws on ≥2 source classes per run where available: news,
  public/government open data, trend signals. Degradation rules (FR2.4) apply
  per source class.

Verification rule (re-baseline R6): every FR/AC traceability row must point at
an assertion that FAILS when the FR breaks. Proxy verification is a defect.

## Re-spec BR3.1 → FR10 (2026-12-06) — research follows the user's idea
- **FR10** — Candidate sector framings are DERIVED FROM THE USER'S IDEA TEXT by
  the model before research (4-5 framings, sanitized; fixed URL templates kept —
  SSRF rule intact). The fixed catalogue remains only as a FALLBACK when planning
  fails. Rationale: a fixed 5-sector menu made a protein-snacks idea read tiffin
  and metal-fabrication sections — correct-looking but off-intent output the user
  reasonably called "hardcoded". Verified by tests/planner.spec.ts + the FR10
  scenario in streaming.scenarios.spec.ts (a protein-snacks idea must produce
  protein-snacks framings and never unrelated sectors).
