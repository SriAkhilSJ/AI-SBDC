# Security Design — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u1-shell` (kind: ui), Full mode. Summary confirmed before writing (auth e47a0323).
Answers: Q1 A (markdown + DOMPurify sanitizer), Q2 A (budgets + marks).

## Inputs

Consumes for this stage: `performance-requirements.md`, `security-requirements.md`, `tech-stack-decisions.md`, `functional-spec.md`, `contract-summary.md`, and `rules.md` (u3 contract rules honored by the shell).

## NFR3.1 — Key never reaches the client (mechanism)

- The shell calls **first-party `/api/*` routes only**; the envelope is the fixed contract field set — zod validation (`.strip()` semantics of `@sbdc/contracts`) drops anything else before it can render.
- **No `VITE_*` secret env vars exist** (Vite would inline them): the verify step asserts the env namespace contains no secret-shaped variables, and the built bundle is grepped for the known key pattern during release checks (release-stage concern recorded here as the mechanism).
- Nothing in localStorage, no rendered string, no log line holds a key (NFR3.1 is also enforced by the fact that the client has no code path that ever receives it).

## NFR3.2 — Untrusted content pipeline (Q1 A mechanism)

```
raw section text
  → markdown renderer (inline, no raw-HTML passthrough)
  → DOMPurify.sanitize(configured allowlist)
      allow: em/strong/code/pre/ul/ol/li/a/p/br/blockquote
      a:[href] restricted to http(s)/mailto, forced rel="noopener noreferrer" target="_blank"
      strip: img, script, style, iframe, svg, on* attributes
  → single sanctioned innerHTML use — only on DOMPurify's OUTPUT (MarkdownSection)
```

- **All other model-derived strings** (progress lines, sector/titles, contact names, error messages, place chip) render as **React text nodes** — zero HTML interpretation.
- The XSS fixture corpus (script, `img onerror`, `javascript:` links, nested mutation-XSS payloads) is part of the MarkdownSection test suite: every fixture must render inert.

## NFR3.3 — Storage contents & privacy (mechanism)

localStorage carries only `{version, savedAt, report}` records — user-typed input plus received payloads (place, sector, sections, contacts). No credentials, no identifiers, no analytics. The privacy notice modal (FD W6, NFR3) states exactly this before the first run; there is no other outbound channel from stored data.

## NFR3.4 — Validate-on-read (mechanism)

`HistoryRecord` has its own zod schema (independent of the server contract but reusing its payload type). Boot pipeline: parse blob → per-record schema check → known-version migrate-forward chain → **discard failures** (dev-mode counter only). A poisoned or foreign record never reaches the view (NFR4.3 covers the live stream; this covers the stored path).

## NFR3.5 — Transport & error surfaces (mechanism)

HTTPS-only hosting; no secrets in URLs; production builds ship without sourcemaps; every error/degradation surface renders copy from the contract's fixed message table (DegradationRouter) — never exception text, never stacks.

## NFR4.1 — Terminal-event-only completion (mechanism)

`ShellReducer` is the single state authority: `result` is reachable **only** from `streaming` on a validated `complete` event carrying a valid `ReportPayload`. `error(interrupted)` → error block + manual Retry; `unavailable`/`retryable` → degradation block; `partial` sections keep the ⚠ badge. Single-flight: `submit` is a no-op unless state ∈ {idle} (history/composer entry points re-enable). Save-on-complete only — the persistence hook fires in the same transition that enters `result`.

## NFR4.2 — Storage faults (mechanism)

Quota: evict-oldest → retry → non-blocking notice (performance-design RES1). Unreadable blob: NFR3.4 discard; if the whole store is unusable, HistoryStore reports `unavailable` → sidebar degrades to "history unavailable this session", composer fully functional. Every HistoryStore call is `try/catch`-wrapped at its boundary (construction Error Handling standard).

## NFR4.3 — Live-stream tolerance (mechanism)

StreamConsumer validates against the contract event union: known events dispatch; **unknown event types are ignored** (dev warn) for forward compatibility; malformed payloads stop the render into the error block — the reducer never receives unvalidated data, so the client cannot crash on data.

## Threats → mechanism (final map)

| Threat | Mechanism |
|--------|-----------|
| Key exfiltration via client | NFR3.1 — first-party calls only, no VITE_* secrets, fixed envelope |
| XSS via streamed content | NFR3.2 — DOMPurify allowlist pipeline + text nodes everywhere else |
| Poisoned localStorage | NFR3.4 — schema-validate on read, discard failures |
| Partial mistaken for complete | NFR4.1 — reducer gate on terminal `complete` |
| Double submit / run flood | NFR4.1 — single-flight reducer guard (+ server `400 validation`) |
| Error text leaking internals | NFR3.5 — fixed copy map, no sourcemaps in prod |
