// ResearchDeskUI: complete V2 integration root inside the preserved u1-shell
// React/TypeScript/Zod/Vite shell. Wires RunGateway (C-01/S-01), authenticated
// SSE with cursor replay/reconnect (C-01/S-02), HistoryIndex (capability
// storage exception), theme precedence, privacy acknowledgment, delete flow,
// PDF export, and S1-S17 states.
import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import { V2Shell } from "./V2Shell";
import { V2Composer } from "./V2Composer";
import { V2Conversation } from "./V2Conversation";
import { DeleteRunDialog, PrivacyNoticeDialog } from "./V2Dialogs";
import {
  deskReducer,
  firstErrorField,
  initialDeskState,
  isTerminalLifecycle,
  makeRunView,
  resolveSubmittedPlace,
  runViewFromState,
  validateComposer,
  type DeskState,
  type RunView,
} from "./ResearchDeskReducer";
import { GatewayApiError, RunGateway, downloadBlob, newIdempotencyKey } from "./RunGateway";
import { openRunEventStream, type SseStreamHandle } from "./SseClient";
import { HistoryIndex, ideaLabel, type HistoryEntry } from "./HistoryIndex";
import { applyTheme, initTheme, resolveTheme, saveTheme, type Theme } from "./theme";
import { acknowledgePrivacy, isPrivacyAcked } from "./privacy";
import { isActiveLifecycle, type LifecycleState } from "./contracts";

function safeMessage(err: unknown, fallback: string): { code?: string; message: string } {
  if (err instanceof GatewayApiError) {
    if (err.code === "conflict") {
      return { code: err.code, message: "A research run is already in progress. Finish or reopen that run before starting another." };
    }
    if (err.code === "plan_version_conflict") {
      return { code: err.code, message: "The plan changed. Reopen the run and try again." };
    }
    return { code: err.code, message: err.message };
  }
  return { message: fallback };
}

function entryFromRun(run: RunView, nowIso: string): HistoryEntry {
  return {
    capability: run.capability,
    label: run.label || ideaLabel(run.inputs.idea),
    status: run.historyStatus,
    createdAt: nowIso,
    updatedAt: nowIso,
    ...(run.failure?.retryAllowed ? { retryAllowed: true } : {}),
  };
}

