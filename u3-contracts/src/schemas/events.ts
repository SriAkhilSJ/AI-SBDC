import { z } from "zod";
import { ProblemEnvelopeSchema } from "./problem";
import { ReportPayloadSchema } from "./report";

/** Section content cap in bytes (confirmed 32 KB; see code-summary Note B). */
export const SECTION_CONTENT_MAX_BYTES = 32768;

const utf8ByteLength = (value: string): number => new TextEncoder().encode(value).length;

/**
 * One streamed result section (entities.md `Section`).
 * `continuation: more` means another section event with the same `key` follows.
 */
export const SectionSchema = z.object({
  key: z.string().min(1, "section key is required"),
  title: z.string().min(1).max(200, "title must be at most 200 characters"),
  content: z
    .string()
    .refine(
      (v) => utf8ByteLength(v) <= SECTION_CONTENT_MAX_BYTES,
      `content must be at most ${SECTION_CONTENT_MAX_BYTES} bytes (32 KB)`,
    ),
  partial: z.boolean().optional(),
  continuation: z.enum(["none", "more"]).optional(),
  /** Source URLs actually used for this section (FR8, re-baseline R2). */
  citations: z.array(z.string().url().max(500)).max(12).optional(),
});

export type Section = z.infer<typeof SectionSchema>;

const seqSchema = z.number().int().min(1, "seq starts at 1");

/**
 * SSE run event (entities.md `RunEvent`, contract-summary AsyncAPI).
 * Discriminated on `type`; payloads attach only to their variant.
 */
export const RunEventSchema = z.discriminatedUnion("type", [
  z.object({
    type: z.literal("progress"),
    seq: seqSchema,
    text: z.string().max(500, "progress text must be at most 500 characters"),
  }),
  z.object({
    type: z.literal("delta"),
    seq: seqSchema,
    key: z.string().min(1).max(120),
    title: z.string().min(1).max(200),
    text: z.string().max(2000, "delta text must be at most 2000 characters"),
  }),
  z.object({
    type: z.literal("section"),
    seq: seqSchema,
    section: SectionSchema,
  }),
  z.object({
    type: z.literal("partial"),
    seq: seqSchema,
    section: SectionSchema,
  }),
  z.object({
    type: z.literal("complete"),
    seq: seqSchema,
    report: ReportPayloadSchema,
  }),
  z.object({
    type: z.literal("error"),
    seq: seqSchema,
    error: ProblemEnvelopeSchema,
  }),
]);

export type RunEvent = z.infer<typeof RunEventSchema>;

/** The SSE event names, in stream order of meaning. */
export const SSE_EVENT_TYPES = ["progress", "delta", "section", "partial", "complete", "error"] as const;
