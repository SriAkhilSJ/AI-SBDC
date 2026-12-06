# Stage Diary — Infrastructure Design (u2-research-api)

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/infrastructure-design/`
Date: 2026-12-03 · lead `aidlc-aws-platform-agent` (inline, gate false, summary_confirmation required)

## Diary

- Questions Q1–Q4 written and presented (deployment/env layout, CI/CD shape, key management, shell+API topology). The person first asked about credential handling (advised: never in chat; `VELONA_API_KEY` entered directly in the Vercel dashboard — checked via connector: present as sensitive/secret on project `ai-sbdc`, production + preview).
- Person's "okk continue" (msg `4e312b60`) left the four choices to the recommendation path → all four answered **A** on-instruction (QUESTION_ANSWERED). A already-live fact: `VELONA_API_KEY` (name decided by the person) is the code's env var name.
- Consolidated Summary Confirmation run (required): decision `45934dae` → person replied "looks correct" (msg `f58317ff`) → SUMMARY_CONFIRMATION_RECORDED (auth `2a649d90`). Learned: the `answer --checkpoint summary-confirmation` command refuses until the questions file's confirmation section shows `[Answer]: Looks correct` — fill the file first, then run `answer`.
- Artifacts written tabular per the stage schema: `infrastructure-specification.md` (Deployment / Infrastructure Services / Shared Infrastructure — shared applies because Q4 A deliberately joins u1's shell and u2's API in one Vercel project), `monitoring-design.md` (metrics/alerts/SLIs/logs implementing observability-design OBS6–8: grep dashboards, no vendor), `cicd-pipeline.md` (review artifact: PR verify → review → deploy-on-merge → smoke → one-click rollback; zero secrets in CI), `traceability.json` (11 NFR ids — the sensor added NFR3.2 beyond nfr-design's 10; rows OK where a concrete resource/config exists, N/A + reason for pure in-code mechanisms).
- Decisions kept (not re-opened): zero-storage (no DB/queue/cache), platform-automatic scale-out only, no alerting/tracing vendors, one-click rollback (RECOV2), same-origin single project (Q4 A), default vercel.app domain.

## Learnings

- The `sensor-traceability --write-upstream` list for infrastructure-design can exceed nfr-design's own traceability ids (it resolved NFR3.2 here) — always take the skeleton's ids as the row set, not the previous stage's file.
- Vercel's project listing exposes env var names + types (values masked) — enough to verify secret provisioning without ever touching the value.
