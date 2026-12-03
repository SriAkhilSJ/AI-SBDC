# Contract Summary

Formal contracts for the SBDC research MVP. Derived from the dependency DAG in `../units-generation/unit-of-work-dependency.md` (every edge is a candidate contract), unit definitions in `../units-generation/unit-of-work.md`, entity shapes in `../domain-design/components.md`, and NFRs in `../requirements-analysis/requirements.md`. Decisions confirmed at the design-plan gate: no public API exposed by us; SSE + REST/JSON; `u3-contracts` owns the spec; atomic breaking changes; standard error envelope with capped backoff + manual Retry.

## Contracts table

| # | Provider | Consumer | Mechanism | Owner |
|---|---|---|---|---|
| 1 | u2-research-api | u1-shell (via u3-contracts) | SSE event stream + REST/JSON over same-origin HTTPS | u3-contracts |
| 2 | External: OpenAI-compatible model API | u2-research-api | HTTPS (standard OpenAI-compatible REST + streaming) | external standard — conform, do not re-specify |

## Contract 1 — Shell ⇄ Research API (inter-unit)

### REST/JSON calls (OpenAPI)

```yaml
openapi: 3.1.0
info:
  title: SBDC Shell to Research API
  version: 1.0.0
paths:
  /api/runs:
    post:
      summary: Start a research run (single-flight: one active run per client)
      requestBody:
        content:
          application/json:
            schema:
              type: object
              required: [text, place, depth]
              properties:
                text: { type: string, maxLength: 4000, description: Raw idea text (emoji/unicode-safe) }
                place: { type: string, description: Resolved place — never a server default }
                depth: { type: string, enum: [short, deep] }
      responses:
        "202":
          description: Accepted; stream events follow on the SSE endpoint
          content:
            application/json:
              schema:
                type: object
                required: [runId]
                properties:
                  runId: { type: string }
        "400": { $ref: "#/components/responses/Problem" }
        "503": { $ref: "#/components/responses/Problem" }
  /api/runs/{runId}/stream:
    get:
      summary: SSE stream of run events (no fixed time cap while active)
      parameters:
        - name: runId
          in: path
          required: true
          schema: { type: string }
      responses:
        "200":
          description: text/event-stream of the events defined in the AsyncAPI block
        "404": { $ref: "#/components/responses/Problem" }
  /api/runs/{runId}/pdf:
    post:
      summary: Generate the report PDF at the chosen depth (no share link produced)
      parameters:
        - name: runId
          in: path
          required: true
          schema: { type: string }
      requestBody:
        content:
          application/json:
            schema:
              type: object
              required: [depth]
              properties:
                depth: { type: string, enum: [short, deep] }
      responses:
        "200":
          description: PDF bytes
          content:
            application/pdf:
              schema: { type: string, format: binary }
        "503": { $ref: "#/components/responses/Problem" }
components:
  responses:
    Problem:
      description: Standard error envelope (see ownership rules)
      content:
        application/json:
          schema:
            type: object
            required: [error]
            properties:
              error:
                type: object
                required: [code, message, retryable]
                properties:
                  code: { type: string, enum: [validation, unavailable, retryable, interrupted] }
                  message: { type: string, description: Plain language, safe to show the user }
                  retryable: { type: boolean }
```

### Run event stream (AsyncAPI)

```yaml
asyncapi: 3.0.0
info:
  title: SBDC research run events
  version: 1.0.0
channels:
  /api/runs/{runId}/stream:
    address: /api/runs/{runId}/stream
    messages:
      runEvent:
        $ref: "#/components/messages/runEvent"
servers:
  production:
    host: <same-origin>
    protocol: sse
components:
  messages:
    runEvent:
      name: runEvent
      payload:
        type: object
        required: [type]
        properties:
          type:
            type: string
            enum: [progress, section, partial, complete, error]
          text: { type: string, description: type=progress: inline progress line }
          section:
            type: object
            description: type=section|partial — one streamed result section
            properties:
              key: { type: string }
              title: { type: string }
              content: { type: string, description: Markdown/plain content, appended chat-style }
              partial: { type: boolean, description: true when some sources failed (FR2.4) }
          report:
            type: object
            description: type=complete — payload for u1-shell to persist via HistoryStore
            properties:
              runId: { type: string }
              sector: { type: string }
              trending: { type: string }
              problemStatement: { type: string }
              contacts: { type: array, items: { type: object } }
              savedAt: { type: string, format: date-time }
          error:
            type: object
            description: type=interrupted — stream stopped; no complete state follows
            properties:
              code: { type: string, enum: [unavailable, retryable, interrupted] }
              message: { type: string }
```

## Contract 2 — Outbound model API (external, conforming)

`u2-research-api` consumes a standard OpenAI-compatible API (chat-completions-style streaming) with the founder-provided key. This boundary is **not re-specified** here (confirmed): we conform to the external standard. Contract obligations on our side (from NFR3/NFR4/NFR5): key attached only by ModelGateway, never logged/returned; provider failures mapped into the standard envelope above (`unavailable` for missing/exhausted key, `retryable` for idle-window/cold-start timeouts).

## Contract ownership rules

- `u3-contracts` owns Contract 1's spec (both OpenAPI and AsyncAPI blocks live with that unit); changes land there first.
- **Breaking changes are atomic:** one change updates the spec and both consumers (`u1-shell`, `u2-research-api`) together — solo team, single repository, no migration window (confirmed policy).
- **Additive changes are safe by default:** consumers ignore unknown JSON fields and unknown SSE event `type` values they do not recognize (forward compatibility within the atomic policy).
- Contract 2 is owned by the external standard; we track conformance, not the spec.
- The error envelope is part of Contract 1: every non-2xx response and every `error` event uses it — no ad-hoc error shapes anywhere.

## Error, timeout, and retry behaviour

| Condition | Boundary behaviour |
|---|---|
| Validation (empty text, missing place, double submit) | `400` + `code: validation`, `retryable: false`; shell shows inline hint (no network retry) |
| Key missing/exhausted | `503` + `code: unavailable`, `retryable: false`; shell shows "Research is temporarily unavailable" |
| Cold start / idle window exceeded | `503` + `code: retryable`, `retryable: true`; capped automatic backoff (≤3 attempts, jittered) then the shell's manual Retry |
| Stream interrupted mid-run | SSE `error` event `code: interrupted`; no automatic stream re-open — manual Retry restarts the run (single-flight preserved) |
| Partial source failures | `partial` events (not an error); labeled in the UI |

## Open questions

| Contract | Question | Blocks |
|---|---|---|
| — | None. All plan questions answered at the gate (Q1–Q5, message 45075496). | — |
