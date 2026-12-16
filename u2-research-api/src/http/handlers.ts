/**
 * HTTP handlers for the /api surface (W1 run start, W2 stream, W4 pdf).
 *
 * These live outside `app/` so the whole API ships as ONE Vercel function
 * (app/api/[[...path]]/route.ts). The run store is per-instance by design
 * (BR6.5 — the server persists nothing), so run creation, event streaming and
 * pdf rendering must share one lambda process or the stream/pdf requests would
 * land in a different instance's empty store and 404. Keep the three entry
 * points in this one module — do not split them back into separate route files.
 */
import { NextResponse, type NextRequest } from "next/server";
import { PdfRequestSchema, PDF_CONTENT_TYPE, SectionSchema, ReportPayloadSchema, StartRunRequestSchema } from "@/lib/schemas";
import { problemBody, unknownRunProblem, ProblemError } from "@/lib/envelope";
import { rateLimiter } from "@/ratelimit/bucket";
import { createRun, getRun, isTerminal, type RunRecord } from "@/pipeline/run-store";
import { encodeRunId, decodeRunId } from "@/pipeline/run-id";
import { selectShortlist } from "@/feeds/catalogue";
import { runPipeline } from "@/pipeline/orchestrator";
import { renderPdf } from "@/report/pdf";
import type { RunEvent } from "@/lib/schemas";
import { logLine, newRequestId } from "@/log/logger";

function clientIp(req: NextRequest): string {
  return req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() ?? "local";
}

/**
 * POST /api/runs — start a research run (W1, BR1).
 * Whole-request validation → rate buckets → 202 { runId } with a
 * self-describing id (see src/pipeline/run-id.ts). The pipeline is owned by
 * the stream endpoint: it hydrates the record and kicks the run inside the
 * SSE request, which pins that instance for the run's lifetime. Nothing is
 * created or started here — this handler must return an idle instance.
 */
/**
 * A streaming pipeline lives in the serverless invocation that started it. If
 * the client's connection drops (common on mobile), that invocation may be
 * frozen or cancelled while the run record is left in `streaming`. When a
 * reconnect reaches an instance holding such a stale record, restart the
 * pipeline under a new generation (stale runner becomes inert) so the run
 * completes instead of replaying old events forever.
 */
const STALL_MS = 25_000;

