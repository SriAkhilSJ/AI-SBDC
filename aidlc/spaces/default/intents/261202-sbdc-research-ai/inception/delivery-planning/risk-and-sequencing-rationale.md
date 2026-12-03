# Risk & Sequencing Rationale

Why the Bolt sequence in `bolt-plan.md` is ordered that way. A **Bolt** is one build pass over a piece of the work, ending in something that runs; the sequence follows the Unit DAG from `../units-generation/unit-of-work-dependency.md` (topology) with economic reasoning added here. Heuristic used: **WSJF-style scoring** (Weighted Shortest Job First, Reinertsen; as popularized by SAFe) — score = (user-business value + time criticality + risk-reduction value) ÷ job size — applied lightly, per the plan gate (one table, no heavier model).

## Light WSJF-style scores

| Bolt | Value | Urgency | Risk reduction | Size | Score | Notes |
|---|---|---|---|---|---|---|
| 1 — `u3-contracts` | 2 | 3 | 4 | S (2) | **4.5** | Unblocks both other Bolts; contract mistakes are the costliest to fix late |
| 2 — `u2-research-api` | 3 | 3 | 5 | L (8) | **1.4** | Highest risk-reduction: attacks the #1 worry (streaming reliability, Q6=A) |
| 3 — `u1-shell` | 5 | 3 | 1 | M (5) | **1.8** | Highest direct user value; benefits from a proven contract and API |

## Reading of the scores

1. **Bolt 1 first — foundation + skeleton start.** Highest score (4.5): small job, maximum unblocking, and the walking skeleton (the thin end-to-end slice that proves the pieces connect, the team's affirmed practice) opens on it. Topological necessity anyway (both units depend on the contract).
2. **Bolts 2 and 3 are parallel** (the DAG allows it — confirmed choice). Because they run concurrently, their relative WSJF order does not gate delivery; within the pair, risk focus puts the streaming API's demo milestones first, honouring the team's top worry (streaming reliability) without delaying the shell.
3. **Skeleton deviation, stated plainly:** with one Unit per Bolt, the first Bolt alone cannot be a full UI-to-database slice — the DAG root is a spec. The thin end-to-end slice is therefore defined as **Bolts 1+2 together** (contract + API streaming a real result over HTTP), with its gated checkpoint at Bolt 2, and the UI completes the path at Bolt 3. Alternative considered and rejected: bundling all three Units into one fat first Bolt — it would defeat the parallel window and make the riskiest work arrive all at once.
4. **No critical path is claimed beyond the DAG:** this file records economic rationale; the engine builds batches from `unit-of-work-dependency.md`.

## Risk register (what we tackle early)

| Risk | Where it's handled |
|---|---|
| Streaming reliability (interruptions, half-written results) — team's top worry | Bolt 2 DoD + confidence hypothesis; contract error envelope from Contract Design |
| Key leaks (never logged/shown) | Bolt 2 DoD; ModelGateway choke point (ADR-003) |
| Contract rework | Bolt 1 first; atomic change policy (Contract Design) |
| Accessibility debt | Bolt 3 DoD includes the WCAG 2.2 AA checklist |
| Free-tier cold starts | Error envelope `retryable` path, exercised in Bolt 2 tests |
