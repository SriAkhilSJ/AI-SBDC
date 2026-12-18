# Code Generation Plan — u3-research-workers-evidence

## Summary

- Builds: U3 workers/tooling/evidence deepening (atomic multi-write transactions, error-invocation reuse, source-quality classification/ranking and canonical-URL independence, canonical_url extraction, conflict/claim hardening, rework/guard/deletion semantics, deterministic tests).
- Touches: `services/research-runtime/app/adapters/u3_skeleton.py`, `services/research-runtime/app/adapters/research_tooling.py`, `services/research-runtime/tests/bdd/test_u3_research_workers_evidence.py`, `services/research-runtime/tests/unit/test_u3_deepening.py`, plus U3 stage records under `aidlc/spaces/default/intents/261216-sbdc-v2-research/construction/u3-research-workers-evidence/code-generation/`.
- Tests: 14 deterministic tests — 6 new BDD Harness/PostgreSQL scenarios + 8 new unit tests — plus existing U3/U1/U2 suites remain green (no test weakened/skipped).

## Grounding and Approach

- **Functional source of truth:** `functional-design/functional-spec.md` (WF-1–WF-7), `rules.md` (BR1.1–BR3.3), `entities.md` (including `contract_extensions`), `traceability.json`; stories mapped to U3: US2.1, US2.2, US2.3, US3.1, US3.2, US4.1, US4.3, US4.4, US4.6.
- **Contract:** `inception/contract-design/contract-summary.md` (C-02/C-04/C-05/C-06/C-11/C-12/C-15/C-19, URL/retry/error/deletion rules) plus the additive U3 extensions formalized in `functional-design/entities.md` and `nfr-requirements/reliability-requirements.md` (async C-02 `append(..., conn=None)`, C-15 repository `conn=None`, C-04 `set_continue_guard(async guard)` + `reworkFindings(...)` + `deleteByRun(run_id, conn=None)`, C-12 `ExtractResult.canonical_url` and `WebTransport.fetch(..., resolved_addresses=None)`).
- **NFR/design:** U3 `nfr-requirements/` and `nfr-design/` (local p95 targets, bounded caps/timeouts, URL/DNS-pinning/untrusted content, provenance/dedup/independence/conflict/claim/rework rules, atomic multi-write write order/rollback, honest category deletion/revocation, allowlisted logs/EventSink boundary, deterministic doubles, ≥80% coverage/Ruff/Black/mypy strict). `infrastructure-design/infrastructure-specification.md` (reuse U1 single-host runtime/PostgreSQL/existing CI; no new schema/deps/env/secrets/frontend/TS; `SBDC_WEB_TRANSPORT` stays fail-closed `unavailable` in this release with deterministic WebTransport doubles).
- **Testing Contract:** BDD scenario-first (`Methodology: bdd`; `Ordering: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite`), Standard strategy, MVP ≥80% line coverage floor, deterministic/network-free with real PostgreSQL and ProviderGateway/WebTransport doubles only.
- **Existing implementation baseline:** U1 skeleton already provides `u3_skeleton.py`, `research_tooling.py`, `provider_gateway.py`, `repositories.py`, `0001_initial.sql` and U3 baseline tests (74 tests passing before changes). U3 deepens only what its design requires: no new tables/columns/indexes/migrations/dependencies/env/secrets/frontend/TS, no changes to ProviderGateway semantics beyond verification tests.

## Story-to-Plan-Step Traceability

