# Component Catalogue

Domain Design for the SBDC research MVP. Components are **code you write** — databases, queues, and the model API are dependencies of components, not components. Refines `requirements.md`, `user-stories/stories.md`, and `team-practices.md`; UI structure follows the approved refined mockups. Decomposition style was chosen at the design-plan gate (workflow slice over layer split — see ADR-001); no open boundary option remains.

## Machine-readable catalogue

```yaml
components:
  - name: AppShell
    summary: UI shell — layout, composer, streaming view, result view, sidebar drawer, global states
    behaviour: >
      Renders the two-breakpoint layout (phone <768px drawer, desktop >=768px fixed sidebar) and every
      screen from the refined mockups. Owns single-flight submit (one run at a time, empty/whitespace
      input blocked with an inline hint), the depth selector default (Short), focus management, and the
      privacy-notice surface. Streams research output chat-style into the response region and renders
      error/unavailable blocks with Retry. Never holds the model key.
    responsibilities:
      - Screen layout, navigation, and the left-sidebar history UI on every screen
      - Free-text capture UI, place chip/ask UI, depth selector UI
      - Chat-style streaming display and inline progress
      - Error, empty, loading, success, and partial state rendering
      - Accessibility shell (keyboard order, focus ring, live regions)
    depends_on:
      - component: PlaceResolver
        interaction: resolve place from submitted text, or learn that a place must be asked
        style: sync
      - component: ResearchOrchestrator
        interaction: start a run, subscribe to stream events, retry after interruption
        style: async
      - component: HistoryStore
        interaction: list saved reports, open one, receive new-save highlight
        style: sync
      - component: ReportBuilder
        interaction: request PDF generation at the chosen depth
        style: sync
    dependents: []
    external_dependencies: []
    entities: []

  - name: PlaceResolver
    summary: Reads the target place from the user's words; asks only when missing — never assumes a market
    behaviour: >
      Parses a place or region from the submitted text. When found, it becomes the run scope with no
      question; when absent, it drives the ask-field flow and blocks research until answered. The
      user's edit overrides the parse. Standing project rule: place comes from input, never a default.
    responsibilities:
      - Place extraction from free text
      - Ask-when-missing flow state
      - User override handling
    depends_on: []
    dependents:
      - component: AppShell
        interaction: resolve place from submitted text, or learn that a place must be asked
        style: sync
    external_dependencies: []
    entities: []

  - name: ResearchOrchestrator
    summary: Owns the research run lifecycle — start, stream, interrupt, partial-label, finish, fail
    behaviour: >
      Runs the fixed shortlist of 3-5 candidate sectors near the resolved locality using free/public
      sources only (no paid market-data feeds). Streams output incrementally with no time cap while
      streaming is active. On interruption: plain-language error + Retry, never a half-written result
      presented as complete, nothing saved. When some sources fail and others succeed, marks affected
      sections partial. Coordinates ReportBuilder and HistoryStore on completion; failed runs are
      never persisted.
    responsibilities:
      - Run lifecycle state machine (streaming, interrupted, partial, complete, failed)
      - Shortlist research over free sources
      - Stream event fan-out to the shell
      - Completion handshake with ReportBuilder and HistoryStore
    depends_on:
      - component: ModelGateway
        interaction: obtain streamed model output and section results for the run
        style: async
      - component: ReportBuilder
        interaction: request result/PDF content assembly at completion
        style: sync
      - component: HistoryStore
        interaction: persist the completed report
        style: sync
    dependents:
      - component: AppShell
        interaction: start a run, subscribe to stream events, retry after interruption
        style: async
    external_dependencies: []
    entities:
      - name: ResearchRun
        identifier: runId
        attributes: [runId, placeText, depth, status, createdAt]
        references:
          - entity: Report
            owned_by: HistoryStore
            relationship: "each completed ResearchRun has at most one saved Report"

  - name: ModelGateway
    summary: Single choke point for the founder-supplied OpenAI-compatible key — never logged, never shown
    behaviour: >
      The only component where the key exists. Loads it at runtime, attaches it to outbound
      model calls, and maps failures to user-facing conditions: missing/exhausted key ->
      "Research is temporarily unavailable"; idle-window/cold-start timeout -> retryable message.
      Never writes the key to logs, responses, the interface, or the report.
    responsibilities:
      - Key custody and attachment
      - Model API error mapping (unavailable / retryable)
      - Outbound call shaping for the orchestrator
    depends_on: []
    dependents:
      - component: ResearchOrchestrator
        interaction: obtain streamed model output and section results for the run
        style: async
    external_dependencies:
      - name: OpenAI-compatible model API
        kind: third-party-api
        purpose: model inference for research content (reached via founder-provided key)

  - name: ReportBuilder
    summary: Assembles result content and generates the downloadable PDF at Short or Deep depth
    behaviour: >
      From a completed run, assembles the recommendation (chosen sector + trending signal), written
      problem statement, and place-scoped recent-startup contacts (explicit empty text when none).
      Generates the PDF at the selected depth for device download; offers no shareable link and
      hosts no copy.
    responsibilities:
      - Result content assembly rules
      - Short/Deep depth handling
      - PDF generation for download
    depends_on: []
    dependents:
      - component: AppShell
        interaction: request PDF generation at the chosen depth
        style: sync
      - component: ResearchOrchestrator
        interaction: request result/PDF content assembly at completion
        style: sync
    external_dependencies: []
    entities: []

  - name: HistoryStore
    summary: Owns saved reports on the user's own device — list, open, empty-state data; no accounts
    behaviour: >
      Persists completed reports device-locally (no accounts exist in v1), newest first. Serves the
      sidebar list and stored report view. Exposes empty-state data guiding the first research.
      Refuses to persist interrupted or failed runs.
    responsibilities:
      - Report persistence and retrieval (single owner of the Report entity)
      - Sidebar list ordering and active highlight data
      - Empty-state data
    depends_on: []
    dependents:
      - component: AppShell
        interaction: list saved reports, open one, receive new-save highlight
        style: sync
      - component: ResearchOrchestrator
        interaction: persist the completed report
        style: sync
    external_dependencies:
      - name: Browser local storage
        kind: other
        purpose: device-local persistence of saved reports (FR5.1)
    entities:
      - name: Report
        identifier: reportId
        attributes: [reportId, runId, sector, place, depth, content, savedAt]
        references:
          - entity: ResearchRun
            owned_by: ResearchOrchestrator
            relationship: "each Report belongs to one ResearchRun"
```

