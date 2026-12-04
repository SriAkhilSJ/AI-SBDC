import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { startRun as POST, streamRun as streamGET } from "@/http/handlers";
import { appendEvent, createRun, resetStore, setState, type RunRecord } from "@/pipeline/run-store";
import { SECTOR_CATALOGUE } from "@/feeds/catalogue";

vi.mock("@/pipeline/orchestrator", () => ({
  runPipeline: vi.fn(async () => {}),
  emitError: vi.fn(),
}));

function post(body: unknown, ip = "10.0.0.1"): Promise<Response> {
  const req = new NextRequest("http://localhost/api/runs", {
    method: "POST",
    body: typeof body === "string" ? body : JSON.stringify(body),
    headers: { "content-type": "application/json", "x-forwarded-for": ip },
  });
  return POST(req);
}

beforeEach(() => resetStore());
afterEach(() => vi.clearAllMocks());

describe("route glue (W1/W2 entry points)", () => {
  it("202s a valid start with an AcceptedRun body", async () => {
    const res = await post({ text: "let's brew something", place: "Mysuru", depth: "short" });
    expect(res.status).toBe(202);
    const body = (await res.json()) as { runId: string };
    expect(body.runId).toBeTruthy();
  });

  it("400s malformed JSON with the validation envelope", async () => {
    const res = await post("{not json");
    expect(res.status).toBe(400);
    const body = (await res.json()) as { error: { code: string; retryable: boolean } };
    expect(body.error.code).toBe("validation");
    expect(body.error.retryable).toBe(false);
  });

  it("serves the SSE stream as text/event-stream with seq-ordered replay", async () => {
    const record: RunRecord = createRun("run-s", { text: "t", place: "Mysuru", depth: "short" }, [...SECTOR_CATALOGUE]);
    appendEvent(record, { type: "progress", text: "shortlisting sectors" });
    appendEvent(record, {
      type: "complete",
      report: {
        runId: "run-s",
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
      },
    });
    setState(record, "complete");

    const res = await streamGET(new NextRequest("http://localhost/api/runs/run-s/stream"), {
      params: Promise.resolve({ runId: "run-s" }),
    });
    expect(res.headers.get("content-type")).toContain("text/event-stream");
    const text = await res.text();
    expect(text).toContain('"seq":1');
    expect(text).toContain('"seq":2');
    expect(text).toContain("event: complete");
  });

  it("404s an unknown runId on the stream with a Problem body", async () => {
    const res = await streamGET(new NextRequest("http://localhost/api/runs/nope/stream"), {
      params: Promise.resolve({ runId: "nope" }),
    });
    expect(res.status).toBe(404);
    const body = (await res.json()) as { error: { code: string } };
    expect(body.error.code).toBe("validation");
  });
});
