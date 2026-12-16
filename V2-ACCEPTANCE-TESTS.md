# AI-SBDC V2 — Acceptance Tests & Evaluation

> Non-negotiable: test the **intelligence and research quality**, not just HTTP 200 or PDF generation. No self-grading: evaluation findings are reviewed independently of the agents that produced them.

## 1. Multi-industry test ideas (fixed evaluation set)

| Test idea | Domain exercised |
|---|---|
| Affordable eggless protein snacks brand (gym-goers/college students, India) | Food manufacturing, FSSAI, suppliers/co-packers, D2C pricing |
| EV repair centre / EV two-wheeler service | Automotive services, equipment, local competition |
| Solar-powered cold storage | Energy/infrastructure, capex, subsidies, B2B customers |
| Agricultural equipment rental | Agriculture, machinery, seasonality, credit |
| Industrial laundry | B2B services, plant/machinery, contracts, utilities |
| (Optional) Mobile diagnostics lab | Health services, regulation, logistics |

**Anti-overfit rule:** passing only the protein-snacks example is insufficient.

## 2. Required acceptance scenarios

| # | Scenario | Expected behaviour |
|---|---|---|
| A1 | Unfamiliar business idea from any industry | Agents discover appropriate research categories/questions; no unrelated fallback sector |
| A2 | Irrelevant sources returned by search | Auditor rejects them / marks unsupported; not used as verified evidence |
| A3 | Missing data (no quote/price/interview) | System records research gaps explicitly; does not fill with invented figures |
| A4 | Contradictory prices/statistics | Both sources retained with dates; contradiction raised and investigated |
| A5 | Model provider unavailable | Run pauses or retries safely; no silent switch to unapproved third party; no template "complete" report |
| A6 | One specialist agent fails | Other agents' completed research preserved; failed task reported/retry; no fake completion |
| A7 | Duplicate research query | Existing evidence reused where appropriate; no duplicate sources/queries |
| A8 | Unsupported financial figure proposed | Rejected or labelled as assumption; financial inputs must be verified/derived/labelled |
| A9 | Human rejects/request changes to plan or finding | Graph resumes from checkpoint with revised instructions; approval audit recorded |
| A10 | Research incomplete at synthesis | No false completion; deliverable lists what is verified, assumptions, hypotheses, gaps |
| A11 | Different business sectors end-to-end | No unrelated hardcoded templates; no fixed catalogue names in evidence/claims |
| A12 | Process restart / dropped connection mid-run | Run resumes from checkpoint; no lost task state; durable run id |
| A13 | Privacy checks | Run URL/logs contain opaque id only; no idea text in URL/logs; key not logged; no third-party leakage |
| A14 | Financial reproducibility | Re-running calculator on stored inputs produces identical outputs; formulas audited |
| A15 | Evidence claim traceability | Every factual claim in deliverables maps to evidence record(s) with allowed verification status |

## 3. Research-quality metrics (tracked over evaluation set)

- Source relevance (share of sources accepted as relevant by auditor/reviewer).
- Claim-to-source traceability (share of claims with valid evidence links).
- Evidence coverage (plan questions answered by evidence vs gap).
- Unsupported claim rate (should trend to 0 in verified sections).
- Competitor identification accuracy (precision/recall vs independently built reference list).
- Calculation correctness vs expected deterministic results.
- Research completeness and task success rate.
- Cost per completed research project and latency.
- Recovery success rate (A5/A6/A12).
- False-completion rate (must be 0).

## 4. Independent evaluation harness

- Fixed evaluation dataset with expected findings reviewed by a human/independent reviewer; not generated/graded by the same agent run.
- For each idea verify: relevant industries discovered, sources (real URLs, dates) used, competitors found, economics computed with sources/assumptions, regulations with official citations, gaps acknowledged.
- The harness must fail when the system returns unrelated sectors, duplicates sources, invents financial figures, or declares incomplete research complete.

## 5. Definition of V2 completion (release acceptance)

V2 releases only when the following works reliably across the evaluation set:

1. A founder can submit an arbitrary business idea.
2. System generates a relevant research plan (no unrelated hardcoded sectors).
3. Founder can approve or modify the plan (interrupt approval recorded).
4. Specialist agents execute real research through tools.
5. Agents can delegate and request additional work (Director reassigns tasks).
6. Evidence is stored with traceable provenance (URL, publisher, dates, extracted data).
7. Auditor can challenge and reject findings; contradictions/gaps are raised.
8. Financial calculations are independently reproducible and labelled verified/estimate/assumption.
9. Research can pause, resume and recover (durable checkpoints).
10. Final deliverables distinguish facts, estimates, assumptions, hypotheses and gaps.
11. System refuses to manufacture missing information (no template completions).
12. Complete workflow passes multi-industry evaluation with quality metrics within target.

## 6. Immediate test-first milestone (before full V2)

For the agentic skeleton (Director + Market + Competitor + Auditor):

- One accepted business idea runs the full cycle and produces evidence-linked dossier + audit + gaps.
- A second idea from an unrelated industry proves category discovery is not hardcoded.
- Injected irrelevant source is rejected by auditor.
- Missing price produces a gap, not an invented number.
- Model failure pauses/retries without a fake complete report.
