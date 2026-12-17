<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-17T17:40:44Z — Applied all seven A infrastructure choices: single-host Python 3.12+ Uvicorn process (one worker) + local PostgreSQL; loopback/private networking with TLS at proxy; single-node PostgreSQL sbdc_v2; stdout-only allowlisted JSON logs; new GitHub Actions ci.yml; manual staging-before-production procedure with green-commit rollback; env/secret-store configuration and fixed free-tier capacity.
- 2026-12-17T17:40:44Z — Treated Operation phases as skipped: staging/production hosting, provisioning, and auto-deployment are documented manual procedures, not provisioned resources in U1; existing Vercel frontend/PDF and existing live workflows remain unchanged.
- 2026-12-17T17:52:43Z — Revision after adversarial review 1 (3 Major, 4 Minor): CI now uses exact `npm run test:coverage` for touched TS packages (U1 CI Pipeline stage adds missing `u1-shell` coverage script) and documents that Prettier/ESLint are currently absent and are added by U1 CI Pipeline stage with pinned devDeps/config/scripts/lockfiles fail-closed; `.env` ignore rule is an explicit required repo-carried U1 deliverable with `git check-ignore`/secret-scan verification; egress allows HTTP 80 only for validated public-web targets per NFR1.4/C-12; PostgreSQL guard notes split active-index + deletion-pending admission check; CI jobs always run/report with unconditional required checks and conditional package steps; retargeted traceability rows and added boundary/isolation checks.
- 2026-12-17T17:56:15Z — Adversarial review iteration 2 returned READY with all R-01–R-07 fixed, traceability 38/38 with zero gaps/orphans/invalid targets, and no new blocking concerns; Infrastructure Design unit completion follows.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-17T17:40:44Z — No cloud IaC (CDK/Terraform/CloudFormation), Docker Compose requirement, container registry, managed database, Redis/S3/queue/search/CDN/DNS/LB/WAF, PITR/backup guarantee, or paid observability/alerting was added; zero-paid-budget/no-AWS/local/free-tier constraints take priority and limitations are documented.

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-17T17:40:44Z — Chose a single-host process + local PostgreSQL over Docker/serverless/cloud to match the single-process modular monolith and zero-budget demo; CI uses free GitHub Actions with ephemeral PostgreSQL for repeatable verification.
- 2026-12-17T17:40:44Z — Chose stdout-only JSON logs and deterministic CI/local harness verification over hosted monitoring/alerting; ensures no secret leakage/paid vendor while accepting that no production dashboards/paging/SLO exist for U1.

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-17T17:40:44Z — Exact host/provider for optional later staging/production single-host deployment remains an operator choice (local/free-tier only); no environment provisioning stage is executed in this workflow.
- 2026-12-17T17:40:44Z — U1 real end-to-end verification command selection remains at the U1 Code Generation checkpoint; it must be recorded and pass before U2 starts.
- 2026-12-17T17:40:44Z — U5 owns future `SBDC_PDF_ADAPTER_SECRET` wiring on the Vercel V2 PDF endpoint; only the secret/config handoff is recorded here.
