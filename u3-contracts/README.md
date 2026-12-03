# @sbdc/contracts (u3-contracts)

The single integration contract of the SBDC research MVP: strict zod schemas
and TypeScript types for the start-run request, SSE run events, sections,
report payload, contacts, error envelope, and PDF request. Consumed in place
by `u1-shell` (client) and `u2-research-api` (server). This package has no
runtime of its own.

Contract changes are **breaking by default**: both consumers are updated
together (atomic changes), per `inception/contract-design/contract-summary.md`.

## Run this unit's tests

```
cd u3-contracts && npm install
cd u3-contracts && npx vitest run
```

Coverage floor (80% lines on `src/`, this unit's source):

```
cd u3-contracts && npx vitest run --coverage
```

Typecheck: `cd u3-contracts && npx tsc --noEmit`

See `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u3-contracts/code-generation/code-summary.md`
for what this build produced.
