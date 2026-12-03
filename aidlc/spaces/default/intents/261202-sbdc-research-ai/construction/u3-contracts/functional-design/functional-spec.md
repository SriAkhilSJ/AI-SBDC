# Functional Specification — u3-contracts

Behavioural specification for the contract unit (kind: spec). **Source of truth for workflows and state machines** below; the ER diagram and rules summary are derived views (`entities.md` and `rules.md` hold the authoritative YAML). Stories: this Unit implements **no `USx.y` rows** in `unit-of-work-story-map.md` — it is the contract leaf that `u1-shell` and `u2-research-api` both build against; story acceptance criteria are delivered by those Units and traced there.

## Inputs

Read for this design: `unit-of-work.md` (unit definition and kind), `requirements.md`, `components.md`, `unit-of-work-story-map.md` (rows for this unit), and `contract-summary.md` (normative endpoint/event shapes).

## Workflows

### W1 — Start run (request/response)

1. Client sends `POST /api/runs` with `StartRunRequest` { text, place, depth }.
2. Server validates the whole request (BR1.1): length, non-whitespace, place present (BR1.3), depth enum.
3. Single-flight check (BR1.2): if a run is active → 400 `validation`, no run created.
4. On success → `202` `AcceptedRun` { runId }; server opens the event stream resource for that run.
5. Client opens `GET /api/runs/{runId}/stream` (SSE) with the runId.

### W2 — Stream lifecycle (happy path)

1. Server emits `progress` events (inline progress lines) and `section`/`partial` events (chunked content, 32 KB cap + continuation, BR2.2), each with monotonic `seq` (BR2.1).
2. When research completes server-side, server emits `complete` carrying the full `ReportPayload`, then closes the stream — `complete` is terminal (BR2.4).
3. Client persists the payload via HistoryStore (outside this unit) and renders the result view.

### W3 — Stream drop and resume (confirmed behaviour)

1. Transport drops mid-run (network blip).
2. Client auto-resumes from last received `seq` + 1, up to **3** attempts with backoff (BR2.3).
3. Resume replays missed events; duplicates are dropped by seq comparison (BR2.1).
4. If a 4th attempt would be needed → run treated as `interrupted`: client shows the interrupted error block with manual Retry; no half-written result is presented as complete, nothing is saved.
5. Manual Retry starts a fresh run under single-flight (returns to W1).

### W4 — Failure paths

1. Validation failure at any request → 400 `ProblemEnvelope { validation }`, single plain message (BR1.1, BR3.1).
2. Key missing/exhausted → `unavailable` (BR3.2) — client shows "Research is temporarily unavailable"; content preserved for retry.
3. Idle-window/cold-start timeout → `retryable` (BR3.2) — capped automatic backoff at the HTTP layer, then the client's retryable message.
4. All error messages pass the secret filter (BR3.3).

### W5 — PDF download

1. Client sends `POST /api/runs/{runId}/pdf` with `PdfRequest` { depth } against a **completed** run.
2. Invalid run state or depth → standard envelope (BR4.1).
3. Valid → PDF bytes (`application/pdf`), no share link, no hosted copy — device download only (FR4.2).

## State machine (client view of a run, as the contract defines it)

```mermaid
stateDiagram-v2
    [*] --> idle
    idle --> starting: POST /api/runs (validated)
    starting --> streaming: 202 accepted + stream opened
    starting --> failed: validation/unavailable/retryable
    streaming --> resuming: transport drop (attempt <= 3)
    resuming --> streaming: replay from seq+1
    resuming --> interrupted: attempt 4 would be needed
    streaming --> complete: type=complete (terminal)
    streaming --> interrupted: server error/interrupted
    interrupted --> idle: manual Retry (fresh run, single-flight)
    failed --> idle: Retry / edit input
    complete --> [*]: payload persisted by client
```

## Derived ER diagram (from entities.md)

```mermaid
erDiagram
    StartRunRequest ||--|| AcceptedRun : "acknowledged by"
    StartRunRequest ||--o{ RunEvent : "yields"
    RunEvent ||--o{ Section : "carries (seq-ordered)"
    RunEvent ||--o| ReportPayload : "complete only"
    RunEvent ||--o| ProblemEnvelope : "error only"
    ReportPayload ||--o{ Contact : "lists (place-scoped)"
    PdfRequest ||--|| ReportPayload : "rendered from"
```

## Derived rules summary (from rules.md)

| ID | Statement (short) | Source |
|---|---|---|
| BR1.1 | Whole-request validation; 400 + envelope | FR1, FR1.1–1.3, FR4.1 |
| BR1.2 | Single-flight per client | FR1.3 |
| BR1.3 | Place mandatory; no server default | FR1.2 |
| BR2.1 | Monotonic seq; ordered resume | NFR1 |
| BR2.2 | 32 KB section cap + continuation | NFR1 |
| BR2.3 | ≤3 auto-resumes then interrupted/manual | FR2.3 |
| BR2.4 | complete terminal; report only on complete | FR2.3, FR2.4 |
| BR3.1 | One envelope; closed code set | NFR3–5, FR2.3 |
| BR3.2 | unavailable vs retryable mapping | NFR4, NFR5 |
| BR3.3 | No secrets/internals in messages | NFR3 |
| BR4.1 | PDF: completed run only; bytes, no link | FR4.1, FR4.2 |

## Integration notes

- The OpenAPI/AsyncAPI normative definitions live in `contract-design/contract-summary.md`; this spec adds ordered behaviour (workflows, resume semantics, state machine) that endpoint shapes alone do not express.
- Consumers: `u1-shell` (client of every workflow above), `u2-research-api` (server). Boundary changes follow the atomic-change policy.
