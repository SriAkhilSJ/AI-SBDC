import { z } from "zod";

/**
 * POST /api/runs request body (contract-summary OpenAPI, entities.md).
 * - `text`: raw idea text, emoji/unicode-safe; presence and length enforced
 *   here (≤ 4000), non-whitespace-after-trim also enforced (whole-request
 *   reject with `400 validation`).
 * - `place`: resolved by the client from the user's words — never defaulted
 *   server-side (US1.2).
 * - `depth`: required by the OpenAPI contract; the shell applies its UI
 *   default (`short`) before calling (entities.md default is the UI's).
 */
export const StartRunRequestSchema = z.object({
  text: z
    .string()
    .max(4000, "text must be at most 4000 characters")
    .refine((v) => v.trim().length > 0, "text must contain non-whitespace"),
  place: z.string().min(1, "place is required"),
  depth: z.enum(["short", "deep"]),
});

export type StartRunRequest = z.infer<typeof StartRunRequestSchema>;

/** 202 response body: acceptance of the run; stream events follow (US1.1). */
export const AcceptedRunSchema = z.object({
  runId: z.string().min(1, "runId is required"),
});

export type AcceptedRun = z.infer<typeof AcceptedRunSchema>;
