# Team Allocation

Planned Bolt-to-mob assignment — a mob is the group that builds one Bolt together. Team Formation (stage 1.5) did not run for this mvp scope, so every Bolt is planned for **aidlc-developer-agent** (AI) as the stage prescribes. Team count is 1, so no Program Board (the multi-team coordination analog) is needed.

| Bolt | Units | Mob (builder) | Consulted during the Bolt |
|---|---|---|---|
| Bolt 1 — Contract foundation | `u3-contracts` | aidlc-developer-agent | aidlc-architect-agent (contract shapes) |
| Bolt 2 — Research API | `u2-research-api` | aidlc-developer-agent | aidlc-architect-agent (contract conformance, error envelope) |
| Bolt 3 — Shell UI | `u1-shell` | aidlc-developer-agent | aidlc-design-agent (mockups, WCAG checklist) |

Notes:
- All Bolts run under the shared workflow: design stages for the Unit, then Code Generation, then the verified completion checkpoint (unit-major, serial, checkpoints enabled).
- Work lands on `main` via **pull requests** — every Bolt's changes are reviewed before merge (Way of Working, affirmed).
- Deployment follows the team default: merge → test/staging version; production only after manual approval.
- Single mob → single Program Board would be redundant; the Bolt plan itself is the sequencing record.
