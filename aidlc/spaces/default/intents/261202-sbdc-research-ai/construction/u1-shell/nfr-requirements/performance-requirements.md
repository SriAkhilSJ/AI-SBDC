# Performance Requirements — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u1-shell` (kind: ui), Full mode. Summary confirmed before writing (auth 968a2bd9).
Answers: Q1 A (React 18 + TS + Vite); defaults accepted (minimal tooling, no router, hand-rolled CSS, plain stores, localStorage cap 50).

## Inputs

Consumes for this stage: `functional-spec.md`, `requirements.md`, `contract-summary.md`, and `rules.md` (the u3 contract rules this shell honors — error table, key-safety, single-flight).
Also read: `inception/domain-design/components.md`, `inception/refined-mockups/mockups.md`, `memory/phases/construction.md`.

## NFR1 — Performance (u1 requirements)

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| NFR1.1 | Every stream event (progress/section/partial/complete/error) must be schema-validated and rendered within **100 ms** of arrival on a mid-range phone; appends are batched per animation frame so a 32 KB chunk never blocks input or the recap line. | NFR1; contract chunk cap 32 KB; streaming is the mandated primary experience |
| NFR1.2 | First shell interactive ≤ **2.5 s** on mid-range phone over 4G: initial JS bundle budget ≤ **150 KB gzip** (React + Vite baseline ≈ 45 KB gzip + app code), system fonts (zero font fetch), no render-blocking resources. | NFR1; zero-budget MVP (free-tier visitors on ordinary devices) |
| NFR1.3 | History operations: rendering the 50-record sidebar list ≤ **100 ms**; opening a saved report ≤ **100 ms** (single localStorage read, records capped at 32 KB payloads); save-on-complete write ≤ **50 ms** and never blocks the result render. | NFR1; HistoryStore cap 50 (FD Q2 A) |
| NFR1.4 | Interaction feedback: submit → pending state ≤ **50 ms** (single-flight disable); Download → pending state ≤ **50 ms**; place-chip announcement and inline hints are immediate (no network). | NFR1; UX responsiveness |
| PERF1 | Cross-unit latency targets (aligned with u3 PERF1): time-to-first progress line ≤ **2 s** after submit; first section ≤ **10 s** (free-tier cold start tolerated via `retryable`); PDF ready ≤ **15 s** after run completion. The shell measures and displays nothing it cannot meet — it renders server timing as-is. | contract-summary, u3 tech-stack-decisions PERF1 |

## Resource constraints (client)

| ID | Constraint | Source |
|----|------------|--------|
| RES1 | localStorage budget: ≤ 50 records × ≤ 32 KB payload ≈ **1.6 MB** worst case — inside the ~5 MB browser quota; on `QuotaExceededError` evict oldest first (cap already 50), then surface a non-blocking "couldn't save" notice without failing the run. | FD Q2 A, Q4 A |
| RES2 | Memory: only the active run's accumulated sections plus the opened report are held; the sidebar list holds metadata only (sector, place, time, id) — no duplicate payload copies. | components.md AppShell/HistoryStore |

## Out of scope for u1

Server timings (cold starts, function duration) belong to u2/u3 (`PERF1` there); u1 only renders their envelope honestly.
