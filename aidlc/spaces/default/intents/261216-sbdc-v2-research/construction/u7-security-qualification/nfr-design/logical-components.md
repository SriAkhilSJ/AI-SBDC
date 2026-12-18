# Logical Components - u7-security-qualification

Grounded in `functional-spec.md`, `entities.md`, `nfr-requirements/*`, `nfr-design/*`, `contract-summary.md` (C-22 and consumed contracts), `components.md`, and `nfr-design-questions.md` (Q1 = A).

## Purpose and Boundary

U7 is the shared packaging and qualification layer across U1-U6. It owns no product feature, runtime module, database table, UI screen, or deployment resource. It owns the deterministic qualification test harness, the always-run CI quality-gate workflow, non-secret packaging/qualification notes, and recorded evidence/traceability. It consumes declared contracts, deterministic doubles, repository ports, and existing CI/build tooling.

## Logical Component Inventory

| Logical component | Type / module role | Owns / access | Depends on | Key NFR patterns applied |
|---|---|---|---|---|
| `ATQualificationHarness` | U7 pytest suite in `services/research-runtime/tests/qualification/test_at01_at10_qualification.py` | Deterministic AT-01..AT-10 scenarios, isolation/negative/restart/deletion qualification, test-local `AllClassificationsProvider` double | Real runtime/FastAPI/orchestrator/repositories/PostgreSQL via `tests/support/harness.py`; `ScriptedProvider`, `ScriptedWebTransport`, `DeterministicPdfRenderer`, `FakeClock` | NFR5.30 keyless/network-free; NFR1.31/NFR1.32 negative/isolation; NFR2.30 restart/delete; NFR3.30 honest failure; NFR4.30 bounded execution |
| `StaticSecurityConfigChecks` | U7 pytest suite in `services/research-runtime/tests/qualification/test_security_config_ci_static.py` | CI gate static verification, env template/ignore/tracking hygiene, source secret/route scans, safe tool URL/SSRF/redirect permission checks, TS gate prerequisite checks | Repo files (`.github/workflows/ci.yml`, `.env.example`, `.gitignore`, `routes.py`, `u1-shell/scripts/assert-bundle-budget.mjs`), `ResearchTooling`, `ScriptedWebTransport`, `git` CLI | NFR1.30 hygiene; NFR1.31 tool permissions; NFR7.30 redaction; NFR8.30/NFR8.31/NFR8.32 CI/packaging |
| `CIGateWorkflow` | U7 repo workflow `.github/workflows/ci.yml` | Three always-run required jobs `python-runtime`, `typescript-checks`, `shell-bundle-budget`; no path filters; fail-closed TS script checks; ephemeral PostgreSQL/migrations; coverage/lint/mypy/bundle gates | `actions/checkout@v4`, `actions/setup-python@v5`, `actions/setup-node@v4`, `postgres:17-alpine`, pinned requirements, package lockfiles, `assert-bundle-budget.mjs` | NFR8.30/NFR8.31/NFR8.32; BR8.2/BR8.3/BR8.4/BR8.7 |
| `QualificationNotes` | U7 documentation `services/research-runtime/QUALIFICATION.md` and U7 stage records | Run/test commands, non-secret env names, CI gate summary, explicit caveats (U6 UI, U5 live Vercel PDF, TS tooling prerequisite, Python host caveat, live checks excluded) | Existing service README/pyproject/env files, U1/U2/U5/U6 ownership boundaries | NFR8.32 packaging reproducibility; BR8.7; BR8.8 scope boundary |

External/shared boundaries consumed (not owned by U7): U1-U6 runtime/FastAPI/PostgreSQL/repository ports and deterministic double support; U5 PDF adapter boundary; U6 frontend/TS packages and bundle script; GitHub Actions runners/service containers; existing `live-smoke.yml`/`live-proof.yml` (untouched, not called).

## Service Boundaries and Component Isolation Strategy

- **Test-only boundary:** U7 code exists only under `tests/qualification/` (plus CI workflow and docs/records); it does not alter runtime imports, routes, schemas, migrations, or dependency manifests.
- **Contract consumption only:** tests import declared app modules/harness/doubles and call public HTTP routes/repositories; they do not add shadow contracts or cross-Unit SQL; `AllClassificationsProvider` subclasses the existing test provider double only.
- **CI isolation:** each required job runs independently on a fresh `ubuntu-latest` runner; `python-runtime` uses an ephemeral PostgreSQL service container; no provider/application secrets are shared; existing live workflows remain separate manual paths.
- **Packaging isolation:** env templates/ignore rules are verified statically; no `.env` values or credentials are committed; `QUALIFICATION.md` records caveats rather than hiding gaps.

## Failure Domains and Blast Radius

- **Qualification failure:** a failing AT/security/restart/deletion/static assertion fails pytest and blocks CI/merge; it identifies the missing integrated behaviour without changing runtime source. Runtime defects are reported to the owning Unit.
- **CI gate failure:** missing TS tooling/script, lint/format/typecheck/coverage failure, migration failure, or bundle >150 KB fails the specific required job and blocks merge; no silent skip/bypass.
- **Packaging/config failure:** tracked env file, secret pattern, missing ignore rule, or wrong route/secret config fails static checks; no runtime outage is caused by U7 artifacts.
- **No runtime blast radius:** because U7 adds no runtime code/table/env/route and does not touch deployment/live workflows, qualification artifacts cannot alter production behaviour.

## Shared Resource Identification

| Shared resource | Owner/manager | U7 usage rule |
|---|---|---|
| Runtime test harness/doubles (`tests/support/*`, `tests/conftest.py`) | U1 test platform | Import/use unchanged; isolated schema/truncate fixture per pytest run/test; no modification. |
| PostgreSQL 16+ test database / PostgreSQL 17 CI service | U1 platform/CI | Real durable persistence for tests; ephemeral test credentials only; no production DB accessed or modified. |
| `.github/workflows/ci.yml` required checks | U7 workflow | Versioned in repo; no path filters; no provider/app secrets; thresholds match approved design and are not weakened. |
| `u1-shell` bundle script/build (`assert-bundle-budget.mjs`, Vite build) | U6/U1 shell baseline | Invoked by CI bundle job and static check; 150 KB gzip budget never removed/weakened. |
| TypeScript package manifests/lockfiles | Existing frontend/contracts owners | CI runs fail-closed changed-package gates; U7 does not add scripts/configs or modify TS source. |
| Existing live workflows (`live-smoke.yml`, `live-proof.yml`) | Existing V1 deployment | Left untouched/optional; `ci.yml` does not call live endpoints or require live keys. |
| U1-U6 contracts/ports (C-01..C-22) | Each owning Unit | Consumed only; no new runtime API or entity; qualification evidence targets existing U7 files/tests. |

## Infrastructure Design Handoff

- No new compute, database, queue, cache, object store, secret, CDN/DNS, or cloud resource is introduced. CI uses free GitHub-hosted runners + ephemeral PostgreSQL service; local packaging uses existing Python/PostgreSQL host or free-tier target.
- Infrastructure handoff: `.github/workflows/ci.yml` implementation, env/ignore hygiene checks, qualification documentation, and caveats for U6 UI/U5 live Vercel/TS tooling prerequisites; Python 3.12 CI versus local 3.11.9 recorded honestly.
- Monitoring/observability: existing U1 allowlisted logs/safe errors are verified; no external telemetry/vendor is added.

## Traceability

- Logical components implement NFR1.30-NFR1.32, NFR2.30, NFR3.30, NFR4.30, NFR5.30, NFR7.30, and NFR8.30-NFR8.32 across `performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, and `observability-design.md`.
