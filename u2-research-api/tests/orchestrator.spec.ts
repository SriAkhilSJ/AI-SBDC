import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { emitError, runPipeline } from "@/pipeline/orchestrator";
import { createRun, getRun, resetStore, type RunRecord } from "@/pipeline/run-store";
import { SECTOR_CATALOGUE } from "@/feeds/catalogue";
import { ModelError } from "@/model/gateway";

vi.mock("@/feeds/client", () => ({
  FEED_TIMEOUT_MS: 5000,
  collectSectorFeeds: vi.fn(async (shortlist: Array<{ sector: string }>) =>
    shortlist.map((spec) => ({
      sector: spec.sector,
      results: [{ url: "https://example.test", ok: true, payload: "snippet", error: "none" }],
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
    callModel: vi.fn(async () => ({ text: "A solid analysis.", usage: { prompt_tokens: 1, completion_tokens: 1 }, retries: 0 })),
  };
});

const { callModel } = await import("@/model/gateway");

function newRecord(): RunRecord {
  return createRun(
    "run-1",
    { text: "I want to start something", place: "Mysuru", depth: "short" },
    [...SECTOR_CATALOGUE],
  );
}

beforeEach(() => {
  resetStore();
  vi.mocked(callModel).mockClear();
  vi.mocked(callModel).mockImplementation(async (call: { messages: Array<{ content: string }> }) => ({
    text: call.messages.some((m) => m.content.includes("JSON object"))
      ? JSON.stringify({
          sector: SECTOR_CATALOGUE[0]!.sector,
          trending: "signal",
          problemStatement: "statement",
          contacts: [],
        })
      : "A solid analysis.",
    usage: { prompt_tokens: 1, completion_tokens: 1 },
    retries: 0,
  }));
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("ResearchOrchestrator", () => {
  it("walks progress → sections → complete with monotonic seq", async () => {
    const record = newRecord();
    await runPipeline(record);
    expect(record.state).toBe("complete");
    const seqs = record.events.map((e) => e.seq);
    expect(seqs).toEqual([...seqs].sort((a, b) => a - b));
    expect(seqs[0]).toBe(1);
    expect(record.events[0]!.type).toBe("progress");
    const sections = record.events.filter((e) => e.type === "section");
    expect(sections).toHaveLength(SECTOR_CATALOGUE.length);
    const last = record.events.at(-1)!;
    expect(last.type).toBe("complete");
  });

  it("emits safe-copy progress narration only", async () => {
    const record = newRecord();
    await runPipeline(record);
    const texts = record.events.filter((e) => e.type === "progress").map((e) => (e as { text: string }).text);
    for (const text of texts) {
      expect(text).toMatch(
        /^(framing candidate sectors around your idea|still framing|shortlisted |checking sources for |drafting section |sources slow|putting your recommendation together)/,
      );
    }
  });

  it("completes with a validated report payload (never malformed)", async () => {
    vi.mocked(callModel).mockImplementation(async (call: { messages: Array<{ content: string }> }) => {
      const wantsRecommendation = call.messages.some((m) => m.content.includes("JSON object"));
      return {
        text: wantsRecommendation
          ? JSON.stringify({
              sector: SECTOR_CATALOGUE[0]!.sector,
              trending: "Tiffin subscriptions",
              problemStatement: "Discovery is hard for home food.",
              contacts: [],
            })
          : "Section analysis.",
        usage: { prompt_tokens: 1, completion_tokens: 1 },
        retries: 0,
      };
    });
    const record = newRecord();
    await runPipeline(record);
    expect(record.draft?.runId).toBe("run-1");
    expect(record.draft?.sector).toBe(SECTOR_CATALOGUE[0]!.sector);
    expect(record.draft?.place).toBe("Mysuru");
  });

  it("degrades a ModelError to a resilient template report (never a dead end)", async () => {
    vi.mocked(callModel).mockRejectedValue(new ModelError("unavailable"));
    const record = newRecord();
    await runPipeline(record);
    expect(record.state).toBe("complete");
    expect(record.events.some((e) => e.type === "complete")).toBe(true);
    expect(record.draft?.runId).toBe("run-1");
  });

  it("emitError sets interrupted vs failed states correctly", () => {
    const record = newRecord();
    emitError(record, "interrupted");
    expect(record.state).toBe("interrupted");
    const record2 = createRun("run-2", { text: "x", place: "y", depth: "deep" }, []);
    emitError(record2, "retryable");
    expect(record2.state).toBe("failed");
    expect(getRun("run-2")).toBe(record2);
  });
});
