# Business Rules — u3-contracts

Contract-level rules for `u3-contracts`. Source of truth: the YAML block below; the summary table is derived. `BR{group}.{seq}` IDs are traceable. This unit owns no story rows (the story map assigns none to `u3-contracts`), so requirement-driven rules cite their FR/NFR source and technical contract rules are explained in `traceability.json`'s `reverse` array.

```yaml
rules:
  - id: BR1.1
    statement: A start-run request is accepted only when text, place, and depth are all present and well-formed; otherwise the whole request is rejected — no partial parsing, no partial execution.
    category: validation
    applies_to: StartRunRequest
    trigger: POST /api/runs received
    logic: IF any required field is missing, text exceeds 4000 chars, text is whitespace-only, place is empty, or depth is not in {short, deep} THEN respond 400 with ProblemEnvelope { code: validation, retryable: false } and start no run.
    violation_behaviour: 400 + standard envelope, single plain message; run not created.
    source: FR1, FR1.1, FR1.2, FR1.3, FR4.1

  - id: BR1.2
    statement: At most one run may be active per client session (single-flight at the contract level).
    category: constraint
    applies_to: StartRunRequest
    trigger: POST /api/runs received while a run is active
    logic: IF a run is already active for this session THEN respond 400 with ProblemEnvelope { code: validation, retryable: false }.
    violation_behaviour: Second start rejected; first run unaffected.
    source: FR1.3

  - id: BR1.3
    statement: The server never invents or defaults the place — the place field is mandatory exactly because the client must resolve it from the user's words or ask.
    category: policy
    applies_to: StartRunRequest
    trigger: Request validation
    logic: IF place is absent THEN reject per BR1.1; there is no default market path.
    violation_behaviour: 400 + standard envelope.
    source: FR1.2

  - id: BR2.1
    statement: Every run event carries a monotonic seq starting at 1; streams are ordered; resume replays from the last received seq + 1.
    category: constraint
    applies_to: RunEvent
    trigger: Event emission
    logic: IF an event would break ordering THEN hold emission until order is preserved; never renumber delivered events.
    violation_behaviour: Order preserved; duplicates suppressed on resume by seq comparison.
    source: NFR1

  - id: BR2.2
    statement: A section event's content is capped at 32 KB; overflow is split into continuation events carrying the same section key.
    category: constraint
    applies_to: Section
    trigger: Section emission
    logic: IF content would exceed 32 KB THEN emit continuation: more events under the same key until the whole section is delivered; the final chunk carries continuation: none.
    violation_behaviour: Stream stays small and resumable; client reassembles by key in seq order.
    source: NFR1

  - id: BR2.3
    statement: A transport-level stream drop resumes automatically at most 3 times, then the stream fails as interrupted for manual Retry.
    category: policy
    applies_to: RunEvent stream
    trigger: SSE connection lost mid-run
    logic: IF the connection drops THEN reconnect from last seq up to 3 attempts with backoff; IF attempt 4 would be needed THEN emit type=error { code: interrupted, retryable: false } semantics — no half-written result presented as complete, nothing auto-saved.
    violation_behaviour: After 3 failed resumes the client shows the interrupted error block with manual Retry; a Retry restarts the run under single-flight.
    source: FR2.3

  - id: BR2.4
    statement: type=complete is terminal for a run; no events follow it, and only a complete run yields a ReportPayload.
    category: constraint
    applies_to: RunEvent
    trigger: Event emission
    logic: IF type=complete was emitted for runId THEN reject any further emission for that runId.
    violation_behaviour: Later events dropped (defensive); client treats complete as final.
    source: FR2.3, FR2.4

  - id: BR3.1
    statement: Non-success responses and type=error events use only the ProblemEnvelope shape and the closed code set {validation, unavailable, retryable, interrupted}.
    category: policy
    applies_to: ProblemEnvelope
    trigger: Any error path
    logic: IF an error occurs THEN map it to exactly one code with a plain-language message and retryable flag; never emit ad-hoc error shapes, never include the model key or internal stack in message.
    violation_behaviour: Client renders the matching pre-specified UI block (unavailable / retryable / interrupted / validation hint).
    source: NFR3, NFR4, NFR5, FR2.3

  - id: BR3.2
    statement: A missing or exhausted key surfaces as code=unavailable (retryable: false); an idle-window/cold-start timeout surfaces as code=retryable (retryable: true).
    category: policy
    applies_to: ProblemEnvelope
    trigger: ModelGateway error mapping (enforced by contract via the closed code set)
    logic: IF key missing/exhausted THEN code=unavailable; IF idle window exceeded THEN code=retryable; neither renders a partial result as finished.
    violation_behaviour: Client shows "Research is temporarily unavailable" or the retryable message — never a partial-complete state.
    source: NFR4, NFR5

  - id: BR3.3
    statement: The message field never contains the model key, credentials, or internal stack traces.
    category: constraint
    applies_to: ProblemEnvelope
    trigger: Error construction
    logic: IF a message would include a secret or internal detail THEN replace with the fixed plain-language text for that code.
    violation_behaviour: Message withheld; fixed text used; the leak attempt is a defect against NFR3.
    source: NFR3

  - id: BR4.1
    statement: A PDF request must name a completed run and a valid depth; the response is PDF bytes only — no shareable link, no hosted copy.
    category: validation
    applies_to: PdfRequest
    trigger: POST /api/runs/{runId}/pdf
    logic: IF the run is not complete OR depth is invalid THEN respond with the standard envelope (validation); ELSE stream PDF bytes with content-type application/pdf and no Location/share fields.
    violation_behaviour: Invalid requests rejected; valid ones produce exactly a device-downloadable file.
    source: FR4.1, FR4.2
```

## Rules summary

| ID | Category | One-line statement | Source |
|---|---|---|---|
| BR1.1 | validation | Whole-request validation; 400 + envelope; no partial parse | FR1, FR1.1–FR1.3, FR4.1 |
| BR1.2 | constraint | One active run per client (single-flight) | FR1.3 |
| BR1.3 | policy | Place is mandatory; no server default | FR1.2 |
| BR2.1 | constraint | Monotonic seq, ordered stream, resume from seq+1 | NFR1 |
| BR2.2 | constraint | 32 KB section cap with continuation events | NFR1 |
| BR2.3 | policy | ≤3 automatic resumes, then interrupted + manual Retry | FR2.3 |
| BR2.4 | constraint | complete is terminal; only complete yields a report | FR2.3, FR2.4 |
| BR3.1 | policy | One envelope, closed code set, no ad-hoc errors | NFR3–NFR5, FR2.3 |
| BR3.2 | policy | unavailable vs retryable mapping fixed | NFR4, NFR5 |
| BR3.3 | constraint | Messages never carry secrets or internals | NFR3 |
| BR4.1 | validation | PDF only for completed runs; bytes, no share link | FR4.1, FR4.2 |
