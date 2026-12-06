import { z } from "zod";

/** Place-scoped contact line (entities.md `Contact`). */
export const ContactSchema = z.object({
  name: z.string().min(1, "contact name is required"),
  location: z.string().optional(),
  detail: z.string().optional(),
});

export type Contact = z.infer<typeof ContactSchema>;

/**
 * Unit-economics band (re-baseline R2, FR6). Values are CURATED BENCHMARK
 * RANGES from the sector templates — never model-invented numbers. `note`
 * must label them as such (AC6.1.1).
 */
export const EconomicsBandSchema = z.object({
  capex: z.string().min(1).max(120),
  monthlyCost: z.string().min(1).max(120),
  margin: z.string().min(1).max(120),
  breakEven: z.string().min(1).max(200),
  note: z.string().min(1).max(200),
  costStructure: z
    .array(z.object({ label: z.string().min(1).max(60), pct: z.number().min(0).max(100) }))
    .min(2, "cost structure needs at least two buckets"),
});

export type EconomicsBand = z.infer<typeof EconomicsBandSchema>;

/** Regulatory checklist item (re-baseline R2, FR7). */
export const RegulationItemSchema = z.object({
  name: z.string().min(1).max(160),
  authority: z.string().min(1).max(160),
  note: z.string().max(200).optional(),
});

export type RegulationItem = z.infer<typeof RegulationItemSchema>;

/** Chart data for the report's rendered figures (FR4 "graphs", re-baseline R3). */
export const ChartSeriesSchema = z.object({
  id: z.string().min(1).max(60),
  title: z.string().min(1).max(160),
  kind: z.literal("bar"),
  unit: z.string().max(40).optional(),
  series: z
    .array(z.object({ label: z.string().min(1).max(60), value: z.number().min(0) }))
    .min(2, "a chart needs at least two bars"),
});

export type ChartSeries = z.infer<typeof ChartSeriesSchema>;

/**
 * Report payload emitted on `complete` and persisted by the shell's
 * HistoryStore (entities.md `ReportPayload`). `savedAt` is client-assigned
 * on persist. Empty `contacts` renders the explicit no-contacts text (AC3.2.2).
 * `economics`/`regulation`/`charts` are required (re-baseline R2, FR6/FR7/FR4).
 */
export const ReportPayloadSchema = z.object({
  runId: z.string().min(1, "runId is required"),
  sector: z.string().min(1, "sector is required"),
  trending: z.string().min(1, "trending signal is required"),
  problemStatement: z.string().min(1).max(4000, "problemStatement must be at most 4000 characters"),
  contacts: z.array(ContactSchema),
  place: z.string().min(1, "place is required"),
  savedAt: z.string().datetime("savedAt must be an ISO timestamp"),
  economics: EconomicsBandSchema,
  regulation: z.array(RegulationItemSchema).min(3, "checklist needs at least three items (AC6.2.1)"),
  charts: z.array(ChartSeriesSchema).min(2, "the report carries at least two charts (FR4)"),
  /**
   * Advisor checklist (ReMVP 2026-12-06): 3-6 concrete next steps for THIS
   * idea and place, model-written. Optional so pre-ReMVP stored reports still
   * validate; the shell renders the card only when present.
   */
  nextSteps: z.array(z.string().min(1).max(200)).max(6).optional(),
});

export type ReportPayload = z.infer<typeof ReportPayloadSchema>;
