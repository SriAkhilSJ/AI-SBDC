# Risk and Sequencing Rationale

Grounded in `requirements.md`, `stories.md`, `mockups.md`, `components.md`, `unit-of-work.md`, `unit-of-work-dependency.md`, `unit-of-work-story-map.md`, `contract-summary.md`, `team-practices.md`, and `delivery-planning-questions.md`.

## Heuristic and Sequence Decision

A **Bolt** is one planned Construction delivery slice ending in something that runs and is verified. A **walking skeleton** is a thin end-to-end slice that proves the pieces connect before later capabilities are added. **WSJF** (Weighted Shortest Job First) is a scoring idea combining value, time criticality, and risk reduction divided by job size; here it is used only as light rationale prose, with no numeric ranking.

**Chosen heuristic:** walking-skeleton-first, then risk-first for the remaining Units in dependency order.

**Why this order is valid:** the approved Unit dependency DAG (`unit-of-work-dependency.md`) is a single strict chain: `u1-research-skeleton` → `u2-director-approval` → `u3-research-workers-evidence` → `u4-evidence-auditor` → `u5-reporting-pdf` → `u6-research-desk-ui` → `u7-security-qualification`. Every Unit after U1 depends directly on its predecessor, so there are no independent Unit pairs to parallelize and no topological ordering freedom. The plan does not deviate from the DAG and does not claim parallelism the DAG cannot support.

**Why walking-skeleton-first:** the team's affirmed practice (`team-practices.md`) requires a thin end-to-end V2 slice first, verified by a recorded end-to-end command before later Units start, and the `mvp` scope declares skeleton-on. U1 is the first resolved DAG Unit and the only Unit shaped as that end-to-end slice; starting elsewhere would postpone the highest architectural risk (runtime, PostgreSQL durability, event ordering, approval, evidence linking, audit bound, report composition) until too late.

**Why risk-first after B1:** after the runtime path is proven, the remaining risk is concentrated in Director plan quality/approval edge behavior (U2), real evidence capture and safe tooling/provenance (U3), bounded Auditor outcome correctness (U4), the Python-to-Vercel PDF/internal-token boundary (U5), the full contract-driven UI/accessibility/bundle budget (U6), and deterministic acceptance/security qualification (U7). Running them in DAG order surfaces each risk as soon as its dependency permits.

**Light WSJF-style rationale (non-numeric):** evidence integrity and durable approval/restart carry the highest combined risk-reduction and user-value weight; provider/web reliability and PDF cross-boundary integration are next; UI polish and qualification packaging have lower uncertainty once contracts and backends are proven. Because the DAG fixes the order, these weights explain the emphasis inside each Bolt rather than changing the sequence.

## Risk Register

| ID | Risk | Likelihood | Impact | Mitigation | Owner / Bolt |
|---|---|---|---|---|---|
| RK-01 | Fabricated or untraceable evidence; unsupported claims presented as verified | Medium | Critical | EvidenceRegistry requires source URL/title/retrieval timestamp/excerpt/raw excerpt/metadata/dedup/independence/conflict fields; workers reference EvidenceRegistry IDs only; Auditor challenges material claims and enforces max two rework cycles; never mark unsupported verified; deterministic negative tests | `aidlc-developer-agent` / B3, B4, B7 |
| RK-02 | Provider outage, timeout, rate limit, blocked source, or silent fallback | High | High | ProviderGateway/ResearchTooling explicit 30s/15s timeout, max 3 attempts (2 retries) only for transient failures, backoff+jitter; blocked/unsafe URL policy; explicit safe errors/limitations; no silent unapproved provider fallback; permanent outage routes `Stopped with limitations`, never fake completion | `aidlc-developer-agent` / B1, B3, B4, B7 |
| RK-03 | Durable state loss, duplicate execution, or broken restart/resume | Medium | Critical | PostgreSQL single-owner repository ports; atomic per-run RunEvent sequence; persisted approval/checkpoint/RunEvent; optimistic lifecycle transitions; idempotency keys; restart tests; opaque bearer capability isolation | `aidlc-developer-agent` / B1, B2, B7 |
| RK-04 | PDF/Vercel boundary failure, V1 template leakage, or unprotected internal endpoint | Medium | High | U5 owns PdfExportAdapter + Vercel-side V2 endpoint; existing `/api/report/pdf` untouched; no fabricated V1 fields/second renderer; internal `X-SBDC-Internal-Token`/`SBDC_PDF_ADAPTER_SECRET`; only completed/completed_with_limitations; explicit errors, no false success | `aidlc-developer-agent` / B5, B7 |
| RK-05 | Scope/time overrun (12-hour delivery window) or P1 scope creep | High | High | Explicit per-Bolt time budgets; drop-first optional P1 and non-essential polish; never weaken persistence/isolation/evidence/approval/security gates; serial one-Unit Bolts | Project owner + `aidlc-developer-agent` / all Bolts |
| RK-06 | Hosting or provider credentials unavailable in the environment | Medium | High | Record in `external-dependency-map.md`; local/free-tier runtime + PostgreSQL for demo; deterministic doubles for tests; live smoke only when credentials exist; no paid/AWS dependency; explicit failure if unavailable | Project owner / B1, B3, B5, B7 |
| RK-07 | UI state/contract drift, reconnect duplicates, accessibility or 150 KB bundle-budget failure | Medium | High | Contract-first V2 client via RunGateway bearer header/cursor replay; state-by-state S1–S17/S2A tests; Vitest accessibility/responsive/dialog tests; failing 150 KB gzip budget gate | `aidlc-developer-agent` / B6, B7 |
| RK-08 | Acceptance/security coverage incomplete before demo | Medium | High | U7 deterministic AT-01–AT-10 harness, negative validation/authorization/tool-permission tests, secret/no-log/raw-data checks, CI gates (typecheck/tests/80% per-package coverage/lint/bundle budget) | `aidlc-developer-agent` / B7 |

