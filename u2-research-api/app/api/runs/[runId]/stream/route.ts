/**
 * GET /api/runs/{runId}/stream — SSE stream of run events (W2, BR2).
 * Events are seq-ordered (BR2.1); the terminal event closes the stream
 * (contract: no auto re-open). Unknown runId → 404 Problem.
 */
import { getRun, isTerminal, type RunRecord } from "@/pipeline/run-store";
import { unknownRunProblem, problemBody } from "@/lib/envelope";
import type { RunEvent } from "@/lib/schemas";
import { logLine, newRequestId } from "@/log/logger";
import { NextResponse, type NextRequest } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export const maxDuration = 300;

function sseChunk(event: RunEvent): string {
  return `event: ${event.type}\nid: ${event.seq}\ndata: ${JSON.stringify(event)}\n\n`;
}

export async function GET(
  _req: NextRequest,
  context: { params: Promise<{ runId: string }> },
): Promise<Response> {
  const requestId = newRequestId();
  const { runId } = await context.params;
  const record: RunRecord | undefined = getRun(runId);
  if (!record) {
    const { body, status } = unknownRunProblem();
    return NextResponse.json(body, { status });
  }

  const encoder = new TextEncoder();
  let detach: (() => void) | null = null;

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

      const finish = (): void => {
        if (closed) return;
        closed = true;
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

      if (isTerminal(record.state)) finish();
    },
    cancel() {
      // Listener gone: the run continues to terminal on its own (BR1.3).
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

export { problemBody };
