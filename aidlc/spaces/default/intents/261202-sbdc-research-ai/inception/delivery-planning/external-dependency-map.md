# External Dependency Map

Gated items outside this team, mapped to the Bolts that consume them (a **Bolt** is one build pass over a piece of the work, ending in something that runs). Confirmed at the plan gate: only two external items exist — the founder's model API key and free-hosting signup; the build is otherwise fully AI-contained.

| External item | Owner | Lead time | Blocks | What we do if it slips |
|---|---|---|---|---|
| OpenAI-compatible model API **key** (founder provides; quota/funding) | Founder | Minutes to issue; unknown quota review cadence | Bolt 2 (live streaming tests need a real key; mock key used for contract fixtures meanwhile) | Build and test against a recorded mock stream first; live runs pause until the key arrives; no paid alternatives introduced without a new decision |
| **Free-hosting signup** (Vercel/Render/Supabase-style choice still open — see team Deployment note) | Founder | Minutes | First staging deploy (post-Bolt-2 merge) and production approval flow | Keep verifying locally/preview; deployment practice says staging-on-merge then manual production approval once hosting exists |
| Anything else | — | — | — | None identified: no partner APIs, no data windows, no other-team hand-offs, no approval queues beyond the founder's two items |

Notes:
- The outbound model API itself (availability during a run) is handled as a runtime condition by the contract's error envelope (`unavailable` / `retryable`), not as a project gate.
- Team Deployment practice: merges go to a test version first; production goes live only after manual approval — revisit when the free-hosting choice is made (affirmed team practice).
