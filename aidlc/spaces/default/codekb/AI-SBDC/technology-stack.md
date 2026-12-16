# Technology Stack

## Summary

V1 is a TypeScript / JavaScript stack: React 18 browser SPA (Vite 8, Vitest 5) + Next.js 15 Node-runtime backend (Vitest 3.2.7) + shared Zod schema package. Deployment targets Vercel as one Next.js project with one API lambda and static shell hosting. There is no database, queue, Python runtime, or container/IaC code in the repository. V2 baseline docs target Python + LangGraph + FastAPI + PostgreSQL + Redis + S3-compatible storage, but none of those exist as code yet (`V2-ARCHITECTURE.md:156-173`, `V2-IMPLEMENTATION-ROADMAP.md`).

## Languages & Runtimes

| Item | Version / evidence | Where |
|---|---|---|
| TypeScript (frontend) | declared `^7.0.2`, lock `7.0.2` (`u1-shell/package.json:31`, `u1-shell/package-lock.json`) | `u1-shell` |
| TypeScript (api/contracts) | pinned `5.9.3` (`u2-research-api/package.json:29`, `u3-contracts/package.json:23`) | `u2-research-api`, `u3-contracts` |
| JavaScript runtime | Node.js (Next.js `runtime = "nodejs"`; no Volta/nvm/engines pin found) | `u2-research-api` |
| JSX/TSX | React JSX (`react-jsx` in `u1-shell/tsconfig.json`; `preserve` in `u2-research-api/tsconfig.json`) | frontend + Next config |
| CSS | Hand-rolled CSS with custom properties and responsive/print media queries (`u1-shell/src/styles/app.css`, 956 lines) | frontend |
| HTML | `u1-shell/index.html`; standalone prototype `blueprint.html` with vanilla JS | frontend/design |
| Shell scripting / YAML / PowerShell | `.github/workflows/*.yml` shell steps; `fix-aidlc-console-flash.ps1` (AI-DLC harness utility, not app) | CI/dev tooling |
| Python (planned only) | V2 docs show Python `TypedDict` examples; no `.py` files in repo | docs only |

TypeScript compiler settings include `strict: true` everywhere; `noUncheckedIndexedAccess` in `u2`/`u3`; `exactOptionalPropertyTypes` in `u3`; `noUnusedLocals`/`noUnusedParameters` in `u1`; `noImplicitOverride`, `noFallthroughCasesInSwitch` in `u2`/`u3`; `noEmit: true` everywhere.

## Frameworks & Build Tools

| Library / Tool | Declared range | Lock / resolved | Purpose | Evidence |
|---|---|---|---|---|
| React | `^18.3.1` (`u1`), `18.3.1` (`u2`), `^18.3.1` (`u3` not present) | 18.3.1 | UI runtime, also used by `@react-pdf/renderer` element tree | `u1-shell/package.json:17-18`, `u2-research-api/package.json:20-21` |
| React DOM | `^18.3.1` (`u1`), `18.3.1` (`u2`) | 18.3.1 | DOM rendering | package manifests |
| Next.js | `^15.1.0` | 15.5.29 | Route handlers, build, Vercel serverless runtime, config tracing | `u2-research-api/package.json:19`, lock |
| Vite | `^8.4.1` | 8.4.1 | Frontend dev/build | `u1-shell/package.json:32`, `vite.config.ts` |
| `@vitejs/plugin-react` | `^6.3.1` | — | Vite React plugin | `u1-shell/package.json:28` |
| `@react-pdf/renderer` | `^4.0.0` | 4.9.2 | PDF document layout/rendering | `u2-research-api/package.json:17` |
| pdfkit | transitive (peer/dep of react-pdf) | 0.21.0 | Standard AFM font data/registration | `u2-research-api/package-lock.json`, `src/report/pdf.ts:35-48` |
| marked | `^18.4.0` | 18.4.0 | Markdown → HTML for section/problem text | `u1-shell/package.json:16` |
| DOMPurify | `^3.5.1` | 3.5.1 | HTML sanitization allowlist | `u1-shell/package.json:15` |
| Zod | `3.25.76` (`u2`,`u3`), `^3.25.76` (`u1`) | 3.25.76 | Runtime schemas and validation | package manifests |

## Test, Typecheck & Build Tooling

