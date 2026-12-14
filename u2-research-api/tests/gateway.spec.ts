import { afterEach, describe, expect, it, vi } from "vitest";
import { callModel, ModelError, MAX_MODEL_RETRIES } from "@/model/gateway";

const MESSAGES = [{ role: "user" as const, content: "hello" }];

function sseResponse(chunks: string[], status = 200): Response {
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      const encoder = new TextEncoder();
      for (const chunk of chunks) controller.enqueue(encoder.encode(chunk));
      controller.close();
    },
  });
  return new Response(stream, { status });
}

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe("ModelGateway (sole key custody, BR5.1–5.4)", () => {
  it("fails unavailable before any provider call when the key is missing", async () => {
    vi.stubEnv("VELONA_API_KEY", "");
    const fetchSpy = vi.fn();
    vi.stubGlobal("fetch", fetchSpy);
    await expect(callModel({ messages: MESSAGES })).rejects.toMatchObject({ failure: "unavailable" });
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("maps 401 to unavailable without retrying", async () => {
    const fetchSpy = vi.fn(async () => new Response("denied", { status: 401 }));
    vi.stubGlobal("fetch", fetchSpy);
    await expect(callModel({ messages: MESSAGES })).rejects.toMatchObject({ failure: "unavailable" });
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  it("retries retryable failures up to the budget, then surfaces retryable", async () => {
    const fetchSpy = vi.fn(async () => new Response("busy", { status: 429 }));
    vi.stubGlobal("fetch", fetchSpy);
    await expect(callModel({ messages: MESSAGES })).rejects.toMatchObject({ failure: "retryable" });
    expect(fetchSpy).toHaveBeenCalledTimes(1 + MAX_MODEL_RETRIES);
  });

  it("recovers within the retry budget (jittered backoff ≤ 3)", async () => {
    const fetchSpy = vi
      .fn()
      .mockResolvedValueOnce(new Response("busy", { status: 503 }))
      .mockResolvedValueOnce(sseResponse(['data: {"choices":[{"delta":{"content":"ok"}}]}\n', "data: [DONE]\n", ""]));
    vi.stubGlobal("fetch", fetchSpy);
    const result = await callModel({ messages: MESSAGES });
    expect(result.text).toBe("ok");
    expect(result.retries).toBe(1);
    expect(fetchSpy).toHaveBeenCalledTimes(2);
  });

  it("accumulates streamed deltas and usage without leaking content into logs", async () => {
    const logSpy = vi.spyOn(console, "log").mockImplementation(() => {});
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        sseResponse([
          'data: {"choices":[{"delta":{"content":"Hel"}}]}\n',
          'data: {"choices":[{"delta":{"content":"lo"}}],"usage":{"prompt_tokens":10,"completion_tokens":5}}\n',
          "data: [DONE]\n",
        ]),
      ),
    );
    const result = await callModel({ messages: MESSAGES });
    expect(result.text).toBe("Hello");
    expect(result.usage).toEqual({ prompt_tokens: 10, completion_tokens: 5 });
    const logged = logSpy.mock.calls.map((c) => String(c[0])).join("\n");
    expect(logged).not.toContain("Hello");
    expect(logged).not.toContain("sk-test-fake-key");
    expect(logged).toContain("model_stream");
  });

  it("attaches the key only to the outbound provider request", async () => {
    let authHeader = "";
    vi.stubGlobal(
      "fetch",
      vi.fn(async (_url: string, init?: RequestInit) => {
        authHeader = String((init?.headers as Record<string, string>)?.authorization ?? "");
        return sseResponse(["data: [DONE]", ""]);
      }),
    );
    await callModel({ messages: MESSAGES });
    expect(authHeader).toBe("Bearer sk-test-fake-key-for-unit-tests");
  });

  it("falls back to the keyless open provider when the primary model fails", async () => {
    vi.stubEnv("VITEST", ""); // enable the fallback provider for this test
    const urls: string[] = [];
    vi.stubEnv("MODEL_FALLBACK_URL", "https://fallback.example/openai");
    const fetchSpy = vi.fn(async (url: string) => {
      urls.push(String(url));
      if (String(url).includes("fallback.example")) {
        return sseResponse(['data: {"choices":[{"delta":{"content":"from-fallback"}}]}\n', "data: [DONE]\n", ""]);
      }
      return new Response("nope", { status: 400 });
    });
    vi.stubGlobal("fetch", fetchSpy);
    const result = await callModel({ messages: MESSAGES });
    expect(result.text).toBe("from-fallback");
    expect(urls.some((u) => u.includes("fallback.example"))).toBe(true);
    vi.stubEnv("VITEST", "true");
  });
});
