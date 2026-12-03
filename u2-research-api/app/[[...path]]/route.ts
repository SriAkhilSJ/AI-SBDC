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
const shellRoot = path.join(here, "..", "..", "..", "public", "shell");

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

export async function GET(_req: Request, context: { params: Promise<{ path?: string[] }> }): Promise<Response> {
  const { path: segments } = await context.params;
  const rel = (segments ?? []).join("/");
  const filePath = path.normalize(path.join(shellRoot, rel));

  // Path containment: never serve outside the shell root.
  if (filePath.startsWith(shellRoot) && existsSync(filePath) && statSync(filePath).isFile()) {
    const immutable = /-[A-Za-z0-9_]{8,}\.(js|css|woff2|png|jpg|svg)$/.test(filePath);
    return serve(filePath, immutable ? "public, max-age=31536000, immutable" : "no-cache");
  }

  const indexPath = path.join(shellRoot, "index.html");
  if (existsSync(indexPath)) return serve(indexPath, "no-cache");

  return new Response(
    "AI-SBDC research API is running. The shell is served here once u1-shell is built and synced (prebuild).",
    { status: 200, headers: { ...SECURITY_HEADERS, "content-type": "text/plain; charset=utf-8", "cache-control": "no-cache" } },
  );
}
