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
