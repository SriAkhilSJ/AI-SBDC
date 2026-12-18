# Functional Specification - u7-security-qualification

Grounded in `requirements.md` (NFR1, NFR5, NFR8), `stories.md` (US4.3, US4.6), `scope-document.md` (AT-01 through AT-10), `V2-ACCEPTANCE-TESTS.md`, `contract-summary.md` (C-22 plus C-01/C-10/C-11/C-12), `unit-of-work.md` (U7 packaging), `unit-of-work-story-map.md`, and the answered `functional-design-questions.md` (Q1-Q2 = A).

This is the behavioural source of truth for U7 integrated qualification and packaging. It is technology-agnostic where possible and adds no product feature, no runtime API, and no new P1 scope. `rules.md` is authoritative for numbered rules BR8.1-BR8.8.

## 1. Scope and Actors

- **Actor:** the single project owner/approver and release reviewer; CI is the automated merge gate.
- **System actors:** U1-U6 runtime/frontend owners provide declared public contracts, deterministic doubles, and their own Unit tests; U7 consumes those contracts to qualify the integrated system, verifies packaging/CI quality gates, and records deterministic evidence. U7 owns no screen, endpoint, table, or migration.
- **Stories directly supported at the U7 boundary:** US4.3 (protect credentials, inputs, tools, fetched content) and US4.6 (verify workflow without external credentials using deterministic test doubles); contributes integrated acceptance evidence for AT-01 through AT-10 and CI/packaging readiness across U1-U6.
- **External boundaries:** deterministic doubles replace LLM provider, public-web transport, PDF renderer, and clock in qualification; real PostgreSQL is the only external dependency; no live network, provider keys, or Vercel secrets are used.

## 2. End-to-End Workflows

### WF-1 Deterministic AT-01 through AT-10 qualification (BR8.1, BR8.3)

1. U7 maintains `services/research-runtime/tests/qualification/test_at01_at10_qualification.py` as executable Given/When/Then qualification scenarios through the real runtime, orchestrator, repositories, LangGraph/PostgreSQL checkpoints, and deterministic doubles.
2. AT-01 creates a run for an unfamiliar business idea, plans, approves, drives to `completed`, verifies 12 distinct evidence records, four-section report, durable ordered SSE replay with terminal `run_completed`, PDF export payload without V1 template fields, and authorized deletion removing all categories and revoking capability.
3. AT-02 creates plans for two unrelated sectors/places and asserts both plans include `market_intelligence` and `competitor_intelligence` with context-specific titles/descriptions/place and contiguous sequence, differ across ideas, and perform no research before rejection.
4. AT-03 advances a run to `awaiting_approval` and rejects it, asserting zero synthesis/web/tool/evidence/report/PDF work while awaiting or after rejection, and 409 `invalid_state` for report/PDF reads.
5. AT-04 restarts the runtime while a plan awaits approval, recovers the same plan/tasks/thread without re-planning or duplicate events, approves after restart, completes the run, and checks persisted decision, monotonic checkpoints, single terminal events, and duration including restart elapsed time.
6. AT-05 fires concurrent create requests, asserts exactly one 201 and one 409 `conflict` recovery_action `resume` with one run row, completes two sequential runs, and verifies run-scoped state/report/evidence/events/plans, foreign report export 404, cross-run claim/evidence link rejection, and deletion isolation.
7. AT-06 verifies evidence records expose source URL, retrieval timestamp, supporting excerpt/raw excerpt, and the authenticated evidence view mirrors those provenance fields.
8. AT-07 runs a critical-unsupported claim with deterministic rework double and asserts at most two rework cycles, no third cycle, unresolved findings, non-verified claims, exactly two `auditor_rework` events, terminal `stopped_with_limitations`, no report/PDF, and preserved evidence.
9. AT-08 runs claims across verified/estimate/assumption/unknown classifications and asserts exactly four fixed report sections with each claim confined to its proper section and explicit basis markers.
10. AT-09 patches live provider/PDF transport methods to fail if invoked, runs the full workflow twice with the deterministic doubles and no provider key, asserts identical normalized report content and identical evidence count, and verifies deterministic PDF renderer use.
11. AT-10 configures one fetch redirecting to a private address and asserts the source is blocked before private request, limitation is disclosed in the report, other 11 evidence records remain, and no blocked/private URL leaks; then configures a permanent competitor search outage and asserts honest `stopped_with_limitations`, zero competitor evidence IDs, market evidence preserved, no report/PDF, and terminal `run_stopped`.
12. Each assertion is executed without skips/xfails for required behaviour; UI-specific U6 behaviour and live Vercel PDF endpoint deployment remain owned/verified by those Units and are recorded as explicit caveats in `QUALIFICATION.md` and `code-summary.md`.

