# Bolt Plan

Ordered sequence of Bolts — a Bolt is one build pass over a piece of the work, ending in something that runs. This plan picks the economic path through the dependency DAG in `../units-generation/unit-of-work-dependency.md` (topology); the engine still batches Units from that DAG. Confirmed at the plan gate: one Unit per Bolt; mix strategy (walking-skeleton thin slice first, then value-first); parallel Bolts where the DAG allows; topological order respected throughout.

**Input set:** `requirements.md`, `components.md`, `unit-of-work.md`, `unit-of-work-dependency.md`, plus stories, mockups, contract-summary, and team-practices (all Inception artifacts read at step 1).

**Practices in force** (from memory): work lands on `main` via **pull requests** (Way of Working); the **walking skeleton** — a thin end-to-end slice built first to prove the pieces connect (affirmed team practice); **deployment** follows the framework default — merges go to a test/staging version, production goes live only after manual approval (until the free-hosting choice lands).

## Bolt sequence

### Bolt 1 — Contract foundation
- **Unit(s):** `u3-contracts` (spec, S)
- **Walking skeleton:** marker **start** — the skeleton (the thin end-to-end slice proving the pieces connect) opens here: the shared contract every other piece uses.
- **Definition of Done:** OpenAPI + AsyncAPI specs merged via PR; schema validation passes against example fixtures; both consumer teams (shell, API) can generate/stub from the spec.
- **Confidence hypothesis:** shipping this Bolt proves the integration vocabulary is stable — event names, error envelope, and payload shapes survive first contact with both consumers' stubs.
- **Expected demo:** load the spec in a viewer; run the fixture validation showing accepted/rejected payloads for progress, section, complete, and error events.
- **Builds:** serial first (DAG root).

### Bolt 2 — Research API (streaming end-to-end)
- **Unit(s):** `u2-research-api` (service, L)
- **Walking skeleton:** marker **completion** — the gated skeleton checkpoint lands here: contract + API streaming a real research result over HTTP proves the integration points end to end (UI arrives in Bolt 3). This Bolt directly attacks the team's top risk (streaming reliability).
- **Definition of Done:** start-run, SSE stream, and PDF endpoints implemented against the contract; single-flight enforced; interrupted stream shows the error envelope and never a half-written result; key custody verified (never logged/returned); unavailable/retryable mappings tested; PR merged to `main`.
- **Confidence hypothesis:** shipping this Bolt proves streaming survives interruption and retry without ever presenting partial output as complete, and the key never leaks.
- **Expected demo:** live SSE session against a real run: sections streaming in, a forced interruption showing Retry (no complete state), a resumed run completing, and a downloaded Short PDF.
- **Builds:** in parallel with Bolt 3 once Bolt 1 lands (DAG allows: Bolts 2 and 3 are independent).

### Bolt 3 — Shell UI (full product surface)
- **Unit(s):** `u1-shell` (ui, M)
- **Walking skeleton:** completes the UI half of the end-to-end path (skeleton's gated checkpoint already passed at Bolt 2; this Bolt upgrades the proof from HTTP client to real user flow).
- **Definition of Done:** all five screens per the approved mockups — composer with place-from-words, chat-style stream display, result view with depth+download, left-sidebar history on every screen, degradation states; WCAG 2.2 AA checklist items verified; all 17 stories' acceptance criteria covered; PR merged to `main`.
- **Confidence hypothesis:** shipping this Bolt proves a first-time user can go from a messy idea text to a downloaded report with their history saved, without an account.
- **Expected demo:** end-to-end user walkthrough on desktop and phone widths: type → (place ask if missing) → watch stream → read recommendation → download PDF → find it in the sidebar → reopen it.
- **Builds:** in parallel with Bolt 2 once Bolt 1 lands.

## Sequence summary

```
Bolt 1 (u3-contracts)
        │
        ├──▶ Bolt 2 (u2-research-api)   ┐ parallel
        └──▶ Bolt 3 (u1-shell)          ┘
```

Topological order preserved (no deviation from the DAG). Skeleton deviation from "one Unit per Bolt makes the first Bolt a full slice": the DAG root is a spec, so the thin end-to-end slice is defined as Bolts 1+2 (contract + streaming API proven over HTTP) with its gated checkpoint at Bolt 2 — justification recorded in `risk-and-sequencing-rationale.md`.

## Construction settings (preserved defaults)

- Construction Checkpoints: **enabled**
- Construction Iteration: **unit-major** (each Unit's design stages + Code Generation complete, then its checkpoint)
- Construction Execution: **serial**
- Verification command: unset at planning time (greenfield — no runnable project check yet); the first checkpoint asks before verification.
