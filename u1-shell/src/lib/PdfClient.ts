// PdfClient (ReMVP 2026-12-06): STATELESS download. The browser posts the
// report + streamed sections it already holds from the `complete` event to
// POST /api/report/pdf — the server renders a paper from the body and never
// looks anything up, so the download works across serverless instances and
// after restarts (the old run-map lookup was why mobile downloads hung).
// A slow network gets a hard 150 s abort; failures fall back to printing.
import { PDF_CONTENT_TYPE, type ProblemCode, type ReportPayload, type Section } from "./contracts";
import { codeFromStatus } from "./DegradationRouter";

export type PdfOutcome =
  | { ok: true; filename: string }
  | { ok: false; code: ProblemCode };

type SectionLike = Pick<Section, "key" | "title" | "content"> &
  Partial<Pick<Section, "partial" | "citations">>;

export async function downloadReportPdf(
  report: ReportPayload,
  sections: SectionLike[],
  depth: "short" | "deep",
): Promise<PdfOutcome> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 150_000);
  let response: Response;
  try {
    response = await fetch("/api/report/pdf", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ report, sections, depth }),
      signal: controller.signal,
    });
  } catch {
    return { ok: false, code: "retryable" };
  } finally {
    clearTimeout(timer);
  }

  if (!response.ok) {
    let code: ProblemCode = codeFromStatus(response.status);
    try {
      const body = (await response.json()) as { error?: { code?: ProblemCode } };
      if (body?.error?.code) code = body.error.code;
    } catch {
      /* status-derived code stands */
    }
    return { ok: false, code };
  }

  const type = response.headers.get("content-type") ?? "";
  if (!type.includes(PDF_CONTENT_TYPE)) {
    return { ok: false, code: "retryable" };
  }

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const filename = `sbdc-case-file-${report.runId.slice(0, 8)}.pdf`;
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
  return { ok: true, filename };
}

/** Guaranteed fallback: the browser's own Save-as-PDF (print stylesheet). */
export function printCaseFile(): void {
  window.print();
}
