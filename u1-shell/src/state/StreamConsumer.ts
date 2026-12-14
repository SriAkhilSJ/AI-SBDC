// StreamConsumer: consumes GET /api/runs/{runId}/stream (SSE), with a
// resume-by-poll fallback for flaky connections.
// - validates every message against RunEventSchema (contract)
// - unknown event `type` values are ignored (forward compatibility, NFR4.3)
// - malformed known events stop the render (error block, NFR4.3)
// - terminal events close the socket: no re-open after complete/error (contract)
// - connection drops: the EventSource auto-reconnects and the server replays
//   the run's events by seq, so replayed seqs are dropped here.
// - MOBILE / proxy drops: SSE long-lived connections are frequently cut on
//   mobile networks. When the socket is silent past RECONNECT_SILENCE_MS and a
//   `resume` poller is provided, the consumer polls GET
//   /api/runs/{id}/events?after=<seq> until a terminal event arrives, instead
//   of failing the run. Only a genuinely unreachable run maps to `interrupted`.
import {
  RunEventSchema,
  SSE_EVENT_TYPES,
  type RunEvent,
  type StreamErrorCode,
} from "../lib/contracts";

/** No bytes for this long after a drop → start resuming (poll) / give up. */
export const RECONNECT_SILENCE_MS = 45_000;

/** While polling a stalled stream, keep trying for at most this long. */
export const RESUME_MAX_MS = 180_000;

/** Resume poll cadence while the server keeps working. */
export const RESUME_POLL_MS = 2_500;

/** Give up after this many failed resume calls in a row (~45 s). */
const MAX_RESUME_FAILURES = 18;

export interface StreamCallbacks {
  onEvent(event: RunEvent): void;
  onDisconnect(): void;
}

export interface ResumeResult {
  state: string;
  events: unknown[];
}

export type ResumeFn = (afterSeq: number) => Promise<ResumeResult>;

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
  resume?: ResumeFn,
): StreamHandle {
  const source = new ctor(`/api/runs/${runId}/stream`);
  let closed = false;
  let lastSeq = 0;
  let dropTimer: ReturnType<typeof setTimeout> | null = null;
  let pollTimer: ReturnType<typeof setTimeout> | null = null;
  let resumeFailures = 0;

  const clearTimers = (): void => {
    if (dropTimer) {
      clearTimeout(dropTimer);
      dropTimer = null;
    }
    if (pollTimer) {
      clearTimeout(pollTimer);
      pollTimer = null;
    }
  };

  const close = (): void => {
    if (closed) return;
    closed = true;
    clearTimers();
    source.close();
  };

  /** Apply one contract event (from SSE bytes or a resume poll). */
  const apply = (raw: unknown): void => {
    if (closed) return;
    // Any event means the pipe is alive again — cancel the give-up timer.
    if (dropTimer) {
      clearTimeout(dropTimer);
      dropTimer = null;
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
    // A server restart for the same run id (a fresh instance rehydrates a new
    // record) resets `seq` to 1. Detect the restart and accept the new stream
    // instead of dropping it as a stale replay. Same-record replays also start
    // at seq 1; re-applying them is idempotent (sections upsert by key).
    if (typeof event.seq === "number" && event.seq === 1 && lastSeq > 1) {
      lastSeq = 0;
    }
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

  const handle = (ev: { data: string }): void => {
    if (closed) return;
    let raw: unknown;
    try {
      raw = JSON.parse(ev.data);
    } catch {
      close();
      callbacks.onDisconnect();
      return;
    }
    apply(raw);
  };

  let resumeStart: number | null = null;

  const tryResume = async (): Promise<void> => {
    if (closed || !resume) return;
    if (resumeStart === null) resumeStart = Date.now();
    if (Date.now() - resumeStart > RESUME_MAX_MS) {
      close();
      callbacks.onDisconnect();
      return;
    }
    try {
      const result = await resume(lastSeq);
      if (closed) return;
      resumeFailures = 0;
      for (const raw of result.events ?? []) apply(raw);
      if (closed) return; // a terminal event arrived and closed us
      // Keep polling while the run is still working.
      pollTimer = setTimeout(() => void tryResume(), RESUME_POLL_MS);
    } catch {
      if (closed) return;
      resumeFailures += 1;
      if (resumeFailures >= MAX_RESUME_FAILURES) {
        close();
        callbacks.onDisconnect();
        return;
      }
      pollTimer = setTimeout(() => void tryResume(), RESUME_POLL_MS);
    }
  };

  const onDrop = (): void => {
    if (closed) return;
    // Let the EventSource reconnect on its own; the server replays by seq.
    if (dropTimer || pollTimer) return;
    dropTimer = setTimeout(() => {
      dropTimer = null;
      if (closed) return;
      if (resume) {
        // Stream is silent but the run may still be alive: poll until terminal.
        void tryResume();
        return;
      }
      close();
      callbacks.onDisconnect(); // maps to `interrupted` upstream — manual Retry
    }, RECONNECT_SILENCE_MS);
  };

  // One listener per wire event name — the only way a real EventSource
  // delivers `event: <type>` frames to us.
  for (const type of SSE_EVENT_TYPES) {
    source.addEventListener(type, handle);
  }
  source.onerror = onDrop;

  return { close };
}

export function isStreamErrorCode(code: string): code is StreamErrorCode {
  return code === "unavailable" || code === "retryable" || code === "interrupted";
}
