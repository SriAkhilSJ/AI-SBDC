# Bolt Plan

Grounded in approved `requirements.md`, `stories.md`, `mockups.md`, `components.md`, `unit-of-work.md`, `unit-of-work-dependency.md`, `unit-of-work-story-map.md`, `contract-summary.md`, `team-practices.md`, and the answered `delivery-planning-questions.md`.

A **Bolt** is one planned Construction delivery slice: a pass over one or more Units of Work that ends in something that runs and is verified. A **walking skeleton** is a Bolt that delivers the smallest working end-to-end slice through the real integration boundaries before later Bolts add capability. A **mob** is the small delivery group working on one Bolt; team formation was skipped for this `mvp` scope, so the planned mob for every Bolt is `aidlc-developer-agent` (AI), with human approval at each Unit checkpoint.

## Ordering Summary

- **Heuristic:** walking-skeleton-first, then risk-first along the Unit dependency DAG; no numeric WSJF ranking. WSJF-style reasoning is rationale prose only and never overrides the DAG order.
- **DAG constraint:** the 7 Units form a strict chain: `u1-research-skeleton` → `u2-director-approval` → `u3-research-workers-evidence` → `u4-evidence-auditor` → `u5-reporting-pdf` → `u6-research-desk-ui` → `u7-security-qualification`. No independent Unit pairs exist, so parallel Bolts are infeasible.
- **Bolt size:** one Unit of Work per Bolt, 7 Bolts in DAG order (`B1`–`B7`).
- **Execution settings:** serial, one Bolt at a time; unit-major iteration; Construction Checkpoints enabled with human approval at each Unit checkpoint. Parallelism, stage-major iteration, or autonomous completion were not chosen.

| Bolt | Unit of Work | Walking Skeleton? | Planned Mob | Expected Demo |
|---|---|---|---|---|
| B1 | `u1-research-skeleton` (U1) | Yes | `aidlc-developer-agent` (AI) | Runtime-only end-to-end research lifecycle with real durable state and deterministic external doubles |
| B2 | `u2-director-approval` (U2) | No | `aidlc-developer-agent` (AI) | Dynamic plans across unrelated ideas, persisted approval gate, rejection and planning-failure retry |
| B3 | `u3-research-workers-evidence` (U3) | No | `aidlc-developer-agent` (AI) | Mandatory Market + Competitor execution with safe tools and traceable evidence registry |
| B4 | `u4-evidence-auditor` (U4) | No | `aidlc-developer-agent` (AI) | Bounded Auditor challenges, max-two rework cycles, classifications, and terminal outcomes |
| B5 | `u5-reporting-pdf` (U5) | No | `aidlc-developer-agent` (AI) | Four-section evidence-backed report and PDF export through the preserved renderer |
| B6 | `u6-research-desk-ui` (U6) | No | `aidlc-developer-agent` (AI) | Full chat-first Research Desk across S1–S17 including S2A, reconnect, themes, and accessibility |
| B7 | `u7-security-qualification` (U7) | No | `aidlc-developer-agent` (AI) | Deterministic acceptance/security qualification, CI gates, and packaging evidence |

## Bolt Details

### B1 — `u1-research-skeleton` (U1) — Walking Skeleton

