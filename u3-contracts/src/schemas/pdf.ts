import { z } from "zod";

/** POST /api/runs/{runId}/pdf request body (contract-summary OpenAPI). */
export const PdfRequestSchema = z.object({
  depth: z.enum(["short", "deep"]),
});

export type PdfRequest = z.infer<typeof PdfRequestSchema>;

/**
 * The PDF response is raw bytes with this content type — no share link is
 * produced (contract-summary: "no share link produced", US4.2).
 */
export const PDF_CONTENT_TYPE = "application/pdf";
