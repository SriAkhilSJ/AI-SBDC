# Monitoring Design — u5-reporting-pdf

Grounded in U5 `nfr-design/observability-design.md` (NFR7.16–NFR7.19), `nfr-requirements/observability-requirements.md`, and U1 monitoring baseline.

## Signals

| Signal | Source | Fields / Behavior | Access |
|---|---|---|---|
| V2 PDF endpoint request log | `v2ReportPdf` via existing `logLine` | `request_id`, `route="/api/v2/report/pdf"`, `status` (200/400/401/413/422/503), `duration_ms`, `outcome` (`pdf_rendered_v2`, `validation`, `unauthorized_caller`, `pdf_render_failed_v2`), optional `code="pdf_unavailable"`; no secret/raw run id/body/content. | Host/Vercel stdout logs only; no external telemetry vendor. |
| Report events | U1 `RunEvent` stream via EventSink | `report_section_delta` ×4 in fixed section order then `report_completed` with report_id/outcome/generated_at/sections/optional limitations_notice. | Authorized SSE client + durable RunEvent replay. |
| PdfExport lifecycle | `pdf_export` PostgreSQL table via `list_pdf_exports`/`get_pdf_export` | `pending`, `in_progress`, `succeeded`, `failed`; filename/export_id/report_id/generated_at persisted. | Internal run-scoped reads/tests; no public metrics endpoint. |
| Python runtime logs | Existing U1 SafeLogger | U1/U5 state/outcome/error allowlisted fields; keyed run ref only; no raw run ids/secrets/raw content. | Local/host stdout; no new dashboard/alert config. |
| Health/readiness | Existing U1 startup check (`check_ready`) and PostgreSQL connectivity | Fail-closed startup diagnostic names keys only; Vercel deployment health via existing platform checks. | Operator/host only. |

## Alerts / SLO Position

- No paid monitoring SaaS, external metrics/tracing endpoint, new dashboard, alert manager, or PagerDuty integration is provisioned (NFR4.30/tech stack).
- No uptime, availability, or throughput SLO/SLA is claimed; NFR4 demo-grade timing only. Local smoke checks: V2 endpoint returns 200 `application/pdf` with valid secret/payload; 401 without secret; 503 `pdf_unavailable` on renderer failure; Python full test suite covers report/PDF events/statuses.

## Redaction Verification

- Vitest route tests capture logs and assert seeded secret/raw run id absent; Python tests assert secret absent from payload/error envelopes; static review confirms no secret/content in log calls. Error envelopes contain allowlisted codes/plain fixed copy only. V1 log behavior unchanged.