| Story / rule / NFR | Primary plan steps | Main code/test files |
|---|---|---|
| US2.1, US2.2, US2.3, US4.1, US4.3, US4.4, US4.6; BR1.1–BR3.3; NFR1.13–NFR1.17, NFR2.11–NFR2.15, NFR3.8–NFR3.10, NFR4.15–NFR4.23, NFR5.8–NFR5.10, NFR7.9–NFR7.13, NFR8.12–NFR8.16 | Steps 1–8 | `app/adapters/u3_skeleton.py`, `app/adapters/research_tooling.py`, `tests/bdd/test_u3_research_workers_evidence.py`, `tests/unit/test_u3_deepening.py` |
| US3.1, US3.2; BR2.1–BR2.5; AC3.1.1, AC3.1.4, AC3.2.1–AC3.2.4 | Steps 2–5 | `app/adapters/u3_skeleton.py`, `tests/bdd/test_u3_research_workers_evidence.py`, `tests/unit/test_u3_deepening.py` |
| US4.3; BR1.2, BR2.5, BR3.3; canonical_url extraction | Steps 2–5 | `app/adapters/research_tooling.py`, `app/adapters/u3_skeleton.py`, tests |

## Implementation Steps (execute sequentially; mark each checkbox as completed)

- [x] **Step 1 — Verify existing test runner/configuration and record exact unit-scoped command.**
  Confirm existing `services/research-runtime/pyproject.toml` pytest/asyncio/coverage strict mypy/Ruff/Black config and PostgreSQL test fixture. Run baseline U3 existing tests (`tests/bdd/test_research_tools_evidence.py`, `tests/unit/test_evidence_registry.py`, `tests/unit/test_research_tooling.py`, `tests/unit/test_provider_gateway.py`) against shared test PostgreSQL (`$env:SBDC_TEST_DATABASE_URL="postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test"`), verify 74 passing baseline, and record exact U3 unit-scoped commands in `unit-test-instructions.md`; do not change thresholds/config.

- [x] **Step 2 — Behavior scenarios first (executable examples before implementation).**
  Create `services/research-runtime/tests/bdd/test_u3_research_workers_evidence.py` before production edits with 6 Given/When/Then scenarios using existing Harness + real PostgreSQL + deterministic ProviderGateway/WebTransport doubles: (1) errored ToolInvocation cached reuse on duplicate dispatch — error invocation remains terminal, no re-open/tool_started/transport call and cached safe limitation preserved; (2) atomic execution finalization with `research_activity` event — injected EventSink failure rolls back execution status update/event so resume re-runs without partial row or lost event; (3) source-quality classification/ranking and canonical URL dedup/independence — `.gov`/`.edu` authoritative, `/pricing`/`/about`/PDF primary, claim support independent slot prefers primary/authoritative, duplicate final URL from two search results emits one evidence row/event; (4) canonical_url extraction independence — fetch page with `<link rel="canonical">` passed as metadata canonical_source_url and linked as corroborating_copy not independent; (5) conflict_status registration flags (`outdated`/`incomplete`/`inaccessible`) visible in evidence views/limitations and never promoted verified; explicit conflict arg required for validation; (6) continuation guard revocation inside transaction + deletion partial failure/retry convergence + camelCase rework aliases (`applyReworkDecision`/`applyLinksExisting`, `reworkFindings`) idempotent same-claim behavior. Every scenario names its AC/FR/NFR/BR IDs. Run new scenario file to record genuine failing baseline behavior before Step 3; do not skip/xfail/weaken expectations.

