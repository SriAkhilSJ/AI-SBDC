// PdfClient: POST PdfRequest → bytes → browser save + announcement (FD W4).
// Pending state is applied synchronously by the caller before this runs (NFR1.4).
import { PDF_CONTENT_TYPE, type ProblemCode, type PdfRequest } from "./contracts";
import { codeFromStatus } from "./DegradationRouter";

export type PdfOutcome =
  | { ok: true; filename: string }
  | { ok: false; code: ProblemCode };

export async function downloadPdf(runId: string, depth: PdfRequest["depth"]): Promise<PdfOutcome> {
  let response: Response;
  try {
    response = await fetch(`/api/runs/${runId}/pdf`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ depth } satisfies PdfRequest),
    });
  } catch {
    return { ok: false, code: "retryable" };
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
  const filename = `sbdc-report-${runId}.pdf`;
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
  return { ok: true, filename };
}
