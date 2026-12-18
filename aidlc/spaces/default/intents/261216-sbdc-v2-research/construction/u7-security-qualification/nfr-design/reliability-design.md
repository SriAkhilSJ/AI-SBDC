# Reliability Design - u7-security-qualification

Grounded in `nfr-requirements/reliability-requirements.md` (NFR2.30, NFR3.30, NFR5.30, NFR8.30-NFR8.32), `functional-spec.md` (WF-1, WF-3, WF-4), `rules.md` (BR8.1-BR8.3, BR8.6, BR8.7), `contract-summary.md` (C-22 plus timeout/retry/deletion rules), U1/U2 infrastructure baselines, and `nfr-design-questions.md` (Q1 = A).

## Design Summary

U7 verifies reliability through the real runtime/PostgreSQL with deterministic doubles and implements the approved always-run CI quality gates. It adds no persistence feature, retry logic, or runtime source change; failures in runtime behaviour are reported to the owning Unit. All qualification evidence requires executed assertions, never skipped-as-pass.

## Restart/Resume and Deletion Design (NFR2.30)

- **Restart while awaiting approval (AT-04):** create run, advance to `awaiting_approval`, capture plan/task IDs, thread ID, event count, and provider `plan_calls=1`; close first harness; build second harness with same provider/web/pdf doubles and a `FakeClock` advanced by 30 seconds (`mono_ns` reset); call `runtime.recover_startup()`; assert token in `resumed_runs`, same plan/task IDs, unchanged event count, no extra `plan_calls`; approve with `plan_version=1`; advance; assert `completed`, `COMPLETED`, duration >= 30,000ms, one persisted approved decision, all checkpoints share thread ID with contiguous sequence, and event counts `plan_ready=1`, `plan_approved=1`, `run_completed=1`.
- **Deletion across restart:** complete run with PDF export (so `pdf_export` row exists); close harness; start second harness with recovery; delete via `POST /api/v2/runs/delete` with fresh Idempotency-Key; assert 200, `deleted_categories == ALL_CATEGORIES`, and direct repository checks show run/approval/checkpoints/events/plan/evidence/findings/rework/report/pdf exports empty/absent for that run; state returns 401; close and start third harness; recovery does not resume token; state still 401; same-key delete replays identical 200 JSON; different key returns 401.
- **Design rationale:** real PostgreSQL is the sole state source; restart constructs new runtime/connection pool objects so any reliance on in-memory state fails; deterministic clock prevents wall-clock flake while asserting duration persistence.

## Failure Handling and No Fallback Design (NFR3.30)

- AT-10 blocked-source test configures deterministic web page 302 to `http://10.0.0.9/internal`; asserts market execution `partial`, limitation text disclosed, 11 evidence records (blocked URL absent, private IP absent from evidence/report text), outcome `completed_with_limitations` with limitations notice and limitation in `unknowns_limitations`.
- AT-10 permanent outage test configures three transient timeouts for competitor search (matching bounded 3 attempts); asserts `stopped_with_limitations`, `STOPPED_WITH_LIMITATIONS`, competitor execution `error` with zero evidence IDs, six market evidence records only, no competitor source URL, report endpoint 409 `invalid_state`, `u5.get_report` None, last event `run_stopped`, and no `report_completed`.
- AT-07 critical-unsupported test uses deterministic provider with `rework_mode=keep`; asserts cycles exactly `[1,2]`, `rework_calls=4` (no third cycle), unresolved cycle-2 findings, claims never verified, two `auditor_rework` events, stopped outcome, no report/PDF, evidence preserved.
- AT-09 monkeypatches `HttpProviderTransport.complete` and `HttpPdfRenderer.render` to raise `AssertionError` if invoked, guaranteeing no live fallback path during deterministic workflow; provider key setting is None and PDF/web/provider doubles record expected calls.

## Deterministic Testability Design (NFR5.30)

- External doubles are the existing `ScriptedProvider`, `ScriptedWebTransport`, `DeterministicPdfRenderer`, `FakeClock`, plus a test-local `AllClassificationsProvider` subclass that emits deterministic estimate/assumption/unknown claims for AT-08. Internal orchestration, repositories, state machine, evidence integrity, Auditor, report composer, and PostgreSQL/LangGraph checkpointer remain real.
- No sleeps/real network; `noop_sleep`/`jitter_zero`/public resolver are used by the harness; live checks remain only in existing manual workflows.
- AT-09 runs the same payload twice in deterministic order with the same fake clock/doubles, normalizes evidence IDs in report sections and sorts lines, and asserts identical normalized four-section content and evidence count (12).

## Engineering Quality Gate Design (NFR8.30, NFR8.31, NFR8.32)

- **CI workflow structure (`NFR8.30`):** `.github/workflows/ci.yml` has `on.pull_request.branches=[main]` with opened/synchronize/reopened and `on.push.branches=[main]`, no path filters, `permissions: contents: read`, and jobs `python-runtime`, `typescript-checks`, `shell-bundle-budget` always defined. `typescript-checks` computes changed files from PR base/head SHAs or push before/head (falling back to empty-tree diff on new branch), sets outputs for each TS package, sets up Node 22, and for each changed package runs a Node script that fails if `typecheck`, `test:coverage`, `format:check`, or `lint` is absent from `package.json`, then runs `npm ci`, `npm run typecheck`, `npm run test:coverage`, `npm run format:check`, `npm run lint`. If none changed, it writes a note to step summary and exits 0.
- **Python gate (`NFR8.31`):** Python 3.12 with pip cache, pinned `requirements-dev.txt`, env ignore/tracking check, ephemeral `postgres:17-alpine` service with `pg_isready` healthcheck, migration command `python -m app.persistence.migrations` against the fresh database, Ruff check, Black check, strict mypy on `app`, and full pytest with generated ephemeral test-only `SBDC_CURSOR_SECRET` and `--cov=app --cov-fail-under=80`.
- **Bundle gate (`NFR8.31`):** `u1-shell` job runs `npm ci`, `npm run build`, and an independent `node scripts/assert-bundle-budget.mjs` step; the script enforces `150 * 1024` gzip and exits 1 when exceeded. Existing live workflows are not modified or invoked.
- **Packaging reproducibility (`NFR8.32`):** `services/research-runtime/QUALIFICATION.md` documents qualification suite commands, runtime env names/placeholders, migration/startup commands, CI gates, and honest caveats (U6 UI, U5 live Vercel PDF endpoint, TS tooling prerequisite, host Python 3.11.9 vs CI 3.12, live checks excluded). `source-manifest.json` lists only U7 CI/test/doc/record paths; no threshold is lowered and no runtime source is edited.

## Traceability

- NFR2.30 -> restart/resume and deletion across restart.
- NFR3.30 -> honest provider/source failure and no silent fallback.
- NFR5.30 -> keyless/network-free deterministic AT-01..AT-10 harness.
- NFR8.30, NFR8.31, NFR8.32 -> CI required jobs/fail-closed checks, enforced quality gates, packaging reproducibility/no weakening.
