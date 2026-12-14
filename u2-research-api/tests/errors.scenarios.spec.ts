/**
 * BDD scenarios — Error mapping & degradation (US6.2–6.3, W5 table, BR5):
 * the fixed envelope table, the no-complete guarantee, and the scrub rule
 * (no key, no internals in any event or log line).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { startRun as POST } from "@/http/handlers";
import { runPipeline } from "@/pipeline/orchestrator";
import { createRun, resetStore, type RunRecord } from "@/pipeline/run-store";
import { SECTOR_CATALOGUE } from "@/feeds/catalogue";
import { ModelError } from "@/model/gateway";

vi.mock("@/feeds/client", () => ({
  FEED_TIMEOUT_MS: 5000,
  collectSectorFeeds: vi.fn(async (shortlist: Array<{ sector: string }>) =>
    shortlist.map((spec) => ({
      sector: spec.sector,
      results: [{ url: "u", ok: true, payload: "s", error: "none" }],
      allFailed: false,
    })),
  ),
  buildFeedUrl: vi.fn(),
  parseFeedTitles: vi.fn(() => []),
}));
vi.mock("@/model/gateway", async (importOriginal) => {
  const original = await importOriginal<typeof import("@/model/gateway")>();
  return { ...original, callModel: vi.fn() };
});

const { callModel } = await import("@/model/gateway");
function record(): RunRecord {
  return createRun("run-e", { text: "idea", place: "Mysuru", depth: "short" }, [...SECTOR_CATALOGUE]);
}

beforeEach(() => {
  resetStore();
  vi.mocked(callModel).mockResolvedValue({ text: "fine", usage: { prompt_tokens: 1, completion_tokens: 1 }, retries: 0 });
});
afterEach(() => {
  vi.clearAllMocks();
  vi.restoreAllMocks();
});

describe("Scenario: every failure surfaces a fixed envelope", () => {
  it("model unavailable → resilient template report completes (never a blank failure)", async () => {
    vi.mocked(callModel).mockRejectedValue(new ModelError("unavailable"));
    const run = record();
    await runPipeline(run);
    const last = run.events.at(-1)! as { type: string; report?: { sector?: string; place?: string } };
    expect(last.type).toBe("complete");
    expect(run.state).toBe("complete");
    expect(last.report?.sector).toBeTruthy();
  });

  it("provider retries exhausted → resilient template report (no dead end)", async () => {
    vi.mocked(callModel).mockRejectedValue(new ModelError("retryable"));
    const run = record();
    await runPipeline(run);
    expect(run.state).toBe("complete");
    expect(run.events.some((e) => e.type === "complete")).toBe(true);
  });

  it("unexpected exceptions never leak internals and still yield a report (NFR4.2)", async () => {
    vi.mocked(callModel).mockRejectedValue(new Error("stack frames at secretFn (/srv/key.ts)"));
    const run = record();
    await runPipeline(run);
    const everything = JSON.stringify(run.events);
    expect(everything).not.toContain("secretFn");
    expect(everything).not.toContain("stack");
    expect(run.events.some((e) => e.type === "complete")).toBe(true);
  });

  it("the resilient fallback always produces a valid complete (BR2.3)", async () => {
    vi.mocked(callModel).mockRejectedValue(new ModelError("unavailable"));
    const run = record();
    await runPipeline(run);
    const complete = run.events.find((e) => e.type === "complete") as
      | { report: { sector: string; place: string; economics: unknown; regulation: unknown[]; charts: unknown[] } }
      | undefined;
    expect(complete).toBeTruthy();
    expect(complete!.report.place).toBe("Mysuru");
    expect(complete!.report.regulation.length).toBeGreaterThanOrEqual(3);
    expect(complete!.report.charts.length).toBeGreaterThanOrEqual(2);
  });

  it("no event or log line ever carries the key (US6.3/BR5.2 scrub)", async () => {
    const logs: string[] = [];
    vi.spyOn(console, "log").mockImplementation((line: unknown) => {
      logs.push(String(line));
    });
    vi.mocked(callModel).mockRejectedValue(new Error("boom"));
    const run = record();
    await runPipeline(run);
    const everything = JSON.stringify(run.events) + logs.join("\n");
    expect(everything).not.toContain("sk-test-fake-key");
    expect(everything).not.toContain("VELONA_API_KEY");
    expect(everything).not.toMatch(/Bearer\s+\S+/);
  });

  it("schema violation → 400 validation with no run created (W5 row 1)", async () => {
    const res = await POST(
      new NextRequest("http://localhost/api/runs", {
        method: "POST",
        body: JSON.stringify({ text: "", place: "", depth: "wrong" }),
        headers: { "content-type": "application/json", "x-forwarded-for": "10.9.9.9" },
      }),
    );
    expect(res.status).toBe(400);
  });

  it("rate cap → 429 retryable:true (W5 row 2)", async () => {
    for (let i = 0; i < 3; i++) {
      await POST(
        new NextRequest("http://localhost/api/runs", {
          method: "POST",
          body: JSON.stringify({ text: "idea", place: "Mysuru", depth: "short" }),
          headers: { "content-type": "application/json", "x-forwarded-for": "10.8.8.8" },
        }),
      );
    }
    const res = await POST(
      new NextRequest("http://localhost/api/runs", {
        method: "POST",
        body: JSON.stringify({ text: "idea", place: "Mysuru", depth: "short" }),
        headers: { "content-type": "application/json", "x-forwarded-for": "10.8.8.8" },
      }),
    );
    expect(res.status).toBe(429);
  });
});
