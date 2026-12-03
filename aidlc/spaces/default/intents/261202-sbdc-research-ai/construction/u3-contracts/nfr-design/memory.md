# Memory — nfr-design (u3-contracts)

Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), construction, unit u3-contracts (kind: spec), lead aidlc-architect-agent, inline, Full mode. Narration: "Now working on u3-contracts: the NFR Design pass."

Consumes (directive): nfr-requirements/security-requirements.md, nfr-requirements/tech-stack-decisions.md, functional-design/functional-spec.md, inception/contract-design/contract-summary.md. (Stage file lists more upstream artifacts, but the engine narrowed to these four — the ones that exist for this unit.)
Produces (directive): security-design.md, traceability.json only — engine-narrowed for the spec unit (no performance/scalability/reliability/observability/logical-components designs for u3).
Ceremony: summary confirmation on; plan approval on; sensors on (required-sections, upstream-coverage, linter, type-check, traceability); reviewer aidlc-architecture-reviewer-agent, review_artifact security-design, max 2 iterations; human_completion_required FALSE.

Predecessor facts carried in: NFR1.1 (stream no fixed cap, idle→interrupted), NFR3.1 (key only ModelGateway), NFR4.1 (never-render-partial-as-finished), NFR5.1 (cold start→retryable ≤3 backoff), PERF1 (page≤3s TTFT≤10s sections≤32KB PDF≤15s), SEC2–SEC6 (no persistence, metadata logs, caps 3/30 per IP), Q1–Q4 A answers.

Flow notes learned this stage (apply to later construction stages):
- PostToolUse write hooks do NOT fire automatically in this harness — after summary confirmation, record artifact writes manually: `printf '{"session_id":...,"tool_name":"Write","tool_input":{"file_path":"<abs>"}}' | bun aidlc.ts engine hook write-audit-log` (stamps current Summary Authorization Id). Without it, `log review` refuses with SUMMARY_ARTIFACT_UNAUTHORIZED ("save each again so each write descends from the current confirmation").
- Relay recipe: `cat payload.json | bun aidlc.ts engine hook record-human-turn` (stdin payload {hook_event_name:"UserPromptSubmit", session_id, prompt}) — direct hook-file runs are no-ops; it returns the message id to use with `log answer --message`.
- Summary confirmation: questions file needs `## Consolidated Summary Confirmation` section with exactly one blank `[Answer]:`; then `log decision --checkpoint summary-confirmation --stage X --unit Y --questions-file ... --decision '<summary>'`; answer with `log answer --checkpoint summary-confirmation ... --value 'Looks correct' --details ... --message <id>` (auth recorded).
- Review fallback per iteration: plain `log review --iteration N` → `--retry-pending` same iteration → `--verdict NOT-READY` (no subagent seam; append-raw notes). max 2 iterations, then no further pass.

Questions file: nfr-design-questions.md (Q1 encryption scope, Q2 validation strategy, Q3 security headers, Q4 abuse depth). Awaiting person's answers.
