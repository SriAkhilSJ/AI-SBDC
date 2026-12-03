# Unit ↔ Story Map

One row per upstream story (`../user-stories/stories.md`), keyed by `USx.y`. Units: U1 `u1-shell`, U2 `u2-research-api`, U3 `u3-contracts` (see `unit-of-work.md`). Several units in a cell are separated by `;` — each named unit traces that row's acceptance criteria in its Functional Design. Every screen, control, and command from `../refined-mockups/mockups.md` belongs to U1 (builds the UI) or U2 (builds the endpoint behind it); U3 (the contract) is named on the eight rows whose acceptance criteria it implements in part — request validation, streaming/sequence semantics, resume and error-envelope policy, PDF response shape, key/secret constraints. Mixed rows (with U1/U2 runtime units) need no `Reached through` answer; U3 appears on no spec-only row.

## Story rows

| Upstream | Units | How the work splits |
|---|---|---|
| US1.1 | U1; U3 | Composer UI, emoji/long-text input, single-flight submit |
| US1.2 | U1; U3 | Place chip/ask UI + PlaceResolver logic (place-from-input rule) |
| US1.3 | U1; U3 | Empty-input hint, double-submit guard |
| US2.1 | U2 | Shortlist research over free sources |
| US2.2 | U1; U2; U3 | U2 streams events; U1 renders chat-style with inline progress |
| US2.3 | U1; U2; U3 | U2 interruption detection; U1 error block + Retry, no-complete guarantee |
| US2.4 | U1; U2 | U2 partial labels; U1 renders ⚠ badges |
| US3.1 | U1; U2 | U2 assembles recommendation/trending/problem statement; U1 renders card |
| US3.2 | U1; U2 | U2 assembles place-scoped contacts (+ empty text); U1 renders list |
| US4.1 | U1; U2 | U1 depth selector; U2 honors depth in generation |
| US4.2 | U1; U2; U3 | U1 download button; U2 generates PDF, no share link |
| US5.1 | U1 | Sidebar on every screen (desktop column + phone drawer) |
| US5.2 | U1; U2 | U2 emits report payload on completion; U1 HistoryStore persists (no failed saves) |
| US5.3 | U1 | Empty-state placeholder + guidance link |
| US6.1 | U1 | Responsive shell, clean default look, accessibility defaults |
| US6.2 | U1; U2; U3 | U2 key/cold-start mapping; U1 unavailable/retryable rendering |
| US6.3 | U1; U2; U3 | U2 key custody (never logged/returned); U1 privacy notice surface |

## Cross-cutting concerns

- **Accessibility (US6.1, all screens):** owned by U1 end-to-end (focus, labels, contrast, live regions) — single-unit concern, verified against `accessibility-checklist.md`.
- **Key security (NFR3):** U2 only; U1 never touches the key — enforced by the U3 boundary.
- **Contract changes:** any story forcing a schema change touches U3 plus both consumers (noted in each affected row's split).

## Implementation order within each unit

Within U1: shell frame → composer/place → stream display → result view → history → degradation polish.
Within U2: contract implementation → orchestrator + gateway streaming → PDF generation → error mapping.
Within U3: endpoint event shapes → JSON schemas.
(Exact sequence across units is Delivery Planning's economic decision — this section is intra-unit only.)

## Coverage verification

- 17 upstream IDs enumerated, 17 rows — every `USx.y` assigned.
- Every unit has rows: U1 on 15 rows, U2 on 11 rows, U3 on 8 rows (contract halves: US1.1, US1.2, US1.3, US2.2, US2.3, US4.2, US6.2, US6.3) — added during Functional Design of u3-contracts so its rules trace to real criteria; U1/U2 targets unchanged, units-generation traceability re-verified.
- No row names only `library`/`spec`/`packaging` units → no `Needed through`/`Reached through` answers required.
- No `none` rows (no story is handled outside Construction).
