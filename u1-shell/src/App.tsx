// App: wires ShellReducer + effects (run start, stream consume, save-on-complete,
// privacy notice first-run gate, perf marks, announcements). Presentation is a
// chat-style feed: user prompt bubble, assistant panel that streams live, and a
// input dock pinned to the bottom in every phase.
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

const SUGGESTIONS = [
  "Organic tiffin delivery for working professionals in Mysuru",
  "Protein-preserved healthy snacks in Whitefield, Bengaluru",
  "EV two-wheeler sales and service in Mangaluru",
];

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

      const handle = consumeStream(
        runId,
        {
          onEvent: (event: RunEvent) => dispatch({ type: "EVENT", event }),
          onDisconnect: () => dispatch({ type: "ERROR", code: "interrupted" }),
        },
        undefined,
        // Resume-by-poll: a dropped SSE (common on mobile) keeps the run alive
        // by polling the event replay endpoint until it finishes.
        async (afterSeq: number) => {
          const res = await fetch(`/api/runs/${encodeURIComponent(runId)}/events?after=${afterSeq}`);
          if (!res.ok) throw new Error("resume failed");
          return (await res.json()) as { state: string; events: unknown[] };
        },
      );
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
  const inFlight = state.phase === "submitting" || state.phase === "streaming";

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

      <div className="feed" data-testid="feed">
        {/* Idle hero — the research desk intake. */}
        {state.phase === "idle" && !state.request && (
          <section className="hero">
            <h1>SBDC Research Desk</h1>
            <p>
              Describe your business idea and the place you want to serve — we research
              it live and hand you a business case file: demand signals, local help,
              regulations, economics and your next steps.
            </p>
            <div className="suggestions">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => dispatch({ type: "SET_TEXT", text: s })}
                >
                  {s}
                </button>
              ))}
            </div>
          </section>
        )}

        {/* User prompt bubble — echoes the submitted request. */}
        {state.request && (
          <div className="msg msg-user">
            <div className="bubble bubble-user" data-testid="user-prompt">
              {state.request.text}
              <div className="bubble-meta">
                <span className="meta-chip">{state.request.place}</span>
                <span className="meta-chip">
                  {state.request.depth === "deep" ? "Deep" : "Short"}
                </span>
              </div>
            </div>
          </div>
        )}

        {state.phase === "submitting" && (
          <div className="msg msg-assistant">
            <div className="bubble bubble-assistant status-line">
              <span className="pulse-dot" aria-hidden="true" />
              <span>Starting your research…</span>
            </div>
          </div>
        )}

        {/* The streamed research notes stay on screen for the life of the run —
            the case file below ADDS to them, never replaces them (ReMVP). */}
        {(state.phase === "streaming" ||
          ((state.phase === "result" || state.phase === "error" || state.phase === "degradation") &&
            (state.sections.length > 0 || state.drafts.length > 0))) && (
          <div className="msg msg-assistant">
            <StreamView
              recap={state.recap}
              progress={state.progress}
              sections={state.sections}
              drafts={state.drafts}
            />
          </div>
        )}

        {(state.phase === "result" || state.phase === "history") && state.report && (
          <div className="msg msg-assistant">
            <ResultView
              report={state.report}
              sections={state.sections}
              depth={state.depth}
              onDepth={(depth) => dispatch({ type: "SET_DEPTH", depth })}
              onNewResearch={() => dispatch({ type: "NEW_RESEARCH" })}
              onPdfError={(code) => setDownloadingError(code)}
              onAnnounce={(message) => dispatch({ type: "ANNOUNCE", message })}
            />
          </div>
        )}

        {(state.phase === "error" || state.phase === "degradation") && state.blockCode && (
          <div className="msg msg-assistant">
            <ErrorBlock code={state.blockCode} onRetry={() => dispatch({ type: "RETRY" })} />
          </div>
        )}

        {downloadingError && (
          <div className="msg msg-assistant">
            <ErrorBlock code={downloadingError} onRetry={() => setDownloadingError(null)} />
          </div>
        )}
      </div>

      {/* Persistent bottom dock — the composer while idle/submitting, a
          status bar while the run streams, a restart bar once done. */}
      {state.phase === "idle" || state.phase === "submitting" ? (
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
      ) : inFlight ? (
        <div className="dock">
          <div className="locked-bar" role="status">
            <span className="pulse-dot" aria-hidden="true" />
            <span>Researching — streaming above…</span>
          </div>
        </div>
      ) : (
        <div className="dock">
          <div className="locked-bar">
            <span>
              {state.phase === "error" || state.phase === "degradation"
                ? "Run ended."
                : "Report ready."}
            </span>
            <button
              type="button"
              className="research-action"
              onClick={() => dispatch({ type: "NEW_RESEARCH" })}
            >
              New research
            </button>
          </div>
        </div>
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
