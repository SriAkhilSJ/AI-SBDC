/**
 * Self-describing run ids (opaque to the contract — `z.string().min(1)`).
 *
 * The run store is per-instance (BR6.5 — no server persistence) and Vercel
 * routes each request to whichever instance has capacity, so a run created in
 * one request cannot be looked up by a later one. Encoding the start request
 * in the runId makes every instance able to reconstruct and serve any run:
 * the stream endpoint hydrates the record (and starts the pipeline) on a
 * store miss, and the pdf endpoint rebuilds on a miss. The id is a base64url
 * JSON echo of StartRunRequest plus a nonce — no secrets, and the same text
 * already travels in the POST body.
 */
import { randomUUID } from "node:crypto";
import { StartRunRequestSchema, type StartRunRequest } from "@/lib/schemas";

const PREFIX = "r1.";

export function encodeRunId(request: StartRunRequest): string {
  const payload = JSON.stringify({
    t: request.text,
    p: request.place,
    d: request.depth,
    n: randomUUID(),
  });
  return PREFIX + Buffer.from(payload, "utf8").toString("base64url");
}

export function decodeRunId(runId: string): StartRunRequest | null {
  try {
    if (!runId.startsWith(PREFIX)) return null;
    const raw = JSON.parse(Buffer.from(runId.slice(PREFIX.length), "base64url").toString("utf8")) as {
      t?: unknown;
      p?: unknown;
      d?: unknown;
    };
    const parsed = StartRunRequestSchema.safeParse({ text: raw.t, place: raw.p, depth: raw.d });
    return parsed.success ? parsed.data : null;
  } catch {
    return null;
  }
}
