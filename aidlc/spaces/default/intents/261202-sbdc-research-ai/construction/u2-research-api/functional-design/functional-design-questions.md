# Functional Design Questions — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/functional-design/`
Date: 2026-12-03
Stage: Functional Design (stage 13 walk, unit 3 of 3), unit `u2-research-api` (kind: service), Full mode. Summary confirmation is OFF for this stage — after your answers I go straight to writing the artifacts.

Inputs read for this stage: `unit-of-work.md` (U2 responsibilities + implementation notes), `unit-of-work-story-map.md` (**U2 owns 11 rows: US2.1–2.4, US3.1–3.2, US4.1–4.2, US5.2, US6.2–6.3**), `stories.md`, `requirements.md`, `components.md` (ResearchOrchestrator, ModelGateway, ReportBuilder, ResearchRun entity), `contract-summary.md`.

Already decided — not re-asked: SSE + REST contract, error envelope with capped backoff ≤ 3, no server-side persistence (client saves on complete), PDF server-side via `@react-pdf/renderer`, key from env at runtime only, free/public sources only, rate limiting in-memory per instance, cold-start → `retryable` mapping, no fixed stream time cap, single-flight + no-save-on-failure.

Answer in one line (e.g. "1A 2B"), or say "your recommendation".

## Q1 — How is the 3–5 sector shortlist chosen for a run?

`unit-of-work.md` says the ResearchOrchestrator runs "the fixed shortlist of 3–5 candidate sectors near the resolved locality". What "fixed" means here:

- **A (Recommended): Fixed catalogue, localized.** A curated catalogue of 3–5 SBDC-relevant sectors ships in the code (e.g. food service, retail, services…); every run researches that same shortlist with content localized to the user's place. Predictable output, testable, no model discretion over which sectors appear.
- **B: Model-selected from the catalogue.** The model picks the 3–5 sectors best matching the submitted idea (still from the fixed catalogue). More tailored results; adds a model decision point to test and a small consistency risk.
- **C: Fully model-chosen.** The model freely names sectors. Most flexible; least predictable, diverges from "fixed".

## Q2 — What are the free sources, and how are they used?

Sections can come back `partial` when sources fail, so the design needs a concrete source strategy (free/public only — decided):

- **A (Recommended): Server-fetched public feeds + model synthesis.** The service fetches a small set of public endpoints per sector/place (e.g. Google News RSS by query, public directory/listing pages where available) with short timeouts; the model synthesizes sections from what arrived. Fetch failures → the affected section is `partial` (contract behavior), progress events narrate stages. Real grounding; some source diversity risk on free tiers.
- **B: Model knowledge only, feeds as enhancement.** The model answers from its own knowledge; feeds are best-effort enrichment. Simplest and never blocks on sources, but "partial" rarely fires and grounding is weaker.
- **C: You name the sources** — tell me which feeds/endpoints to build around and I'll design around them.

## [Answer]

Q1 A — Fixed catalogue, localized: curated 3–5 sector shortlist ships in code; every run researches it with content localized to the user's place.
Q2 A — Server-fetched public feeds + model synthesis: small set of public endpoints per sector/place with short timeouts; fetch failure → section partial per contract; progress events narrate stages.
