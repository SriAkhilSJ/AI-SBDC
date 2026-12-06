// StreamConsumer: consumes GET /api/runs/{runId}/stream (SSE).
// - validates every message against RunEventSchema (contract)
// - unknown event `type` values are ignored (forward compatibility, NFR4.3)
// - malformed known events stop the render (error block, NFR4.3)
// - terminal events close the socket: no re-open after complete/error (contract)
// - connection drops: the EventSource auto-reconnects and the server replays
//   the run's events by seq, so replayed seqs are dropped here. Only silence
//   beyond RECONNECT_SILENCE_MS with no bytes maps to `interrupted` (manual
//   Retry) — a transient drop no longer kills a healthy run.
import {
  RunEventSchema,
  SSE_EVENT_TYPES,
  type RunEvent,
  type StreamErrorCode,
} from "../lib/contracts";

/** No bytes for this long after a drop → the run is gone; give up. */
export const RECONNECT_SILENCE_MS = 20_000;

export interface StreamCallbacks {
  onEvent(event: RunEvent): void;
  onDisconnect(): void;
}

export interface StreamHandle {
  close(): void;
}

type EventSourceLike = {
  // Spec: named SSE events (`event: progress` …) are delivered ONLY to
  // same-name addEventListener handlers — `onmessage` never fires for them.
  addEventListener(type: string, handler: (ev: { data: string }) => void): void;
  onerror: (() => void) | null;
  close(): void;
};

type EventSourceCtor = new (url: string) => EventSourceLike;

function getCtor(): EventSourceCtor {
  const ctor = (globalThis as { EventSource?: EventSourceCtor }).EventSource;
  if (!ctor) throw new Error("EventSource is not available in this environment");
  return ctor;
}

export function consumeStream(
  runId: string,
  callbacks: StreamCallbacks,
  ctor: EventSourceCtor = getCtor(),
): StreamHandle {
  const source = new ctor(`/api/runs/${runId}/stream`);
  let closed = false;
  let lastSeq = 0;
  let dropTimer: ReturnType<typeof setTimeout> | null = null;

  const close = (): void => {
    if (closed) return;
    closed = true;
    if (dropTimer) {
      clearTimeout(dropTimer);
      dropTimer = null;
    }
    source.close();
  };

  const handle = (ev: { data: string }): void => {
    if (closed) return;
    // Any byte means the pipe is alive again — cancel the give-up timer.
    if (dropTimer) {
      clearTimeout(dropTimer);
      dropTimer = null;
    }
    let raw: unknown;
    try {
      raw = JSON.parse(ev.data);
    } catch {
      close();
      callbacks.onDisconnect();
      return;
    }
    const type = (raw as { type?: unknown })?.type;
    if (typeof type !== "string" || !(SSE_EVENT_TYPES as readonly string[]).includes(type)) {
      return; // unknown event type: ignore (NFR4.3)
    }
    const parsed = RunEventSchema.safeParse(raw);
    if (!parsed.success) {
      close();
      callbacks.onDisconnect();
      return;
    }
    const event = parsed.data;
    // Reconnect replay: the server re-sends every event the run produced.
    // Keep the stream idempotent by seq (BR2.1 monotonic).
    if (typeof event.seq === "number") {
      if (event.seq <= lastSeq) return;
      lastSeq = event.seq;
    }
    callbacks.onEvent(event);
    if (event.type === "complete" || event.type === "error") {
      close(); // terminal: never re-open (contract)
    }
  };

  // One listener per wire event name — the only way a real EventSource
  // delivers `event: <type>` frames to us.
  for (const type of SSE_EVENT_TYPES) {
    source.addEventListener(type, handle);
  }

  source.onerror = () => {
    if (closed) return;
    // Let the EventSource reconnect on its own; the server replays by seq.
    // Declare `interrupted` only if nothing arrives within the silence budget.
    if (dropTimer) return;
    dropTimer = setTimeout(() => {
      dropTimer = null;
      if (closed) return;
      close();
      callbacks.onDisconnect(); // maps to `interrupted` upstream — manual Retry
    }, RECONNECT_SILENCE_MS);
  };

  return { close };
}

export function isStreamErrorCode(code: string): code is StreamErrorCode {
  return code === "unavailable" || code === "retryable" || code === "interrupted";
}
