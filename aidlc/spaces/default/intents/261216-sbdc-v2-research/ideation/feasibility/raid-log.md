# RAID Log

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`) and the confirmed answers in `feasibility-questions.md` (Q1–Q7).

## Risks

- **RISK-01:** External LLM provider unavailable or rate-limited. — response: provider health checks and bounded retries; surface failures explicitly; no silent fallback to an unapproved provider. (Q7)
- **RISK-02:** Public websites block automated research. — response: use multiple sources; record explicit evidence gaps; handle blocked pages, rate limits, and unavailable sources explicitly. (Q7)
- **RISK-03:** PostgreSQL deployment delays. — response: validate hosting early; use local PostgreSQL for development. (Q6)
- **RISK-04:** Single-builder delivery bottleneck. — response: use AI coding agents, small commits, and parallelizable tasks. (Q3, Q4)
- **RISK-05:** Agent outputs contain unsupported claims. — response: evidence validation, Auditor rework, and maximum two Auditor rework cycles. (Intent Statement)
- **RISK-06:** Scope expansion threatens the 12-hour deadline. — response: enforce agreed MVP exclusions and keep the demonstration to one unfamiliar business idea. (Intent Statement, Q4)
- **RISK-07:** Research sources are outdated, inaccessible, duplicated, or contradictory. — response: record retrieval dates, source URLs, and evidence quality; never treat inaccessible evidence as verified. (Q7)
- **RISK-08:** Business ideas or research data are sent to unapproved LLM providers. — response: keep credentials server-side; do not send data to unapproved providers; protect sensitive run data. (Q7, minimum security controls)
- **RISK-09:** Approval state or research data is not isolated between runs or is lost after a runtime restart. — response: unique opaque run/thread IDs, durable PostgreSQL checkpoints, and isolation/restart-recovery tests. (Q6, Intent Statement)

## Assumptions

- **ASSUMPTION-01:** A suitable free or existing runtime host is available. — validate before implementation. (Q4, Q6)
- **ASSUMPTION-02:** LLM API credentials are valid and usable. — run a connectivity smoke test. (Q7)
- **ASSUMPTION-03:** Free or existing hosting for the Python runtime and PostgreSQL is not yet confirmed. — validate hosting early; do not assume availability. (Q6)

## Issues

- None open.

## Dependencies

- **DEPENDENCY-01:** LLM provider and public web access. — validate early. (Q7)
- **DEPENDENCY-02:** PostgreSQL availability. — establish persistence before full workflow integration. (Q6)
- **DEPENDENCY-03:** Provider readiness: valid LLM credentials, API access, and web-research connectivity must be tested before end-to-end execution. (Q7)
