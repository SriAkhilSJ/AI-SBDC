/**
 * JSON log lines on stdout (observability-design log families, OBS4/SEC3).
 * Allowlisted fields only: durations, counters, codes, ids. Never request
 * text, place strings, report content, provider bodies, or the key — free-form
 * strings cannot enter a line at all.
 */
import { createHash, randomUUID } from "node:crypto";

export type LogFamily =
  | "request"
  | "run_start"
  | "run_complete"
  | "model_stream"
  | "error";

export interface LogFields {
  request_id?: string;
  run_id?: string;
  route?: string;
  status?: number;
  duration_ms?: number;
  outcome?: string;
  code?: string;
  feeds_ms?: number;
  model_ms?: number;
  assembly_ms?: number;
  partial_count?: number;
  model_retry?: number;
  feed_retried?: number;
  feed_dead?: number;
  prompt_tokens?: number;
  completion_tokens?: number;
  count?: number;
}

export function newRequestId(): string {
  return randomUUID();
}

export function logLine(family: LogFamily, fields: LogFields): void {
  // Allowlisted scalar fields only — the shape itself prevents content leaks.
  const line: Record<string, string | number> = { family };
  for (const [key, value] of Object.entries(fields)) {
    if (value === undefined || (typeof value !== "string" && typeof value !== "number")) continue;
    // Privacy: the run id is a base64url echo of the start request (readable
    // idea text). Never log it raw — log a stable hash for correlation only.
    line[key] = key === "run_id" && typeof value === "string" ? `h:${createHash("sha256").update(value).digest("hex").slice(0, 12)}` : value;
  }
  console.log(JSON.stringify(line));
}
