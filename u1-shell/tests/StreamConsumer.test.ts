import { describe, expect, it, vi } from "vitest";
import { consumeStream, RECONNECT_SILENCE_MS } from "../src/state/StreamConsumer";
import { SSE_EVENT_TYPES, type RunEvent } from "../src/lib/contracts";

type Handler = (ev: { data: string }) => void;

/**
 * Spec-faithful EventSource double: named events (`event: <type>`) are
 * delivered ONLY to same-name addEventListener handlers. `onmessage` is not
 * part of the surface — mirroring the browser, which never fires it for
 * named events.
 */
class MockEventSource {
  static instances: MockEventSource[] = [];
  listeners = new Map<string, Handler[]>();
  onerror: (() => void) | null = null;
  closed = false;
  constructor(public url: string) {
    MockEventSource.instances.push(this);
  }
  addEventListener(type: string, handler: Handler): void {
    const arr = this.listeners.get(type) ?? [];
    arr.push(handler);
    this.listeners.set(type, arr);
  }
  close(): void {
    this.closed = true;
  }
  /** Deliver a frame under its `event: <payload.type>` name. */
  emit(payload: unknown): void {
    const type = (payload as { type?: string }).type ?? "message";
    for (const h of this.listeners.get(type) ?? []) h({ data: JSON.stringify(payload) });
  }
  /** Deliver raw frame bytes under a specific wire name. */
  deliverRaw(type: string, data: string): void {
    for (const h of this.listeners.get(type) ?? []) h({ data });
  }
  /** Deliver raw bytes under every wire name (malformed frame test). */
  emitRaw(data: string): void {
    for (const handlers of this.listeners.values()) for (const h of handlers) h({ data });
  }
}

beforeEach(() => {
  MockEventSource.instances = [];
});

function setup() {
  const onEvent = vi.fn<(e: RunEvent) => void>();
  const onDisconnect = vi.fn();
  const handle = consumeStream(
    "run-9",
    { onEvent, onDisconnect },
    MockEventSource as unknown as new (url: string) => never,
  );
  const source = MockEventSource.instances[0];
  return { onEvent, onDisconnect, handle, source };
}