### WF-2 Integrated security negative qualification (BR8.4, BR8.5)

1. Static checks verify `.github/workflows/ci.yml` has all three required jobs, no path filters, Python 3.12, ephemeral PostgreSQL, migrations, Ruff/Black/mypy strict, coverage floor, TS fail-closed script checks and exact commands, bundle budget script, no secrets expressions/provider keys, and existing live workflows untouched.
2. Static checks verify `.env.example` files contain names/empty placeholders only, `.gitignore` ignores env/venv/cache/coverage files, `git check-ignore` passes for runtime `.env`, no tracked `.env` file exists, runtime/CI source has no hardcoded provider key patterns, no public health/metrics route exists, and run-scoped route paths are run-agnostic.
3. Tool-permission checks call real `ResearchTooling` with deterministic transport/resolver and assert unsafe schemes, userinfo/fragments, non-80/443 ports, localhost/private/link-local/metadata IPs, private DNS answers, and redirects to private addresses raise `source_blocked` before any transport fetch.
4. Runtime negative checks assert missing/malformed/unknown capabilities return uniform 401 `unauthorized_run` with no run data; invalid create/JSON/idempotency inputs return safe 400/422 envelopes with no run created; validation field errors include `place_required`; captured logs use allowlisted fields only and contain no raw capability, cursor, secret, input, or stack trace.

### WF-3 Restart, deletion, and tombstone qualification (BR8.6)

1. Complete a run with PDF export, close the runtime, start a new runtime against the same PostgreSQL with deterministic doubles and recovery enabled.
2. Delete the run through `POST /api/v2/runs/delete`; assert 200, all categories deleted, every U1-U5 run-scoped repository empty for that run, and subsequent state access returns 401.
3. Restart again and assert recovery does not resume the deleted run, state stays 401, same-key tombstone replay returns the stored 200 response, and a different delete key returns 401.

### WF-4 CI gate and packaging orchestration (BR8.2, BR8.3, BR8.7)

1. On every PR to `main` and push to `main`, `ci.yml` starts `python-runtime`, `typescript-checks`, and `shell-bundle-budget` with no path filters.
2. `python-runtime` installs pinned dependencies on Python 3.12, checks env hygiene, applies forward-only migrations to a fresh PostgreSQL 17 service, runs Ruff, Black, strict mypy, then full pytest incl. qualification with coverage >=80% using a generated ephemeral test-only cursor secret.
3. `typescript-checks` computes changed files for `u1-shell`, `u2-research-api`, `u3-contracts`; if none changed it reports success with a note; for each changed package it fails closed if any of `typecheck`, `test:coverage`, `format:check`, `lint` is missing, otherwise runs `npm ci` and those four commands.
4. `shell-bundle-budget` installs `u1-shell`, runs `npm run build`, and independently runs `node scripts/assert-bundle-budget.mjs` enforcing 150 KB gzip.
5. Existing `live-smoke.yml` and `live-proof.yml` are untouched and never invoked by `ci.yml`; packaging notes document runtime env names, migration/startup commands, and remaining prerequisites/caveats honestly.

## 3. State Machines

### 3.1 Qualification gate outcome

```mermaid
stateDiagram-v2
  [*] --> pending: qualification test collected
  pending --> passed: executed assertions exit 0 (no skip/xfail)
  pending --> failed: assertion error, skipped required behaviour, leaked secret, or missing tooling
  passed --> [*]
  failed --> [*]
```

- A gate has only `passed` or `failed` states; `skipped`/`xfail` is not a pass for required qualification behaviour.
- CI required jobs always report a status; missing changed-package scripts force `failed`, never silent success.
- Quality thresholds are immutable without an explicit reviewed scope/requirements change.

### 3.2 Evidence/scan disposition

