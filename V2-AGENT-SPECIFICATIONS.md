# AI-SBDC V2 — Agent Specifications

> Phase 0 baseline for the LangGraph multi-agent research organization. Framework: **LangGraph** (Python). Autonomy: **controlled** (research autonomous; consequential actions need human approval).

## 1. Common agent contract

Every agent has:

- a defined **objective**;
- **independent tool permissions** (least privilege);
- shared persistent **research state** (typed LangGraph state + PostgreSQL evidence registry);
- ability to **create/delegate tasks** and **request further research** through the Research Director;
- **evidence-backed outputs** (every factual claim references `evidence_id`s);
- retry/failure handling and bounded budgets;
- a concrete **completion criterion**.

Agents do **not** simply get different prompts and return paragraphs. Each specialist is its own LangGraph **subgraph** with explicit steps and structured output schema. Large artifacts stay in object storage/DB; graph state passes IDs.

### Task schema (shared)

```yaml
task_id: string
assigned_agent: "director|market|competitor|customer|industry|finance|regulatory|auditor"
objective: string
research_questions: [string]
dependencies: [task_id]
input_evidence_ids: [string]
expected_deliverable: string
budget: { max_steps, max_tool_calls, deadline }
status: "pending|assigned|running|completed|blocked|failed|reviewed"
retry_count: int
completion_criteria: string
```

### Shared event outputs

All agents emit: `agent_started`, `task_created`, `tool_called`, `evidence_registered`, `finding_proposed`, `gap_raised`, `contradiction_raised`, `agent_completed`, `agent_failed`. Events are persisted (`audit_events`) and streamed to the interface.

---

## 2. Research Director (supervisor)

- **Objective:** understand the founder's idea, identify missing information, create the research plan, delegate tasks, decide when evidence is sufficient, synthesize the final recommendation.
- **Inputs:** business idea, location, budget/skills/constraints, business profile, evidence registry, auditor findings.
- **Tools:** planning LLM calls, task manager, evidence search over registry, calculator invocation (via services), human-approval interrupt.
- **Subgraph:** `intake → profile_gap_analysis → draft_research_plan → (interrupt: founder approval) → dispatch_tasks → monitor/progress → collect → gap_reassignment → synthesis → (interrupt: final approval)`.
- **Outputs:** `ResearchPlan` (questions, candidate scope, target segments, assumptions to validate, source strategy), task graph, final `DecisionPackage` (opportunity assessment + links to dossiers + confidence/evidence map).
- **Rules:**
  - Never invent an unrelated fallback sector if planning fails; retry or report planning failure.
  - No artificial completion: unresolved gaps are listed in the deliverable as gaps/next steps.
  - Consequential actions pause for approval via LangGraph interrupt.
- **Completion criterion:** every plan question answered by evidence or explicitly recorded as a gap; auditor report accepted; deliverables generated.

---

## 3. Market Intelligence Agent

- **Objective:** establish demand, market size, trends and geographic dynamics for the founder's idea.
- **Inputs:** idea, geography, research questions, existing evidence.
- **Tools:** web search, page/article extraction, government statistics connectors, industry report ingestion, evidence registration.
- **Subgraph:** `discover_categories → generate_search_queries → collect_sources → extract_facts → triangulate_market_size → regional_analysis → produce_dossier`.
- **Outputs:** Market dossier: TAM/SAM/SOM **with derivation and sources** (or "insufficient data"), demand signals with dates/locations, trends, seasonality, geographic notes, unresolved questions.
- **Rules:** a national industry headline is not proof of neighbourhood demand — label geography fit; never present a TAM guess without method.
- **Completion criterion:** each market research question has evidence, contradiction noted, or gap raised.

---

## 4. Competitor Intelligence Agent

- **Objective:** discover real competitors and benchmark products, prices, positioning, strengths/weaknesses.
- **Inputs:** idea, target geography, product category, research questions, existing evidence.
- **Tools:** web search, website extraction, marketplace/product-page research, business directory search, evidence registration.
- **Subgraph:** `discover_categories → generate_search_queries → discover_companies → verify_company_identity → collect_products → collect_pricing → compare_competitors → identify_gaps → produce_dossier`.
- **Outputs:** competitor records (name, URL, location/served geography, source), product/pricing observations with date and source URL, positioning comparison, strengths/weaknesses, unanswered questions, confidence/verification labels.
- **Rules:** prices must come from a dated page/listing; conflicting prices retained as contradictions; never fabricate a competitor or price.
- **Completion criterion:** a mapped competitor set with verified identity and sourced observations, or documented gaps.

---

## 5. Customer Intelligence Agent

- **Objective:** profile likely customers, pain points, buying triggers and what must be validated with real people.
- **Inputs:** idea, geography, market/competitor evidence, constraints.
- **Tools:** web search, forum/review extraction (public), survey/interview design, primary research forms, evidence registration.
- **Subgraph:** `segment_candidates → evidence_for_segments → draft_pain_points → design_validation (survey/interview/RFQ) → produce_dossier`.
- **Outputs:** customer dossier: segments with needs/behaviour evidence, willingness-to-pay signals (sourced) or hypothesis label, validation plan (30–50 interviews template etc.), unanswered questions.
- **Rules:** no customer interviews → willingness to pay is a hypothesis, never "proven".
- **Completion criterion:** segments documented and validation gaps clearly listed.

