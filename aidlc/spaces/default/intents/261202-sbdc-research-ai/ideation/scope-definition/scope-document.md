# Scope Document

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`), the feasibility assessment (`ideation/feasibility/feasibility-assessment.md`), the constraint register (`ideation/feasibility/constraint-register.md`), and the confirmed answers in `scope-definition-questions.md` (Q1–Q5).

## In Scope (v1)

- The core loop: the user types what they feel or want (with their place read from the input text) → the AI researches candidate sectors → recommends which sector to choose. [Q1][intent]
- Saved history of past reports — the user can come back to reports they generated. [Q1]
- Trending-sector signal ("what's hot right now") in the recommendation. [Q2]
- A written problem statement for the chosen sector. [Q2]
- A choice of report depth/length (short vs deep). [Q2]
- Contacts of recent startups in the output — added by the person at the summary confirmation: "Also providing contacts of recent startups,it's great i feel,as SBDC did😁" [Q2][feedback]
- PDF report with deep analysis and graphs, downloadable (download is fine — no shareable link). [Q2][intent]
- Research scoped to the user's place from their input text — never whole-world analysis. [project rule][intent]

## Out of Scope (this version)

- Live paid market-data feeds — curated and free sources only. [intent]
- Accounts or billing. [intent]
- A mobile app — website only. [intent]
- Shareable links to reports — downloading the PDF is enough. [Q2]
- A follow-up conversation about the same research — not selected for v1. [Q1]
- Whole-world analysis — the product always works from the user's place. [project rule]
- Sector breadth per run: not yet defined — open (see Open Items). [Q3]

## Value Stream

User input (place + intent text) → sector research over free/public sources with the AI agent → analysis, trending signal, and recommendation → problem statement + startup contacts → report generation with graphs → PDF download → saved to history.

## Success Metrics

- The user receives a PDF report with deep analysis, research, and graphs — "pure SBDC" quality. [intent]

## Open Items

- Sector breadth per run is "not yet defined" (Q3): whether the AI picks the candidate shortlist, a fixed 3–5 list, or the user names them — settle before or during construction. [Q3]
- Regulatory floor from feasibility: a basic privacy notice for user-typed input, pending the "not yet defined" regulatory answer. [feasibility Q2]

## Amendment — re-baseline R1 (2026-12-04)

**Decision: KEEP "PDF with deep analysis and graphs" in scope.** The scope
already lists it (In Scope, Value Stream) and feasibility R4 scoped the
mitigation as free-tier-safe ("generate charts server-side"). The v1 build
missed it; the fix is build compliance, not a scope cut. No silent middle
ground: "deep analysis" is now quantified in requirements (re-baseline R2).

## Amendment 2 — re-spec BR3.1 (2026-12-06)

**Decision: sector framings follow the user's idea (FR10).** The v1 fixed
catalogue ("Sector breadth per run: open" was an Open Item) is demoted to a
fallback. Evidence: the person ran "Protein-preserved healthy snacks in
Whitefield" and received tiffin + metal-fabrication sections — off-intent
output that read as canned. Planning is model-driven with hard sanitization;
URL templates stay fixed.

## Amendment 3 — ReMVP: SBDC Research Desk (2026-12-06)

User decision (4 questions asked and answered): reshape the experience into an
SBDC advisor service; the research-paper PDF must download reliably; the UI
generally "not good" was an accepted complaint.

- **Download never depends on server memory.** POST /api/report/pdf renders
  from the report + sections the browser already holds (stateless), 150 s
  client abort, Print/Save-as-PDF fallback + print stylesheet.
- **The document only grows.** Streamed research notes stay on screen; the
  case file (brief, evidence, next steps, actions) ADDS below them.
- **Advisor experience.** Intake hero ("SBDC Research Desk"), case-file
  deliverable, and a "Your next steps" checklist that ALWAYS renders:
  model-written idea-specific steps when present, curated advisor baseline
  (like the economics templates) when not.
