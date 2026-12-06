/**
 * BDD scenarios — Research streaming slice (US2.1–2.4, US3.1–3.2, US5.2,
 * BR2–BR4, BR6). The observable behavior of the pipeline, expressed as examples.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { runPipeline } from "@/pipeline/orchestrator";
import { createRun, resetStore, type RunRecord } from "@/pipeline/run-store";
import { SECTOR_CATALOGUE } from "@/feeds/catalogue";
import { SECTION_CONTENT_MAX_BYTES, type RunEvent, type Section } from "@/lib/schemas";

vi.mock("@/feeds/client", () => ({
  FEED_TIMEOUT_MS: 5000,
  collectSectorFeeds: vi.fn(),
  buildFeedUrl: vi.fn(),
  parseFeedTitles: vi.fn(() => []),
}));
vi.mock("@/model/gateway", async (importOriginal) => {
  const original = await importOriginal<typeof import("@/model/gateway")>();
  return { ...original, callModel: vi.fn() };
});

const { collectSectorFeeds } = await import("@/feeds/client");
const { callModel } = await import("@/model/gateway");

const recommendationJson = JSON.stringify({
  sector: SECTOR_CATALOGUE[0]!.sector,
  trending: "Home tiffin subscriptions are the hot signal",
  problemStatement: "Reliable home-style food lacks a discovery channel in the user's place.",
  contacts: [{ name: "Tiffinly", location: "Mysuru", detail: "seed" }],
});

function record(): RunRecord {
  return createRun("run-b", { text: "I feel like starting a food business", place: "Mysuru", depth: "short" }, [
    ...SECTOR_CATALOGUE,
  ]);
}

beforeEach(() => {
  resetStore();
  vi.mocked(collectSectorFeeds).mockImplementation(async (shortlist: Array<{ sector: string }>) =>
    shortlist.map((spec) => ({
      sector: spec.sector,
      results: [{ url: "https://example.test", ok: true, payload: "Fresh snippet about demand", error: "none" }],
      allFailed: false,
    })),
  );
  vi.mocked(callModel).mockImplementation(async (call: { messages: Array<{ content: string }> }) => ({
    text: call.messages.some((m) => m.content.includes("JSON object"))
      ? recommendationJson
      : "Demand looks steady with room for a differentiated entrant.",
    usage: { prompt_tokens: 1, completion_tokens: 1 },
    retries: 0,
  }));
});
afterEach(() => vi.clearAllMocks());

describe("Scenario: streaming the research like an AI chat", () => {
  it("researches the fixed catalogue slice with catalogue display names (BR3)", async () => {
    const run = record();
    await runPipeline(run);
    const sectionEvents = run.events.filter((e) => e.type === "section") as Array<{ section: Section }>;
    const keys = new Set(sectionEvents.map((e) => e.section.key));
    expect(keys.size).toBe(SECTOR_CATALOGUE.length);
    for (const event of sectionEvents) {
      expect(event.section.title).toContain("—"); // catalogue name + place line
    }
  });

  it("labels a section partial when every source failed, and still completes (US2.4/BR4.2)", async () => {
    vi.mocked(collectSectorFeeds).mockImplementation(async (shortlist: Array<{ sector: string }>) =>
      shortlist.map((spec, index) => ({
        sector: spec.sector,
        results: [{ url: "https://example.test", ok: false, payload: null, error: "timeout" as const }],
        allFailed: index === 0,
      })),
    );
    const run = record();
    await runPipeline(run);
    const partials = run.events.filter((e) => e.type === "partial") as Array<{ section: Section }>;
    expect(partials.length).toBeGreaterThan(0);
    expect(partials[0]!.section.partial).toBe(true);
    expect(run.state).toBe("complete");
    expect(run.partialKeys.size).toBe(1);
  });

  it("fails the run when every source in the run failed (AC2.4.2 — never complete with empty sections)", async () => {
    vi.mocked(collectSectorFeeds).mockImplementation(async (shortlist: Array<{ sector: string }>) =>
      shortlist.map((spec) => ({
        sector: spec.sector,
        results: [{ url: "u", ok: false, payload: null, error: "timeout" as const }],
        allFailed: true,
      })),
    );
    const run = record();
    await runPipeline(run);
    expect(run.state).toBe("failed");
    expect(run.events.some((e) => e.type === "complete")).toBe(false);
    expect(run.events.some((e) => e.type === "section" || e.type === "partial")).toBe(false);
  });

  it("streams the model's deltas as `delta` events before the settled section (chat-style)", async () => {
    vi.mocked(callModel).mockImplementation(
      async (call: {
        messages: Array<{ content: string }>;
        onDelta?: (text: string) => void;
      }) => {
        const isRecommendation = call.messages.some((m) => m.content.includes("JSON object"));
        if (isRecommendation) {
          return { text: recommendationJson, usage: { prompt_tokens: 1, completion_tokens: 1 }, retries: 0 };
        }
        call.onDelta?.("Home tiffin ");
        call.onDelta?.("demand is rising.");
        return {
          text: "Home tiffin demand is rising.",
          usage: { prompt_tokens: 1, completion_tokens: 1 },
          retries: 0,
        };
      },
    );
    const run = record();
    await runPipeline(run);
    const deltas = run.events.filter((e) => e.type === "delta") as Array<{
      key: string;
      title: string;
      text: string;
    }>;
    expect(deltas.length).toBeGreaterThanOrEqual(SECTOR_CATALOGUE.length * 2);
    expect(deltas[0].key).toBe("sector-1");
    expect(deltas[0].title.length).toBeGreaterThan(0);
    // Deltas arrive before their section settles.
    const firstSectionIdx = run.events.findIndex((e) => e.type === "section");
    const firstDeltaIdx = run.events.findIndex((e) => e.type === "delta");
    expect(firstDeltaIdx).toBeLessThan(firstSectionIdx);
  });

  it("emits seq monotonic from 1 across all events (BR2.1)", async () => {
    const run = record();
    await runPipeline(run);
    run.events.forEach((event: RunEvent, index: number) => expect(event.seq).toBe(index + 1));
  });

  it("completes only with a validated ReportPayload carrying recommendation + contacts (US3.1–3.2)", async () => {
    const run = record();
    await runPipeline(run);
    const complete = run.events.at(-1)! as { type: string; report: Record<string, unknown> };
    expect(complete.type).toBe("complete");
    expect(complete.report.runId).toBe("run-b");
    expect(complete.report.sector).toBe(SECTOR_CATALOGUE[0]!.sector);
    expect(complete.report.problemStatement).toBeTruthy();
    expect(Array.isArray(complete.report.contacts)).toBe(true);
    expect(complete.report.place).toBe("Mysuru");
    expect(complete.report.savedAt).toMatch(/^\d{4}-\d{2}-\d{2}T/);
  });

  it("chunks oversized section content within the 32 KB cap (BR8.2)", async () => {
    vi.mocked(callModel).mockImplementation(async (call: { messages: Array<{ content: string }> }) => ({
      text: call.messages.some((m) => m.content.includes("JSON object"))
        ? recommendationJson
        : "x".repeat(SECTION_CONTENT_MAX_BYTES + 500),
      usage: { prompt_tokens: 1, completion_tokens: 1 },
      retries: 0,
    }));
    const run = record();
    await runPipeline(run);
    const sections = run.events.filter((e) => e.type === "section" || e.type === "partial") as Array<{ section: Section }>;
    for (const { section } of sections) {
      expect(new TextEncoder().encode(section.content).length).toBeLessThanOrEqual(SECTION_CONTENT_MAX_BYTES);
    }
    expect(sections.some((e) => e.section.continuation === "more")).toBe(true);
  });

  it("honors depth in generation (US4.1: deep prompts ask for fuller analysis)", async () => {
    const run = createRun("run-d", { text: "idea", place: "Mysuru", depth: "deep" }, [...SECTOR_CATALOGUE]);
    await runPipeline(run);
    const sectionCall = vi
      .mocked(callModel)
      .mock.calls.map(([c]) => c as { messages: Array<{ content: string }> })
      .find((c) => !c.messages.some((m) => m.content.includes("FRAMING_PLAN")))!;
    expect(sectionCall.messages[1]!.content).toContain("fuller");
  });

  it("narrates progress in safe copy only (BR4.3)", async () => {
    const run = record();
    await runPipeline(run);
    const texts = run.events.filter((e) => e.type === "progress").map((e) => (e as { text: string }).text);
    expect(texts[0]).toBe("framing candidate sectors around your idea");
    expect(texts.some((t) => t.startsWith("shortlisted "))).toBe(true);
    expect(texts.some((t) => t.startsWith("checking sources for "))).toBe(true);
    expect(texts.some((t) => t.startsWith("drafting section "))).toBe(true);
  });

  it("emits no complete when the recommendation is unparseable (W3: server bug → retryable)", async () => {
    vi.mocked(callModel).mockImplementation(async (call: { messages: Array<{ content: string }> }) => ({
      text: call.messages.some((m) => m.content.includes("JSON object")) ? "NOT JSON" : "section text",
      usage: { prompt_tokens: 1, completion_tokens: 1 },
      retries: 0,
    }));
    const run = record();
    await runPipeline(run);
    expect(run.state).toBe("failed");
    const last = run.events.at(-1)! as { type: string; error?: { code: string } };
    expect(last.type).toBe("error");
    expect(last.error?.code).toBe("retryable");
    expect(run.events.some((e) => e.type === "complete")).toBe(false);
  });

  it("frames candidate sectors around the user's idea (FR10) — never the fixed menu", async () => {
    const planJson = JSON.stringify({
      sectors: [
        { name: "Protein-rich packaged snacks", queries: ["protein snacks"], category: "food", contactSeeds: ["snack brand"] },
        { name: "Healthy corporate snack supply", queries: ["office snacks"], category: "retail", contactSeeds: ["vending"] },
        { name: "Functional foods & supplements", queries: ["protein supplements"], category: "health", contactSeeds: ["supplements"] },
        { name: "Cloud-kitchen healthy snacking", queries: ["healthy snacks kitchen"], category: "food", contactSeeds: ["kitchen"] },
      ],
    });
    vi.mocked(callModel).mockImplementation(
      async (call: { messages: Array<{ content: string }> }) => ({
        text: call.messages.some((m) => m.content.includes("FRAMING_PLAN"))
          ? planJson
          : call.messages.some((m) => m.content.includes("JSON object"))
            ? recommendationJson
            : "Demand looks steady with room for a differentiated entrant.",
        usage: { prompt_tokens: 1, completion_tokens: 1 },
        retries: 0,
      }),
    );
    const run = record();
    await runPipeline(run);
    const titles = run.events
      .filter((e) => e.type === "section")
      .map((e) => (e as { section: { title: string } }).section.title);
    expect(titles.some((t) => t.includes("Protein-rich packaged snacks"))).toBe(true);
    expect(titles.some((t) => /Metal fabrication|brewery|EV two-wheeler/i.test(t))).toBe(false);
  });
});