Well-formedness: names unique; every `component:`/`owned_by` named above is declared; no self-deps; `depends_on`/`dependents` symmetric; graph acyclic (AppShell → {PlaceResolver, ResearchOrchestrator, HistoryStore, ReportBuilder}; ResearchOrchestrator → {ModelGateway, ReportBuilder, HistoryStore}); each entity owned by exactly one component with an identifier; every `references.entity` declared under its `owned_by`.

## Component Diagram

```mermaid
graph TD
    AppShell --> PlaceResolver
    AppShell --> ResearchOrchestrator
    AppShell --> HistoryStore
    AppShell --> ReportBuilder
    ResearchOrchestrator --> ModelGateway
    ResearchOrchestrator --> ReportBuilder
    ResearchOrchestrator --> HistoryStore
    ModelGateway -.->|external: OpenAI-compatible API| API[(Model API)]
    HistoryStore -.->|external: device local| LS[(Browser storage)]
```

## Component Summary

| Component | Purpose | Depends On | Dependents | Entities Owned |
|---|---|---|---|---|
| AppShell | UI shell, screens, streaming display, a11y | PlaceResolver, ResearchOrchestrator, HistoryStore, ReportBuilder | — | — |
| PlaceResolver | Place from input; ask only when missing | — | AppShell | — |
| ResearchOrchestrator | Run lifecycle: start, stream, interrupt, finish | ModelGateway, ReportBuilder, HistoryStore | AppShell | ResearchRun |
| ModelGateway | Key choke point; error mapping | — | ResearchOrchestrator | — |
| ReportBuilder | Result content + PDF (Short/Deep) | — | AppShell, ResearchOrchestrator | — |
| HistoryStore | Device-local report history (no accounts) | — | AppShell, ResearchOrchestrator | Report |

## Entity Ownership

| Entity | Owning Component | Identifier | Attributes | References |
|---|---|---|---|---|
| ResearchRun | ResearchOrchestrator | runId | runId, placeText, depth, status, createdAt | → Report (HistoryStore): each completed run has at most one saved Report |
| Report | HistoryStore | reportId | reportId, runId, sector, place, depth, content, savedAt | → ResearchRun (ResearchOrchestrator): each Report belongs to one ResearchRun |

(Ownership + shape only — types, validation, and cardinality belong to Functional Design `entities.md`.)

## External Dependencies

| Component | Dependency | Kind | Purpose |
|---|---|---|---|
| ModelGateway | OpenAI-compatible model API | third-party-api | Model inference for research content (founder key) |
| HistoryStore | Browser local storage | other | Device-local persistence of saved reports |

Free-tier hosting is a deployment concern (Units Generation), not a component dependency.

## Rationale

| Component | Why it is a separate building block |
|---|---|
| AppShell | Distinct concern: presentation and state rendering only; changes with the mockups, not with research logic |
| PlaceResolver | Distinct data ownership: the place rule (from-input, ask-when-missing) is a standing project Correction — isolated so it can never drift |
| ResearchOrchestrator | Distinct lifecycle: run state machine (streaming/interrupted/partial/complete/failed) is the product's core complexity |
| ModelGateway | Distinct security concern + change rate: key custody and provider error mapping in exactly one place (NFR3/NFR4/NFR5) |
| ReportBuilder | Distinct concern: content assembly and PDF generation, reusable from run-completion and download paths |
| HistoryStore | Distinct data ownership: single owner of the Report entity; device-local persistence with no accounts (FR5.1) |

**Alternatives Rejected** (decomposition): layer-based split (API/domain/storage layers) — rejected because layers would scatter each workflow slice across three places, and with a solo maintainer and a workflow-shaped story set, slice-aligned boundaries keep each story's code in one component (ADR-001). Split orchestrator (shortlist builder + stream runner) — rejected in ADR-002. Key read inside the orchestrator — rejected in ADR-003. History owned directly by the shell — rejected in ADR-004.
