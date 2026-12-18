/**
 * The /api surface as ONE Vercel function (see src/http/handlers.ts for why).
 * Dispatch table:
 *   POST /api/runs                → startRun   (W1)
 *   GET  /api/runs/{runId}/stream → streamRun  (W2)
 *   POST /api/runs/{runId}/pdf    → pdfRun     (W4, server-memory path)
 *   POST /api/report/pdf          → reportPdf  (ReMVP stateless download)
 * Anything else under /api → 404 validation Problem (contract envelope).
 *
 * maxDuration: 300 — the SSE budget; the other endpoints normally finish in
 * milliseconds. One function, one process, one run store.
 */
import { NextResponse, type NextRequest } from "next/server";
import { problemBody, ProblemError } from "@/lib/envelope";
import { startRun, streamRun, pdfRun, reportPdf, v2ReportPdf, eventsRun } from "@/http/handlers";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export const maxDuration = 300;

export async function GET(
  req: NextRequest,
  context: { params: Promise<Record<string, string | string[]>> },
): Promise<Response> {
  const { pathname } = new URL(req.url);
  const stream = pathname.match(/^\/api\/runs\/([^/]+)\/stream\/?$/);
  const streamId = stream?.[1];
  if (streamId) {
    return streamRun(req, { params: Promise.resolve({ runId: decodeURIComponent(streamId) }) });
  }
  const events = pathname.match(/^\/api\/runs\/([^/]+)\/events\/?$/);
  const eventsId = events?.[1];
  if (eventsId) {
    return eventsRun(req, { params: Promise.resolve({ runId: decodeURIComponent(eventsId) }) });
  }
  void context;
  return NextResponse.json(problemBody("validation"), { status: 404 });
}

export async function POST(
  req: NextRequest,
  context: { params: Promise<Record<string, string | string[]>> },
): Promise<Response> {
  const { pathname } = new URL(req.url);
  if (/^\/api\/runs\/?$/.test(pathname)) {
    return startRun(req);
  }
  const pdf = pathname.match(/^\/api\/runs\/([^/]+)\/pdf\/?$/);
  const pdfId = pdf?.[1];
  if (pdfId) {
    return pdfRun(req, { params: Promise.resolve({ runId: decodeURIComponent(pdfId) }) });
  }
  if (/^\/api\/v2\/report\/pdf\/?$/.test(pathname)) {
    return v2ReportPdf(req);
  }
  if (/^\/api\/report\/pdf\/?$/.test(pathname)) {
    return reportPdf(req);
  }
  void context;
  return NextResponse.json(problemBody("validation"), { status: 404 });
}

export { ProblemError };
