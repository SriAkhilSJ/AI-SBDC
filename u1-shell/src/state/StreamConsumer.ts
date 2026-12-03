// StreamConsumer: consumes GET /api/runs/{runId}/stream (SSE).
// - validates every message against RunEventSchema (contract)
// - unknown event `type` values are ignored (forward compatibility, NFR4.3)
// - malformed known events stop the render (error block, NFR4.3)
// - terminal events close the socket: no automatic stream re-open (contract)
// - connection drops map to `interrupted` (manual Retry only)
import {
  RunEventSchema,
  SSE_EVENT_TYPES,
  type RunEvent,
  type StreamErrorCode,
} from "../lib/contracts";

export interface StreamCallbacks {
  onEvent(event: RunEvent): void;
  onDisconnect(): void;
}

export interface StreamHandle {
  close(): void;
}

type EventSourceLike = {
  onmessage: ((ev: { data: string }) => void) | null;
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

  const close = (): void => {
    if (closed) return;
    closed = true;
    source.close();
  };

  source.onmessage = (ev) => {
    if (closed) return;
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
    callbacks.onEvent(event);
    if (event.type === "complete" || event.type === "error") {
      close(); // terminal: never auto-reopen (contract)
    }
  };

  source.onerror = () => {
    if (closed) return;
    close();
    callbacks.onDisconnect(); // maps to `interrupted` upstream — manual Retry
  };

  return { close };
}

export function isStreamErrorCode(code: string): code is StreamErrorCode {
  return code === "unavailable" || code === "retryable" || code === "interrupted";
}
