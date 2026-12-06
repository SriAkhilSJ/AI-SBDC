/**
 * Static shell hosting (Q4 A — one project serves u1's built shell and u2's
 * API at one origin). Serves public/shell with the cache headers the
 * infrastructure spec fixes (hashed assets immutable, HTML no-cache); unknown
 * paths fall back to index.html (SPA behaviour, u1's spec).
 */
import { createReadStream, existsSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const here = path.dirname(fileURLToPath(import.meta.url));

/**
 * Locate the synced u1 shell. Candidates in priority order:
 * 1. `<cwd>/public/shell` — stable under `next start`/`next dev` run from the
 *    package root (the compiled module directory is `.next/server/app/...`, so
 *    a module-relative path resolves to `.next/public/shell` in production —
 *    loop-back 1 fix).
 * 2. module-relative `../../../public/shell` — source-layout fallback.
 * Returns null when no candidate holds a shell.
 */
export function findShellRoot(cwd: string = process.cwd()): string | null {
  const candidates = [
    path.join(cwd, "public", "shell"),
    path.normalize(path.join(here, "..", "..", "..", "public", "shell")),
  ];
  for (const candidate of candidates) {
    if (existsSync(path.join(candidate, "index.html"))) return candidate;
  }
  return null;
}

const CONTENT_TYPES: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
  ".map": "application/json",
};

const SECURITY_HEADERS: Record<string, string> = {
  "strict-transport-security": "max-age=63072000; includeSubDomains",
  "x-content-type-options": "nosniff",
  "x-frame-options": "DENY",
  "referrer-policy": "strict-origin-when-cross-origin",
};

function serve(filePath: string, cacheControl: string): Response {
  const ext = path.extname(filePath).toLowerCase();
  const stream = createReadStream(filePath);
  return new Response(stream as unknown as BodyInit, {
    headers: {
      ...SECURITY_HEADERS,
      "content-type": CONTENT_TYPES[ext] ?? "application/octet-stream",
      "cache-control": cacheControl,
    },
  });
}

/**
 * Serve `rel` from the shell root with the infrastructure-specification cache
 * rules (hashed assets immutable, HTML no-cache); unknown paths fall back to
 * index.html (SPA behaviour). Returns null only when the root has no index.
 */
export function shellResponse(shellRoot: string, rel: string): Response | null {
  const filePath = path.normalize(path.join(shellRoot, rel));

  // Path containment: never serve outside the shell root.
  if (filePath.startsWith(shellRoot) && existsSync(filePath) && statSync(filePath).isFile()) {
    const immutable = /-[A-Za-z0-9_]{8,}\.(js|css|woff2|png|jpg|svg)$/.test(filePath);
    return serve(filePath, immutable ? "public, max-age=31536000, immutable" : "no-cache");
  }

  const indexPath = path.join(shellRoot, "index.html");
  if (existsSync(indexPath)) return serve(indexPath, "no-cache");
  return null;
}

/** The missing-shell notice (dev/offline build) — plain text, never an error page. */
function fallback(): Response {
  return new Response(
    "AI-SBDC research API is running. The shell is served here once u1-shell is built and synced (prebuild).",
    { status: 200, headers: { ...SECURITY_HEADERS, "content-type": "text/plain; charset=utf-8", "cache-control": "no-cache" } },
  );
}

export async function GET(_req: Request, context: { params: Promise<{ path?: string[] }> }): Promise<Response> {
  const { path: segments } = await context.params;
  const root = findShellRoot();
  if (!root) return fallback();
  const rel = (segments ?? []).join("/");
  return shellResponse(root, rel) ?? fallback();
}