| Tool | Version | Details |
|---|---|---|
| Vitest | `^5.1.2` (lock 5.1.2) in `u1-shell`; `3.2.7` in `u2`, `u3` | All tests run with `vitest run` |
| `@vitest/coverage-v8` | `^5.1.2` (`u1`), `3.2.7` (`u2`,`u3`) | 80% lines threshold configured on `src/**` in all three packages |
| `@testing-library/react` | `^16.3.3` | React component/flow tests in `u1-shell` |
| `@testing-library/jest-dom` | `^8.0.0` | DOM matchers |
| `@testing-library/user-event` | `^14.6.14` | User event helpers (dependency present; tests mostly use fireEvent) |
| jsdom | `^31.0.1` | `u1-shell` test environment |
| TypeScript `tsc --noEmit` | per package | `typecheck` script in all three packages |
| Bundle budget script | custom Node `zlib` | Fails `u1-shell` build if built JS/CSS gzip total > 150 KB (`scripts/assert-bundle-budget.mjs:6-43`) |
| Shell sync script | custom Node `fs` | Copies `u1-shell/dist` to `u2-research-api/public/shell` on prebuild (`scripts/sync-shell.mjs`) |

## CI/CD & Deployment Configuration

- **Vercel**: `u2-research-api/vercel.json` (`framework: nextjs`, security headers, cache headers for `/shell/assets/*` and `*.html`, function `maxDuration` entries — note referenced route paths `app/api/runs/route.ts`, `app/api/runs/[runId]/stream/route.ts`, `app/api/runs/[runId]/pdf/route.ts` do not exist in the current single catch-all layout).
- **Next config**: `u2-research-api/next.config.mjs` — `reactStrictMode`, `poweredByHeader: false`, `outputFileTracingIncludes` for `public/shell/**/*` and pdfkit/react-pdf/fontkit node_modules, `serverExternalPackages: ["@react-pdf/renderer", "pdfkit"]`.
- **GitHub Actions**: `.github/workflows/live-smoke.yml` (manual or push to itself; waits for deployment, probes model endpoint, runs live checks against root shell, validation envelope, streaming run, PDF bytes, key scrub) and `.github/workflows/live-proof.yml` (runs nonce-stamped live research run, decodes base64 runId, asserts report fields/charts/economics/regulation/nextSteps, commits proof to an AI-DLC audit file). Both target a hardcoded Vercel preview URL by default. No workflow builds/runs unit tests or typecheck.

## Environment Variables (`u2-research-api/.env.example` and source)

| Variable | Used by | Default / notes |
|---|---|---|
| `VELONA_API_KEY` | `src/model/gateway.ts:56-58` | Required for primary provider; server-side secret only |
| `MODEL_BASE_URL` | `gateway.ts:62` | `https://api.openai.com/v1` |
| `MODEL_NAME` | `gateway.ts:65` | `gpt-4o-mini` |
| `MODEL_FALLBACK_URL` | `gateway.ts:78` | `https://text.pollinations.ai/openai` |
| `MODEL_FALLBACK_NAME` | `gateway.ts:79` | `openai` |
| `MODEL_FALLBACK_KEY` | `gateway.ts:80` | undefined |
| `IDLE_WINDOW_MS` | `orchestrator.ts:29` | `60000` |
| `VITEST` | `gateway.ts:77`, `tests/setup.ts` | Disables fallback provider in tests |
| `CI` | `scripts/sync-shell.mjs:20` | Makes missing shell a hard error on CI |

## External Services & Protocols

- **HTTP/JSON + Server-Sent Events (SSE)** between browser and API; protocol contract defined in `u3-contracts`.
- **OpenAI-compatible Chat Completions API** with SSE streaming (`stream: true`, `choices[].delta.content`, optional `usage`), static model catalog endpoint `/models`.
- **RSS 2.0 XML** (Google News RSS) parsed via regex — no XML library.
- **Overpass API** JSON (`elements`, `type: "count"`, `tags.name`).
- **PDF** generated via `@react-pdf/renderer` (`application/pdf`), standard 14 PDF fonts (Helvetica/Courier/Times/Symbol/ZapfDingbats) with WinAnsi-safe filtering.
- **Browser APIs**: `EventSource`, `fetch`, `localStorage` (`sbdc.history`, `sbdc.privacy.ack`), `URL.createObjectURL`, `performance.mark`, Clipboard not used.

## Planned V2 Stack (Documentation Only — No Code Present)

`V2-ARCHITECTURE.md:156-202` and `V2-EVIDENCE-STANDARDS.md:59-78` name: Python + LangGraph, FastAPI, Pydantic, PostgreSQL (+SQLAlchemy, LangGraph checkpointer tables, pgvector + full-text), Redis + worker orchestration, S3-compatible object storage, provider-agnostic OpenAI-compatible model gateway, OpenTelemetry + LangSmith, retained Next.js frontend and existing PDF renderer, modular-monolith repo target (`apps/web`, `apps/api`, `services/research-runtime`, `packages/`, `migrations/`, `infrastructure/`). None of these directories, dependencies, or code exist in the scanned repository.
