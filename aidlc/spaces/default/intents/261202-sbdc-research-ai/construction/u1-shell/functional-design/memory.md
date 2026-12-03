# Memory — functional-design (u1-shell)

Date: 2026-12-03
Stage: Functional Design (stage 13 of 19), construction, unit u1-shell (kind: ui), lead aidlc-architect-agent, inline, Full mode. Narration: "Now working on u1-shell: the Functional Design pass."

Predecessor: u3-contracts skeleton checkpoint APPROVED (verified via `cd u3-contracts && npx vitest run && npx tsc --noEmit` exit 0, 44/44; approval receipt; change_notice said: reviews for u3 did not finish). Verification command recorded (sha a05b3236…). Walk now at unit 2 of 3.

Directive produces (ui kind): functional-spec.md, frontend-components.md, traceability.json (NOT entities/rules — those were the spec kind's). Consumes: unit-of-work, story-map, stories.md, requirements, domain components, contract-summary. Reviewer: architecture, artifact functional-spec, max 2. Ceremony: summary confirmation ON — ceremony_note: confirm the summary of answers BEFORE writing anything (stage-protocol-summary.md). gate false (no own gate; next when done). protocol_modules: reviewer, reviewer-unit, reviewer-repair, construction, learnings, summary, sensors.

Decided upstream (do not re-ask): sidebar+streaming (project.md Mandated), accessibility checklist treatments (focus, drawer, announcements, responsive ranges), mockups screens 1-5, single-flight UI disable, place-from-input, brand default (A5), privacy notice modal (Escape closes, focus returns), degradation block pattern (one error pattern).

Open upstream: A2 accessibility level (requirements "not yet defined" vs unit-of-work "WCAG 2.2 AA per checklist") — Q1 asks to confirm; NFR2 depends on it.

Questions file: functional-design-questions.md (Q1 a11y level, Q2 history cap/quota, Q3 char counter, Q4 stored-history schema versioning/migration). Awaiting person (Chat mode; say the Chat line before the questions).

Flow for this stage: Q&A → ANSWERED (message id) → summary confirmation of answers BEFORE writing artifacts (ceremony_note) → write functional-spec.md + frontend-components.md + traceability (sensor --write-upstream; story-map rows for U1 = 15) → sensors (required-sections/upstream-coverage/linter/type-check/traceability; name consumes in Inputs: unit-of-work.md, requirements.md, stories.md, components.md, contract-summary.md) → record artifact writes (write-audit-log hook; post-confirmation re-record) → review ×2 fallback (plain → retry-pending → NOT-READY; need summary auth on writes first) → next → unit start/complete → next → NFR Requirements for u1-shell.
