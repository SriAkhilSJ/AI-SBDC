import { describe, expect, it } from "vitest";
import {
  conversationStatusFor,
  deskReducer,
  firstErrorField,
  initialDeskState,
  isTerminalLifecycle,
  makeRunView,
  resolveSubmittedPlace,
  runViewFromState,
  validateComposer,
  type DeskAction,
  type DeskState,
  type RunView,
} from "../../src/v2/ResearchDeskReducer";
import type { RunEvent, RunState } from "../../src/v2/contracts";

const CAP = "cap_abcdefghijklmnopqrstuvwxyz0123456789ABCDEFG";

function run(overrides: Partial<RunView> = {}): RunView {
  return {
    ...makeRunView({
      capability: CAP,
      label: "tiffin idea",
      inputs: { idea: "tiffin idea", place: "Mysuru" },
      lifecycle: "planning",
      history: "Planning",
    }),
    ...overrides,
  };
}

function stateWithRun(overrides: Partial<RunView> = {}): DeskState {
  const r = run(overrides);
  return {
    ...initialDeskState,
    view: "conversation",
    run: r,
    history: [
      {
        capability: CAP,
        label: r.label,
        status: r.historyStatus,
        createdAt: "2026-12-17T00:00:00Z",
        updatedAt: "2026-12-17T00:00:00Z",
      },
    ],
  };
}

let seq = 0;
function ev(event_type: RunEvent["event_type"], payload: Record<string, unknown>, run_id = CAP): RunEvent {
  seq += 1;
  return { run_id, sequence: seq, event_type, timestamp: "2026-12-17T00:00:00Z", payload };
}

function apply(state: DeskState, ...actions: DeskAction[]): DeskState {
  return actions.reduce((s, a) => deskReducer(s, a), state);
}

describe("ResearchDeskReducer validation and helpers", () => {
  it("maps lifecycle states to exact conversation statuses and terminal flags", () => {
    expect(conversationStatusFor("submitted")).toBe("Building your research plan");
    expect(conversationStatusFor("planning")).toBe("Building your research plan");
    expect(conversationStatusFor("awaiting_approval")).toBe("Plan awaiting approval");
    expect(conversationStatusFor("executing")).toBe("Researching");
    expect(conversationStatusFor("auditing")).toBe("Auditor checking");
    expect(conversationStatusFor("reworking")).toBe("Auditor checking");
    expect(conversationStatusFor("rejected")).toBe("Rejected");
    expect(conversationStatusFor("completed")).toBe("Completed");
    expect(conversationStatusFor("completed_with_limitations")).toBe("Completed with limitations");
    expect(conversationStatusFor("stopped_with_limitations")).toBe("Stopped with limitations");
    expect(conversationStatusFor("failed")).toBe("Failed");
    expect(isTerminalLifecycle("completed")).toBe(true);
    expect(isTerminalLifecycle("executing")).toBe(false);
  });

  it("validates idea and optional field limits with exact copy", () => {
    expect(validateComposer({ idea: "  ", objectives: "", constraints: "", place: "" })).toEqual({
      idea: "Please enter a business idea before sending.",
    });
    expect(validateComposer({ idea: "x".repeat(4001), objectives: "o".repeat(1001), constraints: "c".repeat(2001), place: "p".repeat(201) })).toEqual({
      idea: "Business idea must be 4,000 characters or fewer.",
      objectives: "Objectives must be 1,000 characters or fewer.",
      constraints: "Constraints must be 2,000 characters or fewer.",
      place: "Place must be 200 characters or fewer.",
    });
    expect(firstErrorField({ objectives: "x", place: "y" })).toBe("objectives");
    expect(firstErrorField({})).toBeNull();
  });

  it("resolves place from field or idea text but never defaults a market", () => {
    const typed = resolveSubmittedPlace({ idea: "tea stall", objectives: "", constraints: "", place: "Mysuru" });
    expect(typed.place).toBe("Mysuru");
    const fromText = resolveSubmittedPlace({
      idea: "Organic tiffin delivery for working professionals in Mysuru",
      objectives: "",
      constraints: "",
      place: "",
    });
    expect(fromText.place).toBe("Mysuru");
    expect(fromText.composer.place).toBe("Mysuru");
    const none = resolveSubmittedPlace({ idea: "how do I start a small business", objectives: "", constraints: "", place: "" });
    expect(none.place).toBeNull();
  });

  it("SET_FIELD clears field error and place prompt when place supplied; VALIDATION_FAILED requests focus", () => {
    let s: DeskState = { ...initialDeskState, fieldErrors: { idea: "err" }, placePrompt: true };
    s = deskReducer(s, { type: "SET_FIELD", field: "idea", value: "tea stall" });
    expect(s.fieldErrors.idea).toBeUndefined();
    expect(s.placePrompt).toBe(true);
    s = deskReducer(s, { type: "SET_FIELD", field: "place", value: "Pune" });
    expect(s.placePrompt).toBe(false);
    s = deskReducer(s, { type: "VALIDATION_FAILED", errors: { place: "bad" }, placePrompt: true, focus: "place" });
    expect(s.focusRequest?.target).toBe("place");
    expect(s.placePrompt).toBe(true);
    s = deskReducer(s, { type: "ASK_PLACE" });
    expect(s.focusRequest?.target).toBe("place");
  });

  it("HYDRATE_HISTORY, NEW_RESEARCH, drawer/privacy/announce/clear actions", () => {
    let s = deskReducer(initialDeskState, { type: "HYDRATE_HISTORY", entries: [], unavailable: true });
    expect(s.historyUnavailable).toBe(true);
    s = deskReducer(s, { type: "SET_DRAWER", open: true });
    expect(s.drawerOpen).toBe(true);
    s = deskReducer(s, { type: "PRIVACY_OPEN" });
    expect(s.privacyOpen).toBe(true);
    s = deskReducer(s, { type: "PRIVACY_CLOSE" });
    expect(s.privacyOpen).toBe(false);
    s = deskReducer(s, { type: "ANNOUNCE", message: "hi" });
    expect(s.live).toBe("hi");
    s = deskReducer({ ...s, actionError: { kind: "start", message: "x" } }, { type: "CLEAR_ACTION_ERROR" });
    expect(s.actionError).toBeNull();
    s = deskReducer(s, { type: "NEW_RESEARCH" });
    expect(s.view).toBe("new");
    expect(s.run).toBeNull();
  });
});

