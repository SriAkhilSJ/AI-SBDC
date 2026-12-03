// App: wires ShellReducer + effects (run start, stream consume, save-on-complete,
// privacy notice first-run gate, perf marks, announcements).
import { useEffect, useReducer, useRef, useState } from "react";
import { AppShell } from "./components/AppShell";
import { Composer } from "./components/Composer";
import { StreamView } from "./components/StreamView";
import { ResultView } from "./components/ResultView";
import { ErrorBlock } from "./components/Blocks";
import { LiveRegion } from "./components/LiveRegion";
import { PrivacyNoticeModal, PRIVACY_ACK_KEY } from "./components/PrivacyNoticeModal";
import { initialState, shellReducer } from "./state/ShellReducer";
import { consumeStream } from "./state/StreamConsumer";
import { HistoryStore } from "./lib/HistoryStore";
import { resolvePlace } from "./lib/PlaceResolver";
import { codeFromStatus } from "./lib/DegradationRouter";
import { mark, report as perfReport } from "./lib/PerfMarks";
import type { ProblemCode, RunEvent } from "./lib/contracts";

export default function App(): React.ReactElement {
  const [state, dispatch] = useReducer(shellReducer, initialState);
  const [privacyOpen, setPrivacyOpen] = useState(false);
  const [downloadingError, setDownloadingError] = useState<ProblemCode | null>(null);
  const savedRunRef = useRef<string | null>(null);
  const streamRef = useRef<{ close(): void } | null>(null);

  // First-interaction mark (NFR1.2 observability, dev only).
  useEffect(() => {
    mark("shell-interactive");
    return () => streamRef.current?.close();
  }, []);

  // Event → render mark (NFR1.1) whenever sections update.
  useEffect(() => {
    if (state.phase === "streaming") mark("stream-event-render");
  }, [state.sections, state.phase]);

  // Run start effect: phase submitting → POST /api/runs → stream.
  // Reads the snapshot taken at SUBMIT (state.request) — edits during flight
  // cannot retrigger the POST (single-flight).
  useEffect(() => {
    if (state.phase !== "submitting" || !state.request) return;
    const request = state.request;
    let cancelled = false;

    const start = async () => {
      let runId: string;
      try {
        const res = await fetch("/api/runs", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(request),
        });
        if (!res.ok) {
          let code: ProblemCode = codeFromStatus(res.status);
          let message = "That request wasn't valid.";
          try {
            const body = (await res.json()) as { error?: { code?: ProblemCode; message?: string } };
            if (body?.error?.code) code = body.error.code;
            if (body?.error?.message) message = body.error.message;
          } catch {
            /* status-derived */
          }
          if (cancelled) return;
          if (code === "validation") dispatch({ type: "SUBMIT_REJECTED", message });
          else dispatch({ type: "ERROR", code });
          return;
        }
        const body = (await res.json()) as { runId?: string };
        if (!body.runId) {
          if (!cancelled) dispatch({ type: "ERROR", code: "retryable" });
          return;
        }
        runId = body.runId;
      } catch {
        if (!cancelled) dispatch({ type: "ERROR", code: "retryable" });
        return;
      }

      if (cancelled) return;
      dispatch({ type: "ACCEPTED" });

      const handle = consumeStream(runId, {
        onEvent: (event: RunEvent) => dispatch({ type: "EVENT", event }),
        onDisconnect: () => dispatch({ type: "ERROR", code: "interrupted" }),
      });
      streamRef.current = handle;
    };

    void start();
    return () => {
      // Guard only: the live stream is NOT closed here — phase changes
      // (submitting → streaming) re-run this effect, and the stream must
      // survive that. It closes on terminal events / disconnect / unmount.
      cancelled = true;
    };
  }, [state.phase, state.request]);

  // Save-on-complete only (NFR4.1): entering `result` with a report.
  useEffect(() => {
    if (state.phase !== "result" || !state.report) return;
    if (savedRunRef.current === state.report.runId) return;
    savedRunRef.current = state.report.runId;
    const outcome = HistoryStore.save(state.report);
    if (!outcome.ok) {
      dispatch({
        type: "SAVE_FAILED",
        reason: "Couldn't save this report to browser history — it's still shown above.",
      });
    } else {
      dispatch({ type: "HISTORY_SAVED" });
    }
    perfReport();
  }, [state.phase, state.report]);

  // Event → render mark also fires post-result for the final flush.
  useEffect(() => {
    if (state.phase === "result") mark("stream-event-render");
  }, [state.phase]);

  const doSubmit = (): void => {
    if (!state.place) {
      const resolution = resolvePlace(state.text);
      if (resolution.kind === "place") {
        dispatch({ type: "SET_PLACE", place: resolution.place });
        dispatch({ type: "SUBMIT" });
        return;
      }
      dispatch({ type: "ASK_PLACE" });
      return;
    }
    dispatch({ type: "SUBMIT" });
  };

  const handleSubmit = (): void => {
    const acked = localStorage.getItem(PRIVACY_ACK_KEY) === "1";
    if (!acked) {
      setPrivacyOpen(true);
      return;
    }
    doSubmit();
  };

  const activeRunId = state.report?.runId ?? null;

  return (
    <AppShell
      activeRunId={activeRunId}
      refreshKey={`${state.historyTick}:${state.phase}`}
      saveNotice={state.saveNotice}
      onOpen={(runId) => {
        const report = HistoryStore.get(runId);
        if (report) dispatch({ type: "OPEN_HISTORY", report });
      }}
      onNewResearch={() => dispatch({ type: "NEW_RESEARCH" })}
    >
      <LiveRegion message={state.live} />

      {state.phase === "result" && state.report && (
        <ResultView
          report={state.report}
          depth={state.depth}
          onDepth={(depth) => dispatch({ type: "SET_DEPTH", depth })}
          onNewResearch={() => dispatch({ type: "NEW_RESEARCH" })}
          onPdfError={(code) => setDownloadingError(code)}
          onAnnounce={(message) => dispatch({ type: "ANNOUNCE", message })}
        />
      )}

      {state.phase === "history" && state.report && (
        <ResultView
          report={state.report}
          depth={state.depth}
          onDepth={(depth) => dispatch({ type: "SET_DEPTH", depth })}
          onNewResearch={() => dispatch({ type: "NEW_RESEARCH" })}
          onPdfError={(code) => setDownloadingError(code)}
          onAnnounce={(message) => dispatch({ type: "ANNOUNCE", message })}
        />
      )}

      {(state.phase === "error" || state.phase === "degradation") && state.blockCode && (
        <ErrorBlock code={state.blockCode} onRetry={() => dispatch({ type: "RETRY" })} />
      )}

      {state.phase === "streaming" && (
        <StreamView recap={state.recap} progress={state.progress} sections={state.sections} />
      )}

      {(state.phase === "idle" || state.phase === "submitting") && (
        <Composer
          text={state.text}
          place={state.place}
          placeAsk={state.placeAsk}
          depth={state.depth}
          hint={state.hint}
          disabled={state.phase === "submitting"}
          onText={(text) => dispatch({ type: "SET_TEXT", text })}
          onDepth={(depth) => dispatch({ type: "SET_DEPTH", depth })}
          onPlace={(place) => dispatch({ type: "SET_PLACE", place })}
          onSubmit={handleSubmit}
        />
      )}

      {downloadingError && (
        <ErrorBlock code={downloadingError} onRetry={() => setDownloadingError(null)} />
      )}

      {privacyOpen && (
        <PrivacyNoticeModal
          onAck={() => {
            localStorage.setItem(PRIVACY_ACK_KEY, "1");
            setPrivacyOpen(false);
            doSubmit();
          }}
          onCancel={() => setPrivacyOpen(false)}
        />
      )}
    </AppShell>
  );
}
