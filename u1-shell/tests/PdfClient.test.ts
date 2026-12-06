import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { downloadReportPdf, printCaseFile } from "../src/lib/PdfClient";
import type { ReportPayload } from "../src/lib/contracts";

const originalFetch = globalThis.fetch;

const report: ReportPayload = {
  runId: "run-7",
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
  nextSteps: ["Talk to 10 customers"],
};

const sections = [
  { key: "sector-1", title: "Protein Snack Brand — research for Whitefield", content: "Body", citations: ["https://example.com/a"] },
];

beforeEach(() => {
  vi.restoreAllMocks();
});

afterEach(() => {
  globalThis.fetch = originalFetch;
});

describe("PdfClient (stateless ReMVP download)", () => {
  it("POSTs report + sections to /api/report/pdf and saves the returned bytes", async () => {
    // string body: jsdom's Blob lacks .stream() which undici's Response needs
    globalThis.fetch = vi.fn(async () =>
      new Response("%PDF-1.4", {
        status: 200,
        headers: { "content-type": "application/pdf" },
      }),
    ) as unknown as typeof fetch;

    const createObjectURL = vi.fn(() => "blob:mock");
    const revokeObjectURL = vi.fn();
    Object.assign(URL, { createObjectURL, revokeObjectURL });
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});

    const outcome = await downloadReportPdf(report, sections, "deep");
    expect(outcome).toEqual({ ok: true, filename: "sbdc-case-file-run-7.pdf" });
    expect(globalThis.fetch).toHaveBeenCalledWith(
      "/api/report/pdf",
      expect.objectContaining({ method: "POST" }),
    );
    const init = vi.mocked(globalThis.fetch).mock.calls[0]![1] as RequestInit;
    const body = JSON.parse(String(init.body)) as { report: ReportPayload; sections: unknown[]; depth: string };
    expect(body.report.runId).toBe("run-7");
    expect(body.report.nextSteps).toEqual(["Talk to 10 customers"]);
    expect(body.sections).toHaveLength(1);
    expect(body.depth).toBe("deep");
    expect(click).toHaveBeenCalledTimes(1);
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:mock");
  });

  it("maps a 503 Problem envelope to unavailable", async () => {
    globalThis.fetch = vi.fn(async () =>
      Response.json(
        { error: { code: "unavailable", message: "Research is temporarily unavailable.", retryable: true } },
        { status: 503 },
      ),
    ) as unknown as typeof fetch;
    const outcome = await downloadReportPdf(report, sections, "short");
    expect(outcome).toEqual({ ok: false, code: "unavailable" });
  });

  it("maps a network failure to retryable", async () => {
    globalThis.fetch = vi.fn(async () => {
      throw new Error("offline");
    }) as unknown as typeof fetch;
    const outcome = await downloadReportPdf(report, sections, "short");
    expect(outcome).toEqual({ ok: false, code: "retryable" });
  });

  it("rejects a non-PDF response", async () => {
    globalThis.fetch = vi.fn(
      async () => new Response("<html>nope</html>", { status: 200, headers: { "content-type": "text/html" } }),
    ) as unknown as typeof fetch;
    const outcome = await downloadReportPdf(report, sections, "short");
    expect(outcome).toEqual({ ok: false, code: "retryable" });
  });

  it("offers the guaranteed print fallback", () => {
    const print = vi.fn();
    Object.assign(window, { print });
    printCaseFile();
    expect(print).toHaveBeenCalledTimes(1);
  });
});