- [x] **Step 3 — Feature slice: deepen U3 tooling/evidence/worker code.**
  Modify `services/research-runtime/app/adapters/research_tooling.py`: add `canonical_url: str | None = None` to `ExtractResult`, parse HTML `<link rel="canonical" href>` in `_TextExtractor` (preserve existing title/text/stripping behavior), add optional `timeout_ms: int | None = None, max_attempts: int | None = None` params to `extract` validated via `_validate_retry_params` before parsing (local non-transport; invalid bounds raise 422 validation_error), and implement DNS-rebinding guard helper `resolve_vetted_addresses(url, resolver)` used by `fetch` to pass additive optional `resolved_addresses` to transports whose `fetch` accepts it (inspect signature; deterministic old test doubles unchanged; live transport pinned/revalidated); keep all existing behavior/URL policy/redirect/backoff/tests green. Modify `services/research-runtime/app/adapters/u3_skeleton.py`: add deterministic helpers `classify_source_type`, `resolve_independence_key`, `evidence_quality_rank`, `ordered_evidence_records` (primary>authoritative>secondary/reference>web; rank then retrieved_at/evidence_id); `EvidenceRegistry.register_evidence` validates/coerces `conflict_status` against allowed values (default none; metadata flags outdated/incomplete/blocked/unavailable/inaccessible when none), applies caller/derived source_type classification and independence resolution (metadata independence_group/original_source_url/canonical_source_url then publisher host), preserves stable evidence_id from canonical final URL; `_upsert_links` orders supports/contradicts candidates by quality rank (existing-first within rank) before independence assessment; wrap `propose_claim`/`apply_rework_decision`/`apply_links_existing` claim+links+conflict+verification updates in one `db.transaction()` passing `conn` through repository helpers; add camelCase aliases `applyReworkDecision`/`applyLinksExisting` and `reworkFindings` (snake_case implementation alias) and keep existing method names; `_begin_tool` returns completed/error invocations unchanged (terminal, cached limitation reused in `_search_tool`/`_fetch_sources`), resumes existing `queued` to `running`+one `tool_started` without re-emitting `tool_queued`, creates new queued+running with `conn` shared transaction; `_complete_tool`/`_fail_tool` run in `db.transaction()` with awaited continuation guard inside transaction before commit; worker evidence registration passes extracted canonical_url as metadata canonical_source_url, derived source_type from final_url/content_type, sets conflict_status incomplete when extracted text reached cap, and emits `evidence_discovered` once per task/new evidence_id (duplicate final URLs append existing evidence once without duplicate event); `_synthesize_claims` adds awaited guard before provider call and before each claim proposal; `_run_task` finalizes execution status/attempt/error/evidence IDs/retry_state/finished_at and emits single `research_activity` (status completed/error only; partial->completed) in one transaction with guard inside; `rework_findings` adds awaited guard before provider call and before each claim update, dedupes findings by claim_id, propagates PlanOutputError/ProviderCallError safely; `EvidenceRegistry`/read views order evidence by quality rank; `get_evidence_summary` adds safe notice for inaccessible evidence; `delete_by_run` normalizes unit `"U3-Workers/Tooling/Evidence"`, handles optional outer `conn` via savepoints/ambient (caller-supplied conn used for repository calls) and standalone per-category transactions otherwise, reports processed/missing categories as deleted and failed categories as remaining with safe error; no direct cross-Unit SQL. Keep ProviderGateway behavior intact (verified by tests); no API route/schema/migration changes.

- [x] **Step 4 — Run behavior scenarios until green.**
  Run new BDD scenario file + existing U3 baseline tests (`test_research_tools_evidence.py`, `test_evidence_registry.py`, `test_research_tooling.py`, `test_provider_gateway.py`); fix implementation until green without weakening/altering scenario expectations; record pass results in `unit-test-instructions.md`/`code-summary.md`.

- [x] **Step 5 — Add U3 unit tests for edge/capability/quality/performance behavior.**
  Create `services/research-runtime/tests/unit/test_u3_deepening.py` with 8 deterministic unit tests: classify_source_type matrix (primary paths/PDF, authoritative .gov/.edu, web default, invalid coercion) and quality ranking; resolve_independence_key precedence (explicit, metadata group, original/canonical URL host, publisher host); conflict_status allowed/unknown coercion and metadata flags; evidence ordering/ranking in registry read views; `ExtractResult.canonical_url` parsing + extract timeout/attempt validation 422 before parsing; tooling fetch passes resolved_addresses to transport that accepts it and blocks mixed/private DNS; deletion explicit-conn savepoint + partial failure retry convergence with normalized unit; local demo p95 benchmarks for U3 persistence/read ops (mixed valid/invalid/dedup/conflict ≥20 sequential) and evidence+claim link workload (12 evidence/60 claims ≥20 rounds) asserting demo thresholds; rework aliases/same-claim idempotency/guard-before-update. Run unit tests green.