- **Units of Work:** `u1-research-skeleton` only.
- **Is this the thin end-to-end slice (the walking skeleton)?** Yes. It proves the real V2 runtime path across the FastAPI/LangGraph skeleton, versioned V2 HTTP/SSE boundary and opaque bearer run capability, PostgreSQL durable run/approval/checkpoint/event persistence, minimal Director plan and approval interrupt/resume, mandatory Market Intelligence and Competitor Intelligence execution with deterministic doubles only at external provider/web boundaries, real evidence registration, bounded Auditor pass, report composition, and the minimal PDF adapter boundary.
- **Prerequisites:** none (first resolved DAG Unit); V2 runtime/PostgreSQL local or free-tier hosting selected for the demo; no paid infrastructure. The intent-level verification command is **not yet selected**: V2 is greenfield and the human deferred selection to the U1 checkpoint, where the workflow will ask before verification. U1 must define, implement, record, run, and pass a real end-to-end verification command before U2 starts.
- **Definition of Done:** BDD behavior scenarios written first for lifecycle, opaque run access, approval interrupt/resume, evidence linking, bounded audit, and report composition; pytest suite passes with deterministic external doubles and no API keys/network; Python package meets the 80% line-coverage floor; Ruff/Black and typecheck/lint pass; `ResearchRun`/`ApprovalDecision`/`WorkflowCheckpoint`/`RunEvent` persist durably in PostgreSQL with single-owner repository ports; a process restart resumes from the persisted checkpoint without duplicate execution; and the recorded real end-to-end verification command passes.
- **Confidence hypothesis:** Shipping B1 proves one separate Python runtime can run a complete, durable, evidence-linked research lifecycle end-to-end using deterministic doubles only at external provider/web boundaries, with no in-memory-only production state, no silent provider fallback, and no unsupported claim marked verified. If this fails, later Units must not start.
- **Expected demo:** Via the V2 HTTP API, submit an unfamiliar idea, receive the opaque run capability once, observe a minimal dynamic plan, approve it, watch mandatory Market and Competitor tasks execute with queued/running/completed tool events, see evidence linked to claims, see the bounded Auditor pass, retrieve the composed four-section report and evidence view, restart the runtime process and confirm state/events resume from durable PostgreSQL, and confirm duplicate approval does not start a second execution. No full UI yet.
- **Risks validated:** durable persistence/restart/resume, opaque bearer run access and run isolation, approval-before-execution, evidence provenance linking, bounded audit, deterministic testability, contracted error envelope and ordered SSE replay.

### B2 — `u2-director-approval` (U2)

- **Units of Work:** `u2-director-approval` only.
- **Is this the thin end-to-end slice?** No; it deepens planning and approval behavior on the B1 runtime foundation.
- **Prerequisites:** B1 complete at its Unit checkpoint, including the passing recorded real end-to-end verification command.
- **Definition of Done:** dynamic `ResearchPlanner`/`ResearchPlan`/`PlanTask` generation for different idea contexts with no fixed sector catalogue or template fallback; optional P1 capabilities never automatic tasks; persisted `ResearchPlan.plan_version` used by PlanView/PlanPayload/ApprovePlanRequest; stale/mismatched approval returns `409 plan_version_conflict`; approval interrupt/resume persisted in PostgreSQL (approve before execution only; duplicate approval idempotent; no duplicate execution); rejection sets `rejected`/`Rejected`, performs no research, reinforces new-run flow with no same-run re-planning; planning failure records terminal `failed`/`Failed` with planning-failure reason and no approval card or executable work; `POST /runs/retry` creates a new linked run preserving inputs and never mutates the failed run; run-scoped deletion of plans/tasks works; BDD tests + Python 80% coverage + lint/typecheck pass.
- **Confidence hypothesis:** Shipping B2 proves the Director produces idea-specific plans rather than a fixed sector catalogue and that the explicit approval gate durably blocks execution until the human approves. Observable signs: two unrelated ideas yield distinct task areas; restart restores the same awaiting plan; rejection triggers no research; retry after planning failure creates exactly one new linked run.
- **Expected demo:** Submit two unrelated idea contexts (for example, a local service and a packaged product) and compare distinct plans; reject a plan and confirm `Rejected`/no research/no re-planning; simulate a planning provider failure and confirm `Failed` with a linked retry using preserved inputs; approve a plan, restart the runtime, and confirm persisted `approval` and no duplicate execution.
- **Risks validated:** Director dynamic plan quality, approval gating, idempotency, restart persistence, planning-failure recovery.

### B3 — `u3-research-workers-evidence` (U3)

