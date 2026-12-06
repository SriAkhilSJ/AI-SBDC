/**
 * Unit tests — PDF route glue (attachment naming, validation, body handling).
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { pdfRun as POST, reportPdf } from "@/http/handlers";
import { createRun, resetStore } from "@/pipeline/run-store";
import { SECTOR_CATALOGUE } from "@/feeds/catalogue";

vi.mock("@/report/pdf", () => ({
  renderPdf: vi.fn(async () => new Uint8Array([0x25, 0x50, 0x44, 0x46])),
  buildPdfDocument: vi.fn(),
}));

beforeEach(() => resetStore());

describe("pdf route glue", () => {
  it("names the attachment after the run", async () => {
    const record = createRun("run-z", { text: "t", place: "Mysuru", depth: "short" }, [...SECTOR_CATALOGUE]);
    record.draft = {
      runId: "run-z",
      sector: SECTOR_CATALOGUE[0]!.sector,
      trending: "t",
      problemStatement: "p",
      contacts: [],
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
    const res = await POST(
      new NextRequest("http://localhost/api/runs/run-z/pdf", {
        method: "POST",
        body: JSON.stringify({ depth: "short" }),
        headers: { "content-type": "application/json" },
      }),
      { params: Promise.resolve({ runId: "run-z" }) },
    );
    expect(res.headers.get("content-disposition")).toContain(`sbdc-research-run-z.pdf`);
  });

  it("400s malformed JSON", async () => {
    const res = await POST(
      new NextRequest("http://localhost/api/runs/run-z/pdf", {
        method: "POST",
        body: "{{{",
        headers: { "content-type": "application/json" },
      }),
      { params: Promise.resolve({ runId: "run-z" }) },
    );
    expect(res.status).toBe(400);
  });

  it("stateless POST /api/report/pdf renders from the posted body (ReMVP)", async () => {
    const report = {
      runId: "run-stateless",
      sector: "Protein Snack Brand",
      trending: "t",
      problemStatement: "p",
      contacts: [],
      place: "Whitefield",
      savedAt: new Date().toISOString(),
      economics: {
        capex: "INR 2-10 lakh",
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
        { name: "Trade licence", authority: "Local body" },
      ],
      charts: [
        { id: "c1", title: "Signals", kind: "bar", series: [{ label: "a", value: 1 }, { label: "b", value: 2 }] },
        { id: "c2", title: "Costs", kind: "bar", series: [{ label: "a", value: 1 }, { label: "b", value: 2 }] },
      ],
      nextSteps: ["Talk to 10 customers", "Register Udyam"],
    };
    const sections = [
      { key: "sector-1", title: "Protein Snack Brand — research for Whitefield", content: "Body", citations: ["https://example.com/a"] },
    ];
    const res = await reportPdf(
      new NextRequest("http://localhost/api/report/pdf", {
        method: "POST",
        body: JSON.stringify({ report, sections, depth: "short" }),
        headers: { "content-type": "application/json" },
      }),
    );
    expect(res.status).toBe(200);
    expect(res.headers.get("content-disposition")).toContain("sbdc-research-run-stat.pdf");
    const bytes = new Uint8Array(await res.arrayBuffer());
    expect(Array.from(bytes.slice(0, 4))).toEqual([0x25, 0x50, 0x44, 0x46]);
    // The posted report AND sections reach the renderer — nothing was looked up.
    const { renderPdf } = await import("@/report/pdf");
    expect(vi.mocked(renderPdf)).toHaveBeenCalledWith(
      expect.objectContaining({ runId: "run-stateless", nextSteps: ["Talk to 10 customers", "Register Udyam"] }),
      [expect.objectContaining({ key: "sector-1", content: "Body" })],
      "short",
    );
  });

  it("stateless /api/report/pdf 400s on a bad body (no report)", async () => {
    const res = await reportPdf(
      new NextRequest("http://localhost/api/report/pdf", {
        method: "POST",
        body: JSON.stringify({ sections: [], depth: "short" }),
        headers: { "content-type": "application/json" },
      }),
    );
    expect(res.status).toBe(400);
  });
});
