# Security Design — u6-research-desk-ui

Grounded in `nfr-requirements/security-requirements.md` (NFR1.1–NFR1.7), `nfr-requirements/observability-requirements.md`, `functional-design/functional-spec.md`, `functional-design/rules.md`, `contract-summary.md` (C-01/S-01, C-01/S-02, browser-storage exception / NFR1.5 controls), and `nfr-requirements/tech-stack-decisions.md`.

## Design Summary

U6 treats all server/model/evidence text as untrusted display data and treats the run capability as a bearer secret with a single contract-approved same-origin local history exception. It adds no third-party scripts/fonts/analytics/iframes, no provider credentials, and no HTML injection sinks. Server-side authorization/tool/log redaction remains U1–U5/U7-owned.

## Capability Transport Boundary

- **RunGateway:** `authHeaders(capability)` is the single place constructing `{ Authorization: "Bearer <capability>" }`; applied to all run-scoped GET/POST (`/runs/state`, `/runs/report`, `/runs/evidence`, `/runs/plan/approve`, `/runs/plan/reject`, `/runs/retry`, `/runs/delete`, `/runs/pdf-export`) plus SSE fetch. `createRun` posts `{idea, objectives?, constraints?, place}` with `Idempotency-Key` and **no** Authorization header. URLs are constructed only from `baseUrl + fixed path`; capability never interpolated into URL/query/body/cookies/logs.
- **Runtime origin configuration:** `runtimeBaseUrl()` reads non-secret `VITE_SBDC_RUNTIME_BASE_URL` else `/api/v2`, trims trailing slashes. All authenticated calls go to this base; PDF export goes through runtime `/runs/pdf-export` (never Vercel legacy `/api/report/pdf`).
- **SseClient:** uses `fetch` (not EventSource) with `Accept: text/event-stream` and `Authorization: Bearer`; replay uses only opaque `cursor` query param and `Last-Event-ID` header. Validates `RunEventSchema` and `event.run_id === capability` before dispatch; malformed/foreign events stop stream with safe error. Capability never appears in SSE URLs.
- **PDF filenames:** server `Content-Disposition` filename sanitized; if it contains capability or capability prefix, replaced with `sbdc-research-report.pdf`. `downloadBlob` uses temporary object URL + anchor + revoke.

## Local History Index (Contract Exception)

- **Storage location/shape:** same-origin `window.localStorage` key `sbdc.v2.history`; stored JSON `{version: 2, entries: HistoryEntry[]}` where `HistoryEntry` is Zod-validated `{capability (20–512 chars), label (1–160), status (FR22 enum), createdAt, updatedAt, retryAllowed?}`.
- **Read path:** parses JSON, validates schema/version; corrupt/invalid/unknown-version returns `{entries:[], unavailable:true}` and UI shows `History unavailable this session.` without breaking composer. Sorting newest-first by `updatedAt`.
- **Write path:** `saveAll` maps entries through an explicit whitelist object (capability/label/status/createdAt/updatedAt/retryAllowed only) so headers/credentials/unexpected fields can never persist; storage exceptions caught safely.
- **Removal lifecycle:** `ResearchDeskUI` calls `HistoryIndex.remove` only inside the `DELETE_SUCCESS` branch after `gateway.deleteRun` resolves with HTTP 200 parsed `DeleteResult`. 503 `deletion_incomplete`, network error, 401/404/500 keep entry/dialog/capability intact; delete retry reuses same Idempotency-Key stored in `deleteIdempotencyRef` for the target capability; successful deletion resets ref.
- **Persistent-storage XSS risk (acknowledged):** any script executing in the U6 origin could read stored capabilities and access/delete runs until removed. Controls: strict CSP with `script-src 'self'` and `object-src 'none'`; no third-party scripts/analytics/iframes/fonts; no `dangerouslySetInnerHTML`/`innerHTML`/`document.write`/`eval`/`new Function` in `src/v2/**`; React escapes all untrusted text; only http(s) source links (`safeExternalUrl`) get anchors with `rel="noopener noreferrer"`; capability never rendered into DOM/URL/filename. U7/operations can further reduce origin script surface.
- **Stale/deleted capability:** reopen shows safe error (`Could not open this research run...`); entry is not auto-deleted/fabricated; server 401/404 remains authoritative.

## Output Sanitization and CSP

- **Text rendering:** React text nodes only; server/model/evidence/tool/user strings never injected as HTML. V2 prose uses plain text (`white-space: pre-wrap`), not legacy markdown HTML rendering.
- **URL sanitization:** `safeExternalUrl(value)` constructs `new URL(value)` and allows only `http:`/`https:`; `javascript:`, `data:`, `vbscript:`, invalid strings return null → non-clickable `Source link unavailable`.
- **CSP:** `index.html` meta `Content-Security-Policy` enforces `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self' https: http://127.0.0.1:8000 http://localhost:8000; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'`. Google Fonts preconnect/link removed; system font fallback retained.
- **Error safety:** Gateway parses `ErrorEnvelopeSchema`; fallback status copy fixed; no raw response text/stack/credentials. UI shows fixed safe copy for delete/PDF/approval failures. Capability never included in error messages; `safeMessage` maps conflict/plan_version_conflict/fixed messages.
- **Privacy/ack storage:** `sbdc.v2.privacy.ack` stores only `"1"` after explicit `I understand`; close/Escape does not set it. Theme stores only `"light"`/`"dark"` under `sbdc.theme`.

## Security Verification Matrix

| Control | Test |
|---|---|
| Capability only in Authorization Bearer; no URL/body/DOM | `RunGateway.test.ts`, `SseClient.test.ts`, `ResearchDeskUI.test.tsx` S3/S14/delete, `Security.test.ts` source checks |
| History whitelist/no credentials/corrupt degradation/remove only on 200 | `HistoryIndex.test.ts`, `ResearchDeskUI.test.tsx` S15 503→200 same-key; security source scan |
| XSS-safe text and links; CSP/no third-party | `ResearchDeskUI.test.tsx` S7 script/img/javascript URL; `Security.test.ts` |
| Safe errors/no false PDF success/filename | `RunGateway.test.ts`; `ResearchDeskUI.test.tsx` S10 failure |
| Foreign/malformed SSE rejection | `SseClient.test.ts` |

## Traceability

- NFR1.1, NFR1.2, NFR1.3, NFR1.4, NFR1.5, NFR1.6, NFR1.7; supports FR2/FR19/FR20.
