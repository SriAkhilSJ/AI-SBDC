import { describe, expect, it, vi } from "vitest";
import { openRunEventStream, parseSseBlock } from "../../src/v2/SseClient";
import type { RunEvent } from "../../src/v2/contracts";

const CAP = "cap_abcdefghijklmnopqrstuvwxyz0123456789ABCDEFG";
const encoder = new TextEncoder();

function frame(event: Partial<RunEvent> & { sequence: number }, id?: string): string {
  const full = {
    run_id: CAP,
    timestamp: "2026-12-17T00:00:00Z",
    event_type: "research_activity",
    payload: { stage: "planning", summary: "Working" },
    ...event,
  };
  const lines = [`event: ${full.event_type}`, `data: ${JSON.stringify(full)}`];
  if (id !== undefined) lines.unshift(`id: ${id}`);
  return `${lines.join("\n")}\n\n`;
}

function streamResponse(): { response: Response; push: (text: string) => void; close: () => void } {
  let ctrl!: ReadableStreamDefaultController<Uint8Array>;
  const stream = new ReadableStream<Uint8Array>({
    start(c) {
      ctrl = c;
    },
  });
  return {
    response: new Response(stream, { status: 200, headers: { "content-type": "text/event-stream" } }),
    push: (text) => ctrl.enqueue(encoder.encode(text)),
    close: () => ctrl.close(),
  };
}

function wait(ms = 25): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

describe("parseSseBlock", () => {
  it("parses id/event/multiline data and ignores comments", () => {
    const parsed = parseSseBlock(": comment\nid: v1.1.hmac\nevent: plan_ready\ndata: {\"a\":1}\ndata: {\"b\":2}");
    expect(parsed).toEqual({ id: "v1.1.hmac", event: "plan_ready", data: '{"a":1}\n{"b":2}' });
    expect(parseSseBlock(": only comment")).toBeNull();
    expect(parseSseBlock("event: x")).toBeNull();
  });
});

