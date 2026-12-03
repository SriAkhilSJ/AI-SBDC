# Practices Discovery Questions

Greenfield interview — the suggested answers are the framework defaults from `aidlc/spaces/default/memory/org.md`.

## Q1. [team] Where the work lands

How should changes get into the project?

- A. Everything merges into `main`, and changes reach it through pull requests (suggested default)
- B. Everything merges into `main`, pushed directly — no pull requests
- C. A different branch (say which, in X)
- D. Not yet defined
- X. Other (please specify)

[Answer]: A — their words: "Ur wish but Yahh if u merge to main,u can't do anything in the end"; my call at their deferral: everything merges into `main` via pull requests, so each change is reviewed before it lands [2026-12-03T00:06:28Z] **Mode:** chat

## Q2. [team] Build a thin end-to-end slice first?

Build a thin end-to-end slice first? A walking skeleton is a minimal version that runs the whole way through, built first to prove the pieces connect before the real features go in.

- A. Yes — build the thin slice first
- B. No — build feature by feature instead
- C. Not yet defined
- X. Other (please specify)

[Answer]: A — yes, build the thin slice first [2026-12-03T00:06:28Z] **Mode:** chat

## Q3. [team] How tests get written

- A. Test-after — write the feature, then its tests (suggested default; MVP scope also targets 80% line coverage)
- B. TDD — write the tests first, then the feature
- C. BDD — write behavior scenarios first, then the code
- D. Not yet defined
- X. Other (please specify)

[Answer]: C — BDD: behavior scenarios first, then the code [2026-12-03T00:06:28Z] **Mode:** chat

## Q4. [team] How updates go live

- A. Merges go to a test version first; you approve going live (suggested default)
- B. Every merge goes live automatically
- C. Manual only — you trigger each release yourself
- D. Not yet defined
- X. Other (please specify)

[Answer]: D — Not yet defined [2026-12-03T00:06:28Z] **Mode:** chat

## Q5. [team] Who sets the code style

- A. Standard tools for the language — no custom style rules (suggested default)
- B. I have style rules (say them, in X)
- C. Not yet defined
- D. Not applicable
- X. Other (please specify)

[Answer]: A — standard tools for the language, no custom style rules [2026-12-03T00:06:28Z] **Mode:** chat

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
