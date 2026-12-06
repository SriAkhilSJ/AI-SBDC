# Cross-Unit Traceability — Build and Test (AI-SBDC)

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/build-and-test/`
Source: `engine sensor-traceability --stage build-and-test` (2026-12-03, replay run after loop-back 1).

**Verdict: PASS** — 53/53 traced IDs covered, `uncovered: []`, no `handed_off` entries.

## Per-ID coverage

| ID | Covered | Through / built in |
|---|---|---|
| FR1.1 | true | AC1.1.1, AC1.1.2 |
| FR1.2 | true | AC1.2.1, AC1.2.2, AC1.2.3 |
| FR1.3 | true | AC1.3.1, AC1.3.2 |
| FR2.1 | true | AC2.1.1, AC2.1.2 |
| FR2.2 | true | AC2.2.1, AC2.2.2 |
| FR2.3 | true | AC2.3.1, AC2.3.2 |
| FR2.4 | true | AC2.4.1, AC2.4.2 |
| FR3.1 | true | AC3.1.1, AC3.1.2, AC3.1.3 |
| FR3.2 | true | AC3.2.1, AC3.2.2 |
| FR4.1 | true | AC4.1.1, AC4.1.2 |
| FR4.2 | true | AC4.2.1, AC4.2.2 |
| FR5.1 | true | AC5.1.1, AC5.1.2, AC5.2.1, AC5.2.2, AC5.3.1 |
| FR6.1 | true | AC6.1.1, AC6.1.2 |
| NFR1 | true | u1-shell: NFR1.1–NFR1.4; u2-research-api: NFR1.1–NFR1.6 |
| NFR2 | true | AC6.1.1, AC6.1.2 |
| NFR3 | true | u1-shell: NFR3.1–NFR3.5; u2-research-api: NFR3.1; u3-contracts: NFR3.1 |
| NFR4 | true | u1-shell: NFR4.1–NFR4.3; u2-research-api: NFR4.1, NFR4.2; u3-contracts: NFR4.1 |
| NFR5 | true | u2-research-api: NFR5.1 |
| AC1.1.1 | true | u1-shell/src/App.tsx; u3-contracts/src/schemas/start-run.ts |
| AC1.1.2 | true | u1-shell/tests/App.flow.test.tsx; u3-contracts/tests/start-run.test.ts |
| AC1.2.1 | true | u1-shell/src/lib/PlaceResolver.ts |
| AC1.2.2 | true | u1-shell/src/components/Composer.tsx; u3-contracts/src/schemas/start-run.ts |
| AC1.2.3 | true | u1-shell/tests/App.flow.test.tsx |
| AC1.3.1 | true | u1-shell/src/components/Composer.tsx; u3-contracts/src/schemas/start-run.ts |
| AC1.3.2 | true | u1-shell/tests/ShellReducer.test.ts; u3-contracts/tests/start-run.test.ts |
| AC2.1.1 | true | u2-research-api/src/feeds/catalogue.ts |
| AC2.1.2 | true | u2-research-api/src/feeds/client.ts |
| AC2.2.1 | true | u1-shell/src/components/StreamView.tsx; u2-research-api/src/http/handlers.ts; u3-contracts/src/schemas/events.ts |
| AC2.2.2 | true | u1-shell/tests/FocusManager.test.tsx; u2-research-api/src/pipeline/orchestrator.ts; u3-contracts/tests/events.test.ts |
| AC2.3.1 | true | u1-shell/src/components/Blocks.tsx; u2-research-api/src/lib/envelope.ts; u3-contracts/src/schemas/events.ts |
| AC2.3.2 | true | u1-shell/tests/App.flow.test.tsx; u2-research-api/tests/errors.scenarios.spec.ts; u3-contracts/src/schemas/problem.ts |
| AC2.4.1 | true | u1-shell/src/components/StreamView.tsx; u2-research-api/src/pipeline/orchestrator.ts |
| AC2.4.2 | true | u1-shell/src/state/StreamConsumer.ts; u2-research-api/src/pipeline/orchestrator.ts |
| AC3.1.1 | true | u1-shell/src/components/ResultView.tsx; u2-research-api/src/report/builder.ts |
| AC3.1.2 | true | u1-shell/src/components/Composer.tsx; u2-research-api/src/report/builder.ts |
| AC3.1.3 | true | u1-shell/src/state/ShellReducer.ts; u2-research-api/src/report/builder.ts |
| AC3.2.1 | true | u1-shell/src/components/ResultView.tsx; u2-research-api/src/report/builder.ts |
| AC3.2.2 | true | u1-shell/tests/App.flow.test.tsx |
| AC4.1.1 | true | u1-shell/src/lib/PdfClient.ts; u2-research-api/src/report/builder.ts |
| AC4.1.2 | true | u1-shell/src/lib/PdfClient.ts |
| AC4.2.1 | true (re-baseline R6: content assertions — ≥2 SVG charts, chart labels, economics, checklist, citations in the PDF document; download plumbing alone no longer counts) | u2-research-api/tests/report.depth.spec.ts; u3-contracts/tests/report-depth.test.ts |
| AC4.2.2 | true | u1-shell/src/components/ResultView.tsx; u2-research-api/src/report/pdf.ts; u3-contracts/tests/pdf.test.ts |
| AC5.1.1 | true | u1-shell/src/components/AppShell.tsx |
| AC5.1.2 | true | u1-shell/src/components/HistoryPanel.tsx |
| AC5.2.1 | true | u1-shell/src/lib/HistoryStore.ts |
| AC5.2.2 | true | u1-shell/tests/App.flow.test.tsx; u2-research-api/src/pipeline/run-store.ts |
| AC5.3.1 | true | u1-shell/src/components/HistoryPanel.tsx |
| AC6.1.1 | true | u1-shell/src/styles/app.css |
| AC6.1.2 | true | u1-shell/src/components/AppShell.tsx |
| AC6.2.1 | true | u1-shell/src/lib/DegradationRouter.ts; u2-research-api/src/model/gateway.ts; u3-contracts/src/schemas/problem.ts |
| AC6.2.2 | true | u1-shell/tests/DegradationRouter.test.ts; u2-research-api/src/pipeline/orchestrator.ts; u3-contracts/tests/problem.test.ts |
| AC6.3.1 | true | u1-shell/src/components/PrivacyNoticeModal.tsx; u2-research-api/src/model/gateway.ts; u3-contracts/src/schemas/problem.ts |
| AC6.3.2 | true | u1-shell/src/lib/contracts.ts |

## Uncovered elements

None. No criterion is handed off without being built.

## Re-baseline R6 additions (2026-12-04)

| ID | Satisfied | Evidence (assertion that fails when the FR breaks) |
|---|---|---|
| FR4 (charts) | true | report.depth.spec.ts: countType(doc, Svg) >= 2 + chart-title text; report-depth.test.ts rejects <2 charts |
| FR6 (economics) | true | report.depth.spec.ts AC6.1.2 (model-smuggled economics ignored; template values land); ResultView.depth.test.tsx |
| FR7 (regulation) | true | report.depth.spec.ts: >=3 items + authorities in PDF text; ResultView.depth.test.tsx; schema min(3) |
| FR8 (citations) | true | report.depth.spec.ts: section citations in PDF text; schema url format; StreamView citations-<key> testid |
| FR9 (2 source classes) | true | feeds/osm.ts adapter (OpenStreetMap class) + feeds/client.ts; osm unit tests in report.depth/content paths |
| AC6.1.2 | true | report.depth.spec.ts "economics values never come from the model" |
| AC6.2.1 | true | report-depth.test.ts min(3) + report.depth.spec.ts PDF text |
| AC6.3.1/2 | true | chunkSection citations + StreamView/ResultView renders + PDF text |
