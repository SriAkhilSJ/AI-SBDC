import { z } from "zod";

/** Place-scoped contact line (entities.md `Contact`). */
export const ContactSchema = z.object({
  name: z.string().min(1, "contact name is required"),
  location: z.string().optional(),
  detail: z.string().optional(),
});

export type Contact = z.infer<typeof ContactSchema>;

/**
 * Report payload emitted on `complete` and persisted by the shell's
 * HistoryStore (entities.md `ReportPayload`). `savedAt` is client-assigned
 * on persist. Empty `contacts` renders the explicit no-contacts text (AC3.2.2).
 */
export const ReportPayloadSchema = z.object({
  runId: z.string().min(1, "runId is required"),
  sector: z.string().min(1, "sector is required"),
  trending: z.string().min(1, "trending signal is required"),
  problemStatement: z.string().min(1).max(4000, "problemStatement must be at most 4000 characters"),
  contacts: z.array(ContactSchema),
  place: z.string().min(1, "place is required"),
  savedAt: z.string().datetime("savedAt must be an ISO timestamp"),
});

export type ReportPayload = z.infer<typeof ReportPayloadSchema>;