- **Units of Work:** `u3-research-workers-evidence` only.
- **Is this the thin end-to-end slice?** No; it deepens mandatory research execution and evidence provenance on B1/B2.
- **Prerequisites:** B1 and B2 complete at their Unit checkpoints.
- **Definition of Done:** complete `MarketIntelligenceWorker` and `CompetitorIntelligenceWorker` execution; `ResearchTooling` safe read-only public-web search/fetch/extraction blocking unsafe schemes and private/local targets, revalidating redirects, treating fetched content as untrusted data; timeouts/bounded retries (15s/3 attempts web; 30s/3 attempts provider) and no silent fallback to an unapproved provider/source; stable `invocation_id` `ToolInvocation` lifecycle (`queued → running → completed | error`) and SSE tool events; `EvidenceRegistry` provenance fields (`source_url`, `source_title`, `retrieved_at`, `excerpt`, `raw_excerpt`, `metadata`, `dedup_key`, `independence_key`, `conflict_status`), `Claim`, `ClaimEvidenceLink`, source-quality preference, deduplication/independence, conflicting and blocked/unavailable/rate-limited/timeout limitations reported explicitly; worker outputs carry `evidenceRecordIds` referencing `EvidenceRegistry` records only; run-scoped deletion port; BDD tests with deterministic provider/tool doubles + 80% Python coverage + lint/typecheck.
- **Confidence hypothesis:** Shipping B3 proves the two mandatory specialist workers can retrieve and register traceable evidence through safe tools while the registry enforces provenance, deduplication, independence, and conflict rules without fabricating sources. Observable signs: evidence records contain complete provenance; duplicate source copies do not count twice; blocked/rate-limited sources become limitations.
- **Expected demo:** Run mandatory Market Intelligence and Competitor Intelligence tasks for an unfamiliar idea using deterministic doubles (and, when available, a live-provider smoke check); show tool cards transitioning through queued/running/completed or error with stable IDs; display evidence source links, retrieval dates, excerpts, collapsed raw excerpts/metadata; show a duplicate source not double-counted and a blocked source reported as a limitation with no invented evidence.
- **Risks validated:** evidence integrity/no fabrication, safe web/tool permissions, provider failure transparency, bounded timeouts/retries, provenance/dedup/independence/conflicts.

### B4 — `u4-evidence-auditor` (U4)

- **Units of Work:** `u4-evidence-auditor` only.
- **Is this the thin end-to-end slice?** No; it deepens bounded auditing and terminal outcome rules.
- **Prerequisites:** B3 complete at its Unit checkpoint.
- **Definition of Done:** `EvidenceAuditor` validates material claims against `EvidenceRegistry`, records `AuditFinding`/`ReworkCycle`, enforces maximum two rework cycles, persists/displays cycle count, refuses a third cycle; remaining unsupported claims classified as estimate, assumption, or unknown; outcome criteria implemented: both mandatory capabilities + at least 10 distinct traceable sources + no unresolved material unsupported/conflicting claims for `Completed`; both capabilities + ≥10 distinct sources with non-critical remaining gaps for `Completed with limitations`; one/both mandatory capabilities without usable evidence, insufficient defensible report evidence, or critical evidence-integrity failure for `Stopped with limitations`; technical/runtime failure prevents defensible outcome for `Failed`; unsupported claims never labelled verified and no report/PDF claimed for stopped/failed; deletion port for audit/rework records; BDD tests including max-two cycles, every terminal outcome, classification, restart; 80% Python coverage; lint/typecheck.
- **Confidence hypothesis:** Shipping B4 proves unsupported or conflicting claims are detected and bounded rework works, and terminal outcomes never falsely complete without the required evidence criteria. Observable signs: injected unsupported claim triggers findings/rework; third cycle is refused; below-threshold or critical-integrity failure routes to `Stopped with limitations`, not `Completed`.
- **Expected demo:** Start from collected evidence/claims; inject an unsupported material claim and show findings + bounded rework cycles 1 of 2 and 2 of 2; show classification into estimates/assumptions/unknowns; show a critical integrity failure (untraceable/misattributed evidence) routes to `Stopped with limitations`; show a qualifying run with both capabilities, ≥10 distinct sources, and no unresolved issues routes to `Completed`; show restart preserves audit/rework state.
- **Risks validated:** evidence integrity/no false completion, bounded Auditor loop, classification correctness, terminal outcome criteria, critical-failure handling.

### B5 — `u5-reporting-pdf` (U5)

