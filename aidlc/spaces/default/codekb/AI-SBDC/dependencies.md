# Dependencies

## External Dependencies by Package

### `@sbdc/shell` (`u1-shell/package.json`)

| Dependency | Version (declared → lock) | Purpose |
|---|---|---|
| `@sbdc/contracts` | `file:../u3-contracts` | Shared contract schemas (internal file dependency) |
| `dompurify` | `^3.5.1` → 3.5.1 | HTML sanitization for markdown rendering |
| `marked` | `^18.4.0` → 18.4.0 | Markdown parsing |
| `react` | `^18.3.1` → 18.3.1 | UI runtime |
| `react-dom` | `^18.3.1` → 18.3.1 | DOM renderer |
| `zod` | `^3.25.76` → 3.25.76 | Transitively used via contracts (declared directly too) |
| dev: `@testing-library/jest-dom` | `^8.0.0` | DOM matchers |
| dev: `@testing-library/react` | `^16.3.3` | Component testing |
| dev: `@testing-library/user-event` | `^14.6.14` | User-event helpers |
| dev: `@types/node` | `^26.6.11` | Node types |
| dev: `@types/react` | `^18.3.32` | React types |
| dev: `@types/react-dom` | `^18.3.7` | React DOM types |
| dev: `@vitejs/plugin-react` | `^6.3.1` | Vite React plugin |
| dev: `@vitest/coverage-v8` | `^5.1.2` | Coverage provider |
| dev: `jsdom` | `^31.0.1` | Test DOM environment |
| dev: `typescript` | `^7.0.2` → 7.0.2 | Typechecker |
| dev: `vite` | `^8.4.1` → 8.4.1 | Bundler/dev server |
| dev: `vitest` | `^5.1.2` → 5.1.2 | Test runner |

### `@sbdc/research-api` (`u2-research-api/package.json`)

| Dependency | Version (declared → lock) | Purpose |
|---|---|---|
| `@react-pdf/renderer` | `^4.0.0` → 4.9.2 | PDF generation |
| `@sbdc/contracts` | `file:../u3-contracts` | Shared contract schemas (internal file dependency) |
| `next` | `^15.1.0` → 15.5.29 | HTTP routes/build/runtime |
| `react` | `18.3.1` | Peer runtime for react-pdf and route module |
| `react-dom` | `18.3.1` | Next runtime dependency |
| `zod` | `3.25.76` | Schema validation (also via contracts) |
| transitive `pdfkit` | 0.21.0 (lock) | Standard PDF fonts/AFM data used by renderer |
| dev: `@types/node` | `22.20.7` | Node types |
| dev: `@types/react` | `^18.3.12` | React types |
| dev: `@types/react-dom` | `^18.3.1` | React DOM types |
| dev: `@vitest/coverage-v8` | `3.2.7` | Coverage provider |
| dev: `typescript` | `5.9.3` | Typechecker |
| dev: `vitest` | `3.2.7` | Test runner |

### `@sbdc/contracts` (`u3-contracts/package.json`)

| Dependency | Version (declared → lock) | Purpose |
|---|---|---|
| `zod` | `3.25.76` | Schema definitions/validation |
| dev: `@types/node` | `22.20.7` | Node types |
| dev: `@vitest/coverage-v8` | `3.2.7` | Coverage provider |
| dev: `typescript` | `5.9.3` | Typechecker |
| dev: `vitest` | `3.2.7` | Test runner |

## Internal Cross-Package Dependencies

| From | To | Mechanism | Notes |
|---|---|---|---|
| `u1-shell` (`@sbdc/shell`) | `u3-contracts` (`@sbdc/contracts`) | `file:../u3-contracts` dependency; `src/lib/contracts.ts` re-exports all contracts | Single source of contract truth; changes are breaking by default and update both consumers together (`u3-contracts/README.md:8-10`) |
| `u2-research-api` (`@sbdc/research-api`) | `u3-contracts` (`@sbdc/contracts`) | `file:../u3-contracts` dependency; `src/lib/schemas.ts` re-exports schemas/types + adds `utf8Bytes` | Server never re-specifies wire shapes |
| `u2-research-api` prebuild | `u1-shell` build output | `scripts/sync-shell.mjs` copies `../u1-shell/dist` → `public/shell` | Build-order dependency: build `u1-shell` before `u2-research-api`; missing dist is warning in dev, hard error with `CI` env |
| `u1-shell` browser runtime | `u2-research-api` HTTP endpoints | Relative fetch/EventSource URLs (`/api/runs`, `/api/runs/:id/stream`, `/api/runs/:id/events`, `/api/report/pdf`) | Same-origin deployment contract |
| `u2-research-api` Next config | Node packages | `serverExternalPackages: ["@react-pdf/renderer", "pdfkit"]`; `outputFileTracingIncludes` for shell and PDF node_modules | Runtime asset lookup requirements (`next.config.mjs:10-27`) |

No dependency exists on the AI-DLC engine/workspace (`aidlc/`, `.aidlc/`) from application code; harness config files (`opencode.json`, `AGENTS.md` AI-DLC sections, `fix-aidlc-console-flash.ps1`) are dev-environment tooling only.

## Internal Module Adjacency (`u2-research-api/src`)