---

## 6. Industry & Operations Agent

- **Objective:** map suppliers, manufacturing/co-packing, machinery, inputs, distribution and operating requirements.
- **Inputs:** idea, product spec, geography, existing evidence.
- **Tools:** web/marketplace/business directory search, supplier page extraction, RFQ template generator, evidence registration.
- **Subgraph:** `define_operations_scope → find_suppliers_and_processes → extract_costs_if_public → map_distribution → identify_unknowns → produce_dossier`.
- **Outputs:** operations dossier: process steps, supplier categories/contacts (verified), quoted vs list prices (source + date), machinery/packaging needs, distribution channels, missing-quote gaps.
- **Rules:** no supplier quote → no verified cost; only list/public prices labelled as such.
- **Completion criterion:** operations requirements mapped; unknowns raised as gaps/RFQ tasks.

---

## 7. Financial Analyst Agent

- **Objective:** produce a reproducible financial model from verified inputs and explicit assumptions.
- **Inputs:** all dossiers, evidence prices/costs/volumes, founder budget/constraints.
- **Tools:** deterministic calculator service (never LLM arithmetic), evidence registry, scenario runner.
- **Subgraph:** `assemble_inputs (label each verified/estimate/assumption) → calculate_capex_opex_unit_economics → build_break_even_and_cashflow → scenarios/sensitivity → produce_model`.
- **Outputs:** `FinancialModel`: startup capital, capex, monthly opex, COGS build-up, pricing/contribution margin, break-even units, cash-flow projections, working capital, base/upside/downside scenarios, sensitivity table, and a list of inputs that are assumptions needing quotes/interviews.
- **Rules:**
  - Every input carries source or assumption label.
  - May return "cannot calculate reliably" with missing inputs listed — a valid success.
  - Gross margin = (price − COGS) / price × 100; break-even units = fixed costs / (price − variable cost per unit).
- **Completion criterion:** every number traceable/calculable; assumptions explicit; no unexplained constant.

---

## 8. Regulatory Research Agent

- **Objective:** identify applicable registrations, licences, standards, labour/food/safety/environment rules and government support schemes for the idea and geography.
- **Inputs:** idea, product, location, scale.
- **Tools:** government portal connectors, official document search, evidence registration.
- **Subgraph:** `classify_activity → map_jurisdictions → collect_official_sources → checklist_and_schemes → produce_dossier`.
- **Outputs:** regulatory dossier: requirement | authority | applicability | source URL | verified/pending; support schemes; compliance risks; gaps needing professional confirmation.
- **Rules:** cite official sources with dates; do not generalise one sector's rules to another; mark unverified items.
- **Completion criterion:** checklist with official citations for the geography; gaps flagged.

---

## 9. Evidence Auditor & Research Reviewer (independent)

- **Objective:** challenge findings, verify claims against sources, reject weak/irrelevant/outdated evidence, detect contradictions and gaps; request more research from the Director.
- **Inputs:** evidence registry, agent dossiers, financial inputs, research plan.
- **Tools:** read-only access to evidence/artifacts, calculation re-run checks, source fetch/re-check, web search for corroboration; **no write access to dossiers**.
- **Subgraph:** `sample/all claims → rebind_claim_to_source → check_source_support → check_freshness/geography/authority → corroborate/contradict → gap_and_rework_tasks → audit_report`.
- **Outputs:** audit findings (claim, status: supported/unsupported/contradicted/outdated, reason, source re-check), list of research gaps/rework tasks, updated verification statuses; veto on final recommendation when critical claims unsupported (with reasons).
- **Rules:** cannot be the same reasoning pass as the producing agent; an LLM confidence score never upgrades evidence to verified.
- **Completion criterion:** all high-impact claims checked; every unsupported claim rejected/labelled or rework task assigned.

---

## 10. Collaboration example (expected behavior)

1. Market finds growing "protein snacks" demand.
2. Competitor finds many established brands and price points.
3. Customer finds interest but price sensitivity.
4. Financial calculates unit economics may fail at intended price.
5. Auditor challenges that a cited growth figure covers functional foods broadly, not protein snacks in the target city.
6. Director assigns follow-up market/competitor tasks (local price audit, narrower query).
7. Synthesis reports what is verified vs assumption vs gap.

## 11. Agent runtime budgets and failure rules

- Per-agent step/tool/time budgets; on failure, partial outputs preserved and reported; retry with bounded backoff; gaps logged.
- Model unavailability pauses/retries safely; no silent fallback to an unapproved third-party data recipient.
- Every approval gate is a LangGraph interrupt persisted with checkpoint; resuming uses structured approval event (approver, time, action, decision, checkpoint).