function ensurePipeline(record: RunRecord): Promise<void> {
  const stalled =
    record.state === "streaming" && Date.now() - (record.lastBeat ?? 0) > STALL_MS;
  if (record.state === "created" || stalled) {
    if (stalled) {
      record.sections = [];
      record.partialKeys.clear();
      record.draft = null;
    }
    const p = runPipeline(record);
    record.pipelinePromise = p;
    return p;
  }
  return record.pipelinePromise ?? Promise.resolve();
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function startRun(req: NextRequest): Promise<NextResponse> {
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

  const runId = encodeRunId(parsed.data);

  logLine("request", { request_id: requestId, run_id: runId, route, status: 202, duration_ms: Date.now() - startedAt, outcome: "accepted" });
  return NextResponse.json({ runId }, { status: 202 });
}

/**
 * Reconstruct a run record on a store miss from its self-describing id.
 * Returns undefined when the id is opaque (contract-shaped garbage) or the
 * request it encodes no longer parses.
 */
function hydrateRun(runId: string): RunRecord | undefined {
  const existing = getRun(runId);
  if (existing) return existing;
  const request = decodeRunId(runId);
  if (!request) return undefined;
  return createRun(runId, request, selectShortlist(request.place));
}

function sseChunk(event: RunEvent): string {
  return `event: ${event.type}\nid: ${event.seq}\ndata: ${JSON.stringify(event)}\n\n`;
}

/**
 * GET /api/runs/{runId}/stream — SSE stream of run events (W2, BR2).
 * Events are seq-ordered (BR2.1); the terminal event closes the stream
 * (contract: no auto re-open). Unknown runId → 404 Problem.
 */
export async function streamRun(
  _req: NextRequest,
  context: { params: Promise<{ runId: string }> },
): Promise<Response> {
  const requestId = newRequestId();
  const { runId } = await context.params;
  const record: RunRecord | undefined = hydrateRun(runId);
  if (!record) {
    const { body, status } = unknownRunProblem();
    return NextResponse.json(body, { status });
  }

  const encoder = new TextEncoder();
  let detach: (() => void) | null = null;
  let cancelled = false;

  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      let closed = false;
      const safeEnqueue = (chunk: string): void => {
        if (closed) return;
        try {
          controller.enqueue(encoder.encode(chunk));
        } catch {
          closed = true;
        }
      };

      let revive: ReturnType<typeof setInterval> | null = null;
      const finish = (): void => {
        if (closed) return;
        closed = true;
        if (revive) clearInterval(revive);
        detach?.();
        try {
          controller.close();
        } catch {
          /* already closed */
        }
      };

      // Replay what the run has produced so far (the shell opens the stream
      // right after 202; seq stays contract-monotonic either way).
      for (const event of record.events) safeEnqueue(sseChunk(event));

      const listener = (event: RunEvent): void => {
        safeEnqueue(sseChunk(event));
        if (event.type === "complete" || event.type === "error") finish();
      };
      record.listeners.add(listener);
      detach = () => record.listeners.delete(listener);

      // Serverless safety: if the kick from startRun never got to run (its
      // lambda can freeze right after the 202), or a previous runner was
      // frozen by a dropped connection, start/restart the pipeline from this
      // stream request, which pins this instance alive for the whole run.
      ensurePipeline(record);
      // If a previous runner was frozen by a dropped connection, this stream
      // connection can sit silent on the stale record. Re-check the heartbeat
      // every few seconds and restart the stalled pipeline so the run completes.
      revive = setInterval(() => {
        if (closed || cancelled || isTerminal(record.state)) return;
        ensurePipeline(record);
      }, 5_000);

      if (isTerminal(record.state)) finish();
    },
    cancel() {
      // Listener gone: the run continues to terminal on its own (BR1.3).
      cancelled = true;
      detach?.();
    },
  });

  logLine("request", {
    request_id: requestId,
    run_id: runId,
    route: "/api/runs/:runId/stream",
    status: 200,
    outcome: "stream_open",
  });

  return new Response(stream, {
    headers: {
      "content-type": "text/event-stream; charset=utf-8",
      "cache-control": "no-cache, no-transform",
      connection: "keep-alive",
      "x-accel-buffering": "no",
    },
  });
}

/**
 * POST /api/runs/{runId}/pdf — render the run's report PDF at the requested
 * depth (W4, BR7): raw application/pdf bytes, no share link. The body's
 * `depth` is its own (BR7.2). Unknown runId → Problem; renderer crash →
 * `retryable` Problem (never HTML).
 */
/**
 * Resume/replay endpoint for flaky connections: returns the run's events after
 * `?after=<seq>` as plain JSON. A dropped SSE stream (mobile networks drop
 * long-lived connections) recovers by polling here instead of failing. For an
 * instance that never saw the run, this hydrates from the stateless id and, if
 * the run has not started, kicks the pipeline (same as the stream path).
 */
export async function eventsRun(
  req: NextRequest,
  context: { params: Promise<{ runId: string }> },
): Promise<Response> {
  const { runId } = await context.params;
  const after = Number(new URL(req.url).searchParams.get("after") ?? 0) || 0;
  const record = hydrateRun(runId);
  if (!record) {
    const { body, status } = unknownRunProblem();
    return NextResponse.json(body, { status });
  }
  const pipeline = ensurePipeline(record);
  if (!isTerminal(record.state)) {
    // Keep this invocation alive briefly so polling actually advances the
    // pipeline even when the original SSE connection is gone.
    await Promise.race([pipeline, sleep(90_000)]);
  }
  const events = record.events.filter((e) => (typeof e.seq === "number" ? e.seq : 0) > after);
  return NextResponse.json({ state: record.state, events });
}

