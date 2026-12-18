// V2 SSE consumer over authenticated fetch (EventSource cannot send the
// Authorization header, and the run capability must never be in a URL).
// Features: opaque run-bound cursor replay, Last-Event-ID/cursor reconnect
// from the last accepted event, duplicate sequence ignore, gap detection
// requiring replay, terminal close, bounded auto-reconnect + manual resume.
import {
  ErrorEnvelopeSchema,
  RunEventSchema,
  isTerminalEvent,
  type RunEvent,
} from "./contracts";
import { GatewayApiError, runtimeBaseUrl, type GatewayErrorShape } from "./RunGateway";

export interface ParsedSseFrame {
  id?: string;
  event?: string;
  data: string;
}

/** Parse one SSE frame block (lines separated by \n; multi-line data joined). */
export function parseSseBlock(block: string): ParsedSseFrame | null {
  const lines = block.split(/\r?\n/);
  let id: string | undefined;
  let event: string | undefined;
  const dataLines: string[] = [];
  for (const line of lines) {
    if (line.length === 0 || line.startsWith(":")) continue;
    const colon = line.indexOf(":");
    const field = colon === -1 ? line : line.slice(0, colon);
    let value = colon === -1 ? "" : line.slice(colon + 1);
    if (value.startsWith(" ")) value = value.slice(1);
    if (field === "id") id = value;
    else if (field === "event") event = value;
    else if (field === "data") dataLines.push(value);
  }
  if (dataLines.length === 0) return null;
  return { id, event, data: dataLines.join("\n") };
}

export interface SseStreamOptions {
  baseUrl?: string;
  capability: string;
  cursor?: string | null;
  fetchImpl?: typeof fetch;
  onEvent(event: RunEvent): void;
  onReconnecting?(attempt: number): void;
  onError?(error: GatewayErrorShape): void;
  onClosed?(): void;
  maxReconnectAttempts?: number;
  reconnectDelayMs?: number;
}

export interface SseStreamStatus {
  lastSequence: number;
  cursor: string | null;
  reconnecting: boolean;
  closed: boolean;
}

export interface SseStreamHandle {
  close(): void;
  /** Manual Resume research: reconnect immediately from last accepted cursor. */
  resume(): void;
  status(): SseStreamStatus;
}

const DEFAULT_MAX_ATTEMPTS = 5;
const DEFAULT_RECONNECT_DELAY = 600;

