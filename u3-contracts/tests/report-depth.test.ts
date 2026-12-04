/**
 * Re-baseline R2/R6 — the depth contract: economics + regulation + charts are
 * REQUIRED in every ReportPayload, and their shapes enforce honesty labels.
 */
import { describe, expect, it } from "vitest";
import {
  EconomicsBandSchema,
  ChartSeriesSchema,
  ReportPayloadSchema,
  RegulationItemSchema,
} from "../src/schemas/report";

const economics = {
  capex: "INR 2-5 lakh",
  monthlyCost: "INR 1-2 lakh",
  margin: "20-30%",
  breakEven: "12 months",
  note: "Curated benchmark ranges (India MSME) - verify locally before planning.",
  costStructure: [
    { label: "Inputs", pct: 60 },
    { label: "Labour", pct: 40 },
  ],
};

const regulation = [
  { name: "Udyam MSME registration", authority: "Ministry of MSME" },
  { name: "GST registration", authority: "CBIC" },
  { name: "Trade licence", authority: "Local municipal body" },
];

const charts = [
  {
    id: "chart-signals",
    title: "Research signals collected per sector (source items)",
    kind: "bar" as const,
    series: [
      { label: "Alpha", value: 2 },
      { label: "Beta", value: 1 },
    ],
  },
  {
    id: "chart-cost",
    title: "Typical cost structure",
    kind: "bar" as const,
    series: [
      { label: "Inputs", value: 60 },
      { label: "Labour", value: 40 },
    ],
  },
];

function baseReport() {
  return {
    runId: "run-1",
    sector: "Home-style food service",
    trending: "Rising demand",
    problemStatement: "Busy professionals lack affordable meals.",
    contacts: [],
    place: "Mysuru",
    savedAt: "2026-12-04T10:00:00.000Z",
  };
}

describe("ReportPayload depth blocks (re-baseline R2)", () => {
  it("requires economics, regulation (>=3) and charts (>=2)", () => {
    const bare = ReportPayloadSchema.safeParse(baseReport());
    expect(bare.success).toBe(false);
    const full = ReportPayloadSchema.safeParse({ ...baseReport(), economics, regulation, charts });
    expect(full.success).toBe(true);
  });

  it("rejects a regulation checklist below three items (AC6.2.1)", () => {
    const parsed = ReportPayloadSchema.safeParse({
      ...baseReport(),
      economics,
      regulation: regulation.slice(0, 2),
      charts,
    });
    expect(parsed.success).toBe(false);
  });

  it("rejects a report with fewer than two charts (FR4)", () => {
    const parsed = ReportPayloadSchema.safeParse({
      ...baseReport(),
      economics,
      regulation,
      charts: charts.slice(0, 1),
    });
    expect(parsed.success).toBe(false);
  });

  it("economics bands carry at least two cost buckets (FR6)", () => {
    const bad = EconomicsBandSchema.safeParse({ ...economics, costStructure: [{ label: "All", pct: 100 }] });
    expect(bad.success).toBe(false);
    expect(EconomicsBandSchema.safeParse(economics).success).toBe(true);
  });

  it("chart series need at least two bars and non-negative values", () => {
    const bad = ChartSeriesSchema.safeParse({ ...charts[0], series: [{ label: "Only", value: 1 }] });
    expect(bad.success).toBe(false);
    const negative = ChartSeriesSchema.safeParse({
      ...charts[0],
      series: [
        { label: "A", value: -1 },
        { label: "B", value: 2 },
      ],
    });
    expect(negative.success).toBe(false);
    expect(ChartSeriesSchema.safeParse(charts[0]).success).toBe(true);
    expect(RegulationItemSchema.safeParse(regulation[0]).success).toBe(true);
  });
});
