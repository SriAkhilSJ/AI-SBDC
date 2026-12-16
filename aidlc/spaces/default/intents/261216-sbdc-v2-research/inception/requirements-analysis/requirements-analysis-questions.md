# Requirements Analysis Questions

## Q1. [engineering] Who approves research plans and how are runs accessed in the MVP?

The in-product plan approver identity is an open assumption. The project owner is the first user, production multi-user infrastructure is out of scope, and minimum security controls are mandatory. Who is the approver and how should run access work?

A. The single project owner is the only user and plan approver; no user accounts or login in the MVP; opaque unguessable run IDs control access, and concurrent runs are isolated from each other. (Recommended)
B. The single project owner is the approver, but add user login in the MVP to prepare for multi-user access.
C. Multiple user accounts and roles with separate approvers are required in the MVP.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q2. [operations] How long should research runs and evidence be kept, and what should the privacy notice say?

V2 stores ideas, research output, evidence, and approval state in PostgreSQL. V1's privacy notice said data stayed in the browser, and no specific regulatory requirement has been identified for the MVP. What retention and notice rule should apply?

A. Keep runs and evidence in PostgreSQL while the demo environment exists or until the owner deletes them; update the UI privacy notice to disclose server-side storage and processing by LLM and web providers; no automatic expiry in the MVP. (Recommended)
B. Automatically delete each run and its evidence 30 days after creation; the privacy notice states 30-day retention.
C. Automatically delete each run and its evidence 24 hours after creation; the privacy notice states 24-hour retention.
D. Keep research data indefinitely with no deletion path.
X. Other (please specify)

[Answer]:

## Q3. [quality] What measurable runtime quality targets should the MVP commit to?

The 12-hour target is a delivery window, not a production-readiness claim. Real providers and public web pages may be slow, rate-limited, or blocked. Which measurable runtime targets should the requirements commit to?

A. Demo-grade measurable baseline: every external call has an explicit timeout and bounded retry; the UI reports unavailable or blocked sources as limitations; no uptime or throughput SLO; end-to-end completion time is measured and reported but not guaranteed. (Recommended)
B. Production-style SLOs: at least 99.5 percent monthly availability, p95 API responses under 1 second, and full research cycles under 10 minutes.
C. No timeout, retry, or performance requirements for the MVP.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q4. [product] How much of the approved rough mockups should the MVP requirements cover?

The approved Rough Mockups define chat-first states and a user flow inside the existing Research Desk: streamable tool cards, plan approval and rejection, citations, Auditor outcomes, report sections, PDF export, dark/light themes, responsive layout, and accessibility. Approved scope prohibits structural UI redesign, a new design system or framework, a dashboard, or new product capabilities. Which parts should requirements treat as MVP acceptance scope?

A. Treat the approved chat-first states and interactions within the existing Research Desk as P0 frontend integration requirements, including frame-by-frame stream events, citations, Auditor outcomes, report separation, PDF export, themes, responsive layout, and accessibility; explicitly exclude structural redesign, a new design system or framework, a dashboard, or new capabilities. (Recommended)
B. Requirements only cover the Python runtime and API; the existing frontend and PDF renderer stay as-is with only endpoint URL changes.
C. Include a structural UI redesign and a new dashboard in the MVP.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q5. [product] What source-quality rules should the evidence registry enforce for the MVP?

Success metrics require at least 10 distinct traceable sources across relevant research areas and two independent sources where feasible, with URL, retrieval date, and excerpt for every evidence record. Blocked or unavailable sources must be reported as limitations. No source hierarchy is defined yet. Which source-quality rule should apply?

A. Register public web sources with URL, retrieval date, and excerpt; prefer authoritative or primary sources and independent corroboration for material claims; report blocked or unavailable sources and conflicting evidence as limitations; no categorical exclusion of public source types beyond inaccessible or unsafe content. (Recommended)
B. Restrict the registry to government and academic sources only.
C. Accept any web result without source-quality preference or corroboration rules.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q6. [engineering] Does the V2 runtime need to preserve the V1 HTTP/SSE API contract?

The existing Next.js frontend and PDF renderer stay, while the Python runtime is separate and reached over HTTP APIs. V1 `u3-contracts` defines `/api/runs` and progress/delta/section/partial/complete/error events; the approved UI blueprint suggests a richer V2 event contract. What API compatibility rule should requirements adopt?

A. Use a new versioned V2 HTTP and SSE contract for runtime/frontend integration; no requirement to preserve V1 research endpoint behaviour; adapt the existing PDF renderer input as needed while keeping PDF output. (Recommended)
B. Keep the V1 `/api/runs` requests and SSE event shapes unchanged; new V2 events must fit inside the existing contract.
C. Maintain both V1 and V2 API contracts indefinitely in the MVP.
D. Not yet defined.
X. Other (please specify)

[Answer]:
