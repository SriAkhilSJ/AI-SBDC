# AI-SBDC V2 — Evidence Standards & Data Contracts

> Normative rules for evidence storage, provenance, verification, privacy and audit. Companion to `V2-RESEARCH-METHODOLOGY.md`.

## 1. Core evidence contract

```python
class EvidenceRecord(TypedDict):
    evidence_id: str          # stable id (e.g. ev_<uuid>)
    run_id: str               # opaque run identifier
    claim: str                # proposition this evidence supports or challenges
    source_url: str
    source_title: str
    publisher: str
    published_at: str | None  # ISO 8601 when available
    retrieved_at: str         # ISO 8601
    geography: str | None     # scope of the source (e.g. India, Bengaluru, Whitefield)
    evidence_type: str        # statistic | price | product | regulation | quote | review | other
    extracted_data: dict      # structured fields: amount, unit, currency, effective_date, raw_quote
    verification_status: str  # unverified | source_checked | independently_corroborated | contradicted | rejected | outdated
    confidence: float | None  # optional model estimate; NEVER upgrades verification_status
    agent_id: str             # producing agent
```

## 2. Verification vs confidence

| Field | Meaning |
|---|---|
| `verification_status` | Deterministic/auditor state: has the source been checked, corroborated, contradicted, rejected, or found outdated |
| `confidence` | Optional reasoning estimate; not evidence, cannot turn a claim into fact |

Rules:
- New claims start `unverified`.
- Auditor reopens the source (fetch or cache) and checks whether it supports the exact claim; checking the source alone is only `source_checked`; an independent second source is required for `independently_corroborated`.
- Contradiction: status `contradicted`; both records stay linked in `contradictions`.
- No source → record cannot be `source_checked`; claim remains unverified and appears as a gap.

## 3. Provenance and source-quality rubric

The Auditor scores:
- Authority: official/primary/company/marketplace vs aggregator/blog.
- Relevance: supports the exact product/category and claim.
- Freshness: date vs today; price observations must have retrieval date.
- Geography: national vs state vs city vs neighbourhood.
- Methodological quality: sample, methodology, report type.
- Independent corroboration: second independent publisher/source.
- Support: does the source text actually substantiate the claim (not an adjacent category)?

A "no" on support relevance fails the claim even if the source is authoritative.

## 4. Findings, contradictions, gaps

- `findings`: conclusion text, list of supporting `evidence_id`s, status (`supported_by_evidence` | `assumption` | `hypothesis` | `insufficient_evidence`), agent, created_at.
- `contradictions`: claim, conflicting `evidence_id`s, summary, investigation task id, resolution status.
- `research_gaps`: question, why it matters, suggested method (search, quote, interview, official document), status, owner.

Synthesis/report may only label a claim as verified when its evidence records meet the verification rule; unsupported claims are shown as assumptions/gaps or removed.

## 5. Storage model (PostgreSQL)

| Table | Purpose / key fields |
|---|---|
| `users` | Founder accounts/authorization |
| `businesses` | Persistent business profile; survives multiple research runs |
| `research_runs` | idea/profile snapshot, status, timestamps, opaque run_id |
| `research_plans` | Approved plan, scope, questions, assumptions (versioned) |
| `research_tasks` | lifecycle, dependencies, assigned agent, budgets, completion criteria |
| `agent_executions` | per-agent run logs, tool calls summary, tokens/cost, status |
| `evidence` | EvidenceRecord columns + raw artifact reference |
| `findings` | synthesis claims + evidence links |
| `contradictions` | conflicting evidence pairs + investigation task |
| `research_gaps` | missing info + method + status |
| `approvals` | approver, timestamp, action, decision, langgraph checkpoint id |
| `financial_models` | inputs (with label/source), outputs, formulas/version, scenarios |
| `artifacts` | generated deliverables (object storage key, type, version) |
| `audit_events` | immutable append-only event log |

LangGraph checkpoints are persisted durably in PostgreSQL (its own checkpointer tables). Large artifacts/documents live in S3-compatible storage; graph state carries stable IDs, never full pages.

## 6. Connector result contract

Every connector returns:

```yaml
connector: web_search | page_extract | government | company_site | directory | marketplace | document | primary_research | calculator
query/input: ...
retrieved_at: iso8601
results:
  - url, title, publisher, published_at, snippet/extracted_data, raw_ref
errors: []         # partial failures explicit
data_policy: public | user_provided | requires_consent
```

Rules:
- No industry-specific hardcoding in connectors.
- Respect robots/terms where applicable; rate limits and retries bounded.
- User research content is only sent to providers allowed by the configured data-handling policy.

## 7. Privacy and security requirements

- **Opaque run ids only** (random UUID/ULID). The start request (idea, place, constraints) is stored server-side in PostgreSQL keyed by run id; never base64-encoded into URLs or logs.
- Logs contain metadata only: ids, durations, counters, error codes — never idea text, place strings, evidence content or provider keys. Where correlation needs a run reference in logs, use a non-reversible hash if required.
- API keys only in server-side secret storage; model gateway is sole custodian.
- **No silent third-party fallback**: if the configured model provider fails, retry/pause the graph (`Model unavailable` is a first-class status); any alternate provider requires an explicit configured data policy.
- Approval audit records store who approved what and when; no fake approvals.

## 8. Audit trail requirements

Immutable `audit_events` for: run created/plan approved/modified, task state transitions, tool calls (connector, query hash, result count/status), evidence registered/updated (status changes), finding proposed/challenged, contradiction/gap raised, financial model computed (input hashes + version), agent failure/retry, human approval/rejection/interrupt/resume, deliverable generation. Every material change is replayable.

## 9. Validation gates (evidence must pass before report)

1. Every factual claim in a deliverable maps to ≥1 evidence record with allowed verification status.
2. Every financial number maps to a labelled input and formula/version.
3. Every plan question is answered by evidence or listed as a gap.
4. Every contradiction is either resolved or disclosed.
5. Missing evidence cannot be overridden by model text or template defaults.
