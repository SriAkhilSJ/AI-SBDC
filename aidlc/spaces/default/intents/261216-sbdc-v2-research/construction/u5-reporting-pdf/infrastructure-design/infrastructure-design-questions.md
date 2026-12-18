# Infrastructure Design Questions — u5-reporting-pdf

## Context and Scope

- **Unit:** `u5-reporting-pdf` (U5 embedded Python module + Vercel-side V2 PDF endpoint/schema adapter in existing Next.js app; owns `Report`/`ReportSection`/`PdfExport` in shared PostgreSQL).
- **Inputs:** U5 `nfr-design/`, `functional-design/`, `contract-summary.md` (C-09/C-10/C-17/C-21), U1 infrastructure baseline, `tech-stack-decisions.md`.
- **Settled (not re-asked):** no paid infrastructure/AWS; existing single Python runtime + PostgreSQL; existing Vercel Next.js/React PDF renderer; existing `report`/`report_section`/`pdf_export` tables; no new dependencies; strict checks/coverage floors unchanged.

## Q1. [architect] Which deployment, storage, endpoint routing, monitoring, and CI pattern should U5 use?

Context: U5 must run inside existing U1 runtime and add the C-10 V2 PDF route in the existing Vercel Next.js app without a new service/renderer/database or changing V1 `/api/report/pdf`, and must keep manual staging-then-production deployment with explicit secret config.

A. Inherit U1 single-host Python runtime and shared PostgreSQL unchanged; use existing `report`/`report_section`/`pdf_export` tables (no migration). Add `POST /api/v2/report/pdf` dispatch to existing `u2-research-api` catch-all route/handler with `SBDC_PDF_ADAPTER_SECRET` server-side env on runtime+Vercel and `SBDC_PDF_RENDERER_URL`; reuse existing `@react-pdf/renderer` V2 branch; no new package/config beyond documenting secret. Reuse allowlisted logs/status records (no external telemetry/dashboards/SLO); CI runs Python full/unit/BDD/coverage/Ruff/Black/mypy strict and `u2-research-api` typecheck/Vitest coverage/V1 regressions; manual staging then production with healthy check and rollback by redeploy; `u1-shell` 150 KB gate unchanged. (Recommended)
B. Provision a separate Python PDF service, second PDF library, new PostgreSQL tables, and paid observability SaaS.
C. Put V2 dispatch in a new separate Vercel project and remove V1 `/api/report/pdf`.
D. Skip coverage/typecheck/lint gates for U5 or auto-deploy directly to production.

[Answer]: A. Inherit U1 runtime/PostgreSQL unchanged with existing report tables (no migration); add V2 PDF dispatch/handler in existing `u2-research-api` catch-all route with `SBDC_PDF_ADAPTER_SECRET`/`SBDC_PDF_RENDERER_URL`, reuse existing `@react-pdf/renderer` V2 branch, no new dependency; allowlisted logs/status only, no external telemetry/SLO; CI runs Python coverage/Ruff/Black/mypy strict and TypeScript typecheck/Vitest coverage/V1 regressions; manual staging→production approval/rollback; `u1-shell` budget gate unchanged. [2026-12-17T00:12:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
