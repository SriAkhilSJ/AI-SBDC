# Unit Dependency Map

Dependency DAG between units (topology only — no build order, no critical path; Delivery Planning owns economic sequencing). Units: `u1-shell`, `u2-research-api`, `u3-contracts` (see `unit-of-work.md`).

## DAG

```
u1-shell ──depends_on──▶ u3-contracts ◀──depends_on── u2-research-api
```

- **u1-shell depends on u3-contracts** — the frontend's code and tests build against the contract schemas (client side); it does not need u2's implementation to build or pass (client mocks satisfy the contract).
- **u2-research-api depends on u3-contracts** — the service implements the contract's endpoint and shapes; its tests build against the schemas.
- **u1-shell and u2-research-api have no edge between them** — each can be built in its own copy of the project with none of the other's work in it.
- Cycle-free: the graph is a V (both app units point only at the spec leaf).

## Integration points

| From | To | Contract | Style |
|---|---|---|---|
| u1-shell | u3-contracts | Consumes streaming endpoint + JSON schemas | client implementation of spec |
| u2-research-api | u3-contracts | Implements streaming endpoint + JSON schemas | server implementation of spec |
| u1-shell | u2-research-api (runtime) | Same-origin HTTPS: one streaming research endpoint + ordinary JSON calls; PDF request/response | async stream + sync JSON, per ADR-006 |

Shared data: none at rest — HistoryStore data lives in U1's browser storage; U2 persists nothing (report payloads flow over the contract and are saved client-side). Events: run lifecycle events (progress, section, complete, error) defined in U3.

## Parallel development opportunities

- **{u1-shell, u2-research-api}** — no dependency between them; both build against u3-contracts. Two valid orderings exist after the contract lands (and even the contract can be drafted alongside initial scaffolding). U1 ∥ U2 is the primary parallel window.
- Sets with no edge: {u1-shell} ∥ {u2-research-api} once u3-contracts exists.

## Walking skeleton

Not applicable — the active scope does not declare `skeleton: on`, so no first-unit integrated-slice shaping is imposed here. (Delivery Planning may still choose a thin economic path through this DAG; that is its decision, not this stage's.)

## Edge block (machine-readable)

```yaml
units:
  - name: u1-shell
    kind: ui
    depends_on: [u3-contracts]
  - name: u2-research-api
    kind: service
    depends_on: [u3-contracts]
  - name: u3-contracts
    kind: spec
    depends_on: []
```

Well-formedness: every name declared once; every `depends_on` entry declared; no self-dependencies; acyclic (V-shape); kinds valid (`ui`, `service`, `spec`); no `repos:` because this work records no repositories.
