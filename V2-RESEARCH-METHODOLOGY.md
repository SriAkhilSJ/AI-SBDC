# AI-SBDC V2 — Research Methodology & Evidence Standards

> How a research run must be conducted so outputs can be trusted: source hierarchy, evidence record, verification vs confidence, financial methodology, gaps and deliverables.

## 1. Research lifecycle

```
Idea intake → Discovery (what is unknown?) → Research Plan → Founder approval (scope/assumptions)
→ Parallel specialist research (tools → sources → extracted facts → evidence records)
→ Evidence Auditor (verify claims, contradictions, gaps) → Follow-up tasks
→ Deterministic financial model → Synthesis & feasibility assessment
→ Deliverables (evidence-backed artifacts + gaps + action plan) → Founder approval to finalize
```

## 2. Research planning rules

- The plan is derived from the **founder's idea and location** (plus budget/skills/constraints) and states the research questions, target customer/geography, assumptions to validate, and source strategy.
- There is **no unrelated sector fallback**: if planning fails, retry or report failure; never substitute a fixed unrelated category.
- Test set must cover unrelated sectors (see acceptance tests) to prove no hidden hardcoding.

## 3. Source hierarchy and connectors

Connectors (modular; each returns provenance; industries never hardcoded into connectors):

| Connector | Used for | Notes |
|---|---|---|
| Web search | Discover sources | Query generation per research question |
| Page/article extraction | Read actual pages | Extract title, publisher, **published date**, URL, relevant text/figures; not just news headlines |
| Government portals | Official statistics, rules, schemes | Cite department, page, date |
| Company websites | Products, prices, about | Source URL + retrieval date |
| Business directories / OSM | Local business discovery/supply | OSM retained as one optional connector |
| Marketplaces | Product listings/prices | Dated price observations |
| Industry reports/documents | Market studies | Ingest + cite; check geography/freshness |
| Primary research | Interviews, surveys, supplier RFQs | Human-in-loop; templates and evidence capture |
| Calculators | Deterministic math | Separate from LLMs |

**Per-feed queries:** if a sector has multiple search queries, use them (do not reuse only the first query for every hint; avoid duplicate searches).

## 4. Evidence record (canonical)

```python
class EvidenceRecord(TypedDict):
    evidence_id: str
    run_id: str
    claim: str                 # what the record is used to support
    source_url: str
    source_title: str
    publisher: str
    published_at: str | None
    retrieved_at: str
    geography: str | None
    evidence_type: str         # statistic | price | product | regulation | quote | review | other
    extracted_data: dict       # structured facts (amount, unit, currency, date, ...)
    verification_status: str   # see below
    confidence: float | None   # not a substitute for verification
    agent_id: str
```

### Verification statuses
`unverified` → `source_checked` → `independently_corroborated`; also `contradicted`, `rejected`, `outdated`.

### Evidence quality scoring (Auditor)
- Source **authority** (official/primary vs blog/aggregator).
- **Relevance** to the exact claim/product.
- **Freshness** (publication date vs current date; priced observations dated).
- **Geographic relevance** (national ≠ neighbourhood).
- **Methodological quality** of the source.
- **Independent corroboration** (separate publisher/source).
- Whether the evidence **actually supports the claim** (not adjacent category).

### Hard rules
- **No source, no verified claim.**
- **No supplier quote, no verified supplier cost.**
- **No customer interviews, no proven willingness to pay.**
- Confidence scores never promote a claim to verified; the Auditor decides by source evidence.
- National industry report may support a national trend, not a specific locality's demand; label geography fit explicitly.

## 5. Contradictions, gaps, and "insufficient evidence"

- Conflicting evidence is retained (`contradictions`) with both sources and dates, and triggers an investigation task.
- Missing information is recorded as a `research_gap` and included in deliverables and next actions — never filled with invented numbers or generic templates.
- The system must be able to return: *"Insufficient evidence to conclude X; here is what is missing and how to obtain it."*
- The Financial Analyst may state it cannot compute break-even because input costs are unknown — treated as a successful research outcome.

## 6. Financial methodology (deterministic)

- Every input is labelled **verified (with source)** / **estimate (derived from verified inputs)** / **assumption (needs validation)**.
- Computed by a code service, reproducible from storable inputs; never by LLM arithmetic.
- Covers: startup capital, capex, monthly operating expenses, COGS build-up, pricing & contribution margin, break-even units, cash-flow projections, working capital, scenarios (base/upside/downside), sensitivity.
- Formulas:
  - Gross margin % = (selling price − COGS) / selling price × 100
  - Break-even units = fixed costs / (price per unit − variable cost per unit)
  - Contribution margin = price per unit − variable cost per unit
- Output includes formula/audit trail and list of assumptions that need quotes/interviews.

## 7. Deliverables (multiple evidence-backed artifacts)

1. Business opportunity assessment (recommendation with confidence and evidence map)
2. Market research report
3. Competitor intelligence report
4. Customer research report (incl. validation plan)
5. Operations & supplier report (incl. RFQ templates/gaps)
6. Regulatory checklist
7. Financial feasibility model (with assumptions)
8. Risk assessment
9. Evidence register (all sources, statuses, contradictions, gaps)
10. Founder action plan (next validation steps)

Each section shows facts vs estimates vs assumptions vs gaps; the report cannot mark complete when research is incomplete.

## 8. Evaluation harness (do not self-grade)

- Fixed set of business ideas from **different industries**; for each, check whether the agent independently discovers relevant industries, sources, competitors, economics and regulations.
- Expected findings/evidence reviewed independently of the agents that produced them.
- Quality metrics tracked: source relevance, claim-to-source traceability, evidence coverage, unsupported-claim rate, competitor identification accuracy, calculation correctness, research completeness, task success rate, cost per completed project, recovery success rate.
- Failure tests: unrelated sectors returned, duplicate sources, unsupported financial figures, false completion, model unavailability, agent failure preserving other work, human rejection → revised plan/resume.

## 9. Anti-goals (what V2 must never do)

- No hardcoded sector fallback unrelated to the idea.
- No curated financial/TAM/projection/roadmap templates presented as the idea's own numbers.
- No "complete" report assembled from templates when synthesis fails.
- No silent third-party model/provider receiving founder research; data-handling policy explicit and configurable.
- No user idea/location embedded in opaque-safe run URLs (use opaque IDs; keep inputs server-side).
- No LLM confidence used to fake verification.