| Module | Imports |
|---|---|
| `app/api/[[...path]]/route.ts` | `@/lib/envelope`, `@/http/handlers` |
| `app/[[...path]]/route.ts` | `node:fs`, `node:path`, `node:url` |
| `src/http/handlers.ts` | `@/lib/schemas`, `@/lib/envelope`, `@/ratelimit/bucket`, `@/pipeline/run-store`, `@/pipeline/run-id`, `@/feeds/catalogue`, `@/pipeline/orchestrator`, `@/report/pdf`, `@/log/logger` |
| `src/pipeline/orchestrator.ts` | `@/pipeline/run-store`, `@/feeds/client`, `@/pipeline/planner`, `@/model/gateway`, `@/report/builder`, `@/log/logger`, `@/lib/envelope`, `@/lib/schemas`, `@/feeds/catalogue` |
| `src/pipeline/planner.ts` | `@/model/gateway`, `@/feeds/catalogue`, type `@/pipeline/run-store` |
| `src/pipeline/run-id.ts` | `node:crypto`, `@/lib/schemas` |
| `src/pipeline/run-store.ts` | types `@/lib/schemas` |
| `src/feeds/catalogue.ts` | type `@/pipeline/run-store` |
| `src/feeds/client.ts` | `@/feeds/catalogue`, `@/feeds/osm`, type `@/pipeline/run-store` |
| `src/feeds/osm.ts` | type `@/feeds/client` |
| `src/model/gateway.ts` | (no internal imports) |
| `src/report/builder.ts` | `@/lib/schemas`, types `@/pipeline/run-store`, `@/feeds/client`, `@/feeds/catalogue`, `@/report/templates` |
| `src/report/templates.ts` | types `@/lib/schemas` |
| `src/report/pdf.ts` | `node:module`, `@react-pdf/renderer`, `pdfkit/standard-fonts/*`, types `@/lib/schemas`, `@/report/templates` |
| `src/lib/schemas.ts` | `@sbdc/contracts` |
| `src/lib/envelope.ts` | `@sbdc/contracts` |
| `src/ratelimit/bucket.ts` | (no internal imports) |
| `src/log/logger.ts` | `node:crypto` |

## Internal Module Adjacency (`u1-shell/src`)

| Module | Imports |
|---|---|
| `src/main.tsx` | `react`, `react-dom/client`, `./App`, `./styles/app.css` |
| `src/App.tsx` | `react`, components (`AppShell`, `Composer`, `StreamView`, `ResultView`, `Blocks`, `LiveRegion`, `PrivacyNoticeModal`), `./state/ShellReducer`, `./state/StreamConsumer`, `./lib/{HistoryStore,PlaceResolver,DegradationRouter,PerfMarks,contracts}` |
| `src/state/ShellReducer.ts` | `../lib/contracts` |
| `src/state/StreamConsumer.ts` | `../lib/contracts` |
| `src/components/AppShell.tsx` | `react`, `./HistoryPanel` |
| `src/components/HistoryPanel.tsx` | `react`, `../lib/HistoryStore` |
| `src/components/Composer.tsx` | `react` |
| `src/components/StreamView.tsx` | `react`, `./MarkdownSection`, types `../state/ShellReducer` |
| `src/components/ResultView.tsx` | `react`, `./MarkdownSection`, `../lib/PdfClient`, types `../lib/contracts` |
| `src/components/Blocks.tsx` | `react`, `../lib/DegradationRouter`, type `../lib/contracts` |
| `src/components/MarkdownSection.tsx` | `react`, `marked`, `dompurify` |
| `src/components/PrivacyNoticeModal.tsx` | `react` |
| `src/components/LiveRegion.tsx` | (none) |
| `src/lib/contracts.ts` | `@sbdc/contracts` |
| `src/lib/HistoryStore.ts` | `./contracts`, `./PerfMarks` |
| `src/lib/PlaceResolver.ts` | (none) |
| `src/lib/PdfClient.ts` | `./contracts`, `./DegradationRouter` |
| `src/lib/DegradationRouter.ts` | type `./contracts` |
| `src/lib/PerfMarks.ts` | (none) |

## Internal Module Adjacency (`u3-contracts/src`)

- `index.ts` → `./schemas/index`
- `schemas/index.ts` → `./start-run`, `./events`, `./report`, `./problem`, `./pdf`
- `schemas/events.ts` → `./problem`, `./report`
- `schemas/start-run.ts`, `report.ts`, `pdf.ts`, `problem.ts` → `zod` only

## Circular References

None detected at runtime. `u2-research-api/src/feeds/osm.ts` imports `type FeedResult` from `client.ts` while `client.ts` imports `collectOsmSignals` from `osm.ts`; this is a type-only edge erased by TypeScript (`import type`), so no runtime cycle.

## Version / Toolchain Notes

- Two toolchains coexist: `u1-shell` uses TypeScript 7.0.2 / Vite 8.4.1 / Vitest 5.1.2; `u2-research-api` and `u3-contracts` use TypeScript 5.9.3 / Vitest 3.2.7.
- `react` is pinned exactly to 18.3.1 in `u2-research-api` (to match `@react-pdf/renderer`'s React-18 reconciler expectations; `src/report/pdf.ts:6-20`), range `^18.3.1` in `u1-shell`.
- `zod` is pinned 3.25.76 in `u2`/`u3`.
- Lockfiles (`package-lock.json`) are committed for all three packages; no outdated-major audit could be verified offline, but note `next ^15.1.0` resolves to 15.5.29 and `@react-pdf/renderer ^4.0.0` to 4.9.2.