describe("V2 authenticated SSE client", () => {
  it("sends Authorization Bearer only in header, never capability in URL, applies events and closes on terminal", async () => {
    const s = streamResponse();
    const fetchMock = vi.fn().mockResolvedValue(s.response);
    const events: RunEvent[] = [];
    const onError = vi.fn();
    const onClosed = vi.fn();
    const handle = openRunEventStream({
      baseUrl: "/api/v2",
      capability: CAP,
      fetchImpl: fetchMock as unknown as typeof fetch,
      onEvent: (e) => events.push(e),
      onError,
      onClosed,
    });
    await wait(5);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/v2/runs/events");
    expect(String(url)).not.toContain(CAP);
    expect(init.headers.Authorization).toBe(`Bearer ${CAP}`);
    expect(init.headers.accept).toBe("text/event-stream");

    s.push(frame({ sequence: 1, event_type: "planning_started", payload: { lifecycle_state: "planning", history_status: "Planning" } }, "v1.1.hmac"));
    s.push(frame({ sequence: 2, event_type: "run_completed", payload: { outcome: "COMPLETED", lifecycle_state: "completed", history_status: "Completed" } }, "v1.2.hmac"));
    await wait(10);
    expect(events.map((e) => e.sequence)).toEqual([1, 2]);
    expect(handle.status().lastSequence).toBe(2);
    expect(handle.status().cursor).toBe("v1.2.hmac");
    expect(handle.status().closed).toBe(true);
    expect(onClosed).toHaveBeenCalledTimes(1);
    expect(onError).not.toHaveBeenCalled();
  });

  it("ignores duplicate sequence numbers from replay", async () => {
    const s = streamResponse();
    const fetchMock = vi.fn().mockResolvedValue(s.response);
    const events: RunEvent[] = [];
    openRunEventStream({
      capability: CAP,
      fetchImpl: fetchMock as unknown as typeof fetch,
      onEvent: (e) => events.push(e),
    });
    await wait(5);
    s.push(frame({ sequence: 1 }, "v1.1.a"));
    s.push(frame({ sequence: 1 }, "v1.1.a"));
    s.push(frame({ sequence: 2, event_type: "run_stopped", payload: { outcome: "STOPPED_WITH_LIMITATIONS", lifecycle_state: "stopped_with_limitations", history_status: "Stopped with limitations" } }, "v1.2.b"));
    await wait(10);
    expect(events.map((e) => e.sequence)).toEqual([1, 2]);
  });

  it("reconnects from last accepted cursor on a gap and dedupes replay", async () => {
    const first = streamResponse();
    const second = streamResponse();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(first.response)
      .mockResolvedValueOnce(second.response);
    const events: RunEvent[] = [];
    const onReconnecting = vi.fn();
    const handle = openRunEventStream({
      capability: CAP,
      fetchImpl: fetchMock as unknown as typeof fetch,
      reconnectDelayMs: 5,
      onReconnecting,
      onEvent: (e) => events.push(e),
    });
    await wait(5);
    first.push(frame({ sequence: 1 }, "v1.1.hmac"));
    first.push(frame({ sequence: 3 }, "v1.3.hmac")); // gap -> reconnect
    await wait(30);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    const [url2, init2] = fetchMock.mock.calls[1];
    expect(String(url2)).toContain("cursor=v1.1.hmac");
    expect(String(url2)).not.toContain(CAP);
    expect(init2.headers.Authorization).toBe(`Bearer ${CAP}`);
    expect(init2.headers["Last-Event-ID"]).toBe("v1.1.hmac");
    expect(onReconnecting).toHaveBeenCalled();

    second.push(frame({ sequence: 2 }, "v1.2.hmac"));
    second.push(frame({ sequence: 2 }, "v1.2.hmac"));
    second.push(frame({ sequence: 3 }, "v1.3.hmac"));
    second.push(frame({ sequence: 3, event_type: "run_completed", payload: { outcome: "COMPLETED", lifecycle_state: "completed", history_status: "Completed" } }, "v1.4.hmac"));
    await wait(15);
    // seq3 arrived from replay after seq2; terminal frame has sequence 3 duplicate? no, same seq -> ignored, keep stream via close.
    handle.close();
    expect(events.map((e) => e.sequence)).toEqual([1, 2, 3]);
  });

  it("starts replay from an initial opaque cursor and ignores already-seen sequences", async () => {
    const s = streamResponse();
    const fetchMock = vi.fn().mockResolvedValue(s.response);
    const events: RunEvent[] = [];
    openRunEventStream({
      capability: CAP,
      cursor: "v1.2.hmac",
      fetchImpl: fetchMock as unknown as typeof fetch,
      onEvent: (e) => events.push(e),
    });
    await wait(5);
    expect(String(fetchMock.mock.calls[0][0])).toContain("cursor=v1.2.hmac");
    expect(fetchMock.mock.calls[0][1].headers["Last-Event-ID"]).toBe("v1.2.hmac");
    s.push(frame({ sequence: 2 }, "v1.2.hmac"));
    s.push(frame({ sequence: 3 }, "v1.3.hmac"));
    s.push(frame({ sequence: 4, event_type: "run_failed", payload: { outcome: "FAILED", lifecycle_state: "failed", history_status: "Failed" } }, "v1.4.hmac"));
    await wait(10);
    expect(events.map((e) => e.sequence)).toEqual([3, 4]);
  });

  it("auto-reconnects on network error and then surfaces interrupted after max attempts; manual resume works", async () => {
    const final = streamResponse();
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new Error("offline"))
      .mockRejectedValueOnce(new Error("offline"))
      .mockResolvedValueOnce(final.response);
    const events: RunEvent[] = [];
    const onError = vi.fn();
    const handle = openRunEventStream({
      capability: CAP,
      fetchImpl: fetchMock as unknown as typeof fetch,
      reconnectDelayMs: 2,
      maxReconnectAttempts: 1,
      onReconnecting: () => {},
      onError,
      onEvent: (e) => events.push(e),
    });
    await wait(40);
    expect(onError).toHaveBeenCalledWith(
      expect.objectContaining({ code: "interrupted", retryable: true }),
    );
    expect(handle.status().closed).toBe(false);
    handle.resume();
    await wait(20);
    final.push(frame({ sequence: 1 }, "v1.1.hmac"));
    final.push(frame({ sequence: 2, event_type: "run_completed", payload: { outcome: "COMPLETED", lifecycle_state: "completed", history_status: "Completed" } }, "v1.2.hmac"));
    await wait(15);
    expect(events.map((e) => e.sequence)).toEqual([1, 2]);
    expect(handle.status().closed).toBe(true);
  });

  it("retries 500 stream open failures but stops on 401 unauthorized", async () => {
    const retry = streamResponse();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response("fail", { status: 500 }))
      .mockResolvedValueOnce(retry.response);
    const events: RunEvent[] = [];
    openRunEventStream({
      capability: CAP,
      fetchImpl: fetchMock as unknown as typeof fetch,
      reconnectDelayMs: 2,
      onEvent: (e) => events.push(e),
    });
    await wait(25);
    retry.push(frame({ sequence: 1 }, "v1.1.hmac"));
    await wait(10);
    expect(events).toHaveLength(1);

    const unauth = streamResponse();
    const fetchMock2 = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ error: { code: "unauthorized_run", message: "No access.", retryable: false } }),
          { status: 401, headers: { "content-type": "application/json" } },
        ),
      )
      .mockResolvedValue(unauth.response);
    const onError = vi.fn();
    openRunEventStream({
      capability: CAP,
      fetchImpl: fetchMock2 as unknown as typeof fetch,
      reconnectDelayMs: 2,
      onError,
      onEvent: () => {},
    });
    await wait(20);
    expect(fetchMock2).toHaveBeenCalledTimes(1);
    expect(onError).toHaveBeenCalledWith(expect.objectContaining({ code: "unauthorized_run" }));
  });

  it("rejects malformed frames and foreign run events without applying them", async () => {
    const bad = streamResponse();
    const fetchBad = vi.fn().mockResolvedValue(bad.response);
    const onError = vi.fn();
    const onEvent = vi.fn();
    const h1 = openRunEventStream({
      capability: CAP,
      fetchImpl: fetchBad as unknown as typeof fetch,
      onError,
      onEvent,
    });
    await wait(5);
    bad.push("event: research_activity\ndata: not-json\n\n");
    await wait(10);
    expect(onError).toHaveBeenCalledWith(expect.objectContaining({ code: "internal_error" }));
    expect(onEvent).not.toHaveBeenCalled();
    expect(h1.status().closed).toBe(true);

    const foreign = streamResponse();
    const fetchForeign = vi.fn().mockResolvedValue(foreign.response);
    const onError2 = vi.fn();
    openRunEventStream({
      capability: CAP,
      fetchImpl: fetchForeign as unknown as typeof fetch,
      onError: onError2,
      onEvent,
    });
    await wait(5);
    foreign.push(frame({ run_id: "other_run_capability", sequence: 1 }));
    await wait(10);
    expect(onError2).toHaveBeenCalledWith(expect.objectContaining({ code: "unauthorized_run" }));
    expect(onEvent).not.toHaveBeenCalled();
  });

  it("rejects schema-invalid known events", async () => {
    const s = streamResponse();
    const fetchMock = vi.fn().mockResolvedValue(s.response);
    const onError = vi.fn();
    openRunEventStream({
      capability: CAP,
      fetchImpl: fetchMock as unknown as typeof fetch,
      onError,
      onEvent: () => {},
    });
    await wait(5);
    s.push(`event: research_activity\ndata: ${JSON.stringify({ run_id: CAP, sequence: 0, event_type: "research_activity", timestamp: "x", payload: {} })}\n\n`);
    await wait(10);
    expect(onError).toHaveBeenCalledWith(expect.objectContaining({ code: "internal_error" }));
  });

  it("createStream handles CRLF frames split across chunks", async () => {
    const s = streamResponse();
    const fetchMock = vi.fn().mockResolvedValue(s.response);
    const events: RunEvent[] = [];
    openRunEventStream({
      capability: CAP,
      fetchImpl: fetchMock as unknown as typeof fetch,
      onEvent: (e) => events.push(e),
    });
    await wait(5);
    const text = frame({ sequence: 1 }).replace(/\n/g, "\r\n");
    s.push(text.slice(0, 20));
    s.push(text.slice(20));
    await wait(10);
    expect(events).toHaveLength(1);
  });
});