- **Units of Work:** `u5-reporting-pdf` only.
- **Is this the thin end-to-end slice?** No; it deepens reporting and PDF export across the runtime/Vercel boundary.
- **Prerequisites:** B3 and B4 complete at their Unit checkpoints.
- **Definition of Done:** `ReportComposer` composes `Report`/`ReportSection` with four separated sections (`Verified findings`, `Estimates`, `Assumptions`, `Unknowns & limitations`), citations/evidence references, prominent `limitations_notice` for `Completed with limitations`, no verified unsupported claims, no fabricated/template report fallback; `PdfExportAdapter` plus the U5-owned Vercel-side `POST /api/v2/report/pdf` endpoint/schema adapter maps V2 payloads to the preserved existing React PDF renderer's V2 input branch with no fabricated V1 template fields, no second renderer, and leaves existing `/api/report/pdf` untouched; endpoint protected by `X-SBDC-Internal-Token`/`SBDC_PDF_ADAPTER_SECRET` and returns PDF bytes/filename/content type or V2 error envelope; `POST /runs/pdf-export` requires `report_id`, validates ownership/eligibility (only completed/completed_with_limitations; stopped/failed/rejected/nonterminal → 409; missing/unknown/foreign report → 404), persists `PdfExport`; explicit export failures never claim success; deletion port for report/sections/pdf exports; BDD tests + 80% Python coverage + TypeScript/Vercel adapter coverage where applicable + lint/typecheck.
- **Confidence hypothesis:** Shipping B5 proves a completed evidence-backed report can be composed with the required classification separation and exported to PDF through the preserved existing React PDF renderer boundary without V1 template dependence or false success. Observable signs: four sections/citations/notice render; PDF bytes valid; stopped/failed returns explicit rejection and no PDF; renderer failure returns explicit error.
- **Expected demo:** Compose and display `Completed` and `Completed with limitations` reports; verify exactly four sections in order with citations and limitations notice where required; export PDF through `U6`/`U1`/`U5` flow to the Vercel endpoint and open returned PDF bytes; verify `Stopped with limitations` and `Failed` have no report/PDF action and reject export with 409; simulate renderer failure and confirm explicit error and no false success.
- **Risks validated:** report truthfulness/no fabrication, PDF/Vercel internal adapter boundary, internal secret protection, eligibility enforcement, renderer error transparency.

### B6 — `u6-research-desk-ui` (U6)

- **Units of Work:** `u6-research-desk-ui` only.
- **Is this the thin end-to-end slice?** No; it integrates the complete chat-first UI with the full backend chain through the declared V2 contract.
- **Prerequisites:** B1–B5 complete at their Unit checkpoints.
- **Definition of Done:** complete `ResearchDeskUI` inside preserved `u1-shell` covering every approved Screen/State Index state: S1 empty hero, S2 validation error, S2A place-required prompt, S3 planning/loading, S4 planning failed, S5 plan awaiting approval, S6 plan rejected/returned composer, S7 streaming research/tool cards/citations/evidence, S8 provider/network error/blocked sources/reconnect, S9 Auditor bounded rework, S10 Completed report, S11 Completed with limitations, S12 Stopped with limitations + read-only evidence, S13 Failed run, S14 history sidebar/mobile drawer/statuses/delete action, S15 delete confirmation dialog, S16 first-run privacy notice modal, S17 global header/theme toggle/shell; V2 API/SSE client through RunGateway using `Authorization: Bearer` capability only, fetch streaming, run-bound cursor replay, duplicate ignore, gap reconnect, no duplicate runs/tool calls/cards; one-active-run composer disabling; old/new status vocabulary; theme resolution saved → system → dark with persistence (`sbdc.theme`); responsive no overflow, 44px mobile targets, WCAG 2.1 AA keyboard/focus/live-region/contrast/reduced motion; progressive disclosure; no structural redesign/new framework/dashboard/cancel UI/new capabilities; `u1-shell` bundle stays within 150 KB gzip budget enforced by failing CI gate; Vitest tests cover states/accessibility/reconnect/error/theme/responsive/dialog focus + 80% per-package coverage + `typecheck` + Prettier/ESLint.
- **Confidence hypothesis:** Shipping B6 proves the preserved Research Desk can deliver the complete chat-first V2 experience against the real runtime contract across all approved states, including reconnect/replay, report/PDF actions, deletion/privacy, and accessible themes/responsive behavior, without widening scope or breaking the bundle budget. Observable signs: all S1–S17/S2A states render truthfully from real events/state; keyboard/focus/contrast checks pass; bundle build passes 150 KB gate.
- **Expected demo:** Keyboard walkthrough from S16 privacy notice (S1/S2/S2A), dynamic plan approval S5/S6, streaming research with inline tool cards and citations S7, simulated provider error/reconnect S8, Auditor bounded rework S9, Completed/Completed with limitations reports S10/S11 with PDF export, Stopped/Failed read-only evidence S12/S13, history/drawer/delete dialog S14/S15, theme toggle/global shell S17 at mobile/desktop viewports; show duplicate/reconnect produces no duplicate cards/runs.
- **Risks validated:** UI truthfulness/contract alignment, reconnect/replay, accessibility/themes/responsive, deletion/privacy UX, bundle budget.