describe("ResearchDeskReducer run lifecycle and event handling", () => {
  it("CREATE_SUCCESS adds history and run; SUBMIT_FAILED keeps inputs and shows safe error", () => {
    let s: DeskState = { ...initialDeskState, composer: { idea: "tiffin", objectives: "", constraints: "", place: "Mysuru" } };
    s = deskReducer(s, { type: "SUBMIT_START" });
    expect(s.submitting).toBe(true);
    s = deskReducer(s, { type: "SUBMIT_FAILED", code: "provider_unavailable", message: "offline" });
    expect(s.submitting).toBe(false);
    expect(s.actionError?.message).toBe("offline");
    s = deskReducer(s, { type: "SUBMIT_START" });
    const r = run();
    s = deskReducer(s, {
      type: "CREATE_SUCCESS",
      run: r,
      entry: { capability: CAP, label: r.label, status: "Planning", createdAt: "a", updatedAt: "a" },
    });
    expect(s.view).toBe("conversation");
    expect(s.history).toHaveLength(1);
    expect(s.submitting).toBe(false);
  });

  it("handles planning_started -> plan_ready -> plan_approved -> research events", () => {
    let s = stateWithRun();
    s = apply(
      s,
      { type: "EVENT", event: ev("planning_started", { lifecycle_state: "planning", history_status: "Planning" }) },
      {
        type: "EVENT",
        event: ev("plan_ready", {
          lifecycle_state: "awaiting_approval",
          history_status: "Awaiting approval",
          plan_version: 1,
          tasks: [
            { plan_task_id: "t1", title: "Market", description: "Demand", capability: "market_intelligence", sequence: 1 },
            { plan_task_id: "t2", title: "Competitors", description: "Pricing", capability: "competitor_intelligence", sequence: 2 },
          ],
        }),
      },
    );
    expect(s.run?.lifecycleState).toBe("awaiting_approval");
    expect(s.run?.plan?.tasks).toHaveLength(2);
    expect(s.run?.conversationStatus).toBe("Plan awaiting approval");
    expect(s.history[0].status).toBe("Awaiting approval");

    s = deskReducer(s, {
      type: "EVENT",
      event: ev("plan_approved", {
        decision: "approved",
        decided_at: "2026-12-17T00:00:00Z",
        plan_version: 1,
        lifecycle_state: "executing",
        history_status: "In progress",
      }),
    });
    expect(s.run?.lifecycleState).toBe("executing");
    expect(s.run?.plan?.status).toBe("approved");
    expect(s.history[0].status).toBe("In progress");

    s = deskReducer(s, {
      type: "EVENT",
      event: ev("research_started", { lifecycle_state: "executing", history_status: "In progress" }),
    });
    s = deskReducer(s, {
      type: "EVENT",
      event: ev("message_start", { message_id: "m1", done: false }),
    });
    s = deskReducer(s, {
      type: "EVENT",
      event: ev("message_delta", { message_id: "m1", delta: "Hello ", done: false }),
    });
    s = deskReducer(s, {
      type: "EVENT",
      event: ev("message_delta", { message_id: "m1", delta: "world", done: false }),
    });
    s = deskReducer(s, {
      type: "EVENT",
      event: ev("message_complete", { message_id: "m1", text: "Hello world", done: true }),
    });
    s = deskReducer(s, {
      type: "EVENT",
      event: ev("message_delta", { message_id: "m2", delta: "Second", done: true }),
    });
    expect(s.run?.messages).toEqual([
      { messageId: "m1", text: "Hello world", done: true },
      { messageId: "m2", text: "Second", done: true },
    ]);
  });

  it("updates tool cards in place by invocation_id, preserves partial output/errors, counts blocked sources", () => {
    let s = stateWithRun({ lifecycleState: "executing", historyStatus: "In progress" });
    const tool = (event_type: RunEvent["event_type"], payload: Record<string, unknown>) =>
      ({ type: "EVENT", event: ev(event_type, payload) }) as DeskAction;
    s = apply(
      s,
      tool("tool_queued", { invocation_id: "inv-1", tool_name: "Web Search", status: "queued", summary: "Waiting" }),
      tool("tool_started", { invocation_id: "inv-1", tool_name: "Web Search", status: "running", summary: "Searching" }),
      tool("tool_output_delta", { invocation_id: "inv-1", tool_name: "Web Search", status: "running", output_delta: "partial " }),
      tool("tool_output_delta", { invocation_id: "inv-1", tool_name: "Web Search", status: "running", output_delta: "output" }),
      tool("tool_failed", {
        invocation_id: "inv-1",
        tool_name: "Web Search",
        status: "error",
        summary: "Source blocked",
        error: { code: "source_blocked", message: "Blocked source", retryable: true },
      }),
    );
    expect(s.run?.tools).toHaveLength(1);
    expect(s.run?.tools[0]).toMatchObject({
      invocationId: "inv-1",
      status: "error",
      output: "partial output",
      error: { code: "source_blocked", retryable: true },
    });
    expect(s.run?.blockedSources).toBe(1);

    s = deskReducer(s, tool("tool_queued", { invocation_id: "inv-2", tool_name: "PDF Writing & Export", status: "queued" }));
    s = deskReducer(s, tool("tool_completed", { invocation_id: "inv-2", tool_name: "PDF Writing & Export", status: "completed", summary: "Done" }));
    expect(s.run?.tools[1].status).toBe("completed");
    expect(s.run?.tools[1].output).toBe("");

    s = deskReducer(
      s,
      tool("tool_failed", {
        invocation_id: "inv-3",
        tool_name: "Web Fetch",
        status: "error",
        error: { code: "provider_unavailable", message: "Paused", retryable: true },
      }),
    );
    expect(s.run?.providerPaused).toBe(true);
  });

  it("handles research_activity, evidence_discovered dedupe, auditor bounded cycles, report drafts", () => {
    let s = stateWithRun({ lifecycleState: "executing", historyStatus: "In progress" });
    s = apply(
      s,
      { type: "EVENT", event: ev("research_activity", { stage: "market", summary: "Searching", status: "running" }) },
      { type: "EVENT", event: ev("research_activity", { stage: "market", summary: "Blocked", status: "error" }) },
    );
    expect(s.run?.activity).toHaveLength(2);
    expect(s.run?.providerPaused).toBe(true);

    const evidencePayload = {
      evidence_id: "ev1",
      source_url: "https://example.org/a",
      source_title: "Report A",
      retrieved_at: "2026-12-17T00:00:00Z",
      excerpt: "Excerpt",
      conflict_status: "none",
    };
    s = apply(
      s,
      { type: "EVENT", event: ev("evidence_discovered", evidencePayload) },
      { type: "EVENT", event: ev("evidence_discovered", evidencePayload) },
    );
    expect(s.run?.evidence).toHaveLength(1);

    s = apply(
      s,
      { type: "EVENT", event: ev("auditor_started", { cycle: 0, max_cycles: 2, state: "checking" }) },
      {
        type: "EVENT",
        event: ev("auditor_rework", {
          cycle: 1,
          max_cycles: 2,
          state: "rework",
          summary: "Needs evidence",
          findings: [{ finding_id: "f1", claim_id: "c1", issue_type: "unsupported", required_evidence: "Traceable source" }],
        }),
      },
    );
    expect(s.run?.auditor?.cycle).toBe(1);
    expect(s.run?.auditorFindings).toHaveLength(1);
    expect(s.live).toBe("Auditor checking · Rework cycle 1 of 2");
    s = deskReducer(s, {
      type: "EVENT",
      event: ev("auditor_completed", { cycle: 2, max_cycles: 2, state: "resolved", summary: "All supported" }),
    });
    expect(s.run?.auditor?.state).toBe("resolved");

    s = apply(
      s,
      { type: "EVENT", event: ev("report_section_delta", { report_id: "rep_1", section_id: "s1", section_type: "verified_findings", content_delta: "A " }) },
      { type: "EVENT", event: ev("report_section_delta", { report_id: "rep_1", section_id: "s1", section_type: "verified_findings", content_delta: "B", citation_evidence_ids: ["ev1"] }) },
      { type: "EVENT", event: ev("report_section_delta", { report_id: "rep_1", section_id: "s2", section_type: "estimates", content_delta: "Est" }) },
    );
    expect(s.run?.reportDrafts).toHaveLength(2);
    expect(s.run?.reportDrafts[0]).toMatchObject({ content: "A B", citationEvidenceIds: ["ev1"] });
  });

  it("reaches Completed with report and four sections, sets terminal/focus, ignores later events", () => {
    let s = stateWithRun({ lifecycleState: "auditing", historyStatus: "In progress" });
    const sections = [
      { section_id: "s1", section_type: "verified_findings", content: "Verified", citation_evidence_ids: ["ev1"] },
      { section_id: "s2", section_type: "estimates", content: "Estimates", citation_evidence_ids: [] },
      { section_id: "s3", section_type: "assumptions", content: "Assumptions", citation_evidence_ids: [] },
      { section_id: "s4", section_type: "unknowns_limitations", content: "Unknowns", citation_evidence_ids: [] },
    ];
    s = apply(
      s,
      {
        type: "EVENT",
        event: ev("report_completed", {
          report_id: "rep_1",
          outcome: "COMPLETED",
          generated_at: "2026-12-17T00:00:00Z",
          sections,
        }),
      },
      {
        type: "EVENT",
        event: ev("run_completed", {
          outcome: "COMPLETED",
          lifecycle_state: "completed",
          history_status: "Completed",
          report_id: "rep_1",
          completion_duration_ms: 1234,
        }),
      },
    );
    expect(s.run?.lifecycleState).toBe("completed");
    expect(s.run?.terminal).toBe(true);
    expect(s.run?.report?.sections).toHaveLength(4);
    expect(s.run?.pdfExportEligible).toBe(true);
    expect(s.run?.completionDurationMs).toBe(1234);
    expect(s.history[0].status).toBe("Completed");
    expect(s.focusRequest?.target).toBe("outcome");
    expect(s.run?.conversationStatus).toBe("Completed");

    const before = s;
    s = deskReducer(s, { type: "EVENT", event: ev("message_delta", { message_id: "m", delta: "late", done: false }) });
    expect(s).toBe(before);
  });

  it("handles completed_with_limitations with limitations notice", () => {
    let s = stateWithRun({ lifecycleState: "auditing", historyStatus: "In progress" });
    s = deskReducer(s, {
      type: "EVENT",
      event: ev("run_completed", {
        outcome: "COMPLETED_WITH_LIMITATIONS",
        lifecycle_state: "completed_with_limitations",
        history_status: "Completed with limitations",
        report_id: "rep_2",
        limitations_notice: "Two sources blocked.",
      }),
    });
    expect(s.run?.lifecycleState).toBe("completed_with_limitations");
    expect(s.run?.limitationsNotice).toBe("Two sources blocked.");
    expect(s.run?.pdfExportEligible).toBe(true);
    expect(s.history[0].status).toBe("Completed with limitations");
  });

  it("handles stopped with limitations and failed outcomes without report/PDF", () => {
    let s = stateWithRun({ lifecycleState: "executing", historyStatus: "In progress" });
    s = deskReducer(s, {
      type: "EVENT",
      event: ev("run_stopped", {
        outcome: "STOPPED_WITH_LIMITATIONS",
        lifecycle_state: "stopped_with_limitations",
        history_status: "Stopped with limitations",
        reason_code: "source_blocked",
        message: "Mandatory evidence was insufficient.",
        limitations_notice: "Gaps remain.",
      }),
    });
    expect(s.run?.terminal).toBe(true);
    expect(s.run?.pdfExportEligible).toBe(false);
    expect(s.run?.reportAvailable).toBe(false);
    expect(s.run?.reasonMessage).toBe("Mandatory evidence was insufficient.");
    expect(s.history[0].status).toBe("Stopped with limitations");

    let f = stateWithRun({ lifecycleState: "executing", historyStatus: "In progress" });
    f = deskReducer(f, {
      type: "EVENT",
      event: ev("run_failed", {
        outcome: "FAILED",
        lifecycle_state: "failed",
        history_status: "Failed",
        reason_code: "internal_error",
        message: "Unrecoverable failure.",
      }),
    });
    expect(f.run?.terminal).toBe(true);
    expect(f.run?.pdfExportEligible).toBe(false);
    expect(f.run?.failure?.retryAllowed).toBe(false);
    expect(f.history[0].status).toBe("Failed");
    expect(f.history[0].retryAllowed).toBe(false);
  });

  it("handles plan_failed and run_rejected terminal events with retry/focus", () => {
    let s = stateWithRun();
    s = deskReducer(s, {
      type: "EVENT",
      event: ev("plan_failed", {
        lifecycle_state: "failed",
        history_status: "Failed",
        failure_code: "plan_failed",
        message: "Provider unavailable.",
        retryable: true,
        retry_allowed: true,
      }),
    });
    expect(s.run?.terminal).toBe(true);
    expect(s.run?.failure).toMatchObject({ code: "plan_failed", retryAllowed: true });
    expect(s.history[0].status).toBe("Failed");
    expect(s.history[0].retryAllowed).toBe(true);

    let r = stateWithRun({ lifecycleState: "awaiting_approval", historyStatus: "Awaiting approval" });
    r = deskReducer(r, {
      type: "EVENT",
      event: ev("run_rejected", {
        decision: "rejected",
        decided_at: "2026-12-17T00:00:00Z",
        plan_version: 1,
        lifecycle_state: "rejected",
        history_status: "Rejected",
      }),
    });
    expect(r.run?.terminal).toBe(true);
    expect(r.focusRequest?.target).toBe("composer");
    expect(r.history[0].status).toBe("Rejected");
  });

  it("ignores malformed/unknown payloads and unknown events harmlessly", () => {
    let s = stateWithRun();
    const before = s;
    s = deskReducer(s, { type: "EVENT", event: ev("plan_ready", {}) });
    expect(s).toBe(before);
    s = deskReducer(s, { type: "EVENT", event: ev("plan_approved", { decision: "approved" }) });
    expect(s).toBe(before);
    s = deskReducer(s, { type: "EVENT", event: ev("run_failed", {}) });
    expect(s).toBe(before);
    s = deskReducer(s, { type: "ACTION_NOT_REAL" } as unknown as DeskAction);
    expect(s).toBe(before);
  });
});

