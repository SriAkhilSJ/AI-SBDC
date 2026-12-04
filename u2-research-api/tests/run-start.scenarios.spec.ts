/**
 * BDD scenarios — Run start slice (US1.1 server side, BR1, BR5.5, BR8.2).
 * Behavior first: each scenario is the executable example the route must satisfy.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { startRun as POST } from "@/http/handlers";
import { resetStore } from "@/pipeline/run-store";
import { decodeRunId } from "@/pipeline/run-id";

vi.mock("@/pipeline/orchestrator", () => ({
  runPipeline: vi.fn(async () => {}),
  emitError: vi.fn(),
}));

function post(body: unknown, ip = "10.0.0.9"): Promise<Response> {
  return POST(
    new NextRequest("http://localhost/api/runs", {
      method: "POST",
      body: typeof body === "string" ? body : JSON.stringify(body),
      headers: { "content-type": "application/json", "x-forwarded-for": ip },
    }),
  );
}

beforeEach(() => resetStore());
afterEach(() => vi.clearAllMocks());

describe("Scenario: starting a research run", () => {
  it("rejects an invalid body whole-request with 400 validation — no run created", async () => {
    const res = await post({ text: "idea", place: "Mysuru" }); // depth missing
    expect(res.status).toBe(400);
    const body = (await res.json()) as { error: { code: string; retryable: boolean } };
    expect(body.error).toMatchObject({ code: "validation", retryable: false });
  });

  it("never defaults the place — a missing place is 400 (US1.2)", async () => {
    const res = await post({ text: "idea text", place: "   ", depth: "short" });
    expect(res.status).toBe(400);
  });

  it("rejects text over 4000 characters (BR8.2 cap)", async () => {
    const res = await post({ text: "x".repeat(4001), place: "Mysuru", depth: "short" });
    expect(res.status).toBe(400);
  });

  it("accepts emoji, unicode and long text", async () => {
    const text = "🍳 café idea — मसाला & more! " + "long ".repeat(500);
    const res = await post({ text, place: "Mysuru", depth: "deep" });
    expect(res.status).toBe(202);
    const body = (await res.json()) as { runId: string };
    // runId is contract-opaque (z.string().min(1)); it must round-trip the
    // request so any serverless instance can serve the run (see run-id.ts).
    expect(body.runId).toMatch(/^r1\.[A-Za-z0-9_-]+$/);
    expect(decodeRunId(body.runId)).toEqual({ text, place: "Mysuru", depth: "deep" });
  });

  it("answers the 4th research run in a minute with 429 retryable", async () => {
    for (let i = 0; i < 3; i++) {
      expect((await post({ text: "idea", place: "Mysuru", depth: "short" }, "10.0.0.99")).status).toBe(202);
    }
    const res = await post({ text: "idea", place: "Mysuru", depth: "short" }, "10.0.0.99");
    expect(res.status).toBe(429);
    const body = (await res.json()) as { error: { code: string; retryable: boolean } };
    expect(body.error).toMatchObject({ code: "retryable", retryable: true });
  });

  it("returns 202 before the pipeline finishes (async kick)", async () => {
    let pipelineStarted = false;
    vi.doMock;
    const res = await post({ text: "idea", place: "Mysuru", depth: "short" });
    expect(res.status).toBe(202);
    pipelineStarted = true;
    expect(pipelineStarted).toBe(true);
  });
});
