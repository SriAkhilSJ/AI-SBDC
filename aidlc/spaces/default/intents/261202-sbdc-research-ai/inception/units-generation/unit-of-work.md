# Unit of Work

Units for the SBDC research MVP — topology only (Delivery Planning chooses the economic build order from this DAG). Decomposition: workflow slice, coarse, 3 units (plan-approved). Derived from `../domain-design/components.md` (component→unit grouping), `../domain-design/decisions.md` (boundary/ownership ADRs constrain grouping), `../requirements-analysis/requirements.md`, `../user-stories/stories.md`, `../refined-mockups/mockups.md`, and `../refined-mockups/interaction-spec.md`.

No repos are recorded for this work (`/aidlc intent --json` shows none), so units carry folders-in-one-repo guidance only — the project lives in a single repository.

## Units

| Unit ID | Directory | Name | Kind | Description / boundaries | Deployment | Complexity |
|---|---|---|---|---|---|---|
| U1 | `u1-shell` | Shell Frontend | `ui` | All browser-side code: AppShell, PlaceResolver, HistoryStore components. Builds every screen the mockups show — start view, streaming view (display half), result view, history sidebar/drawer, degradation message rendering, privacy notice. | standalone (static frontend) | M |
| U2 | `u2-research-api` | Research API | `service` | The one small backend: ResearchOrchestrator, ModelGateway, ReportBuilder components. Owns the streaming research endpoint, JSON calls, key custody, and PDF generation. | standalone (small backend) | L |
| U3 | `u3-contracts` | Contracts | `spec` | The streaming endpoint shape + JSON request/response schemas consumed by U1 and U2 — the single integration contract. | embedded (consumed in place) | S |

## Unit responsibilities

### U1 — `u1-shell` (ui)
- Builds all five screens/behaviors from `mockups.md`: composer/place-ask UI, chat-style stream display with inline progress, result view (recommendation card, contacts, depth selector, download button), left-sidebar history (list/open/empty state, phone drawer), degradation/unavailable rendering.
- Owns PlaceResolver logic (place-from-input, ask-when-missing) and HistoryStore persistence (browser-local, no accounts).
- Single-flight submit, empty-input hint, focus management, live-region announcements, two-breakpoint responsive layout.
- Consumes U3's contract to talk to U2: starts runs, receives stream events, requests PDFs, receives report payloads to save.

### U2 — `u2-research-api` (service)
- ResearchOrchestrator: run lifecycle (start, stream, interrupt, partial-label, complete, fail), fixed 3–5 sector shortlist over free sources, single-flight enforcement, no-save-on-failure.
- ModelGateway: sole custody of the OpenAI-compatible key; unavailable/retryable error mapping (NFR3/NFR4/NFR5); never logs or returns the key.
- ReportBuilder: result content assembly (recommendation, trending signal, problem statement, place-scoped contacts) and Short/Deep PDF generation for download.
- Implements U3's contract: streaming endpoint + JSON responses; on completion emits the report payload for U1 to persist.

### U3 — `u3-contracts` (spec)
- Defines the streaming research endpoint (event shapes for progress/sections/complete/error) and JSON schemas: start-run request (text, place, depth), run events, report payload, PDF request/response, unavailable/retryable error shapes.
- Consumed in place by U1 (client) and U2 (server); carries no runtime of its own.

## Implementation notes and constraints
- **U1:** hand-rolled minimal CSS (no framework); system fonts; WCAG 2.2 AA per `accessibility-checklist.md`; sidebar reachable from every screen; stream region `aria-live="polite"` (section-level, not per chunk).
- **U2:** key loaded from environment at runtime only; free/public sources only (no paid feeds); stream has no fixed time cap while active; failed/interrupted runs never produce a saved report.
- **U3:** contract changes are breaking by default — both consumers must be updated together; contract is the parallel-build enabler (U1 ∥ U2).
- Deployment: hybrid — static frontend + one small backend, both free-hosting friendly; same-origin HTTPS only.

## Likely repos / folders
No repos recorded. In the single project repository: `u1-shell/` (frontend app), `u2-research-api/` (backend service), `u3-contracts/` (shared schemas). The engine writes construction artifacts under `construction/<unit-name>/`.
