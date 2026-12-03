/**
 * Integration stub — the full pipeline through the SSE route over mocked
 * external boundaries (keyed integration: gateway + feeds are the only I/O).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { GET as streamGET } from "../../app/api/runs/[runId]/stream/route";
import { runPipeline } from "@/pipeline/orchestrator";
import { createRun, resetStore } from "@/pipeline/run-store";
import { SECTOR_CATALOGUE } from "@/feeds/catalogue";

vi.mock("@/feeds/client", () => ({
  FEED_TIMEOUT_MS: 5000,
  collectSectorFeeds: vi.fn(async (shortlist: Array<{ sector: string }>) =>
    shortlist.map((spec) => ({
      sector: spec.sector,
      results: [{ url: "u", ok: true, payload: "demand snippet", error: "none" }],
      allFailed: false,
    })),
  ),
  buildFeedUrl: vi.fn(),
  parseFeedTitles: vi.fn(() => []),
}));
vi.mock("@/model/gateway", async (importOriginal) => {
  const original = await importOriginal<typeof import("@/model/gateway")>();
  return {
    ...original,
    callModel: vi.fn(async (call: { messages: Array<{ content: string }> }) => ({
      text: call.messages.some((m) => m.content.includes("JSON object"))
        ? JSON.stringify({
            sector: SECTOR_CATALOGUE[0]!.sector,
            trending: "signal",
            problemStatement: "statement",
            contacts: [],
          })
        : "Analysis text.",
      usage: { prompt_tokens: 1, completion_tokens: 1 },
      retries: 0,
    })),
  };
});

beforeEach(() => resetStore());
afterEach(() => vi.clearAllMocks());

describe("integration: run pipeline → SSE stream", () => {
  it("streams every event seq-ordered and ends with complete", async () => {
    const record = createRun("run-i", { text: "idea", place: "Mysuru", depth: "short" }, [...SECTOR_CATALOGUE]);
    const pipeline = runPipeline(record);
    const res = await streamGET(new NextRequest("http://localhost/api/runs/run-i/stream"), {
      params: Promise.resolve({ runId: "run-i" }),
    });
    await pipeline;
    const text = await res.text();
    expect(text).toContain("event: progress");
    expect(text).toContain("event: section");
    expect(text).toContain("event: complete");
    const seqs = [...text.matchAll(/"seq":(\d+)/g)].map((m) => Number(m[1]));
    expect(seqs).toEqual([...seqs].sort((a, b) => a - b));
  });
});