## Per-Bolt Confidence Hypotheses

- **B1 (`u1-research-skeleton`):** passing a real recorded end-to-end verification command proves a single Python runtime can durably execute the complete research lifecycle from opaque run creation through minimal plan, approval interrupt/resume, mandatory capability execution with external doubles, evidence registration, bounded audit, report composition, and PDF boundary; includes process-restart resume without duplicate execution.
- **B2 (`u2-director-approval`):** two unrelated idea contexts produce distinct dynamic plans (no fixed sector catalogue), approval durably blocks execution until persisted consent, rejection performs no research, and planning failure creates a linked retry with preserved inputs.
- **B3 (`u3-research-workers-evidence`):** mandatory Market and Competitor workers retrieve and register traceable evidence through safe read-only tools, with deduplication/independence/conflict rules and explicit limitations, without fabricating evidence.
- **B4 (`u4-evidence-auditor`):** the Auditor catches unsupported/conflicting claims, never exceeds two rework cycles, classifies remaining unsupported claims correctly, and only routes to Completed/Completed with limitations when evidence/outcome criteria hold.
- **B5 (`u5-reporting-pdf`):** completed reports render four separated sections with citations/limitations notice and export to PDF bytes through the preserved React PDF renderer boundary with internal authentication, no V1 template synthesis, and no false success.
- **B6 (`u6-research-desk-ui`):** the preserved Research Desk renders every approved S1–S17/S2A state truthfully from the real V2 contract, handles reconnect/replay/duplicates and deletion/privacy accessibly, and stays within the 150 KB gzip bundle budget.
- **B7 (`u7-security-qualification`):** deterministic AT-01–AT-10 and security qualification tests pass without keys/network, CI quality gates enforce coverage/typecheck/lint/bundle budget, and packaging/config reproduces the MVP demo environment securely.

## Sequencing Trade-offs Considered

| Alternative | Why not chosen |
|---|---|
| Value-first UI first | UI depends on U1–U5 and would either mock the runtime (violating no-fabrication/no-mocked-slice) or build against unstable contracts; walking-skeleton-first proves the risky architecture earlier |
| Risk-first only (no end-to-end slice) | Could start with the riskiest module (for example evidence registry) without proving lifecycle/persistence/approval integration; violates the affirmed walking-skeleton practice |
| Full numeric WSJF ranking | The strict DAG fixes the only valid order; numeric scores would add false precision and could tempt an invalid order |
| Bundled/fewer Bolts | Would hide checkpoint evidence and compound failures across multiple Units; one Unit per Bolt gives a clear Definition of Done and confidence check |
| Parallel Bolts/mobs or stage-major batches | No independent Unit pairs exist in the DAG; parallel execution would violate dependencies |
| Autonomous completion after skeleton | Human checkpoints and approvals are affirmed for this MVP; recorded setting is gated checkpoints |

## Safeguard Commitments

1. **Real walking skeleton:** U1 must exercise real runtime, PostgreSQL persistence, lifecycle, approval interrupt/resume, evidence linking, bounded audit, report composition, and a recorded real end-to-end verification command. A compiling scaffold or mocked demo does not pass B1.
2. **Doubles only at external boundaries:** deterministic provider/web doubles are used for tests and safe demos at external provider/web boundaries; internal lifecycle/persistence/approval/evidence/audit logic stays real. Live research demo uses real retrieval where available.
3. **Verification command deferral:** V2 is greenfield, so the intent-level verification command is not yet selected; selection is deferred until the U1 checkpoint. U1 must define, implement, record, run, and pass that command before U2 starts.
4. **No weak completion:** no `Completed` or `Completed with limitations` without report criteria and required evidence; no PDF for stopped/failed; unsupported claims never verified; no silent provider fallback.
5. **Security gates:** U7 deterministic security acceptance tests cover input validation, run-ID authorization/isolation, secret exposure/no-log checks, and safe tool permissions alongside AT-01–AT-10.
6. **Time discipline:** 12-hour window with explicit Bolt budgets and drop-first order in `bolt-plan.md`; P1 never displaces mandatory MVP and quality/security gates are never weakened to make a step pass.
