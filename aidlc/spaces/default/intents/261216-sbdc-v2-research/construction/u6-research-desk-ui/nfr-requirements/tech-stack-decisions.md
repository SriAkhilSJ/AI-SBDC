# Technology Stack Decisions — u6-research-desk-ui

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (constraints, NFR5, NFR6, NFR8), `contract-summary.md` (C-01/S-01, C-01/S-02), and existing `u1-shell` package (`package.json`, `vite.config.ts`, `tsconfig.json`). U6 preserves the existing frontend stack and adds no new dependency, framework, design system, or tooling.

## Selected Stack for U6

| Layer | Selection | Version / Constraint | Rationale |
|---|---|---|---|
| UI framework | React 18 | Existing `u1-shell` pinned `react`/`react-dom` retained | Preserve existing Research Desk; no framework replacement. |
| Build/dev | Vite 8 + `@vitejs/plugin-react` | Existing pinned versions retained | Existing `u1-shell` build and 150 KB gzip budget script; no new bundler. |
| Language | TypeScript (strict, `noUnusedLocals`, `noUnusedParameters`, `noEmit`) | Existing `tsconfig.json` retained | Strict typecheck gate; no config weakening. |
| Validation | Zod 3 | Existing pinned `zod`; local V2 schemas in `src/v2/contracts.ts` | Existing frontend validation library; avoids modifying V1 `@sbdc/contracts` while pinning C-01/S-01/S-02 shapes. |
| Styling | Existing hand-rolled CSS token approach (`src/styles/app.css` preserved) + additive `src/styles/v2.css` semantic tokens | No Tailwind/CSS-in-JS/component library | Preserves existing stylesheet/tokens and two-range responsive model; no new design system. |
| Icons | Existing inline glyphs/emoji/text symbols with accessible labels | No icon library dependency | Avoids bundle growth and third-party assets (CSP-safe). |
| SSE transport | Browser `fetch` streaming + `ReadableStream`/`TextDecoder` parser | Native browser APIs, typed local implementation | EventSource cannot send `Authorization` header and URL capability is forbidden. |
| Storage | Browser `localStorage` (`sbdc.v2.history`, `sbdc.theme`, `sbdc.v2.privacy.ack`) | Same-origin only | Contract-approved capability history exception + theme/ack; no cookies/session storage/provider secrets. |
| Tests | Vitest 5 + jsdom 31 + Testing Library (`@testing-library/react`, `jest-dom`, `user-event`) | Existing pinned devDependencies retained | Team tooling for TypeScript; deterministic network-free tests with fetch/SSE doubles. |
| Typecheck | `tsc --noEmit` via `npm --prefix u1-shell run typecheck` | Strict config unchanged | NFR8/team practice. |
| Bundle gate | `vite build && node scripts/assert-bundle-budget.mjs` (150 KB gzip) | Budget 153,600 bytes unchanged; Windows path resolution fixed with `fileURLToPath` | Required failing CI gate; measured build 84,414 bytes gzip. |
| Lint/format | Prettier/ESLint default configs per team practice | Not present/installed in current `u1-shell` package | Caveat recorded; U6 does not add tooling outside approved package; U1/U7 CI pipeline owns tooling introduction. |
| Coverage | `@vitest/coverage-v8` config in `vite.config.ts` (lines 80 threshold) | Dependency declared in package.json but missing from current installed `node_modules`; no `test:coverage` script | Caveat recorded honestly; all 158 tests pass via `npm test`; threshold/config not weakened; Build and Test/CI verifies full floor. |
| CSP/transport | Static CSP meta in `index.html`; runtime origin via `VITE_SBDC_RUNTIME_BASE_URL` (default `/api/v2`) | No third-party scripts/fonts/analytics/iframes; HTTPS connect-src allowed for runtime host | Aligns FR2/NFR1/NFR6; existing Vercel static hosting preserved. |

## Decisions and Constraints

- **Legacy V1 shell preserved:** existing `App.tsx`, legacy components, `HistoryStore`, `StreamConsumer`, `ResultView`, `PdfClient`, and their 11 test files remain intact and passing; `main.tsx` mounts the V2 `ResearchDeskUI` root, which keeps legacy V1 source excluded from the production bundle via tree-shaking (reducing gzip size) while retaining compatibility.
- **No V1 contract changes:** `u3-contracts` V1 Zod schemas are untouched; V2 UI schemas are local to `u1-shell/src/v2/contracts.ts` per U6 boundary (does not modify other Units).
- **No second PDF renderer:** `Export PDF` calls `POST {runtime}/runs/pdf-export` through U1 RunGateway; Vercel-side V2 PDF adapter/renderer is owned by U5 and preserved.
- **No provider credentials:** the frontend never reads provider API keys or server secrets; only non-secret runtime base URL config is supported (`VITE_SBDC_RUNTIME_BASE_URL`).
- **Deterministic tests:** all V2 tests use mock fetch and in-memory ReadableStream SSE doubles; no network, no real provider calls, no API keys.
- **No new package changes:** `u1-shell/package.json`, `package-lock.json`, `vite.config.ts`, `tsconfig.json` unchanged; no lint/format tooling added.

## Deliberate Simplifications

- Markdown in V2 assistant/report text is rendered as escaped plain text with preserved whitespace (`white-space: pre-wrap`) rather than pulling `marked`/`dompurify` into the V2 entry graph; this avoids HTML injection risk and reduces bundle size while meeting safe-rendering/accessibility requirements. Legacy V1 markdown components remain for legacy `App`.
- No client-side caching beyond local history index/theme/ack; server state is always reconciled through authenticated reads/replay.
- No service worker/offline mode; resume/reconnect relies on runtime cursor replay and manual `Resume research`.

## Traceability

- Supports NFR1, NFR2, NFR4, NFR5, NFR6, NFR7, NFR8 and FR2/FR12–FR22 UI implementation.
