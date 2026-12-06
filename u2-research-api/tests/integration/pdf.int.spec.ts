/**
 * Integration stub — the real @react-pdf/renderer path: a built report
 * renders to actual PDF bytes (the download boundary).
 */
import { describe, expect, it } from "vitest";
import { renderPdf } from "@/report/pdf";
import type { ReportPayload, Section } from "@/lib/schemas";

const payload: ReportPayload = {
  runId: "run-pdf",
  sector: "Home-style food service",
  trending: "Tiffin subscriptions",
  problemStatement: "Discovery is hard for home-style food.",
  contacts: [{ name: "Tiffinly", location: "Mysuru", detail: "seed" }],
  place: "Mysuru",
  savedAt: new Date().toISOString(),
  economics: {
    capex: "INR 2-5 lakh",
    monthlyCost: "INR 1-2 lakh",
    margin: "20-30%",
    breakEven: "12 months",
    note: "Curated benchmark ranges (India MSME) - verify locally before planning.",
    costStructure: [
      { label: "Inputs", pct: 60 },
      { label: "Labour", pct: 40 },
    ],
  },
  regulation: [
    { name: "Udyam MSME registration", authority: "Ministry of MSME" },
    { name: "GST registration", authority: "CBIC" },
    { name: "Trade licence", authority: "Local municipal body" },
  ],
  charts: [
    {
      id: "chart-signals",
      title: "Research signals collected per sector (source items)",
      kind: "bar",
      series: [
        { label: "Alpha", value: 2 },
        { label: "Beta", value: 1 },
      ],
    },
    {
      id: "chart-cost",
      title: "Typical cost structure",
      kind: "bar",
      series: [
        { label: "Inputs", value: 60 },
        { label: "Labour", value: 40 },
      ],
    },
  ],
};

const sections: Section[] = [
  { key: "sector-1", title: "Home-style food service", content: "Demand looks steady.", partial: true, continuation: "none" },
];

describe("integration: report → PDF bytes", () => {
  it("renders real application/pdf bytes", async () => {
    const bytes = await renderPdf(payload, sections, "deep");
    expect(bytes.byteLength).toBeGreaterThan(100);
    expect(String.fromCharCode(...bytes.slice(0, 5))).toBe("%PDF-");
  }, 30_000);
});
