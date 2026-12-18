# NFR Requirements Questions - u7-security-qualification

## Context and Scope

- **Unit:** `u7-security-qualification` (U7, kind packaging; shared packaging/qualification across U1-U6; depends on all feature Units).
- **Inputs:** `functional-spec.md`, `rules.md`, `entities.md`, `requirements.md` (NFR1-NFR8), `contract-summary.md` (C-22 and existing runtime contracts), U1/U2 NFR baselines, and `functional-design-questions.md` (Q1-Q2 = A).
- **Purpose:** turn the inception NFRs into U7-specific measurable qualification/packaging requirements without adding product features. Already settled: Python 3.12+ FastAPI/LangGraph/PostgreSQL runtime; pytest/Vitest; BDD scenario-first; 80% line coverage per package; Ruff/Black/mypy strict; default Prettier/ESLint for changed TS packages; 150 KB gzip `u1-shell` budget; deterministic keyless/network-free tests; no production SLO/SLA claims; no paid/AWS infrastructure; C-22 consumes contracts only.

## Q1. [architect] What NFR scope and failure posture should U7 own without touching runtime source or weakening existing gates?

Context: U7 qualifies AT-01..AT-10 and security/restart/deletion/CI/packaging, but runtime implementations and contracts are owned by U1-U6. The existing TS packages lack some required scripts/configs, and U6 UI/U5 live Vercel endpoint cannot be exercised in a network-free Python suite.

A. U7 owns measurable qualification requirements: NFR1.30-NFR1.32 (secret/env/packaging hygiene, integrated security negatives incl. uniform 401/validation/tool permissions/no silent fallback, run isolation), NFR2.30 (restart/resume/deletion durability), NFR3.30 (honest provider/source failure), NFR4.30 (bounded deterministic qualification with honest measurement), NFR5.30 (keyless/network-free AT-01..AT-10), NFR7.30 (allowlisted log/error redaction), NFR8.30-NFR8.32 (always-run CI jobs + fail-closed changed-package checks, enforced coverage/lint/format/typecheck/bundle budget, packaging reproducibility/no weakening). No product feature or runtime API is added; runtime source is not modified; gaps for U6 UI/live Vercel PDF endpoint/TS tooling are recorded honestly as caveats/prerequisites; NFR6 remains N/A owned by U6. (Recommended)
B. Let U7 patch runtime source to fix any qualification failure and add new endpoints/performance features to satisfy tests.
C. Drop security/restart/deletion qualification and rely only on static CI checks.
D. Lower coverage/lint/bundle gates and mark missing TS tooling as skipped.

[Answer]: A. U7 owns NFR1.30-NFR1.32, NFR2.30, NFR3.30, NFR4.30, NFR5.30, NFR7.30, NFR8.30-NFR8.32 covering deterministic AT-01..AT-10, security/isolation/restart/deletion/redaction, always-run CI fail-closed gates, packaging reproducibility, and honest caveats; no runtime source change, no product feature, no gate weakening, and NFR6 remains N/A owned by U6. [2026-12-17T23:58:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