export function openRunEventStream(opts: SseStreamOptions): SseStreamHandle {
  const base = (opts.baseUrl ?? runtimeBaseUrl()).replace(/\/+$/, "");
  const fetchImpl = opts.fetchImpl ?? ((input, init) => globalThis.fetch(input, init));
  const maxAttempts = opts.maxReconnectAttempts ?? DEFAULT_MAX_ATTEMPTS;
  const baseDelay = opts.reconnectDelayMs ?? DEFAULT_RECONNECT_DELAY;

  let lastSequence = 0;
  if (opts.cursor) {
    const m = /^v1\.(\d+)\./.exec(opts.cursor);
    if (m) lastSequence = Number(m[1]) || 0;
  }
  let lastCursor: string | null = opts.cursor ?? null;
  let closed = false;
  let terminal = false;
  let reconnecting = false;
  let attempts = 0;
  let timer: ReturnType<typeof setTimeout> | null = null;
  let controller: AbortController | null = null;
  let generation = 0;

  const clearTimer = (): void => {
    if (timer !== null) {
      clearTimeout(timer);
      timer = null;
    }
  };

  const close = (): void => {
    if (closed) return;
    closed = true;
    clearTimer();
    generation += 1;
    controller?.abort();
    controller = null;
  };

  const fail = (error: GatewayErrorShape, reconnectable: boolean): void => {
    if (closed) return;
    if (!reconnectable) {
      reconnecting = false;
      clearTimer();
      opts.onError?.(error);
      close();
      return;
    }
    scheduleReconnect();
  };

  const scheduleReconnect = (): void => {
    if (closed || terminal) return;
    if (attempts >= maxAttempts) {
      reconnecting = true;
      // Keep the handle open for manual Resume research; surface the lost
      // connection as a retryable state without creating a new run.
      opts.onError?.({
        code: "interrupted",
        message: "Connection lost. Reconnecting to your research run… No duplicate run will be created.",
        retryable: true,
        status: 0,
      });
      return;
    }
    reconnecting = true;
    attempts += 1;
    opts.onReconnecting?.(attempts);
    const delay = Math.min(baseDelay * Math.pow(2, attempts - 1), 5000);
    clearTimer();
    timer = setTimeout(() => {
      timer = null;
      void connect();
    }, delay);
  };

  const handleFrame = (frame: ParsedSseFrame, gen: number): "ok" | "gap" | "fatal" => {
    if (closed || gen !== generation) return "fatal";
    let raw: unknown;
    try {
      raw = JSON.parse(frame.data);
    } catch {
      opts.onError?.({
        code: "internal_error",
        message: "Received an unreadable research update.",
        retryable: false,
        status: 200,
      });
      close();
      return "fatal";
    }
    const parsed = RunEventSchema.safeParse(raw);
    if (!parsed.success) {
      opts.onError?.({
        code: "internal_error",
        message: "Received a malformed research update.",
        retryable: false,
        status: 200,
      });
      close();
      return "fatal";
    }
    const event = parsed.data;
    if (event.run_id !== opts.capability) {
      // Never mix another run's events into this conversation.
      opts.onError?.({
        code: "unauthorized_run",
        message: "This research run could not be accessed.",
        retryable: false,
        status: 401,
      });
      close();
      return "fatal";
    }
    if (event.sequence <= lastSequence) return "ok"; // duplicate replay ignore
    if (lastSequence > 0 && event.sequence > lastSequence + 1) {
      // Gap: do not apply out-of-order; reconnect/replay from last cursor.
      return "gap";
    }
    lastSequence = event.sequence;
    if (frame.id) lastCursor = frame.id;
    attempts = 0;
    reconnecting = false;
    opts.onEvent(event);
    if (isTerminalEvent(event.event_type)) {
      terminal = true;
      clearTimer();
      controller?.abort();
      controller = null;
      closed = true;
      opts.onClosed?.();
    }
    return "ok";
  };

  const connect = async (): Promise<void> => {
    if (closed || terminal) return;
    clearTimer();
    const gen = ++generation;
    controller?.abort();
    controller = new AbortController();
    const headers: Record<string, string> = {
      accept: "text/event-stream",
      Authorization: `Bearer ${opts.capability}`,
    };
    if (lastCursor) headers["Last-Event-ID"] = lastCursor;
    const query = lastCursor ? `?cursor=${encodeURIComponent(lastCursor)}` : "";
    let res: Response;
    try {
      res = await fetchImpl(`${base}/runs/events${query}`, {
        method: "GET",
        headers,
        signal: controller.signal,
      });
    } catch {
      if (gen !== generation || closed || terminal) return;
      scheduleReconnect();
      return;
    }
    if (gen !== generation || closed || terminal) return;
    if (!res.ok) {
      let error: GatewayErrorShape;
      try {
        const body: unknown = await res.json();
        const parsed = ErrorEnvelopeSchema.safeParse(body);
        error = parsed.success
          ? {
              code: parsed.data.error.code,
              message: parsed.data.error.message,
              retryable: parsed.data.error.retryable,
              status: res.status,
            }
          : { code: "internal_error", message: "Could not open the research stream.", retryable: res.status >= 500, status: res.status };
      } catch {
        error = { code: "internal_error", message: "Could not open the research stream.", retryable: res.status >= 500, status: res.status };
      }
      const retryable = error.retryable && (res.status >= 500 || res.status === 429);
      fail(error, retryable);
      return;
    }
    if (!res.body) {
      scheduleReconnect();
      return;
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    try {
      for (;;) {
        const { value, done } = await reader.read();
        if (closed || terminal || gen !== generation) return;
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        buffer = buffer.replace(/\r\n/g, "\n");
        let boundary = buffer.indexOf("\n\n");
        while (boundary !== -1) {
          const block = buffer.slice(0, boundary);
          buffer = buffer.slice(boundary + 2);
          const frame = parseSseBlock(block);
          if (frame) {
            const outcome = handleFrame(frame, gen);
            if (outcome === "gap") {
              // Abort current stream and replay from last accepted cursor.
              generation += 1;
              controller?.abort();
              controller = null;
              if (!closed && !terminal) scheduleReconnect();
              return;
            }
            if (outcome === "fatal") return;
          }
          boundary = buffer.indexOf("\n\n");
        }
      }
    } catch {
      if (gen !== generation || closed || terminal) return;
      scheduleReconnect();
      return;
    }
    if (gen !== generation || closed || terminal) return;
    // Stream ended without a terminal event (proxy/network cut): reconnect.
    scheduleReconnect();
  };

  const resume = (): void => {
    if (closed || terminal) return;
    clearTimer();
    attempts = 0;
    reconnecting = true;
    opts.onReconnecting?.(0);
    void connect();
  };

  void connect();

  return {
    close,
    resume,
    status: () => ({ lastSequence, cursor: lastCursor, reconnecting, closed }),
  };
}

export function isGatewayError(err: unknown): err is GatewayApiError {
  return err instanceof GatewayApiError;
}