### B7 — `u7-security-qualification` (U7)

- **Units of Work:** `u7-security-qualification` only.
- **Is this the thin end-to-end slice?** No; it qualifies and packages the integrated feature set without adding product features.
- **Prerequisites:** B1–B6 complete at their Unit checkpoints.
- **Definition of Done:** deterministic end-to-end acceptance harness covering AT-01–AT-10 verification using provider/web doubles with no API keys/network; CI quality gates (typecheck, tests, 80% per-package coverage floor, lint/format defaults, BDD scenario-first, failing 150 KB gzip `u1-shell` bundle-budget check); Python FastAPI/LangGraph packaging and non-secret environment configuration template (PostgreSQL URL, provider key placeholders, `SBDC_PDF_ADAPTER_SECRET` placeholders, no real secrets committed); security qualification checks: run isolation, unauthorized/foreign run capability negative tests, secret/no-log/raw-ID/raw-input checks, safe tool URL/tool-permission restrictions, restart/recovery tests, request validation and no silent provider fallback; reproducible release-readiness evidence for the MVP demo; adds no product features and no new P1 scope; qualification uses declared contracts and repository-port boundary checks.
- **Confidence hypothesis:** Shipping B7 proves the integrated system satisfies deterministic acceptance and security qualification gates without live credentials or network access, and packaging/config can be reproduced for the MVP demo. Observable signs: deterministic AT suite passes; CI gates enforce coverage/lint/typecheck/bundle budget; logs/errors contain no secrets/raw run IDs/raw user input; restart-recovery and negative security tests pass.
- **Expected demo:** Run the deterministic acceptance and security qualification suite (AT-01–AT-10, negative validation/authorization/tool-permission, run-isolation, secret/no-log, restart/recovery); show CI gate output for per-package coverage, typecheck, lint, and 150 KB bundle budget; start/restart runtime from packaging configuration; show explicit provider-unavailable behavior without silent fallback or fake completion.
- **Risks validated:** acceptance completeness, security controls, CI gate enforcement, packaging/runtime reproducibility, deterministic no-key testability.

## 12-Hour Window, Time Budgets, and Drop-First Priorities

The MVP has a 12-hour demo delivery window; these are planning time boxes, not a production-readiness or uptime claim.

| Bolt | Time budget |
|---|---|
| B1 `u1-research-skeleton` (walking skeleton + verification command) | 2.5 hours |
| B2 `u2-director-approval` | 1.0 hour |
| B3 `u3-research-workers-evidence` | 2.0 hours |
| B4 `u4-evidence-auditor` | 1.5 hours |
| B5 `u5-reporting-pdf` | 1.5 hours |
| B6 `u6-research-desk-ui` | 2.0 hours |
| B7 `u7-security-qualification` | 1.5 hours |
| **Total** | **12.0 hours** |

**Drop-first order if time slips:** (1) never add or retain P1/optional capabilities as hidden dependencies; (2) reduce non-essential presentation polish while keeping WCAG 2.1 AA, themes, responsive behavior, and all approved S1–S17/S2A states; (3) defer optional live-provider smoke checks (deterministic doubles and explicit failure handling remain mandatory). Never drop or weaken U1's recorded real end-to-end verification, durable PostgreSQL persistence/checkpoints/restart recovery, run isolation/opaque capability access, explicit approval gate, evidence provenance/deduplication/independence, bounded two-cycle Auditor, terminal-outcome truthfulness, PDF eligibility/internal-secret boundary, or U7 deterministic acceptance/security gates.

## Stage Handoff

This bolt-plan.md, `team-allocation.md`, `risk-and-sequencing-rationale.md`, `external-dependency-map.md`, and `verification/phase-check-inception.md` complete Delivery Planning.