export default function ResearchDeskUI(): React.ReactElement {
  const [state, dispatch] = useReducer(deskReducer, initialDeskState);
  const [theme, setTheme] = useState<Theme>(() => resolveTheme());
  const gatewayRef = useRef<RunGateway | null>(null);
  if (gatewayRef.current === null) gatewayRef.current = new RunGateway();
  const gateway = gatewayRef.current;

  const streamRef = useRef<{ capability: string; handle: SseStreamHandle } | null>(null);
  const ideaRef = useRef<HTMLTextAreaElement>(null);
  const placeRef = useRef<HTMLInputElement>(null);
  const outcomeHeadingRef = useRef<HTMLHeadingElement>(null);
  const deleteTriggerRef = useRef<HTMLElement | null>(null);
  const deleteOutcomeRef = useRef<"cancel" | "success" | null>(null);
  const prevDeleteTargetRef = useRef<HistoryEntry | null>(null);
  const deleteIdempotencyRef = useRef<{ capability: string; key: string } | null>(null);
  const inFlightRef = useRef(false);
  const pdfInFlightRef = useRef(false);
  const hydratedRef = useRef(false);
  const firstHistoryEffectRef = useRef(true);
  const privacySessionRef = useRef(false);
  const stateRef = useRef(state);
  stateRef.current = state;

  const closeStream = useCallback((): void => {
    streamRef.current?.handle.close();
    streamRef.current = null;
  }, []);

  const startStream = useCallback(
    (capability: string, cursor: string | null = null): void => {
      closeStream();
      const handle = openRunEventStream({
        capability,
        cursor,
        fetchImpl: (input, init) => globalThis.fetch(input, init),
        onEvent: (event) => dispatch({ type: "EVENT", event }),
        onReconnecting: (attempt) => dispatch({ type: "STREAM_RECONNECTING", attempt }),
        onError: (error) =>
          dispatch({
            type: "STREAM_ERROR",
            code: error.code,
            message: error.message,
            retryable: error.retryable,
          }),
      });
      streamRef.current = { capability, handle };
    },
    [closeStream],
  );

  // Theme initialization: apply before paint; saved -> system -> dark.
  useEffect(() => {
    const cleanup = initTheme();
    setTheme(resolveTheme());
    let mq: MediaQueryList | null = null;
    const onChange = (): void => {
      let saved: string | null = null;
      try {
        saved = window.localStorage.getItem("sbdc.theme");
      } catch {
        saved = null;
      }
      if (saved !== "light" && saved !== "dark") setTheme(resolveTheme());
    };
    try {
      if (typeof window.matchMedia === "function") {
        mq = window.matchMedia("(prefers-color-scheme: light)");
        mq?.addEventListener?.("change", onChange);
      }
    } catch {
      /* ignore */
    }
    return () => {
      cleanup();
      try {
        mq?.removeEventListener?.("change", onChange);
      } catch {
        /* ignore */
      }
      closeStream();
    };
  }, [closeStream]);

  // Hydrate local history on first mount.
  useEffect(() => {
    const result = HistoryIndex.list();
    dispatch({ type: "HYDRATE_HISTORY", entries: result.entries, unavailable: result.unavailable });
    hydratedRef.current = true;
  }, []);

  // Persist history changes (capability exception). Never contains headers or
  // provider credentials (HistoryIndex whitelists fields).
  useEffect(() => {
    if (firstHistoryEffectRef.current) {
      firstHistoryEffectRef.current = false;
      return;
    }
    if (!hydratedRef.current) return;
    HistoryIndex.saveAll(state.history);
  }, [state.history]);

  // Focus requests (validation first invalid field, place prompt, rejection
  // focus return, terminal outcome heading, blocking alerts).
  useEffect(() => {
    const req = state.focusRequest;
    if (!req) return;
    if (req.target === "idea" || req.target === "composer") {
      ideaRef.current?.focus();
    } else if (req.target === "place") {
      placeRef.current?.focus();
    } else if (req.target === "objectives") {
      document.getElementById("v2-objectives")?.focus();
    } else if (req.target === "constraints") {
      document.getElementById("v2-constraints")?.focus();
    } else if (req.target === "outcome") {
      outcomeHeadingRef.current?.focus();
    } else if (req.target === "alert") {
      const el = document.querySelector<HTMLElement>(
        '[data-testid="action-error"], [data-testid="plan-failed"], [role="alert"]',
      );
      if (el) {
        if (!el.hasAttribute("tabindex")) el.setAttribute("tabindex", "-1");
        el.focus();
      }
    }
  }, [state.focusRequest?.nonce, state.focusRequest]);

  // Focus handling after the delete dialog closes: return to trigger on
  // cancel, or move to next logical control on successful deletion.
  useEffect(() => {
    const prev = prevDeleteTargetRef.current;
    prevDeleteTargetRef.current = state.deleteTarget;
    if (prev !== null && state.deleteTarget === null) {
      if (deleteOutcomeRef.current === "success") {
        const next =
          document.querySelector<HTMLElement>('[data-testid="history-item"]') ??
          document.querySelector<HTMLElement>('[data-testid="new-research"]');
        next?.focus();
      } else {
        deleteTriggerRef.current?.focus();
      }
      deleteOutcomeRef.current = null;
    }
  }, [state.deleteTarget]);

  const toggleTheme = (): void => {
    const next: Theme = theme === "dark" ? "light" : "dark";
    saveTheme(next);
    applyTheme(next);
    setTheme(next);
  };

  const attemptSubmit = async (): Promise<void> => {
    if (inFlightRef.current) return;
    const current = stateRef.current;
    if (current.run && !current.run.terminal) return; // one active run
    const composer = current.composer;
    const errors = validateComposer(composer);
    if (Object.keys(errors).length > 0) {
      const field = firstErrorField(errors) ?? "idea";
      dispatch({ type: "VALIDATION_FAILED", errors, focus: field });
      return;
    }
    const resolved = resolveSubmittedPlace(composer);
    if (!resolved.place) {
      dispatch({ type: "VALIDATION_FAILED", errors: {}, placePrompt: true, focus: "place" });
      return;
    }
    if (resolved.composer.place !== composer.place) {
      dispatch({ type: "SET_FIELD", field: "place", value: resolved.composer.place });
    }
    inFlightRef.current = true;
    dispatch({ type: "SUBMIT_START" });
    const inputs = {
      idea: composer.idea,
      ...(composer.objectives.trim() ? { objectives: composer.objectives } : {}),
      ...(composer.constraints.trim() ? { constraints: composer.constraints } : {}),
      place: resolved.place,
    };
    try {
      const response = await gateway.createRun(inputs, { idempotencyKey: newIdempotencyKey() });
      const label = ideaLabel(composer.idea);
      const run = makeRunView({
        capability: response.run_id,
        label,
        inputs,
        lifecycle: response.lifecycle_state,
        history: response.history_status,
      });
      const now = response.created_at || new Date().toISOString();
      dispatch({ type: "CREATE_SUCCESS", run, entry: entryFromRun(run, now) });
      startStream(response.run_id);
    } catch (err) {
      const mapped = safeMessage(err, "Could not start research. Your input is still here — try again.");
      dispatch({ type: "SUBMIT_FAILED", code: mapped.code, message: mapped.message });
      if (err instanceof GatewayApiError && err.code === "validation_error" && err.fields?.length) {
        const fieldErrors: DeskState["fieldErrors"] = {};
        let placeRequired = false;
        for (const f of err.fields) {
          if (f.field === "idea") fieldErrors.idea = f.message;
          else if (f.field === "objectives") fieldErrors.objectives = f.message;
          else if (f.field === "constraints") fieldErrors.constraints = f.message;
          else if (f.field === "place") {
            if (f.code === "place_required") placeRequired = true;
            else fieldErrors.place = f.message;
          }
        }
        if (placeRequired) {
          dispatch({ type: "VALIDATION_FAILED", errors: fieldErrors, placePrompt: true, focus: "place" });
        } else {
          const field = firstErrorField(fieldErrors) ?? "idea";
          dispatch({ type: "VALIDATION_FAILED", errors: fieldErrors, focus: field });
        }
      }
    } finally {
      inFlightRef.current = false;
    }
  };

  const handleSubmit = (): void => {
    if (inFlightRef.current) return;
    const current = stateRef.current;
    if (current.run && !current.run.terminal) return;
    if (!privacySessionRef.current && !isPrivacyAcked()) {
      dispatch({ type: "PRIVACY_OPEN" });
      return;
    }
    void attemptSubmit();
  };

  const handlePrivacyAck = (): void => {
    acknowledgePrivacy();
    privacySessionRef.current = true;
    dispatch({ type: "PRIVACY_CLOSE" });
    void attemptSubmit();
  };

  const handlePrivacyClose = (): void => {
    dispatch({ type: "PRIVACY_CLOSE" });
    ideaRef.current?.focus();
  };

  const handleApprove = async (): Promise<void> => {
    const current = stateRef.current;
    if (!current.run || inFlightRef.current) return;
    if (current.run.lifecycleState !== "awaiting_approval" || !current.run.plan) return;
    inFlightRef.current = true;
    dispatch({ type: "COMMAND_START", command: "approve" });
    try {
      const result = await gateway.approvePlan(current.run.capability, current.run.plan.plan_version, {
        idempotencyKey: newIdempotencyKey(),
      });
      dispatch({
        type: "APPROVE_OK",
        result: {
          lifecycle_state: result.lifecycle_state,
          history_status: result.history_status,
          approval: result.approval,
        },
      });
    } catch (err) {
      const mapped = safeMessage(err, "Could not approve the plan. Nothing was started — try again.");
      dispatch({ type: "COMMAND_FAILED", kind: "approve", code: mapped.code, message: mapped.message });
    } finally {
      inFlightRef.current = false;
    }
  };

  const handleReject = async (): Promise<void> => {
    const current = stateRef.current;
    if (!current.run || inFlightRef.current) return;
    if (current.run.lifecycleState !== "awaiting_approval") return;
    inFlightRef.current = true;
    dispatch({ type: "COMMAND_START", command: "reject" });
    try {
      const result = await gateway.rejectPlan(current.run.capability, {
        idempotencyKey: newIdempotencyKey(),
      });
      dispatch({
        type: "REJECT_OK",
        result: {
          lifecycle_state: result.lifecycle_state,
          history_status: result.history_status,
          approval: result.approval,
        },
      });
    } catch (err) {
      const mapped = safeMessage(err, "Could not reject the plan. Nothing was changed — try again.");
      dispatch({ type: "COMMAND_FAILED", kind: "reject", code: mapped.code, message: mapped.message });
    } finally {
      inFlightRef.current = false;
    }
  };

  const handleRetryFailedPlanning = async (entry?: HistoryEntry): Promise<void> => {
    const current = stateRef.current;
    if (inFlightRef.current) return;
    const targetCapability = entry?.capability ?? current.run?.capability;
    if (!targetCapability) return;
    inFlightRef.current = true;
    dispatch({ type: "COMMAND_START", command: "retry" });
    try {
      let inputs = current.run?.capability === targetCapability
        ? current.run?.inputs
        : undefined;
      if (!inputs) {
        const priorState = await gateway.getState(targetCapability);
        inputs = priorState.inputs;
      }
      const response = await gateway.retryRun(targetCapability, { idempotencyKey: newIdempotencyKey() });
      const label = entry?.label ?? current.run?.label ?? ideaLabel(inputs.idea);
      const now = response.created_at || new Date().toISOString();
      const newRun = makeRunView({
        capability: response.run_id,
        label,
        inputs,
        lifecycle: response.lifecycle_state,
        history: response.history_status,
      });
      const newEntry: HistoryEntry = {
        ...entryFromRun(newRun, now),
        label,
      };
      startStream(response.run_id);
      dispatch({ type: "RETRY_OK", response, entry: newEntry });
    } catch (err) {
      const mapped = safeMessage(err, "Could not start a new planning attempt. Your inputs are preserved — try again.");
      dispatch({ type: "COMMAND_FAILED", kind: "retry", code: mapped.code, message: mapped.message });
    } finally {
      inFlightRef.current = false;
    }
  };

  const handleResume = (): void => {
    const current = stateRef.current;
    if (!current.run || current.run.terminal) return;
    dispatch({ type: "STREAM_RESUMING" });
    const existing = streamRef.current;
    if (existing && existing.capability === current.run.capability) {
      const status = existing.handle.status();
      if (!status.closed) {
        existing.handle.resume();
        return;
      }
      startStream(current.run.capability, status.cursor);
      return;
    }
    startStream(current.run.capability, null);
  };

  const handleReviewEvidence = async (): Promise<void> => {
    const current = stateRef.current;
    if (!current.run || inFlightRef.current) return;
    inFlightRef.current = true;
    dispatch({ type: "COMMAND_START", command: "evidence" });
    try {
      const res = await gateway.getEvidence(current.run.capability);
      dispatch({ type: "EVIDENCE_OK", items: res.items, unresolvedGaps: res.unresolved_gaps ?? [] });
    } catch {
      dispatch({ type: "EVIDENCE_FAILED", message: "Could not load collected evidence. Try again." });
    } finally {
      inFlightRef.current = false;
    }
  };

  const handleExportPdf = async (): Promise<void> => {
    const current = stateRef.current;
    if (!current.run || pdfInFlightRef.current) return;
    const eligible =
      current.run.lifecycleState === "completed" ||
      current.run.lifecycleState === "completed_with_limitations";
    if (!eligible) return;
    const reportId = current.run.report?.report_id ?? current.run.reportId;
    if (!reportId) {
      dispatch({ type: "PDF_FAILED", message: "Could not export the PDF. Nothing was downloaded. Try again." });
      return;
    }
    pdfInFlightRef.current = true;
    dispatch({ type: "PDF_START" });
    try {
      const outcome = await gateway.exportPdf(current.run.capability, reportId, {
        idempotencyKey: newIdempotencyKey(),
        depth: "deep",
      });
      if (outcome.ok && outcome.blob && outcome.filename) {
        try {
          downloadBlob(outcome.blob, outcome.filename);
        } catch {
          dispatch({ type: "PDF_FAILED", message: "Could not export the PDF. Nothing was downloaded. Try again." });
          return;
        }
        dispatch({ type: "PDF_OK", filename: outcome.filename });
      } else {
        dispatch({ type: "PDF_FAILED", message: "Could not export the PDF. Nothing was downloaded. Try again." });
      }
    } catch {
      dispatch({ type: "PDF_FAILED", message: "Could not export the PDF. Nothing was downloaded. Try again." });
    } finally {
      pdfInFlightRef.current = false;
    }
  };

  const handleOpenRun = async (entry: HistoryEntry): Promise<void> => {
    if (inFlightRef.current) return;
    inFlightRef.current = true;
    try {
      const runState = await gateway.getState(entry.capability);
      let report = null as RunView["report"];
      if (runState.report_available) {
        report = await gateway.getReport(entry.capability);
      }
      let items: RunView["evidence"] = [];
      let gaps: string[] = [];
      if (runState.report_available || runState.lifecycle_state === "stopped_with_limitations" || runState.lifecycle_state === "failed") {
        try {
          const ev = await gateway.getEvidence(entry.capability);
          items = ev.items;
          gaps = ev.unresolved_gaps ?? [];
        } catch {
          /* evidence is optional on reopen; Review collected evidence retries */
        }
      }
      const label = entry.label || ideaLabel(runState.inputs.idea);
      const restored = runViewFromState(runState, entry.capability, label, report, items, gaps);
      const updatedEntry: HistoryEntry = {
        ...entry,
        label,
        status: runState.history_status,
        updatedAt: new Date().toISOString(),
        ...(runState.retry_allowed ? { retryAllowed: true } : {}),
      };
      closeStream();
      dispatch({ type: "STATE_RESTORED", run: restored, entry: updatedEntry });
      if (isActiveLifecycle(runState.lifecycle_state)) {
        startStream(entry.capability, null);
      }
    } catch (err) {
      const mapped = safeMessage(err, "Could not open this research run. Check your connection and try again.");
      dispatch({ type: "REOPEN_FAILED", code: mapped.code, message: mapped.message });
    } finally {
      inFlightRef.current = false;
    }
  };

  const handleRequestDelete = (entry: HistoryEntry, trigger: HTMLElement): void => {
    deleteTriggerRef.current = trigger;
    deleteOutcomeRef.current = null;
    dispatch({ type: "OPEN_DELETE", entry });
  };

  const handleCancelDelete = (): void => {
    deleteOutcomeRef.current = "cancel";
    dispatch({ type: "CANCEL_DELETE" });
  };

  const handleConfirmDelete = async (): Promise<void> => {
    const current = stateRef.current;
    const target = current.deleteTarget;
    if (!target || inFlightRef.current) return;
    if (deleteIdempotencyRef.current?.capability !== target.capability) {
      deleteIdempotencyRef.current = { capability: target.capability, key: newIdempotencyKey() };
    }
    const idempotencyKey = deleteIdempotencyRef.current.key;
    inFlightRef.current = true;
    dispatch({ type: "DELETE_START" });
    try {
      await gateway.deleteRun(target.capability, { idempotencyKey });
      // Only a confirmed 200 success removes local history and closes the dialog.
      if (streamRef.current?.capability === target.capability) closeStream();
      deleteIdempotencyRef.current = null;
      deleteOutcomeRef.current = "success";
      HistoryIndex.remove(target.capability);
      dispatch({ type: "DELETE_SUCCESS", capability: target.capability });
    } catch {
      // Partial/failed deletion keeps the dialog, row, and capability intact.
      dispatch({
        type: "DELETE_FAILED",
        message: "Could not delete this run. Nothing was removed. Try again.",
      });
    } finally {
      inFlightRef.current = false;
    }
  };

  const handleNewResearch = (): void => {
    closeStream();
    dispatch({ type: "NEW_RESEARCH" });
  };

  const active = state.run !== null && !state.run.terminal;
  const composerDisabled = state.submitting || active || state.commandPending === "retry";
  let disabledReason: string | null = null;
  if (state.submitting) disabledReason = "Starting your research…";
  else if (state.commandPending === "retry") disabledReason = "Building your research plan…";
  else if (active && state.run) {
    const lc: LifecycleState = state.run.lifecycleState;
    if (lc === "submitted" || lc === "planning") disabledReason = "Building your research plan…";
    else if (lc === "awaiting_approval") {
      disabledReason = "Plan awaiting your approval. Approve or reject the plan to continue.";
    } else {
      disabledReason = "Research in progress. You can start a new research run after this one finishes.";
    }
  }
  const conversationStatus = state.run
    ? state.run.reconnecting && !state.run.terminal
      ? "Reconnecting"
      : state.run.conversationStatus
    : null;

  return (
    <>
      <V2Shell
        theme={theme}
        onToggleTheme={toggleTheme}
        history={state.history}
        historyUnavailable={state.historyUnavailable}
        activeCapability={state.run?.capability ?? null}
        conversationStatus={conversationStatus}
        drawerOpen={state.drawerOpen}
        onDrawerChange={(open) => dispatch({ type: "SET_DRAWER", open })}
        onNewResearch={handleNewResearch}
        onOpenRun={(entry) => void handleOpenRun(entry)}
        onDeleteRun={handleRequestDelete}
        onRetryRun={(entry) => void handleRetryFailedPlanning(entry)}
        onSkipToComposer={() => ideaRef.current?.focus()}
      >
        <div className="v2-live-region sr-only" role="status" aria-live="polite" data-testid="live-region">
          {state.live}
        </div>

        {state.actionError && (
          <div className="v2-alert v2-alert-error" role="alert" tabIndex={-1} data-testid="action-error">
            <span aria-hidden="true">⚠ </span>
            {state.actionError.message}
          </div>
        )}

        {state.view === "new" && !state.run && (
          <section className="v2-hero" data-testid="hero">
            <h1>Let's build your next business.</h1>
            <p>
              Tell me your idea. I'll investigate the opportunity, gather evidence and challenge the
              assumptions.
            </p>
          </section>
        )}

        {state.run && (
          <V2Conversation
            run={state.run}
            pending={state.commandPending}
            pdfPending={state.pdfPending}
            pdfError={state.pdfError}
            pdfSuccess={state.pdfSuccess}
            outcomeHeadingRef={outcomeHeadingRef}
            onApprove={() => void handleApprove()}
            onReject={() => void handleReject()}
            onRetryPlanning={() => void handleRetryFailedPlanning()}
            onResume={handleResume}
            onNewResearch={handleNewResearch}
            onReviewEvidence={() => void handleReviewEvidence()}
            onExportPdf={() => void handleExportPdf()}
          />
        )}

        {!state.run && state.submitting && (
          <div className="v2-starting" role="status" data-testid="starting-status">
            <span aria-hidden="true">◌ </span> Starting your research…
          </div>
        )}

        <V2Composer
          idea={state.composer.idea}
          objectives={state.composer.objectives}
          constraints={state.composer.constraints}
          place={state.composer.place}
          errors={state.fieldErrors}
          placePrompt={state.placePrompt}
          disabled={composerDisabled}
          disabledReason={disabledReason}
          submitting={state.submitting}
          onField={(field, value) => dispatch({ type: "SET_FIELD", field, value })}
          onSubmit={handleSubmit}
          ideaRef={ideaRef}
          placeRef={placeRef}
        />
      </V2Shell>

      {state.deleteTarget && (
        <DeleteRunDialog
          runLabel={state.deleteTarget.label}
          deleting={state.deleting}
          error={state.deleteError}
          onCancel={handleCancelDelete}
          onConfirm={() => void handleConfirmDelete()}
        />
      )}

      <PrivacyNoticeDialog
        open={state.privacyOpen}
        onAck={handlePrivacyAck}
        onClose={handlePrivacyClose}
      />
    </>
  );
}

// Re-export helper types/utilities used by tests and tooling.
export { isTerminalLifecycle };
