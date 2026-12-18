# Infrastructure Specification — u5-reporting-pdf

Grounded in U5 `nfr-design/` (`performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`), `functional-design/functional-spec.md`, `contract-summary.md` (C-09/C-10/C-17/C-21), shared inception `components.md`, U1 infrastructure baseline (`construction/u1-research-skeleton/infrastructure-design/`), and answered `infrastructure-design-questions.md` (Q1 = A).

## Deployment

| Facet | Choice | Rationale |
|---|---|---|
| Compute model | U5 Python module embedded in existing U1 Python 3.12+ FastAPI/Uvicorn single-host process (one worker). V2 PDF endpoint (`POST /api/v2/report/pdf`) is an additional dispatch branch in the existing `u2-research-api` Vercel Next.js catch-all function (`app/api/[[...path]]/route.ts` → `v2ReportPdf`), not a new deployment. | U5 owns report composition/PDF adapter in-process and the V2 endpoint/schema adapter alongside existing React PDF renderer on Vercel per C-10; no new service/container/serverless project. |
| Networking topology | Runtime unchanged (`127.0.0.1:8000` or single-host TLS reverse proxy, SSE buffering disabled); PostgreSQL local/private only. Python runtime calls Vercel HTTPS `SBDC_PDF_RENDERER_URL` (`https://<frontend-host>/api/v2/report/pdf`) server-to-server with `X-SBDC-Internal-Token`. No new public runtime listener; Vercel endpoint is internal-only authenticated. | C-10 requires HTTPS JSON request → `application/pdf` bytes or V2 error envelope; no browser capability sent to Vercel. |
| Storage strategy | Existing shared PostgreSQL 16+ `sbdc_v2`: U5 uses already-defined `report`, `report_section`, `pdf_export` tables from `migrations/0001_initial.sql` (`report.run_id UNIQUE`, `report_section UNIQUE(report_id, section_type)`, FKs). No new migration, table, column, index, bucket, or object store; PDF bytes are streamed/returned, not stored. | U5 owns only its three existing entities through `ReportRepository`; durable report/PDF state inherits U1 backup/RPO 0 assumptions. |
| Environments | `local/dev-demo` + ephemeral CI PostgreSQL; existing Vercel preview/production frontend hosting preserved. Staging-first, manual production approval and healthy check per team deployment practice; rollback by redeploying previous green Vercel deployment/commit and previous runtime commit/venv; no zero-downtime/HPA claim. | Existing deployment policy retained; U5 adds no new environment or pipeline. |
| IaC / config | Repo-carried Python and TypeScript source; existing `services/research-runtime/.env.example` names (`SBDC_PDF_ADAPTER_SECRET`, `SBDC_PDF_RENDERER_URL`); `u2-research-api/.env.example` documents `SBDC_PDF_ADAPTER_SECRET` (server-side Vercel env, never committed/logged). No cloud IaC, new workflow, or new dependency. | C-10 shared internal secret configured server-side on both runtime and Vercel; no V1 config/route change. |
| Resource sizing / cost | Inherit existing single runtime process + shared PostgreSQL pool; Vercel function existing plan. U5 payload capped at 2 MiB and four sections; no paid infrastructure, telemetry SaaS, or AWS dependency. | No paid budget; minimal demo footprint. |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---|---|---|---|
| PostgreSQL 16+ (`sbdc_v2`) | U5 entity persistence (`report`, `report_section`, `pdf_export`) | Existing `SBDC_DATABASE_URL`, least-privilege `sbdc_runtime`; existing schema; `ReportRepository` only; U1 deletion coordinator invokes U5 `delete_by_run`. | No new DDL/migration required; constraints already in `0001_initial.sql`. |
| Python runtime process (`services/research-runtime`) | Hosts U5 `ReportComposer`/`PdfExportAdapter`/`HttpPdfRenderer` | Existing U1 env; optional `SBDC_PDF_ADAPTER_SECRET` + `SBDC_PDF_RENDERER_URL` (unset -> explicit 503 `pdf_unavailable` via `HttpPdfRenderer`/`UnavailablePdfRenderer`). | No new process/port; outbound HTTPS only to configured renderer URL. |
| Vercel Next.js app (`u2-research-api`) | Existing API + static shell hosting; adds `POST /api/v2/report/pdf` internal endpoint and V2 branch in existing React PDF renderer | Existing Vercel project/env; add `SBDC_PDF_ADAPTER_SECRET` server-side env; `@react-pdf/renderer` already dependency; no new package. | Existing V1 `POST /api/report/pdf` and `/api/runs/:runId/pdf` remain unchanged. |
| Queue/cache/search/CDN for runtime | none | No Redis/Kafka/SQS/Celery/Elasticsearch/S3 | U5 uses PostgreSQL + synchronous in-process services. |

## Shared Infrastructure and Access Boundaries

| Shared Resource | Owner | U5 Usage |
|---|---|---|
| Python runtime host/process | U1 | In-process `U5ReportService` wired in `app/runtime.py`; no cross-network calls U1↔U5. |
| PostgreSQL `sbdc_v2` and transaction context | U1 | `ReportRepository` writes `report`/`report_section`/`pdf_export` only; report/section/event writes share U1 finalize transaction; deletion per-category savepoints. |
| U1 RunGateway/EventSink/deletion coordinator | U1 | U5 called in-process via C-09/C-21; events emitted via EventSink only; deletion result reported to coordinator. |
| Existing Vercel Next.js app and React PDF renderer | Existing V1 / U6 (UI) / U5 (V2 endpoint) | U5 adds V2 route dispatch/handler/schema mapper/renderer V2 branch only; no UI source changes (`u1-shell` untouched). |
| `SBDC_PDF_ADAPTER_SECRET` | Server-side env/secret store on both runtime and Vercel | Sent only in internal server-to-server `X-SBDC-Internal-Token`; compared constant-time; never logged/returned/client-exposed. |

## Environment and Configuration Contract

| Variable | Required | Handling | Consumer |
|---|---|---|---|
| `SBDC_PDF_RENDERER_URL` | Optional locally; required for real export | Existing runtime env validated as http(s) URL; unset -> explicit 503 `pdf_unavailable`, no fabricated PDF | Python `HttpPdfRenderer` |
| `SBDC_PDF_ADAPTER_SECRET` | Required for real export and V2 endpoint | Server-side secret on runtime and Vercel; `repr=False` in Settings; constant-time header compare; never logged/returned; `.env.example` names only | Python adapter + Vercel `v2ReportPdf` |
| Existing U1/U6 configs | unchanged | `SBDC_DATABASE_URL`, `SBDC_CURSOR_SECRET`, provider config, hosting configs preserved | U1/U6 |

## Operational Notes

- Startup readiness remains U1-owned; no new migration/table required for U5. Existing schema check must pass before serving.
- V1 `/api/report/pdf` behavior/config untouched; existing tests continue covering it. U5 adds no new public health/metrics endpoint.
- No SLO/SLA claims; demo limitations remain local/free-tier hosting. Rollback is code/config redeploy per `cicd-pipeline.md`.