describe("StreamConsumer", () => {
  it("subscribes to the contract stream endpoint", () => {
    setup();
    expect(MockEventSource.instances[0].url).toBe("/api/runs/run-9/stream");
  });

  it("registers a listener for EVERY wire event name (onmessage never fires for named events)", () => {
    const { source } = setup();
    expect([...source.listeners.keys()].sort()).toEqual([...SSE_EVENT_TYPES].sort());
  });

  it("dispatches valid events", () => {
    const { onEvent, source } = setup();
    source.emit({ type: "progress", seq: 1, text: "hi" });
    expect(onEvent).toHaveBeenCalledTimes(1);
    expect(onEvent.mock.calls[0][0]).toMatchObject({ type: "progress" });
    expect(source.closed).toBe(false);
  });

  it("ignores unknown event types without closing (NFR4.3)", () => {
    const { onEvent, onDisconnect, source } = setup();
    // Spec layer: an `event: telemetry` frame reaches no listener at all.
    source.emit({ type: "telemetry", seq: 1 });
    // Guard layer: an unknown type inside a delivered frame is dropped.
    source.deliverRaw("progress", JSON.stringify({ type: "telemetry", seq: 1 }));
    expect(onEvent).not.toHaveBeenCalled();
    expect(onDisconnect).not.toHaveBeenCalled();
    expect(source.closed).toBe(false);
  });

  it("malformed known event stops the render via onDisconnect (NFR4.3)", () => {
    const { onEvent, onDisconnect, source } = setup();
    source.emit({ type: "section", seq: 1 }); // missing section payload
    expect(onEvent).not.toHaveBeenCalled();
    expect(onDisconnect).toHaveBeenCalledTimes(1);
    expect(source.closed).toBe(true);
  });

  it("closes on terminal complete — no auto re-open (contract)", () => {
    const { onEvent, source } = setup();
    source.emit({
      type: "complete",
      seq: 2,
      report: {
        runId: "run-9",
        sector: "S",
        trending: "T",
        problemStatement: "P",
        contacts: [],
        place: "X",
        savedAt: "2026-12-03T10:00:00.000Z",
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
    expect(onEvent).toHaveBeenCalledTimes(1);
    expect(source.closed).toBe(true);
    // messages after close are ignored
    source.emit({ type: "progress", seq: 3, text: "late" });
    expect(onEvent).toHaveBeenCalledTimes(1);
  });

  it("a drop does not kill the stream — the EventSource reconnects", () => {
    vi.useFakeTimers();
    const { onDisconnect, onEvent, source } = setup();
    source.onerror?.();
    expect(onDisconnect).not.toHaveBeenCalled();
    expect(source.closed).toBe(false);
    // Replay after reconnect: still alive, no duplicate dispatch for seq 1.
    source.emit({ type: "progress", seq: 1, text: "hi" });
    vi.advanceTimersByTime(RECONNECT_SILENCE_MS * 2);
    expect(onDisconnect).not.toHaveBeenCalled();
    expect(onEvent).toHaveBeenCalledTimes(1);
    vi.useRealTimers();
  });

  it("replayed events after reconnect are deduped by seq (BR2.1)", () => {
    const { onEvent, source } = setup();
    source.emit({ type: "progress", seq: 1, text: "hi" });
    source.onerror?.();
    // Server replays from the start after the reconnect.
    source.emit({ type: "progress", seq: 1, text: "hi" });
    source.emit({ type: "progress", seq: 2, text: "more" });
    expect(onEvent).toHaveBeenCalledTimes(2);
    expect(onEvent.mock.calls[1][0]).toMatchObject({ seq: 2 });
  });

  it("silence beyond the reconnect budget maps to onDisconnect (interrupted)", () => {
    vi.useFakeTimers();
    const { onDisconnect, source } = setup();
    source.onerror?.();
    expect(onDisconnect).not.toHaveBeenCalled();
    vi.advanceTimersByTime(RECONNECT_SILENCE_MS);
    expect(onDisconnect).toHaveBeenCalledTimes(1);
    expect(source.closed).toBe(true);
    vi.useRealTimers();
  });

  it("non-JSON payload disconnects safely", () => {
    const { onEvent, onDisconnect, source } = setup();
    source.emitRaw("{not json");
    expect(onEvent).not.toHaveBeenCalled();
    expect(onDisconnect).toHaveBeenCalledTimes(1);
    expect(source.closed).toBe(true);
  });

  it("resumes by polling when the stream drops and the run is still alive (mobile)", async () => {
    vi.useFakeTimers();
    const onEvent = vi.fn<(e: RunEvent) => void>();
    const onDisconnect = vi.fn();
    const resume = vi.fn(async (_after: number) => ({
      state: "streaming",
      events: [{ type: "progress", seq: 2, text: "more" }],
    }));
    consumeStream(
      "run-9",
      { onEvent, onDisconnect },
      MockEventSource as unknown as new (url: string) => never,
      resume,
    );
    const source = MockEventSource.instances[0];
    source.emit({ type: "progress", seq: 1, text: "hi" });
    source.onerror?.();
    await vi.advanceTimersByTimeAsync(RECONNECT_SILENCE_MS);
    expect(resume).toHaveBeenCalled();
    expect(onEvent).toHaveBeenCalledTimes(2);
    expect(onEvent.mock.calls[1][0]).toMatchObject({ seq: 2 });
    expect(onDisconnect).not.toHaveBeenCalled();
    vi.useRealTimers();
  });

  it("accepts a restarted run when the server resets seq to 1 after a drop", () => {
    const { onEvent, source } = setup();
    source.emit({ type: "progress", seq: 1, text: "a" });
    source.emit({ type: "progress", seq: 2, text: "b" });
    source.emit({ type: "progress", seq: 3, text: "c" });
    expect(onEvent).toHaveBeenCalledTimes(3);
    // New instance restarts the record: seq goes back to 1.
    source.onerror?.();
    source.emit({ type: "progress", seq: 1, text: "a2" });
    source.emit({ type: "progress", seq: 2, text: "b2" });
    expect(onEvent).toHaveBeenCalledTimes(5);
    expect(onEvent.mock.calls[4][0]).toMatchObject({ seq: 2 });
  });
});
