# Requirements Analysis Questions

## Q1. [engineering] Who approves research plans and how are runs accessed in the MVP?

The in-product plan approver identity is an open assumption. The project owner is the first user, production multi-user infrastructure is out of scope, and minimum security controls are mandatory. Who is the approver and how should run access work?

A. The single project owner is the only user and plan approver; no user accounts or login in the MVP; opaque unguessable run IDs control access, and concurrent runs are isolated from each other. (Recommended)
B. The single project owner is the approver, but add user login in the MVP to prepare for multi-user access.
C. Multiple user accounts and roles with separate approvers are required in the MVP.
D. Not yet defined.
X. Other (please specify)

[Answer]: A. The single project owner is the only user and plan approver; no user accounts or login in the MVP; opaque unguessable run IDs act as bearer access tokens and concurrent runs are isolated from each other. Run IDs must not contain idea text or personal/business data. [2026-12-16T22:07:48Z, **Mode:** chat]

## Q2. [operations] How long should research runs and evidence be kept, and what should the privacy notice say?

V2 stores ideas, research output, evidence, and approval state in PostgreSQL. V1's privacy notice said data stayed in the browser, and no specific regulatory requirement has been identified for the MVP. What retention and notice rule should apply?

A. Keep runs and evidence in PostgreSQL while the demo environment exists or until the owner deletes them; update the UI privacy notice to disclose server-side storage and processing by LLM and web providers; no automatic expiry in the MVP. (Recommended)
B. Automatically delete each run and its evidence 30 days after creation; the privacy notice states 30-day retention.
C. Automatically delete each run and its evidence 24 hours after creation; the privacy notice states 24-hour retention.
D. Keep research data indefinitely with no deletion path.
X. Other (please specify)

[Answer]: A. Keep runs and evidence in PostgreSQL while the demo environment exists or until the owner deletes them; provide a real owner deletion path that removes run data, evidence, approval state, checkpoints, and associated stored artifacts; update the UI privacy notice to disclose server-side storage and LLM/web-provider processing; no automatic expiry in the MVP. [2026-12-16T22:07:48Z, **Mode:** chat]

## Q3. [quality] What measurable runtime quality targets should the MVP commit to?

The 12-hour target is a delivery window, not a production-readiness claim. Real providers and public web pages may be slow, rate-limited, or blocked. Which measurable runtime targets should the requirements commit to?

A. Demo-grade measurable baseline: every external call has an explicit timeout and bounded retry; the UI reports unavailable or blocked sources as limitations; no uptime or throughput SLO; end-to-end completion time is measured and reported but not guaranteed. (Recommended)
B. Production-style SLOs: at least 99.5 percent monthly availability, p95 API responses under 1 second, and full research cycles under 10 minutes.
C. No timeout, retry, or performance requirements for the MVP.
D. Not yet defined.
X. Other (please specify)

[Answer]: A. Demo-grade measurable baseline: every external call has an explicit timeout and bounded retry; the UI reports unavailable or blocked sources as limitations; no uptime or throughput SLO; end-to-end completion time is measured and reported but not guaranteed. Provider failures and rate limits must be handled explicitly with no silent fallback to an unapproved provider. [2026-12-16T22:07:48Z, **Mode:** chat]

## Q4. [product] How much of the approved rough mockups should the MVP requirements cover?

The approved Rough Mockups define chat-first states and a user flow inside the existing Research Desk: streamable tool cards, plan approval and rejection, citations, Auditor outcomes, report sections, PDF export, dark/light themes, responsive layout, and accessibility. Approved scope prohibits structural UI redesign, a new design system or framework, a dashboard, or new product capabilities. Which parts should requirements treat as MVP acceptance scope?

A. Treat the approved chat-first states and interactions within the existing Research Desk as P0 frontend integration requirements, including frame-by-frame stream events, citations, Auditor outcomes, report separation, PDF export, themes, responsive layout, and accessibility; explicitly exclude structural redesign, a new design system or framework, a dashboard, or new capabilities. (Recommended)
B. Requirements only cover the Python runtime and API; the existing frontend and PDF renderer stay as-is with only endpoint URL changes.
C. Include a structural UI redesign and a new dashboard in the MVP.
D. Not yet defined.
X. Other (please specify)

[Answer]: A. Treat the approved chat-first states and interactions within the existing Research Desk as P0 frontend integration requirements, including frame-by-frame stream events, citations, Auditor outcomes, report separation, PDF export, themes, responsive layout, and accessibility; explicitly exclude structural redesign, a new design system or framework, a dashboard, or new capabilities. [2026-12-16T22:07:48Z, **Mode:** chat]

## Q5. [product] What source-quality rules should the evidence registry enforce for the MVP?

Success metrics require at least 10 distinct traceable sources across relevant research areas and two independent sources where feasible, with URL, retrieval date, and excerpt for every evidence record. Blocked or unavailable sources must be reported as limitations. No source hierarchy is defined yet. Which source-quality rule should apply?

