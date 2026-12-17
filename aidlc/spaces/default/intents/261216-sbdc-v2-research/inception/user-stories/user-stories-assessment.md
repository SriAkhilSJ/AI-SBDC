# User Stories Assessment

## Decision

**Execute** — write personas, INVEST user stories with Given/When/Then acceptance criteria, and requirement-level traceability for the AI-SBDC V2 MVP.

## Rationale

AI-SBDC V2 has a user-facing Research Desk workflow with many distinct interaction states (new research hero, Director planning, plan approval/rejection, streaming research and evidence, inline tool cards, Auditor rework, completed/stopped/failed outcomes, report sections, PDF export), a primary founder persona, complex business rules (evidence provenance, bounded rework, terminal outcomes, run lifecycle), and 22 functional plus 8 non-functional requirements that must be testable before Refined Mockups and design work. User stories convert these requirements into independently testable vertical slices with BDD acceptance criteria and explicit requirement traceability.

## Factors Considered

- **Project type:** Brownfield — existing Next.js Research Desk and PDF renderer are preserved; V2 runtime is new.
- **User-facing scope:** Yes — the MVP includes a complete conversational research workflow in the existing frontend.
- **Persona scope:** Primary founder/entrepreneur user who also performs owner-only actions (plan approval, per-run deletion) as the single project owner.
- **Complexity signals:** Multi-stage Director → Approval → Researchers → Auditor workflow; durable PostgreSQL persistence and restart resume; streaming event contract; evidence integrity and source quality; security/privacy controls; multiple terminal outcomes and error/recovery paths.
- **Team practices:** BDD scenario-first ordering, 80 percent per-package line coverage, deterministic test doubles, CI quality gates — Given/When/Then acceptance criteria align directly with the test approach.

## Key Areas Where Stories Add the Most Value

- Idea intake and validation, including place handling and field limits.
- Dynamic research planning, plan approval, plan rejection/new run, and pending-run visibility after restart.
- Real streaming progress, inline tool cards, reconnect/replay without duplicates, and provider/network error recovery.
- Evidence registry provenance, source quality/deduplication/independence, and citations in the conversation.
- Evidence Auditor bounded rework and distinct `Completed`, `Completed with limitations`, `Stopped with limitations`, and `Failed` outcomes.
- Evidence-backed report classification, PDF export through the existing renderer, and history/navigation statuses.
- Durable persistence, opaque run IDs, concurrent-run isolation, duplicate/retry safety, and owner deletion/privacy notice.
- Accessibility, themes, responsive behavior, and the quality/testability obligations.

## Deferred NFR Handoff

- **NFR7 — Safe observability and error transparency** and **NFR8 — Quality gates and maintainability** remain in scope but are explicitly `Deferred` in `traceability.json` to `nfr-requirements` (with `nfr-design` and CI Pipeline implementation as applicable). `nfr-requirements` owns confirming safe-logging field rules, error-transparency expectations, and the BDD/coverage/typecheck/lint/CI gates so they are not dropped.

## Alternative If Skipped

Not applicable — requirements alone would not express persona value, vertical workflow slices, or the Given/When/Then acceptance criteria needed for the BDD testing posture and downstream Refined Mockups and design stages.
