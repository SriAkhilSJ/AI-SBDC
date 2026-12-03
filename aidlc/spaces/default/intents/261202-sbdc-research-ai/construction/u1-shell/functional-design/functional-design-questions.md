# Functional Design Questions — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/functional-design/`
Date: 2026-12-03
Stage: Functional Design (stage 13 of 19, walk unit 2 of 3), unit `u1-shell` (kind: ui), mode Full.
Context: consumes `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md` (all U1 rows), `requirements.md`, `domain-design/components.md`, `contract-design/contract-summary.md`. Decided already (not re-asked): sidebar+streaming mandate, drawer behaviors + focus + announcements (accessibility-checklist.md), degradation blocks (mockups Screen 5), responsive ranges, single-flight disable, WCAG treatments as written in the checklist, brand = clean default (A5), place-from-input rule.

## Questions

### Q1 — Accessibility level (closes open assumption A2)
Requirements left the level "not yet defined"; `unit-of-work.md` and the accessibility checklist already work to **WCAG 2.2 AA**. Confirm?
**A)** Adopt **WCAG 2.2 AA** as the stated level (checklist boxes are the sign-off; closes assumption A2). **B)** Keep "sensible defaults" with no formal level (checklist stays guidance, not a standard). **C)** Your own level (e.g. WCAG 2.1 AA, AAA).

[Answer]: A — adopt WCAG 2.2 AA as the stated level; checklist boxes are the sign-off; closes assumption A2.

### Q2 — History retention and storage limits
Reports live in browser `localStorage` only (Q2 A of NFR Design). What cap and management?
**A)** Keep the **last 50 reports**, oldest evicted silently when the cap is hit; no manual controls. **B)** Keep the last 50, and show a brief notice when an oldest report is evicted ("oldest report removed to make room"). **C)** No count cap — on `QuotaExceededError` show a "storage full, remove some history" message and stop auto-saving until space exists. **D)** Your own rule.

[Answer]: A — keep the last 50 reports, oldest evicted silently, no manual controls.

### Q3 — Character-count affordance in the composer
The composer accepts up to 4000 characters (contract cap).
**A)** Show a remaining-characters counter only once the user passes 3 600 (warn before the hard stop). **B)** Always show a small `n/4000` counter. **C)** No counter — the existing inline hint appears only if a submit is rejected.

[Answer]: C — no counter; the existing inline hint appears only if a submit is rejected.

### Q4 — Stored history when the contract changes
Contract changes are atomic breaking changes; saved reports may not match a newer schema after an update.
**A)** Every saved record carries a schema `version`; on load, migrate known older versions forward, and **discard only** records that cannot be migrated (they vanish from the sidebar). **B)** On any version mismatch, clear the whole history (simple, users lose everything once). **C)** Keep unknown-version records hidden but not deleted (a later migration could recover them).

[Answer]: A — schema version on every saved record; migrate known older versions forward; discard only unmigratable records.

## Consolidated Summary Confirmation

The four answers above are ready to confirm before any artifact is written.

[Answer]: Looks correct