A. Register public web sources with URL, retrieval date, and excerpt; prefer authoritative or primary sources and independent corroboration for material claims; report blocked or unavailable sources and conflicting evidence as limitations; no categorical exclusion of public source types beyond inaccessible or unsafe content. (Recommended)
B. Restrict the registry to government and academic sources only.
C. Accept any web result without source-quality preference or corroboration rules.
D. Not yet defined.
X. Other (please specify)

[Answer]: A. Register public web sources with URL, retrieval date, and excerpt; prefer authoritative or primary sources and independent corroboration for material claims; report blocked or unavailable sources and conflicting evidence as limitations; no categorical exclusion of public source types beyond inaccessible or unsafe content. Every evidence record needs a stable evidence ID and relationship to the claims it supports; define source deduplication and independent corroboration so repeated copies of one original claim do not count as independent evidence. [2026-12-16T22:07:48Z, **Mode:** chat]

## Q6. [engineering] Does the V2 runtime need to preserve the V1 HTTP/SSE API contract?

The existing Next.js frontend and PDF renderer stay, while the Python runtime is separate and reached over HTTP APIs. V1 `u3-contracts` defines `/api/runs` and progress/delta/section/partial/complete/error events; the approved UI blueprint suggests a richer V2 event contract. What API compatibility rule should requirements adopt?

A. Use a new versioned V2 HTTP and SSE contract for runtime/frontend integration; no requirement to preserve V1 research endpoint behaviour; adapt the existing PDF renderer input as needed while keeping PDF output. (Recommended)
B. Keep the V1 `/api/runs` requests and SSE event shapes unchanged; new V2 events must fit inside the existing contract.
C. Maintain both V1 and V2 API contracts indefinitely in the MVP.
D. Not yet defined.
X. Other (please specify)

[Answer]: A. Use a new versioned V2 HTTP and SSE contract for runtime/frontend integration; no requirement to preserve V1 research endpoint behaviour; adapt the existing PDF renderer input as needed while keeping PDF output. Define versioned event schemas, sequence IDs, run IDs, stable tool invocation IDs, event ordering, reconnect/event replay without duplicate display or execution, and duplicate start/approval handling. [2026-12-16T22:07:48Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Q1 Plan approver and run access — Single project owner is the only user and plan approver; no accounts or login in the MVP; opaque unguessable run IDs act as bearer access tokens with strict isolation between concurrent runs and no idea or personal data inside IDs.
- Q2 Retention and privacy — Keep runs and evidence in PostgreSQL while the demo environment exists or until the owner deletes them; provide owner deletion of run data, evidence, approval state, checkpoints, and stored artifacts; update the privacy notice to disclose server-side storage and LLM/web-provider processing; no automatic expiry in the MVP.
- Q3 Runtime quality targets — Demo-grade measurable baseline: explicit timeout and bounded retry for every external call; blocked/unavailable sources shown as limitations; end-to-end completion time measured and reported; no uptime or throughput SLO; provider failure and rate-limit handling explicit with no silent fallback to an unapproved provider.
- Q4 Frontend and PDF scope — Approved chat-first states and interactions within the existing Research Desk are P0 frontend integration requirements, including frame-by-frame stream events, citations, Auditor outcomes, report separation, PDF export, themes, responsive layout, and accessibility; structural redesign, a new design system or framework, a dashboard, and new capabilities are excluded.
- Q5 Source quality and evidence integrity — Public web sources with URL, retrieval date, and excerpt; prefer authoritative or primary sources and independent corroboration; preserve contradictions and blocked/unavailable sources as limitations; no categorical exclusion beyond inaccessible or unsafe content; every evidence record has a stable evidence ID tied to the claims it supports; deduplication and independence rules prevent repeated copies of one original claim from counting as independent evidence.
- Q6 V2 API and contract — Use a new versioned V2 HTTP and SSE contract for runtime/frontend integration; no requirement to preserve V1 research endpoint behavior; adapt existing PDF renderer input while keeping PDF output; define versioned event schemas, sequence IDs, run IDs, stable tool invocation IDs, event ordering, reconnect/replay without duplicates, and duplicate start/approval handling.
- Additional requirements to make explicit — Define explicit run states (submitted, planning, awaiting approval, rejected, executing, auditing, reworking, completed, failed, stopped); rejected plans must not execute and revising the idea creates a new run; approval and resume survive process restart without duplicate execution; define safe retry, cancellation, partial completion and terminal failure; Auditor rework bounded to two cycles with completion or stop-with-limitations behavior; real progress distinguished from generated narration and no simulated execution; partial results and failures shown clearly; validate inputs and enforce safe tool permissions (especially URL fetching/extraction); protect credentials from responses, logs, and client storage; preserve run isolation across state, checkpoints, tools, evidence, and events; deterministic test doubles permit full workflow testing without external credentials or network; V2 report-to-PDF adapter removes dependence on fabricated template fields; deployment hosting for the Python runtime and PostgreSQL remains unvalidated; include end-to-end acceptance tests covering an unfamiliar idea, concurrent runs, restart/resume, approval enforcement, evidence provenance, Auditor rework, provider failures, report generation, and security.

- Looks correct
- Request changes

[Answer]: Looks correct