export async function pdfRun(
  req: NextRequest,
  context: { params: Promise<{ runId: string }> },
): Promise<Response> {
  const requestId = newRequestId();
  const startedAt = Date.now();
  const { runId } = await context.params;

  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json(problemBody("validation"), { status: 400 });
  }
  const parsed = PdfRequestSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(problemBody("validation"), { status: 400 });
  }

  // The shell renders PDFs statelessly via POST /api/report/pdf, which posts the
  // report it already holds. This server-memory path therefore serves only a run
  // this instance actually holds a FINISHED draft for. It must NOT re-run the
  // pipeline for a hydrated/forged id (R-07): that would let any decodable id
  // trigger up to three full research runs, un-rate-limited, and could return a
  // PDF that differs from what the person streamed.
  const record = hydrateRun(runId);
  if (!record || record.draft === null) {
    const { body: problem, status } = unknownRunProblem();
    return NextResponse.json(problem, { status });
  }

  try {
    const bytes = await renderPdf(record.draft, record.sections, parsed.data.depth);
    logLine("request", {
      request_id: requestId,
      run_id: runId,
      route: "/api/runs/:runId/pdf",
      status: 200,
      duration_ms: Date.now() - startedAt,
      outcome: "pdf_rendered",
    });
    return new Response(bytes as BodyInit, {
      headers: {
        "content-type": PDF_CONTENT_TYPE,
        "content-disposition": `attachment; filename="sbdc-research-${runId.slice(0, 8)}.pdf"`,
      },
    });
  } catch (error) {
    // Renderer crash → generic retryable Problem, never an error page (W4).
    logLine("error", {
      request_id: requestId,
      run_id: runId,
      code: "retryable",
      duration_ms: Date.now() - startedAt,
      outcome: "pdf_render_failed",
    });
    return NextResponse.json(problemBody("retryable"), { status: 503 });
  }
}

/**
 * POST /api/report/pdf — STATELESS paper PDF (ReMVP 2026-12-06).
 * The client posts the report + streamed sections it already holds from the
 * `complete` event; nothing is looked up in server memory, so the download
 * works across serverless instances and after restarts — the run map never
 * matters. Invalid body → validation Problem; renderer crash → retryable.
 */
export async function reportPdf(req: NextRequest): Promise<Response> {
  const requestId = newRequestId();
  const startedAt = Date.now();

  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json(problemBody("validation"), { status: 400 });
  }
  const obj = body as { report?: unknown; sections?: unknown; depth?: unknown };
  const report = ReportPayloadSchema.safeParse(obj.report);
  const depth = obj.depth === "short" ? "short" : obj.depth === "deep" ? "deep" : null;
  const sections = (Array.isArray(obj.sections) ? obj.sections.slice(0, 8) : []).flatMap((s) => {
    const parsed = SectionSchema.safeParse(s);
    return parsed.success ? [parsed.data] : [];
  });
  if (!report.success || depth === null) {
    return NextResponse.json(problemBody("validation"), { status: 400 });
  }

  try {
    const bytes = await renderPdf(report.data, sections, depth);
    logLine("request", {
      request_id: requestId,
      run_id: report.data.runId,
      route: "/api/report/pdf",
      status: 200,
      duration_ms: Date.now() - startedAt,
      outcome: "pdf_rendered_stateless",
    });
    return new Response(bytes as BodyInit, {
      headers: {
        "content-type": PDF_CONTENT_TYPE,
        "content-disposition": `attachment; filename="sbdc-research-${report.data.runId.slice(0, 8)}.pdf"`,
      },
    });
  } catch (error) {
    void error;
    logLine("error", {
      request_id: requestId,
      run_id: report.data.runId,
      code: "retryable",
      duration_ms: Date.now() - startedAt,
      outcome: "pdf_render_failed",
    });
    return NextResponse.json(problemBody("retryable"), { status: 503 });
  }
}

export { ProblemError };