- [x] **Step 6 — Refactor while scenarios stay green.**
  Refactor helpers/type hints/docstrings without changing behavior/assertions; rerun U3 BDD+unit suite and affected U1/U2 regressions green; run scoped Ruff/Black/mypy strict on changed Python files; fix without weakening configs/thresholds.

- [x] **Step 7 — Environment/build configuration verification.**
  Verify no new dependency, env var, secret, migration/schema/table/column/index, workflow, frontend/TypeScript, or config change is required; existing `pyproject.toml`, migrations `0001`/`0002`, `.env.example`, `.gitignore`, and `.github/workflows/ci.yml` remain unchanged; `SBDC_WEB_TRANSPORT` stays fail-closed `unavailable`; record any test not executed with reason.

- [x] **Step 8 — Documentation, summary, manifest, and traceability.**
  Write `code-summary.md` (files changed, key decisions, test results/coverage, tests not executed with reason, deviations), `source-manifest.json` listing exactly every created/modified application source/test path, and `traceability.json` via `bun .aidlc/tools/aidlc.ts engine sensor-traceability --stage code-generation --unit u3-research-workers-evidence --output-path <path> --write-upstream`, mapping every upstream AC/NFRx.y/BRx.y to existing workspace-relative implementation/test files; run required-sections/traceability sensors; final review follows only after Step 5 files exist.

## Verification and Quality Gate Expectations

- **First runnable test command before scenarios:** `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_runner_smoke.py -q`.
- **U3 unit-scoped suite:** `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u3_research_workers_evidence.py services/research-runtime/tests/unit/test_u3_deepening.py services/research-runtime/tests/bdd/test_research_tools_evidence.py services/research-runtime/tests/unit/test_evidence_registry.py services/research-runtime/tests/unit/test_research_tooling.py services/research-runtime/tests/unit/test_provider_gateway.py -q`.
- **BDD ordering:** Step 2 scenarios written and run failing before Step 3 implementation; Step 4/6 green; no skip/xfail/back-fill.
- **Coverage floor:** `services/research-runtime` app ≥80% line coverage via pytest-cov measured by Build and Test on full suite; never lower thresholds or skip tests.
- **Deterministic/network-free:** only ProviderGateway/WebTransport external boundaries doubled; real orchestration/repositories/PostgreSQL; no keys/network/live provider calls; `SBDC_WEB_TRANSPORT=unavailable`.
- **Quality commands:** scoped Ruff/Black/mypy strict on changed U3 Python files; no new infrastructure/CI/TypeScript changes.
- **Build/Test handoff:** U3 commands, existing suite green, migration/startup compatibility, traceability/sensors green; Code Generation review runs only after Step 5 files exist.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "bdd",
  "source": "team",
  "ordering": "Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.",
  "scope": "mvp",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "- **Methodology**: bdd\n- **Methodology evidence**: Behavior-driven development is the affirmed practice: write behavior scenarios first, then the code those scenarios describe.\n- **Ordering**: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.\n- Scope floor: MVP targets 80% line coverage per package, run before merge. The 80 percent MVP floor is the team practice; enforcing it per package is the chosen V2 implementation approach.\n- Tooling for V2: pytest for the Python runtime and Vitest for TypeScript.\n- CI enforcement for V2: CI runs typecheck, tests with the 80 percent line-coverage floor, and lint for changed packages before merge.\n- Tests stay deterministic and network-free, using test doubles instead of external API calls, so the workflow can be tested without external API keys (AT-09)."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "bdd",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Behavior scenarios - define executable examples for the observable feature slice before implementation.",
      "Feature slice - implement the required data, repository, business, API, and frontend layers.",
      "Behavior scenarios - run the scenarios until they pass.",
      "Feature slice - refactor while the scenarios stay green.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:cc5669516df341649a58284b07fb6a351f98a57bed0bde0b5ed030dd5b0a220c",
  "contract_sha256": "sha256:a97121f7415a80cfdd0660260074d0f71ad4a41e87579aa1d17a86f6735878b5"
}
```
