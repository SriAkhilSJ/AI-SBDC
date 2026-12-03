# Domain Design Questions

Design-plan questions for the component catalogue. Context: greenfield MVP website, free hosting, founder-supplied OpenAI-compatible key held server-side, 17 user stories, refined mockups approved. Components are code you write — not infrastructure (databases/queues/LLM APIs are dependencies of components).

## Q1. [architecture] Component boundary style

- A. By workflow slice — mirror the stories: Input, Research, Report, History, Shell (+ small shared services)
- B. By layer — API layer, domain layer, storage layer
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q2. [architecture] Research run orchestration

- A. One ResearchOrchestrator component owns the whole run lifecycle (start, stream, interrupt, finish)
- B. Split it — a shortlist builder plus a stream runner as separate components
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q3. [architecture] Model access choke point

- A. A ModelGateway component wraps the OpenAI-compatible key — the single place the key ever exists, never logged (NFR3)
- B. The research orchestrator calls the model API directly, key read in one place there
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q4. [architecture] History ownership

- A. A HistoryStore component owns saved reports (device-local storage) — one owning component, sidebar reads from it
- B. The shell/UI owns history directly with no separate component
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q5. [architecture] Entity granularity

- A. Two entities — ResearchRun and Report (keep it minimal)
- B. Finer — ResearchRun, Report, SectorCandidate, SourceResult
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
