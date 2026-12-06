/**
 * BDD scenarios — PDF slice (US4.1–4.2, BR6.3, BR7): depth honored, raw bytes,
 * no share link, dead runId → Problem, renderer crash → retryable Problem.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { pdfRun as POST } from "@/http/handlers";
import { createRun, resetStore, type RunRecord } from "@/pipeline/run-store";
import { SECTOR_CATALOGUE } from "@/feeds/catalogue";
import type { ReportPayload } from "@/lib/schemas";

vi.mock("@/report/pdf", () => ({
  renderPdf: vi.fn(async () => new Uint8Array([0x25, 0x50, 0x44, 0x46])), // %PDF
  buildPdfDocument: vi.fn(),
}));

const { renderPdf } = await import("@/report/pdf");

const payload: ReportPayload = {
  runId: "run-p",
  sector: SECTOR_CATALOGUE[0]!.sector,
  trending: "signal",
  problemStatement: "statement",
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

function readyRun(): RunRecord {
  const record = createRun("run-p", { text: "t", place: "Mysuru", depth: "short" }, [...SECTOR_CATALOGUE]);
  record.draft = payload;
  return record;
}

function post(body: unknown, runId = "run-p"): Promise<Response> {
  return POST(
    new NextRequest(`http://localhost/api/runs/${runId}/pdf`, {
      method: "POST",
      body: typeof body === "string" ? body : JSON.stringify(body),
      headers: { "content-type": "application/json" },
    }),
    { params: Promise.resolve({ runId }) },
  );
}

beforeEach(() => {
  resetStore();
  vi.mocked(renderPdf).mockResolvedValue(new Uint8Array([0x25, 0x50, 0x44, 0x46]));
});
afterEach(() => vi.clearAllMocks());

describe("Scenario: downloading the report PDF", () => {
  it("returns raw application/pdf bytes with an attachment name — never a share link", async () => {
    readyRun();
    const res = await post({ depth: "deep" });
    expect(res.status).toBe(200);
    expect(res.headers.get("content-type")).toBe("application/pdf");
    expect(res.headers.get("content-disposition")).toContain("attachment; filename=");
  });

  it("honors the request's own depth (BR7.2: mismatch from the run is allowed)", async () => {
    readyRun(); // run was started at short
    await post({ depth: "deep" });
    expect(vi.mocked(renderPdf)).toHaveBeenCalledWith(payload, [], "deep");
  });

  it("answers a dead runId with a Problem, not HTML", async () => {
    const res = await post({ depth: "short" }, "gone");
    expect(res.status).toBe(404);
    const body = (await res.json()) as { error: { code: string } };
    expect(body.error.code).toBe("validation");
  });

  it("rejects an invalid pdf body with 400 validation", async () => {
    readyRun();
    const res = await post({ depth: "enormous" });
    expect(res.status).toBe(400);
  });

  it("maps a renderer crash to a retryable Problem (never an error page)", async () => {
    readyRun();
    vi.mocked(renderPdf).mockRejectedValue(new Error("renderer exploded: internal/secret details"));
    const res = await post({ depth: "short" });
    expect(res.status).toBe(503);
    const body = (await res.json()) as { error: { code: string; message: string; retryable: boolean } };
    expect(body.error).toMatchObject({ code: "retryable", retryable: true });
    expect(body.error.message).not.toContain("exploded");
  });
});
