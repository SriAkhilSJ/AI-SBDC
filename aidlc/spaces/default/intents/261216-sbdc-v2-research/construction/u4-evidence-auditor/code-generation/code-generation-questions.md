# Code Generation Plan Approval — u4-evidence-auditor

## Plan Approval

Approve the code plan for u4-evidence-auditor?

- Builds: U4 Evidence Auditor deepening (claim/provenance validation, never-verified classification, deterministic findings, max-two bounded rework cycles, fixed outcome criteria/precedence with traceable sources and limitations/conflicts, honest run-scoped deletion/retry).
- Touches: `services/research-runtime/app/adapters/u4_skeleton.py`, `services/research-runtime/tests/unit/test_u4_evidence_auditor.py`, `services/research-runtime/tests/bdd/test_u4_auditor_contract.py`.
- Tests: 12 deterministic tests — 7 BDD Harness/PostgreSQL scenarios + 5 unit tests — plus affected U1/U2 regressions remain green.

Full plan: `code-generation-plan.md`
Test instructions: `unit-test-instructions.md`

- A. Approve Plan
- B. Request Changes
- C. I'll edit the files

[Answer]: A. Approve Plan
