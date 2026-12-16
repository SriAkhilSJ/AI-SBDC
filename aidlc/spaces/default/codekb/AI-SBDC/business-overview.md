# Business Overview

## Product Identity

**AI-SBDC** ("SBDC Research Desk") is a web application for aspiring entrepreneurs that takes a plain-language business idea and a place, runs a live streaming research pass, and produces a downloadable "business case file" (web result view + PDF). The V1 codebase is organised as three packages: the browser shell (`u1-shell`), the research API and PDF service (`u2-research-api`), and the shared contract schemas (`u3-contracts`). Evidence: `u1-shell/README.md:1-3`, `u1-shell/src/App.tsx:180-199`, `u2-research-api/package.json:6`.

The repository also contains an approved-direction design baseline for **AI-SBDC V2** (documents `V2-ARCHITECTURE.md`, `V2-AGENT-SPECIFICATIONS.md`, `V2-EVIDENCE-STANDARDS.md`, `V2-RESEARCH-METHODOLOGY.md`, `V2-ACCEPTANCE-TESTS.md`, `V2-IMPLEMENTATION-ROADMAP.md`, and the interactive UI mockup `blueprint.html`). V2 positions the product as an AI-powered Small Business Development & Research Organization that investigates, evaluates, validates, and develops a business opportunity using traceable real-world evidence — explicitly "not a report generator" (`V2-ARCHITECTURE.md:3-6`). No V2 runtime code exists yet.

## Business Domain

- Small-business advisory / entrepreneurship research support, oriented to India MSME context (curated benchmarks are in INR and reference Indian registrations such as Udyam, GST, FSSAI, municipal trade licences; `u2-research-api/src/report/templates.ts:9-130`).
- Example domains exercised in UI suggestions and validation documents: home-style food/tiffin service, protein-preserved healthy snacks, EV two-wheeler sales/service, craft beverage, metal fabrication, organic farming (`u1-shell/src/App.tsx:21-25`, `u2-research-api/src/feeds/catalogue.ts:15-51`, `primary-validation-pack.md`).

## Purpose & Key Functionality

V1 functionality actually implemented:

1. **Idea intake** — free text (≤ 4000 chars, emoji/unicode-safe), a place (extracted from the text via regex or asked explicitly; never defaulted server-side), and depth (`short` | `deep`). Evidence: `u1-shell/src/components/Composer.tsx`, `u1-shell/src/lib/PlaceResolver.ts:1-45`, `u3-contracts/src/schemas/start-run.ts:4-20`, `u2-research-api/src/http/handlers.ts:65-98`.
2. **Privacy notice gate** — first-run modal stating the text is sent to generate the report, is not stored on servers, and reports are saved only in the browser (up to 50); stored under localStorage key `sbdc.privacy.ack` (`u1-shell/src/components/PrivacyNoticeModal.tsx:5,32-38`, `u1-shell/src/App.tsx:153-160`).
3. **Research run + live streaming** — starts a run (`POST /api/runs` → `202 { runId }`), opens an SSE stream (`GET /api/runs/{runId}/stream`), and renders progress lines, model-typed `delta` drafts, settled section cards, partial badges, citations, and a final `complete` report. Evidence: `u1-shell/src/state/StreamConsumer.ts`, `u1-shell/src/state/ShellReducer.ts`, `u1-shell/src/components/StreamView.tsx`, `u2-research-api/src/http/handlers.ts:122-212`.
4. **Resumable streaming** — client falls back to polling `GET /api/runs/{runId}/events?after=<seq>` when an SSE connection is silent; server replays events by monotonic `seq` and can restart a stalled pipeline (`u1-shell/src/state/StreamConsumer.ts:147-175`, `u2-research-api/src/http/handlers.ts:227-246,174-185`).
5. **Business case file** — result view shows the recommended sector, trending signal, problem statement, executive summary, industry analysis, TAM/SAM/SOM, customer segments, SWOT, business model, advisor next steps, a 3-year financial projection table, 90-day roadmap, bar charts (signals per sector, cost structure), unit economics band, regulatory checklist, local contacts (or explicit "no contacts" text), and download/print actions (`u1-shell/src/components/ResultView.tsx:30-299`). The payload also carries optional `nextSteps` and professional-upgrade fields (`u3-contracts/src/schemas/report.ts:114-141`).
6. **Downloadable research-paper PDF** — `POST /api/report/pdf` renders the report + streamed sections into raw PDF bytes (stateless, no share link), with a browser print fallback (`u1-shell/src/lib/PdfClient.ts`, `u2-research-api/src/report/pdf.ts:213-522`, `u2-research-api/src/http/handlers.ts:315-363`).
7. **Browser-local history** — completed reports saved on `complete` only into `localStorage` (`sbdc.history`, versioned records, cap 50, silent eviction, quota handling, validate-on-read), listed in the left sidebar and reopenable read-only (`u1-shell/src/lib/HistoryStore.ts`, `u1-shell/src/components/HistoryPanel.tsx`).
8. **Degradation / error UX** — fixed safe-copy problem envelopes and error/degradation blocks for `validation`, `unavailable`, `retryable`, `interrupted`, with retry preserving the original request (`u2-research-api/src/lib/envelope.ts`, `u1-shell/src/lib/DegradationRouter.ts`, `u1-shell/src/components/Blocks.tsx`).

## Users & Stakeholders

- **Aspiring entrepreneurs / founders** — primary end users submitting an idea and a location and reading the case file (`u1-shell/src/App.tsx:180-187`).
- **SBDC-style advisors** — the persona used in synthesis prompts and report framing ("SBDC-style small business research advisor", `u2-research-api/src/report/builder.ts:89-94,119-131`; PDF title "Sector Selection Research Report", `u2-research-api/src/report/pdf.ts:265-268`).
- **Project maintainers / operators** — manage Vercel deployment, environment secrets (`VELONA_API_KEY`, `MODEL_BASE_URL`, `MODEL_NAME`, optional `MODEL_FALLBACK_*`), and the live smoke/proof workflows (`.github/workflows/*.yml`, `u2-research-api/.env.example`).

## What the Product Does End-to-End (V1 Evidence)

The server plans 4–5 candidate sector framings with the model around the user's idea (falling back to a fixed 5-sector catalogue on failure), fetches Google News RSS headlines and OpenStreetMap Overpass listing counts per sector with a 5 s per-feed timeout, asks the model to write each sector section from those snippets (streaming deltas), chunks section content at 32 KB, asks the model for a JSON recommendation, then attaches curated India MSME benchmark extras (economics, regulatory checklist, TAM/SAM/SOM, financial projections, roadmap) and validates the result against `ReportPayloadSchema` before emitting `complete` (`u2-research-api/src/pipeline/orchestrator.ts`, `src/pipeline/planner.ts`, `src/feeds/client.ts`, `src/report/builder.ts`, `src/report/templates.ts`). If the model is unavailable or the recommendation is unparseable, V1 still completes using a clearly labelled template report (`src/report/builder.ts:310-345`, `src/pipeline/orchestrator.ts:242-274`).

V2 intends to replace this research core with a LangGraph (Python) multi-agent system, FastAPI service, PostgreSQL evidence store, modular connectors and deterministic finance engine, while preserving the Next.js interface and PDF renderer (`V2-ARCHITECTURE.md:52-90,156-173,210-223`; `V2-IMPLEMENTATION-ROADMAP.md:3,93-96`).
