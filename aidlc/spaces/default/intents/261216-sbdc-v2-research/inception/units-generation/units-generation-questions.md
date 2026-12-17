# Units Generation Questions

## Design Plan

- **Inputs:** `components.md` (12 logical components, 17 entities), `decisions.md` (7 ADRs), `requirements.md`, `stories.md` (US1.1–US4.7), refined `mockups.md`/`interaction-spec.md`, and `intent-backlog.md` P0 units U1–U7.
- **Scope:** implementation units and dependency DAG topology only; no Bolt sequence or critical-path recommendation (Delivery Planning chooses economic ordering). Capture deployment grouping at the logical level; detailed infrastructure belongs to later stages.
- **Walking skeleton:** MVP scope has `skeleton: on` and team practice requires a thin end-to-end slice verified by a recorded end-to-end command before later Units start.
- **Proposed unit set to validate:** `u1-research-skeleton`, `u2-director-approval`, `u3-research-workers-evidence`, `u4-evidence-auditor`, `u5-reporting-pdf`, `u6-research-desk-ui`, `u7-security-qualification`.

## Q1. [architect] Unit boundary strategy?

A. Capability-aligned vertical-slice units mapped to the P0 backlog and domain components (runtime foundation/skeleton, Director+approval, workers+evidence, Auditor, reporting/PDF, UI, security/qualification); one dependency DAG. (Recommended)
B. Deployment-target units only (frontend, runtime, packaging).
C. One single MVP unit containing everything.
D. One unit per domain component / microservice.

[Answer]:

## Q2. [architect] How should the walking-skeleton Unit be shaped?

A. Make `u1-research-skeleton` (first resolved DAG Unit, kind `service`) a thin end-to-end integrated slice: opaque run creation, minimal Director plan, approval interrupt/resume, mandatory Market/Competitor execution with deterministic provider/tool doubles, evidence record, bounded Auditor pass, report composition, and minimal API contract—verifiable by one recorded end-to-end command before later Units start. Later Units deepen capability slices and UI. (Recommended)
B. First Unit is `u1-runtime-foundation` only (FastAPI/LangGraph/Postgres skeleton) without an end-to-end path; later Units complete the workflow.
C. No walking-skeleton Unit; any order is acceptable.
D. Single mega-Unit for all code.

[Answer]:

## Q3. [architect] Unit granularity and proposed Unit list?

A. Seven capability Units with kinds: `u1-research-skeleton` (service), `u2-director-approval` (service), `u3-research-workers-evidence` (service), `u4-evidence-auditor` (service), `u5-reporting-pdf` (service), `u6-research-desk-ui` (ui), `u7-security-qualification` (packaging). (Recommended)
B. Six Units: merge reporting/PDF and UI into one integration Unit.
C. Eight Units: split Market Intelligence and Competitor Intelligence into separate worker Units.
D. Four Units: UI, runtime core, reporting/PDF, security/qualification.

[Answer]:

## Q4. [architect] Deployment model for the Units?

A. Preserve existing Next.js/Vercel frontend and React PDF renderer; run one separate Python FastAPI/LangGraph modular-monolith runtime with PostgreSQL; Units are logical work packages inside that topology (only UI is `ui`, packaging/qualification is `packaging`; runtime Units are `service` logically or embedded in the Python service). (Recommended)
B. Independent microservice deployable per runtime capability Unit.
C. Move all V2 runtime code into Vercel Next.js functions.
D. Deploy the UI and runtime as one monolith inside one Vercel app.

[Answer]:

## Q5. [architect] How should Unit integration points and contracts be defined?

A. Versioned V2 HTTP/SSE contract through RunGateway, PostgreSQL repository ports per owning component/Unit, durable ordered RunEvent handoff, and PdfExportAdapter to the existing renderer; Units depend only through declared interfaces and the dependency DAG. (Recommended)
B. Units share and write one common set of database tables directly.
C. Units call each other through private internal functions without contracts or declared dependencies.
D. UI Unit calls LLM/web providers directly, bypassing the runtime.

[Answer]:

## Q6. [architect] Should security, qualification, and packaging be a dedicated Unit?

A. Yes: `u7-security-qualification` (kind `packaging`) depends on all feature Units and owns end-to-end deterministic test harness/AT-01–AT-10 verification, CI quality gates (typecheck/tests/coverage 80 percent per package/lint), packaging/runtime config, and security qualification checks (run isolation, secret/no-log checks, restart/recovery tests); it adds no new product features. (Recommended)
B. No separate Unit: security/test/packaging work is spread implicitly across all other Units with no owning Unit.
C. Put all security/qualification work out of scope for MVP Construction.
D. Create separate security and packaging Units (eight Units total).

[Answer]:
