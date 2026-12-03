import { z } from "zod";

/** The four legal envelope codes (contract-summary error table). */
export const PROBLEM_CODES = ["validation", "unavailable", "retryable", "interrupted"] as const;
export type ProblemCode = (typeof PROBLEM_CODES)[number];

/** Codes legal on SSE `error` events (`validation` is REST 400 only). */
export const STREAM_ERROR_CODES = ["unavailable", "retryable", "interrupted"] as const;
export type StreamErrorCode = (typeof STREAM_ERROR_CODES)[number];

/**
 * Markers a user-facing `message` must never contain (US6.3, NFR3.1):
 * key material, the gateway component, env-var names, stack frames.
 */
const FORBIDDEN_MESSAGE_PATTERNS: readonly RegExp[] = [
  /sk-[A-Za-z0-9]{6,}/,
  /modelgateway/i,
  /\b[A-Z][A-Z0-9_]*API_KEY[A-Z0-9_]*\b/,
  /\bat\s+[\w.]+\s+\(/,
];

/**
 * Standard error envelope payload (entities.md `ProblemEnvelope`).
 * Plain language, safe to show the user; never the key or internals.
 */
export const ProblemEnvelopeSchema = z.object({
  code: z.enum(PROBLEM_CODES),
  message: z
    .string()
    .min(1)
    .max(500, "message must be at most 500 characters")
    .refine(
      (v) => !FORBIDDEN_MESSAGE_PATTERNS.some((re) => re.test(v)),
      "message must not contain the key or internal markers",
    ),
  retryable: z.boolean(),
});

export type ProblemEnvelope = z.infer<typeof ProblemEnvelopeSchema>;

/** Wire shape for REST responses: `{ error: { code, message, retryable } }`. */
export function wrapProblem(envelope: ProblemEnvelope): { error: ProblemEnvelope } {
  return { error: envelope };
}
