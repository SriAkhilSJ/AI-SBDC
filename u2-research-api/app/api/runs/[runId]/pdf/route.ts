/**
 * POST /api/runs/{runId}/pdf — render the run's report PDF at the requested
 * depth (W4, BR7): raw application/pdf bytes, no share link. The body's
 * `depth` is its own (BR7.2). Unknown runId → Problem; renderer crash →
 * `retryable` Problem (never HTML).
 */
import { NextResponse, type NextRequest } from "next/server";
import { PdfRequestSchema, PDF_CONTENT_TYPE } from "@/lib/schemas";
import { problemBody, unknownRunProblem, ProblemError } from "@/lib/envelope";
import { getRun } from "@/pipeline/run-store";
import { renderPdf } from "@/report/pdf";
import { logLine, newRequestId } from "@/log/logger";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export const maxDuration = 120;

export async function POST(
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

  const record = getRun(runId);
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
  } catch {
    // Renderer crash → generic retryable Problem, never an error page (W4).
    logLine("error", { request_id: requestId, run_id: runId, code: "retryable", duration_ms: Date.now() - startedAt });
    return NextResponse.json(problemBody("retryable"), { status: 503 });
  }
}

export { ProblemError };
