# Entities — u3-contracts

Entity model for the contract unit (kind: spec): the payload and event shapes that cross the `u1-shell` ⇄ `u2-research-api` boundary. Technology-agnostic logical model; field-level detail confirmed at the design-plan gate (codegen-friendly). Source of truth: the YAML block below; the ER view in `functional-spec.md` is derived from it.

```yaml
entities:
  - name: StartRunRequest
    description: Request body that starts a research run (POST /api/runs)
    attributes:
      - { name: text, logical_type: string, required: true, max_length: 4000, constraints: "non-whitespace after trim (validated upstream; contract enforces length and presence)" }
      - { name: place, logical_type: string, required: true, min_length: 1, constraints: "resolved by the client from the user's words or an explicit answer; never defaulted server-side" }
      - { name: depth, logical_type: enum, required: true, allowed_values: [short, deep], default: short }
    entity_constraints:
      - "Single-flight: at most one active run per client session (server rejects with code: validation if a run is active)"
    relationships:
      - { to: RunEvent, cardinality: one_to_many, direction: start_run_request_produces, note: "one request yields the run's event stream" }
      - { to: ReportPayload, cardinality: one_to_one, direction: run_completes_to, note: "a completed run yields at most one report payload" }

  - name: AcceptedRun
    description: 202 response body acknowledging a started run
    attributes:
      - { name: runId, logical_type: string, required: true, constraints: "opaque server-generated identifier" }
    relationships:
      - { to: StartRunRequest, cardinality: one_to_one, direction: acknowledges }

  - name: RunEvent
    description: One SSE event on GET /api/runs/{runId}/stream — discriminated union on `type`
    attributes:
      - { name: type, logical_type: enum, required: true, allowed_values: [progress, section, partial, complete, error] }
      - { name: seq, logical_type: integer, required: true, constraints: "monotonic per run, starts at 1; drives resume position (last-event)" }
      - { name: text, logical_type: string, required: false, applies_to: "type=progress", max_length: 500, constraints: "inline progress line" }
      - { name: section, logical_type: object, required: false, applies_to: "type in [section, partial]", ref: Section }
      - { name: report, logical_type: object, required: false, applies_to: "type=complete", ref: ReportPayload }
      - { name: error, logical_type: object, required: false, applies_to: "type=interrupt/error", ref: ProblemEnvelope }
    entity_constraints:
      - "Exactly one payload field matches `type`; others absent"
      - "Events ordered by seq; resume replays from last received seq + 1"
      - "type=complete is terminal; no events follow for that run"
    relationships:
      - { to: Section, cardinality: many_per_run, direction: event_contains_section }
      - { to: ReportPayload, cardinality: zero_or_one, direction: event_contains_report }
      - { to: ProblemEnvelope, cardinality: zero_or_one, direction: event_contains_error }

  - name: Section
    description: One streamed result section (chat-style chunk group)
    attributes:
      - { name: key, logical_type: string, required: true, constraints: "stable section identifier" }
      - { name: title, logical_type: string, required: true, max_length: 200 }
      - { name: content, logical_type: string, required: true, max_bytes: 33554432, constraints: "32 KB cap (confirmed); overflow split into continuation events" }
      - { name: partial, logical_type: boolean, required: false, default: false, constraints: "true when some sources failed for this section (FR2.4)" }
      - { name: continuation, logical_type: enum, required: false, allowed_values: [none, more], default: none, constraints: "more = another section event with same key follows" }
    relationships:
      - { to: RunEvent, cardinality: many_to_one, direction: carried_by_event }

  - name: ReportPayload
    description: Self-contained completed report — the full history record the client stores (no server persistence)
    attributes:
      - { name: runId, logical_type: string, required: true }
      - { name: sector, logical_type: string, required: true, constraints: "recommended sector from the shortlist" }
      - { name: trending, logical_type: string, required: true, constraints: "trending-sector signal sentence (FR3)" }
      - { name: problemStatement, logical_type: string, required: true, max_length: 4000, constraints: "written problem statement (FR3.1)" }
      - { name: contacts, logical_type: list<Contact>, required: true, default: [], constraints: "place-scoped; empty list renders the explicit no-contacts text (AC3.2.2)" }
      - { name: place, logical_type: string, required: true, constraints: "scope this run used" }
      - { name: savedAt, logical_type: timestamp, required: true, constraints: "client-assigned on persist via HistoryStore" }
    entity_constraints:
      - "Contains everything a saved history entry needs offline — no foreign fetch on reopen"
    relationships:
      - { to: Contact, cardinality: one_to_many, direction: report_lists_contacts }

  - name: Contact
    description: A recent startup contact entry inside a report
    attributes:
      - { name: name, logical_type: string, required: true }
      - { name: location, logical_type: string, required: false, constraints: "scoped to the report's place" }
      - { name: detail, logical_type: string, required: false }
    relationships: []

  - name: ProblemEnvelope
    description: The one error shape for every non-success response and type=error event
    attributes:
      - { name: code, logical_type: enum, required: true, allowed_values: [validation, unavailable, retryable, interrupted] }
      - { name: message, logical_type: string, required: true, max_length: 500, constraints: "plain language, safe to show the user, never contains the key or internals" }
      - { name: retryable, logical_type: boolean, required: true }
    entity_constraints:
      - "validation -> retryable=false; unavailable -> retryable=false; retryable -> retryable=true; interrupted -> retryable=false (manual Retry restarts the run)"
    relationships: []

  - name: PdfRequest
    description: Request body for POST /api/runs/{runId}/pdf
    attributes:
      - { name: depth, logical_type: enum, required: true, allowed_values: [short, deep] }
    relationships:
      - { to: ReportPayload, cardinality: one_to_one, direction: pdf_rendered_from, note: "PDF rendered from the completed run's content; no share link produced (FR4.2)" }
```

## Human-readable summary

Eight contract entities. The request/ack pair (`StartRunRequest`, `AcceptedRun`) opens a run; `RunEvent` is the discriminated stream union carrying progress lines, `Section` chunks (32 KB cap with continuation), the terminal `ReportPayload` (self-contained for device-local history), or a `ProblemEnvelope`. `PdfRequest` covers the depth-pinned download. Every shape matches `contract-summary.md`; `seq` on events is the resume cursor chosen at the plan gate.

ER view (derived): see `functional-spec.md`.
