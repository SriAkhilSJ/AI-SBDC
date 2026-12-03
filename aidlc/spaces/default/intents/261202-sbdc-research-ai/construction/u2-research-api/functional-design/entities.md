# Entities — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/functional-design/`
Date: 2026-12-03
Stage: Functional Design (unit 3 of 3), unit `u2-research-api` (kind: service), Full mode.
Answers: Q1 A (fixed catalogue, localized shortlist), Q2 A (server-fetched public feeds + model synthesis).

## Inputs

Consumes for this stage: `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md`, `requirements.md`, `components.md`, `contract-summary.md`.

## Machine-readable catalogue

```yaml
entities:
  - name: ResearchRun
    owned_by: ResearchOrchestrator
    summary: One run lifecycle: start → streaming → terminal (complete | interrupted | failed)
    attributes:
      - runId: string (uuid, server-generated at 202)
      - state: created | streaming | complete | interrupted | failed
      - request: { text, place, depth }          # StartRunRequest, validated at entry
      - shortlist: SectorSpec[3..5]              # Q1 A: fixed catalogue slice, localized
      - seq: number                              # monotonic event sequence, starts at 1
      - startedAt / endedAt: ISO timestamps
      - partialKeys: set[string]                 # sections that failed source fetches
    lifecycle: |
      created (POST /api/runs, 202 AcceptedRun) → streaming (SSE open, events emitted)
      → complete (ReportPayload emitted on `complete`) | interrupted (`error interrupted`,
      idle window / client drop) | failed (`error unavailable|retryable`, gateway/feed fatal).
      Terminal states are final for this runId; Retry = a NEW run (manual, contract).
    notes: in-memory only — no server-side persistence anywhere (contract decision);
      a cold start loses history of in-flight runs, which is legal (client never saves failures).

  - name: ResearchSection
    owned_by: ResearchOrchestrator
    summary: One streamed section as it is produced (maps 1:1 to contract Section)
    attributes:
      - key: string (stable within the run; continuation chunks reuse it)
      - title: string (≤200 chars)
      - content: string (≤32 768 bytes UTF-8, SECTION_CONTENT_MAX_BYTES)
      - partial: boolean (true when its source fetches failed — Q2 A behavior)
      - continuation: none | more
    lifecycle: produced by the synthesis step → emitted as `section`/`partial` events →
      accumulated into ReportDraft; never persisted server-side.

  - name: SectorSpec
    owned_by: ResearchOrchestrator
    summary: One entry of the fixed 3–5 sector catalogue (Q1 A)
    attributes:
      - sector: string (display name, e.g. "Home-style food service")
      - queries: string[] (localization templates: "{place}" interpolation)
      - sourceHints: string[] (feed query seeds / directory paths)
      - contactsSeeds: string[] (where to look for place-scoped contacts)
    lifecycle: compiled into the code; per run the orchestrator selects/localizes the
      catalogue slice — the SET is fixed, the CONTENT is place-scoped.

  - name: FeedResult
    owned_by: ResearchOrchestrator
    summary: Outcome of one public-source fetch (Q2 A)
    attributes:
      - url / source: string
      - ok: boolean
      - payload: text snippet(s) | null
      - error: timeout | http | parse | none
    lifecycle: fetched with short timeouts during the research window; failures mark the
      affected section partial (never fail the run by themselves).

  - name: ModelRequest / ModelResponse
    owned_by: ModelGateway
    summary: OpenAI-compatible chat-completions-style call (external standard, not re-specified)
    attributes:
      - messages / stream: per external standard
      - usage: { prompt_tokens, completion_tokens } (logged without content)
      - finish_reason: stop | length | error-mapped
    lifecycle: built by ReportBuilder prompts → sent by ModelGateway with the key attached
      in memory only → streamed/parsed back into section drafts.

  - name: ReportDraft
    owned_by: ReportBuilder
    summary: In-memory assembly buffer that becomes ReportPayload on complete
    attributes:
      - recommendation: { sector, trending, problemStatement }
      - contacts: Contact[] (place-scoped; may be empty → explicit empty text downstream)
      - sections: ResearchSection[]
      - depth: short | deep (honored in generation + PDF)
    lifecycle: filled during streaming → validated against ReportPayloadSchema →
      emitted on `complete` → U1 persists it (server saves nothing).

  - name: PdfJob
    owned_by: ReportBuilder
    summary: One POST /api/runs/{runId}/pdf request (depth-scoped)
    attributes:
      - runId, depth: short | deep
      - bytes: application/pdf (from @react-pdf/renderer in the function)
    lifecycle: stateless per call — renders from the in-memory run's ReportDraft if the
      run is still alive, else 404/Problem per contract; no share link, bytes only.

  - name: RateBucket
    owned_by: ModelGateway
    summary: In-memory per-instance request counter (SEC6, best-effort)
    attributes:
      - key: client identity (IP), windowStart, count
    lifecycle: incremented per POST; over-cap → 429 mapped to `retryable` Problem;
      resets on instance cold start (honestly documented, no shared store).
```

## Relationships

- ResearchRun 1 — * ResearchSection; ResearchRun 1 — 1 ReportDraft; ResearchRun * — 1 SectorSpec slice (Q1 A).
- ResearchOrchestrator coordinates ModelGateway + ReportBuilder; only ModelGateway ever holds the key (NFR3 boundary).
- Contract mapping: ResearchRun.state transitions ↔ SSE events; ResearchSection ↔ `SectionSchema`; ReportDraft → `ReportPayloadSchema`; PdfJob ↔ `PdfRequestSchema`/PDF bytes; failures ↔ `ProblemEnvelopeSchema`.

## Well-formedness

Names unique; every `owned_by` is a declared component (`components.md`: ResearchOrchestrator, ModelGateway, ReportBuilder); every entity reachable from ResearchRun; no entity persists (zero server-side storage).