| Observation | Result | Rule |
|---|---|---|
| Required AT/security assertion executes and passes | Evidence pass | BR8.1, BR8.5 |
| Required assertion skipped/xfailed or not collected | Gate fail (unless explicitly documented non-required caveat) | BR8.1 |
| Changed TS package missing required script/tooling | CI fail closed with missing script list | BR8.2 |
| Coverage <80%, lint/format/typecheck failure, or bundle >150 KB gzip | CI fail | BR8.3 |
| Secret/key/raw sensitive sentinel appears in logs/errors/templates/CI | Gate fail | BR8.4 |
| Live provider/Vercel endpoint not exercised in deterministic suite | Explicit documented caveat, not false pass | BR8.1, BR8.7 |
| Runtime issue discovered in U1-U6 source | Report to owning Unit; do not patch in U7 | BR8.8 |

## 4. Entity-Relationship Diagram (Derived from `entities.md`)

```mermaid
erDiagram
  QUALIFICATION_EVIDENCE }o--|| TEST_PATH : "produced by"
  QUALIFICATION_EVIDENCE }o--|| CHECK_REF : "verifies"
  CI_GATE_CONFIG ||--o{ REQUIRED_JOB : "defines"
  ENVIRONMENT_TEMPLATE ||--o{ ENV_VALUE_NAME : "names only"
```

Text fallback: U7 produces qualification evidence records linked to test paths/check refs; CI gate config defines three always-run required jobs; environment templates list variable names only. No relationship creates a runtime entity.

## 5. Derived Rules Summary (from `rules.md`)

| Rule | Summary |
|---|---|
| BR8.1 | Deterministic AT-01..AT-10 harness through real runtime/PostgreSQL with external doubles only |
| BR8.2 | Always-run CI jobs with no path filters; changed TS package missing tooling fails closed |
| BR8.3 | Quality thresholds never weakened (coverage 80%, lint/format/typecheck, TS gates, 150 KB gzip) |
| BR8.4 | No secrets/keys/raw sensitive data in CI/templates/logs/errors/tracked files |
| BR8.5 | Uniform 401 auth negatives, validation negatives, safe tool permissions, no silent fallback |
| BR8.6 | Restart/resume and deletion durability verified through real PostgreSQL |
| BR8.7 | Reproducible packaging/config; migrations in CI; live workflows untouched/optional |
| BR8.8 | U7 consumes contracts/ports only; no product features/runtime source changes |

## 6. Edge Cases and Explicit Handling

- **One-active-run vs concurrent runs:** HTTP creation enforces a single active run; AT-05 verifies concurrent create yields one 201/one 409 and then exercises run-scoped isolation across sequential completed runs plus repository-port cross-run link rejection.
- **Unknown vs completed outcome for classified claims:** current runtime may route non-verified claims/blocks to `completed_with_limitations`; AT-08 accepts that limitation-honest outcome while asserting all four sections and correct classification separation, and never forces `completed` falsely.
- **U6 UI not present in Python tests:** U6 owns browser/accessibility/theme/responsive tests and bundle budget; U7 qualifies the runtime contract and CI, with caveat recorded in `QUALIFICATION.md`.
- **U5 Vercel PDF endpoint live routing:** deterministic qualification asserts C-10 payload/eligibility/secret boundary via renderer double; live Vercel deployment remains U5-owned and is not faked as tested.
- **Missing TS tooling:** CI fails closed rather than silently skipping a changed package; exact prerequisite is documented in `QUALIFICATION.md`.
- **Host Python 3.11 vs CI Python 3.12:** local host verification ran on Python 3.11.9; metadata/CI target 3.12+ and the caveat is recorded.

## 7. Traceability Handoffs

- U1/U2/U3/U4/U5 runtime behaviour is owned and tested by those Units; U7 adds integrated qualification evidence and CI gates without modifying their source.
- U6 UI accessibility/themes/responsive behavior remains U6-owned; U7 CI enforces its changed-package TS and bundle-budget gates.
- U5 live Vercel PDF endpoint/secret provisioning remains U5-owned; U7 verifies the deterministic adapter boundary and payload contract.
- Build and Test/release review consumes U7 `code-generation/traceability.json`, `code-summary.md`, and CI results as release-readiness evidence.
