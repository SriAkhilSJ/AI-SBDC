/**
 * POST /api/runs — start a research run (W1, BR1).
 * Whole-request validation → rate buckets → 202 { runId } → pipeline kicked
 * asynchronously so the SSE endpoint attaches to an already-running job.
 */
import { NextResponse, type NextRequest } from "next/server";
import { StartRunRequestSchema } from "@/lib/schemas";
import { problemBody, ProblemError } from "@/lib/envelope";
import { rateLimiter } from "@/ratelimit/bucket";
import { createRun } from "@/pipeline/run-store";
import { selectShortlist } from "@/feeds/catalogue";
import { runPipeline } from "@/pipeline/orchestrator";
import { logLine, newRequestId } from "@/log/logger";
import { randomUUID } from "node:crypto";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

function clientIp(req: NextRequest): string {
  return req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() ?? "local";
}

export async function POST(req: NextRequest): Promise<NextResponse> {
  const requestId = newRequestId();
  const startedAt = Date.now();
  const route = "/api/runs";

  let body: unknown;
  try {
    body = await req.json();
  } catch {
    logLine("request", { request_id: requestId, route, status: 400, duration_ms: Date.now() - startedAt, outcome: "validation" });
    return NextResponse.json(problemBody("validation"), { status: 400 });
  }

  // Whole-request gate (BR1.1): any failure → 400 validation, no run created.
  // The place rule is strict at the server: present AND non-empty after trim,
  // never defaulted (US1.2) — the contract's min(1) alone admits whitespace.
  const parsed = StartRunRequestSchema.safeParse(body);
  if (!parsed.success || parsed.data.place.trim().length === 0) {
    logLine("request", { request_id: requestId, route, status: 400, duration_ms: Date.now() - startedAt, outcome: "validation" });
    return NextResponse.json(problemBody("validation"), { status: 400 });
  }

  // Rate buckets (BR5.5): 30 req/min + 3 runs/min per IP, best-effort per instance.
  const ip = clientIp(req);
  if (rateLimiter.overCap(ip, "request") || rateLimiter.overCap(ip, "run")) {
    logLine("request", { request_id: requestId, route, status: 429, duration_ms: Date.now() - startedAt, outcome: "rate_limited" });
    return NextResponse.json(problemBody("retryable", true), { status: 429 });
  }

  const runId = randomUUID();
  const shortlist = selectShortlist(parsed.data.place);
  const record = createRun(runId, parsed.data, shortlist);
  void runPipeline(record); // async kick: the stream endpoint attaches to this job

  logLine("request", { request_id: requestId, run_id: runId, route, status: 202, duration_ms: Date.now() - startedAt, outcome: "accepted" });
  return NextResponse.json({ runId }, { status: 202 });
}

export { ProblemError };
