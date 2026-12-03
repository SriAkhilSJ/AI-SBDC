# Units Generation Questions

Decomposition-plan questions. Context: 6 components (AppShell, PlaceResolver, ResearchOrchestrator, ModelGateway, ReportBuilder, HistoryStore), 17 stories, refined mockups, free-tier hosting, website only. This stage produces the dependency DAG (topology) only — Delivery Planning later chooses what to build first.

## Q1. [architecture] Unit boundary strategy

- A. By workflow slice — units follow the component groups (shell, research, report, history)
- B. By deployment target — frontend unit(s) vs backend unit(s)
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q2. [architecture] Unit granularity

- A. Coarse — 3–4 units, each a coherent slice
- B. Fine — 5–6 units, close to the component count
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q3. [architecture] Dependency ordering

- A. Strict topological DAG — independent units may be built in parallel
- B. Strictly sequential — one unit at a time, no parallelism
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q4. [architecture] Integration points

- A. Same-origin HTTPS: one streaming endpoint for research + ordinary JSON calls; in-process calls inside a unit
- B. REST JSON polling for research progress (no streaming endpoint)
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q5. [architecture] Deployment model

- A. Hybrid — static frontend + one small backend service (fits free hosting)
- B. Monolith — one deployable serving pages and API
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
