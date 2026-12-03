# Delivery Planning Questions

Strategic questions for the Bolt plan — a Bolt is one build pass over a piece of the work, ending in something that runs. This stage picks the economic path through the dependency DAG from Units Generation (topology says what *may* depend on what; these answers say what we ship in which order).

## Q1. [delivery] What should we build first?

- A. Mix — start with a thin end-to-end slice that proves the pieces connect (matches your affirmed walking-skeleton practice), then value-first
- B. Value-first — most valuable stories first
- C. Risk-first — riskiest parts first (streaming/model integration)
- D. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q2. [delivery] Formal scoring?

- A. Light WSJF-style scores in the rationale (value + urgency + risk ÷ size), shown in one table
- B. No formal scoring — plain prose reasoning for the order
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q3. [delivery] How big is one Bolt?

- A. One Unit of Work per Bolt — three Bolts (contracts, shell, research API)
- B. Bundled units — e.g., contracts + shell as one Bolt
- C. Thin slices cutting across Units
- D. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q4. [delivery] Can Bolts build at the same time?

- A. Parallel where the DAG allows (shell and research API in parallel once the contract lands)
- B. Strictly one Bolt after another
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q5. [delivery] Outside blockers?

- A. Just the model API key (founder provides) and free-hosting signup — nothing else external
- B. Something else too (say what, in X)
- C. Not yet defined
- X. Other (please specified)

[Answer]: A

## Q6. [delivery] What worries you most?

- A. Streaming reliability (interruptions, half-written results)
- B. PDF quality / graphs
- C. Model key quota running out mid-run
- D. Not yet defined
- X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