describe("ResearchDeskReducer commands and history actions", () => {
  it("APPROVE_OK, REJECT_OK, COMMAND_FAILED, COMMAND_START", () => {
    let s = stateWithRun({
      lifecycleState: "awaiting_approval",
      historyStatus: "Awaiting approval",
      plan: {
        plan_version: 1,
        status: "awaiting_approval",
        tasks: [{ plan_task_id: "t1", title: "Market", description: "d", capability: "market_intelligence", sequence: 1 }],
      },
    });
    s = deskReducer(s, { type: "COMMAND_START", command: "approve" });
    expect(s.commandPending).toBe("approve");
    s = deskReducer(s, {
      type: "APPROVE_OK",
      result: {
        lifecycle_state: "executing",
        history_status: "In progress",
        approval: { decision: "approved", decided_at: "2026-12-17T00:00:00Z", plan_version: 1 },
      },
    });
    expect(s.commandPending).toBeNull();
    expect(s.run?.lifecycleState).toBe("executing");
    expect(s.history[0].status).toBe("In progress");

    s = deskReducer(s, { type: "COMMAND_START", command: "reject" });
    s = deskReducer(s, { type: "COMMAND_FAILED", kind: "reject", code: "invalid_state", message: "Nope" });
    expect(s.commandPending).toBeNull();
    expect(s.actionError?.message).toBe("Nope");

    let r = stateWithRun({
      lifecycleState: "awaiting_approval",
      historyStatus: "Awaiting approval",
      plan: { plan_version: 1, status: "awaiting_approval", tasks: [{ plan_task_id: "t", title: "T", description: "d", capability: "market_intelligence", sequence: 1 }] },
    });
    r = deskReducer(r, {
      type: "REJECT_OK",
      result: {
        lifecycle_state: "rejected",
        history_status: "Rejected",
        approval: { decision: "rejected", decided_at: "2026-12-17T00:00:00Z", plan_version: 1 },
      },
    });
    expect(r.run?.terminal).toBe(true);
    expect(r.focusRequest?.target).toBe("composer");
  });

  it("RETRY_OK creates a new linked run capability and history row, preserving inputs", () => {
    let s = stateWithRun({
      lifecycleState: "failed",
      historyStatus: "Failed",
      failure: { code: "plan_failed", message: "failed", retryAllowed: true },
      inputs: { idea: "tiffin idea", place: "Mysuru", objectives: "learn" },
    });
    const newCap = "cap_new_abcdefghijklmnopqrstuvwxyz0123456789";
    s = deskReducer(s, { type: "COMMAND_START", command: "retry" });
    s = deskReducer(s, {
      type: "RETRY_OK",
      response: {
        run_id: newCap,
        lifecycle_state: "planning",
        history_status: "Planning",
        created_at: "2026-12-17T00:00:00Z",
      },
      entry: { capability: newCap, label: "tiffin idea", status: "Planning", createdAt: "a", updatedAt: "a" },
    });
    expect(s.run?.capability).toBe(newCap);
    expect(s.run?.inputs.place).toBe("Mysuru");
    expect(s.history).toHaveLength(2);
    expect(s.history[0].capability).toBe(newCap);
    expect(s.commandPending).toBeNull();
  });

  it("STATE_RESTORED maps RunState fields including plan/report/evidence/failure", () => {
    const runState: RunState = {
      lifecycle_state: "completed_with_limitations",
      history_status: "Completed with limitations",
      outcome: "COMPLETED_WITH_LIMITATIONS",
      limitations_notice: "Notice",
      inputs: { idea: "tiffin", place: "Mysuru" },
      plan: { plan_version: 1, status: "awaiting_approval", tasks: [{ plan_task_id: "t", title: "T", description: "d", capability: "market_intelligence", sequence: 1 }] },
      approval: { decision: "approved", decided_at: "x", plan_version: 1 },
      auditor: { cycle: 1, max_cycles: 2, state: "resolved", summary: "ok" },
      active: false,
      retry_allowed: false,
      report_available: true,
      pdf_export_eligible: true,
      created_at: "x",
      updated_at: "y",
      completion_duration_ms: 10,
    };
    const report = {
      report_id: "rep_1",
      outcome: "COMPLETED_WITH_LIMITATIONS" as const,
      generated_at: "x",
      sections: [
        { section_id: "s1", section_type: "verified_findings" as const, content: "a", citation_evidence_ids: [] },
        { section_id: "s2", section_type: "estimates" as const, content: "b", citation_evidence_ids: [] },
        { section_id: "s3", section_type: "assumptions" as const, content: "c", citation_evidence_ids: [] },
        { section_id: "s4", section_type: "unknowns_limitations" as const, content: "d", citation_evidence_ids: [] },
      ],
    };
    const view = runViewFromState(runState, CAP, "label", report, [], ["gap"]);
    expect(view.plan?.status).toBe("approved");
    expect(view.report?.report_id).toBe("rep_1");
    expect(view.pdfExportEligible).toBe(true);
    expect(view.unresolvedGaps).toEqual(["gap"]);
    expect(view.auditor?.state).toBe("resolved");

    let s = stateWithRun();
    s = deskReducer(s, {
      type: "STATE_RESTORED",
      run: view,
      entry: { capability: CAP, label: "label", status: "Completed with limitations", createdAt: "a", updatedAt: "b" },
    });
    expect(s.view).toBe("conversation");
    expect(s.run?.report?.sections).toHaveLength(4);
    expect(s.history[0].status).toBe("Completed with limitations");
  });

  it("reconnecting/resuming/stream error state transitions", () => {
    let s = stateWithRun({ lifecycleState: "executing", historyStatus: "In progress" });
    s = deskReducer(s, { type: "STREAM_RECONNECTING", attempt: 1 });
    expect(s.run?.reconnecting).toBe(true);
    expect(s.run?.conversationStatus).toBe("Reconnecting");
    s = deskReducer(s, { type: "EVENT", event: ev("research_activity", { stage: "x", summary: "y" }) });
    expect(s.run?.reconnecting).toBe(false);
    expect(s.run?.conversationStatus).toBe("Researching");

    s = deskReducer(s, { type: "STREAM_RESUMING" });
    expect(s.run?.reconnecting).toBe(true);
    s = deskReducer(s, { type: "STREAM_ERROR", code: "interrupted", message: "lost", retryable: true });
    expect(s.run?.streamExhausted).toBe(true);
    expect(s.run?.reconnecting).toBe(true);
    s = deskReducer(s, { type: "STREAM_ERROR", code: "unauthorized_run", message: "no", retryable: false });
    expect(s.actionError?.kind).toBe("stream");
    expect(s.run?.reconnecting).toBe(false);
  });

  it("evidence, PDF, delete and reopen actions", () => {
    let s = stateWithRun({ lifecycleState: "completed", historyStatus: "Completed" });
    s = deskReducer(s, { type: "EVIDENCE_OK", items: [], unresolvedGaps: ["g"] });
    expect(s.run?.evidenceViewed).toBe(true);
    s = deskReducer(s, { type: "EVIDENCE_FAILED", message: "err" });
    expect(s.run?.evidenceError).toBe("err");
    s = deskReducer(s, { type: "PDF_START" });
    expect(s.pdfPending).toBe(true);
    s = deskReducer(s, { type: "PDF_FAILED", message: "bad" });
    expect(s.pdfPending).toBe(false);
    expect(s.pdfError).toBe("bad");
    s = deskReducer(s, { type: "PDF_START" });
    s = deskReducer(s, { type: "PDF_OK", filename: "a.pdf" });
    expect(s.pdfSuccess).toContain("a.pdf");

    const entry = s.history[0];
    s = deskReducer(s, { type: "OPEN_DELETE", entry });
    expect(s.deleteTarget?.capability).toBe(CAP);
    s = deskReducer(s, { type: "DELETE_START" });
    expect(s.deleting).toBe(true);
    s = deskReducer(s, { type: "DELETE_FAILED", message: "Could not delete" });
    expect(s.deleteError).toBe("Could not delete");
    expect(s.history).toHaveLength(1);
    s = deskReducer(s, { type: "DELETE_START" });
    s = deskReducer(s, { type: "DELETE_SUCCESS", capability: CAP });
    expect(s.history).toHaveLength(0);
    expect(s.deleteTarget).toBeNull();
    expect(s.view).toBe("new");
    expect(s.run).toBeNull();

    let c = stateWithRun();
    c = deskReducer(c, { type: "OPEN_DELETE", entry });
    c = deskReducer(c, { type: "CANCEL_DELETE" });
    expect(c.deleteTarget).toBeNull();
    c = deskReducer(c, { type: "REOPEN_FAILED", code: "not_found", message: "gone" });
    expect(c.actionError?.kind).toBe("reopen");
  });
});
