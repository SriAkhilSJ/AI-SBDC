# User Stories Questions

## Story Plan

- **Persona development approach:** Identify the founder/entrepreneur primary persona who uses the Research Desk end to end, including owner-only actions, with journey states rather than separate multi-user roles unless the human chooses otherwise. (See Q1.)
- **Story format:** Standard INVEST format — `As a [persona], I want [goal], so that [benefit]` — with 3–6 Given/When/Then acceptance criteria per story and stable IDs `US{group}.{seq}` and `AC{group}.{seq}.{seq}`.
- **Story prioritization:** Assign MoSCoW priority to every story, anchored to the approved P0 requirements and non-functional requirements; P1 capabilities remain optional/out of scope unless the human says otherwise. (See Q3.)
- **Breakdown approach:** Small vertical slices organized by user journey/workflow step by default, with explicit dependencies and requirement traceability. (See Q2.)
- **Traceability approach:** Map every FR and NFR from `requirements.md` to story/acceptance-criteria targets where applicable, and mark only genuinely downstream quality/process items `Deferred` to a named downstream stage. (See Q4.)

## Q1. [product] Which personas should the V2 user stories represent?

A. One primary persona — Founder/Entrepreneur evaluating an unfamiliar business idea, who is also the single project owner performing owner-only actions such as plan approval and per-run deletion — with journey states/variants rather than separate multi-user roles. (Recommended)
B. Two personas — Founder/Entrepreneur plus an SBDC advisor or research reviewer who separately approves plans and reviews evidence.
C. Multiple multi-user account roles — Founder, Reviewer, and Administrator with separate permissions.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q2. [product] How should stories be broken down and sized?

A. Break down by user journey/workflow step into small vertical slices (roughly 18–25 stories, 3–6 acceptance criteria each, each deliverable in 1–3 days). (Recommended)
B. Break down by feature/module/epic into larger stories with more acceptance criteria.
C. Break down by persona roles.
D. Break down by data or domain entity.
X. Other (please specify)

[Answer]:

## Q3. [product] How should MoSCoW priority be assigned to V2 stories?

A. Mark every story implementing approved P0 requirements as Must Have; represent optional P1 features as Won't Have (this version) or omit them, with no Should/Could stories that dilute the 12-hour MVP. (Recommended)
B. Mark core happy-path stories Must Have and error/security/privacy/resilience stories Should Have so they can be deferred under time pressure.
C. Include optional P1 features as Could Have stories in the backlog.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q4. [quality] How should NFR1–NFR8 be traced into user stories?

A. Fold applicable NFR acceptance criteria into the relevant user stories (security/run isolation, durability/resume, timeout/failure handling, privacy/deletion, accessibility/themes/responsive, deterministic testability), and defer only implementation/process quality gates (BDD/CI/lint/coverage and detailed safe logging) to `nfr-requirements`/`nfr-design` with a named downstream stage. (Recommended)
B. Create a separate dedicated user story for every NFR so all have explicit story IDs.
C. Leave all NFRs Deferred to `nfr-requirements` with no story-level acceptance criteria.
D. Not yet defined.
X. Other (please specify)

[Answer]:
