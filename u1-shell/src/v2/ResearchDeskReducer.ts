// ResearchDeskReducer: pure client state machine for S1-S17 (V2).
// Never stores rendered run capability strings in UI-facing fields (the
// capability lives on run.capability only for Authorization headers and is
// deliberately never selected by any component's text output).
import {
  ApprovalPayloadSchema,
  AuditorPayloadSchema,
  EvidencePayloadSchema,
  MessagePayloadSchema,
  PlanPayloadSchema,
  PlanningFailedPayloadSchema,
  ReportCompletedPayloadSchema,
  ReportSectionPayloadSchema,
  ResearchActivityPayloadSchema,
  RunOutcomePayloadSchema,
  StatusPayloadSchema,
  ToolPayloadSchema,
  isActiveLifecycle,
  type AuditorFinding,
  type AuditorView,
  type EvidenceItem,
  type HistoryStatus,
  type LifecycleState,
  type Outcome,
  type PlanView,
  type ReportView,
  type RunEvent,
  type RunState,
  type SectionType,
} from "./contracts";
import type { HistoryEntry } from "./HistoryIndex";
import { resolvePlace } from "../lib/PlaceResolver";

export type ConversationStatus =
  | "Building your research plan"
  | "Plan awaiting approval"
  | "Researching"
  | "Auditor checking"
  | "Reconnecting"
  | "Completed"
  | "Completed with limitations"
  | "Stopped with limitations"
  | "Failed"
  | "Rejected";

export interface ToolCard {
  invocationId: string;
  toolName: string;
  status: "queued" | "running" | "completed" | "error";
  summary: string;
  output: string;
  error?: { code: string; message: string; retryable: boolean };
}

export interface ActivityItem {
  stage: string;
  summary: string;
  status?: "queued" | "running" | "completed" | "error";
}

export interface MessageView {
  messageId: string;
  text: string;
  done: boolean;
}

export interface DraftSection {
  sectionId: string;
  sectionType: SectionType;
  content: string;
  citationEvidenceIds: string[];
}

export interface RunView {
  capability: string;
  label: string;
  lifecycleState: LifecycleState;
  historyStatus: HistoryStatus;
  conversationStatus: ConversationStatus;
  inputs: { idea: string; objectives?: string; constraints?: string; place?: string };
  plan: PlanView | null;
  approval: { decision: "approved" | "rejected"; decided_at: string; plan_version: number } | null;
  failure: { code?: string; message: string; retryAllowed: boolean } | null;
  outcome: Outcome | null;
  limitationsNotice: string | null;
  report: ReportView | null;
  reportDrafts: DraftSection[];
  evidence: EvidenceItem[];
  unresolvedGaps: string[];
  tools: ToolCard[];
  activity: ActivityItem[];
  messages: MessageView[];
  auditor: AuditorView | null;
  auditorFindings: AuditorFinding[];
  blockedSources: number;
  providerPaused: boolean;
  reconnecting: boolean;
  streamExhausted: boolean;
  terminal: boolean;
  reportId: string | null;
  reasonMessage: string | null;
  failureCode: string | null;
  pdfExportEligible: boolean;
  reportAvailable: boolean;
  completionDurationMs: number | null;
  evidenceViewed: boolean;
  evidenceError: string | null;
}

export type FieldName = "idea" | "objectives" | "constraints" | "place";

export interface FieldErrors {
  idea?: string;
  objectives?: string;
  constraints?: string;
  place?: string;
}

export interface ActionError {
  kind: "start" | "approve" | "reject" | "retry" | "pdf" | "evidence" | "reopen" | "stream" | "delete";
  code?: string;
  message: string;
}

export interface FocusRequest {
  target: "idea" | "objectives" | "constraints" | "place" | "composer" | "outcome" | "alert";
  nonce: number;
}

export interface DeskState {
  view: "new" | "conversation";
  run: RunView | null;
  composer: { idea: string; objectives: string; constraints: string; place: string };
  fieldErrors: FieldErrors;
  placePrompt: boolean;
  submitting: boolean;
  commandPending: null | "approve" | "reject" | "retry" | "resume" | "evidence";
  actionError: ActionError | null;
  privacyOpen: boolean;
  history: HistoryEntry[];
  historyUnavailable: boolean;
  live: string;
  drawerOpen: boolean;
  deleteTarget: HistoryEntry | null;
  deleteError: string | null;
  deleting: boolean;
  pdfPending: boolean;
  pdfError: string | null;
  pdfSuccess: string | null;
  focusRequest: FocusRequest | null;
  focusNonce: number;
}

export const initialDeskState: DeskState = {
  view: "new",
  run: null,
  composer: { idea: "", objectives: "", constraints: "", place: "" },
  fieldErrors: {},
  placePrompt: false,
  submitting: false,
  commandPending: null,
  actionError: null,
  privacyOpen: false,
  history: [],
  historyUnavailable: false,
  live: "",
  drawerOpen: false,
  deleteTarget: null,
  deleteError: null,
  deleting: false,
  pdfPending: false,
  pdfError: null,
  pdfSuccess: null,
  focusRequest: null,
  focusNonce: 0,
};

export type DeskAction =
  | { type: "HYDRATE_HISTORY"; entries: HistoryEntry[]; unavailable: boolean }
  | { type: "SET_FIELD"; field: FieldName; value: string }
  | { type: "VALIDATION_FAILED"; errors: FieldErrors; placePrompt?: boolean; focus: FocusRequest["target"] }
  | { type: "ASK_PLACE" }
  | { type: "SUBMIT_START" }
  | { type: "SUBMIT_FAILED"; code?: string; message: string }
  | { type: "CREATE_SUCCESS"; run: RunView; entry: HistoryEntry }
  | { type: "EVENT"; event: RunEvent }
  | { type: "STREAM_RECONNECTING"; attempt: number }
  | { type: "STREAM_ERROR"; code: string; message: string; retryable?: boolean }
  | { type: "STREAM_RESUMING" }
  | { type: "COMMAND_START"; command: "approve" | "reject" | "retry" | "resume" | "evidence" }
  | { type: "APPROVE_OK"; result: { lifecycle_state: LifecycleState; history_status: HistoryStatus; approval: RunView["approval"] } }
  | { type: "REJECT_OK"; result: { lifecycle_state: LifecycleState; history_status: HistoryStatus; approval: RunView["approval"] } }
  | { type: "RETRY_OK"; response: { run_id: string; lifecycle_state: LifecycleState; history_status: HistoryStatus; created_at: string }; entry: HistoryEntry }
  | { type: "COMMAND_FAILED"; kind: "approve" | "reject" | "retry"; code?: string; message: string }
  | { type: "STATE_RESTORED"; run: RunView; entry: HistoryEntry }
  | { type: "REOPEN_FAILED"; code?: string; message: string }
  | { type: "EVIDENCE_OK"; items: EvidenceItem[]; unresolvedGaps: string[] }
  | { type: "EVIDENCE_FAILED"; message: string }
  | { type: "PDF_START" }
  | { type: "PDF_OK"; filename: string }
  | { type: "PDF_FAILED"; message: string }
  | { type: "NEW_RESEARCH" }
  | { type: "OPEN_DELETE"; entry: HistoryEntry }
  | { type: "CANCEL_DELETE" }
  | { type: "DELETE_START" }
  | { type: "DELETE_FAILED"; message: string }
  | { type: "DELETE_SUCCESS"; capability: string }
  | { type: "SET_DRAWER"; open: boolean }
  | { type: "PRIVACY_OPEN" }
  | { type: "PRIVACY_CLOSE" }
  | { type: "ANNOUNCE"; message: string }
  | { type: "CLEAR_ACTION_ERROR" };

const MAX_IDEA = 4000;
const MAX_OBJECTIVES = 1000;
const MAX_CONSTRAINTS = 2000;
const MAX_PLACE = 200;

export function validateComposer(composer: DeskState["composer"]): FieldErrors {
  const errors: FieldErrors = {};
  if (composer.idea.trim().length === 0) {
    errors.idea = "Please enter a business idea before sending.";
  } else if (composer.idea.length > MAX_IDEA) {
    errors.idea = "Business idea must be 4,000 characters or fewer.";
  }
  if (composer.objectives.length > MAX_OBJECTIVES) {
    errors.objectives = "Objectives must be 1,000 characters or fewer.";
  }
  if (composer.constraints.length > MAX_CONSTRAINTS) {
    errors.constraints = "Constraints must be 2,000 characters or fewer.";
  }
  if (composer.place.length > MAX_PLACE) {
    errors.place = "Place must be 200 characters or fewer.";
  }
  return errors;
}

export function firstErrorField(errors: FieldErrors): FieldName | null {
  for (const f of ["idea", "objectives", "constraints", "place"] as const) {
    if (errors[f]) return f;
  }
  return null;
}

const LOCATION_STOP_WORDS = new Set([
  "the",
  "a",
  "an",
  "my",
  "your",
  "this",
  "that",
  "india",
  "business",
  "area",
  "market",
  "working",
  "professionals",
]);

/** Extract an explicit place named with in/near/around; never guesses a market. */
function extractPlaceFromIdea(idea: string): string | null {
  const re = /\b(?:in|near|around)\s+([A-Za-z][A-Za-z\u00C0-\u024F'’.\- ]{1,40}?)(?=\s+(?:for|with|and|to)\b|\s*[.!?,]|$)/gi;
  const matches = Array.from(idea.matchAll(re));
  for (let i = matches.length - 1; i >= 0; i -= 1) {
    const candidate = matches[i][1]?.trim().replace(/\s+/g, " ");
    if (!candidate) continue;
    const first = candidate.split(" ")[0]?.toLowerCase() ?? "";
    if (candidate.length >= 2 && !LOCATION_STOP_WORDS.has(first)) {
      return candidate
        .split(" ")
        .map((w) => (w.length > 0 ? w[0].toUpperCase() + w.slice(1) : w))
        .join(" ");
    }
  }
  return null;
}

/** Resolve the submitted place, taking it from text only when explicitly present. */
export function resolveSubmittedPlace(composer: DeskState["composer"]): { place: string | null; composer: DeskState["composer"] } {
  const typed = composer.place.trim();
  if (typed.length > 0) return { place: typed, composer };
  const extracted = extractPlaceFromIdea(composer.idea);
  if (extracted) {
    return { place: extracted, composer: { ...composer, place: extracted } };
  }
  const resolution = resolvePlace(composer.idea);
  if (resolution.kind === "place") {
    return { place: resolution.place, composer: { ...composer, place: resolution.place } };
  }
  return { place: null, composer };
}

export function conversationStatusFor(lifecycle: LifecycleState): ConversationStatus {
  switch (lifecycle) {
    case "submitted":
    case "planning":
      return "Building your research plan";
    case "awaiting_approval":
      return "Plan awaiting approval";
    case "executing":
      return "Researching";
    case "auditing":
    case "reworking":
      return "Auditor checking";
    case "rejected":
      return "Rejected";
    case "completed":
      return "Completed";
    case "completed_with_limitations":
      return "Completed with limitations";
    case "stopped_with_limitations":
      return "Stopped with limitations";
    case "failed":
      return "Failed";
  }
}

export function isTerminalLifecycle(lifecycle: LifecycleState): boolean {
  return !isActiveLifecycle(lifecycle);
}

export function makeRunView(params: {
  capability?: string;
  label?: string;
  inputs: RunView["inputs"];
  lifecycle: LifecycleState;
  history: HistoryStatus;
  now?: string;
}): RunView {
  const terminal = isTerminalLifecycle(params.lifecycle);
  return {
    capability: params.capability ?? "",
    label: params.label ?? "",
    lifecycleState: params.lifecycle,
    historyStatus: params.history,
    conversationStatus: conversationStatusFor(params.lifecycle),
    inputs: params.inputs,
    plan: null,
    approval: null,
    failure: null,
    outcome: null,
    limitationsNotice: null,
    report: null,
    reportDrafts: [],
    evidence: [],
    unresolvedGaps: [],
    tools: [],
    activity: [],
    messages: [],
    auditor: null,
    auditorFindings: [],
    blockedSources: 0,
    providerPaused: false,
    reconnecting: false,
    streamExhausted: false,
    terminal,
    reportId: null,
    reasonMessage: null,
    failureCode: null,
    pdfExportEligible: false,
    reportAvailable: false,
    completionDurationMs: null,
    evidenceViewed: false,
    evidenceError: null,
  };
}

export function runViewFromState(
  state: RunState,
  capability: string,
  label: string,
  report?: ReportView | null,
  evidenceItems?: EvidenceItem[],
  unresolvedGaps?: string[],
): RunView {
  const terminal = isTerminalLifecycle(state.lifecycle_state);
  const view = makeRunView({
    capability,
    label,
    inputs: state.inputs,
    lifecycle: state.lifecycle_state,
    history: state.history_status,
  });
  view.terminal = terminal;
  view.plan = state.plan ?? null;
  view.approval = state.approval ?? null;
  view.auditor = state.auditor ?? null;
  view.auditorFindings = state.auditor?.findings ?? [];
  view.outcome = state.outcome ?? null;
  view.limitationsNotice = state.limitations_notice ?? null;
  view.failure = state.failure_code || state.failure_reason
    ? { code: state.failure_code, message: state.failure_reason ?? "The research run could not continue.", retryAllowed: state.retry_allowed }
    : null;
  view.reasonMessage = state.failure_reason ?? null;
  view.failureCode = state.failure_code ?? null;
  view.reportAvailable = state.report_available;
  view.pdfExportEligible = state.pdf_export_eligible;
  view.reportId = report?.report_id ?? null;
  view.report = report ?? (state.report_available ? null : null);
  view.evidence = evidenceItems ?? [];
  view.unresolvedGaps = unresolvedGaps ?? [];
  view.completionDurationMs = state.completion_duration_ms ?? null;
  // Preserve a rejected/awaiting plan status in the view if present.
  if (state.plan && state.approval) {
    view.plan = { ...state.plan, status: state.approval.decision === "approved" ? "approved" : "rejected" };
  }
  return view;
}

function upsertHistory(entries: HistoryEntry[], capability: string, patch: Partial<HistoryEntry>): HistoryEntry[] {
  return entries.map((e) => (e.capability === capability ? { ...e, ...patch } : e));
}

function updateRun(state: DeskState, patch: Partial<RunView> & { live?: string }): DeskState {
  if (!state.run) return state;
  const { live, ...runPatch } = patch;
  const merged: RunView = { ...state.run, ...runPatch };
  if (!runPatch.conversationStatus && (runPatch.lifecycleState || runPatch.reconnecting === false)) {
    merged.conversationStatus = merged.reconnecting ? "Reconnecting" : conversationStatusFor(merged.lifecycleState);
  }
  const history = runPatch.historyStatus
    ? upsertHistory(state.history, merged.capability, {
        status: runPatch.historyStatus,
        updatedAt: new Date().toISOString(),
        ...(runPatch.failure ? { retryAllowed: merged.failure?.retryAllowed ?? false } : {}),
      })
    : state.history;
  return { ...state, run: merged, history, ...(live !== undefined ? { live } : {}) };
}

function updateTool(run: RunView, invocationId: string, patch: Partial<ToolCard>, fallback?: Partial<ToolCard>): ToolCard[] {
  const idx = run.tools.findIndex((t) => t.invocationId === invocationId);
  if (idx === -1) {
    return [
      ...run.tools,
      {
        invocationId,
        toolName: fallback?.toolName ?? "Tool",
        status: fallback?.status ?? "queued",
        summary: fallback?.summary ?? "",
        output: fallback?.output ?? "",
        ...patch,
      },
    ];
  }
  return run.tools.map((t, i) => (i === idx ? { ...t, ...patch } : t));
}

function applyEvent(state: DeskState, event: RunEvent): DeskState {
  if (!state.run || state.run.terminal) return state;
  const run = state.run;
  const p = event.payload;
  const base: Partial<RunView> = { reconnecting: false, streamExhausted: false };

  switch (event.event_type) {
    case "run_created":
    case "planning_started": {
      const parsed = StatusPayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      return {
        ...updateRun(state, {
          ...base,
          lifecycleState: parsed.data.lifecycle_state,
          historyStatus: parsed.data.history_status,
          live: "Building your research plan",
        }),
      };
    }
    case "plan_ready": {
      const parsed = PlanPayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      return {
        ...updateRun(state, {
          ...base,
          lifecycleState: parsed.data.lifecycle_state,
          historyStatus: parsed.data.history_status,
          plan: { plan_version: parsed.data.plan_version, status: "awaiting_approval", tasks: parsed.data.tasks },
          live: "Plan awaiting approval",
        }),
      };
    }
    case "plan_approved": {
      const parsed = ApprovalPayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      return {
        ...updateRun(state, {
          ...base,
          lifecycleState: parsed.data.lifecycle_state,
          historyStatus: parsed.data.history_status,
          approval: { decision: parsed.data.decision, decided_at: parsed.data.decided_at, plan_version: parsed.data.plan_version },
          plan: run.plan ? { ...run.plan, status: "approved" } : run.plan,
          live: "Plan approved. Research started.",
        }),
      };
    }
    case "run_rejected": {
      const parsed = ApprovalPayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      const next = updateRun(state, {
        ...base,
        lifecycleState: "rejected",
        historyStatus: "Rejected",
        approval: { decision: "rejected", decided_at: parsed.data.decided_at, plan_version: parsed.data.plan_version },
        plan: run.plan ? { ...run.plan, status: "rejected" } : run.plan,
        terminal: true,
        conversationStatus: "Rejected",
        live: "Plan rejected. Nothing was researched.",
      });
      return {
        ...next,
        focusRequest: { target: "composer", nonce: state.focusNonce + 1 },
        focusNonce: state.focusNonce + 1,
      };
    }
    case "plan_failed": {
      const parsed = PlanningFailedPayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      return {
        ...updateRun(state, {
          ...base,
          lifecycleState: "failed",
          historyStatus: "Failed",
          terminal: true,
          conversationStatus: "Failed",
          failure: { code: parsed.data.failure_code, message: parsed.data.message, retryAllowed: parsed.data.retry_allowed },
          reasonMessage: parsed.data.message,
          failureCode: parsed.data.failure_code,
          live: "Failed. Could not generate a research plan.",
        }),
      };
    }
    case "research_started": {
      const parsed = StatusPayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      return {
        ...updateRun(state, {
          ...base,
          lifecycleState: parsed.data.lifecycle_state,
          historyStatus: parsed.data.history_status,
          live: "Researching",
        }),
      };
    }
    case "research_activity": {
      const parsed = ResearchActivityPayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      const activity: ActivityItem = {
        stage: parsed.data.stage,
        summary: parsed.data.summary,
        ...(parsed.data.status ? { status: parsed.data.status } : {}),
      };
      return {
        ...updateRun(state, {
          ...base,
          activity: [...run.activity, activity],
          ...(parsed.data.status === "error" ? { providerPaused: true } : {}),
          live: parsed.data.status === "error" ? "Research paused." : undefined,
        }),
      };
    }
    case "message_start":
    case "message_delta":
    case "message_complete": {
      const parsed = MessagePayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      const idx = run.messages.findIndex((m) => m.messageId === parsed.data.message_id);
      let messages: MessageView[];
      if (idx === -1) {
        messages = [...run.messages, { messageId: parsed.data.message_id, text: parsed.data.text ?? parsed.data.delta ?? "", done: parsed.data.done }];
      } else {
        messages = run.messages.map((m, i) => {
          if (i !== idx) return m;
          const text = parsed.data.text !== undefined ? parsed.data.text : m.text + (parsed.data.delta ?? "");
          return { ...m, text, done: parsed.data.done };
        });
      }
      return updateRun(state, { ...base, messages });
    }
    case "tool_queued":
    case "tool_started":
    case "tool_output_delta":
    case "tool_completed":
    case "tool_failed": {
      const parsed = ToolPayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      const d = parsed.data;
      const existing = run.tools.find((t) => t.invocationId === d.invocation_id);
      const output = d.output_delta ? (existing?.output ?? "") + d.output_delta : existing?.output ?? "";
      const patch: Partial<ToolCard> = {
        toolName: d.tool_name,
        status: d.status,
        summary: d.summary ?? existing?.summary ?? "",
        output,
        ...(d.error ? { error: { code: d.error.code, message: d.error.message, retryable: d.error.retryable } } : {}),
      };
      const isSourceFailure = d.status === "error" && d.error && /^(source_|rate_limited|provider_)/.test(d.error.code);
      const providerFailure = d.status === "error" && d.error && /^provider_/.test(d.error.code);
      return {
        ...updateRun(state, {
          ...base,
          tools: updateTool(run, d.invocation_id, patch, { toolName: d.tool_name, status: d.status, summary: patch.summary ?? "", output }),
          ...(isSourceFailure && !providerFailure ? { blockedSources: run.blockedSources + 1 } : {}),
          ...(providerFailure ? { providerPaused: true } : {}),
          live: `Tool ${d.tool_name}: ${d.status}`,
        }),
      };
    }
    case "evidence_discovered": {
      const parsed = EvidencePayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      const d = parsed.data;
      if (run.evidence.some((e) => e.evidence_id === d.evidence_id)) return updateRun(state, { ...base });
      const item: EvidenceItem = {
        evidence_id: d.evidence_id,
        source_url: d.source_url,
        source_title: d.source_title,
        retrieved_at: d.retrieved_at,
        excerpt: d.excerpt,
        conflict_status: d.conflict_status ?? "none",
      };
      return updateRun(state, { ...base, evidence: [...run.evidence, item], live: "Evidence source added." });
    }
    case "auditor_started":
    case "auditor_rework":
    case "auditor_completed": {
      const parsed = AuditorPayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      const d = parsed.data;
      const auditor: AuditorView = {
        cycle: d.cycle,
        max_cycles: d.max_cycles,
        state: d.state,
        ...(d.summary ? { summary: d.summary } : {}),
        ...(d.findings ? { findings: d.findings } : {}),
      };
      const live =
        d.state === "rework"
          ? `Auditor checking · Rework cycle ${d.cycle} of 2`
          : d.state === "resolved"
            ? "Auditor checking complete"
            : d.state === "stopped"
              ? "Auditor stopped"
              : "Auditor checking";
      return updateRun(state, {
        ...base,
        auditor,
        auditorFindings: d.findings ?? run.auditorFindings,
        // Auditor events report the lifecycle via their state; keep lifecycle state truthful.
        ...(event.event_type === "auditor_started" ? { lifecycleState: "auditing" as LifecycleState } : {}),
        live,
      });
    }
    case "report_section_delta": {
      const parsed = ReportSectionPayloadSchema.safeParse(p);
      if (!parsed.success) return updateRun(state, base);
      const d = parsed.data;
      const idx = run.reportDrafts.findIndex((s) => s.sectionId === d.section_id);
      let reportDrafts: DraftSection[];
      if (idx === -1) {
        reportDrafts = [
          ...run.reportDrafts,
          {
            sectionId: d.section_id,
            sectionType: d.section_type,
            content: d.content_delta,
            citationEvidenceIds: d.citation_evidence_ids ?? [],
          },
        ];
      } else {
        reportDrafts = run.reportDrafts.map((s, i) =>
          i === idx
            ? {
                ...s,
                content: s.content + d.content_delta,
                citationEvidenceIds: d.citation_evidence_ids?.length ? d.citation_evidence_ids : s.citationEvidenceIds,
              }
            : s,
        );
      }
      return updateRun(state, { ...base, reportDrafts });
    }
    case "report_completed": {
      const parsed = ReportCompletedPayloadSchema.safeParse(p);
      if (!parsed.success) return updateRun(state, base);
      const d = parsed.data;
      const report: ReportView = {
        report_id: d.report_id,
        outcome: d.outcome,
        generated_at: d.generated_at,
        ...(d.limitations_notice ? { limitations_notice: d.limitations_notice } : {}),
        sections: d.sections,
      };
      return updateRun(state, {
        ...base,
        report,
        reportId: d.report_id,
        reportAvailable: true,
        outcome: d.outcome,
        ...(d.limitations_notice ? { limitationsNotice: d.limitations_notice } : {}),
      });
    }
    case "run_completed": {
      const parsed = RunOutcomePayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      const d = parsed.data;
      const pdfEligible = d.outcome === "COMPLETED" || d.outcome === "COMPLETED_WITH_LIMITATIONS";
      const next = updateRun(state, {
        ...base,
        outcome: d.outcome,
        lifecycleState: d.lifecycle_state,
        historyStatus: d.history_status,
        terminal: true,
        conversationStatus: conversationStatusFor(d.lifecycle_state),
        limitationsNotice: d.limitations_notice ?? run.limitationsNotice,
        reportAvailable: d.outcome === "COMPLETED" || d.outcome === "COMPLETED_WITH_LIMITATIONS",
        pdfExportEligible: pdfEligible,
        reportId: d.report_id ?? run.reportId,
        completionDurationMs: d.completion_duration_ms ?? run.completionDurationMs,
        ...(d.lifecycle_state === "completed_with_limitations" && d.limitations_notice
          ? { limitationsNotice: d.limitations_notice }
          : {}),
        live: `${d.history_status}.`,
      });
      return {
        ...next,
        focusRequest: { target: "outcome", nonce: state.focusNonce + 1 },
        focusNonce: state.focusNonce + 1,
      };
    }
    case "run_stopped": {
      const parsed = RunOutcomePayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      const d = parsed.data;
      const next = updateRun(state, {
        ...base,
        outcome: d.outcome,
        lifecycleState: d.lifecycle_state,
        historyStatus: d.history_status,
        terminal: true,
        conversationStatus: "Stopped with limitations",
        reasonMessage: d.message ?? d.reason_code ?? "Research stopped because usable evidence was insufficient.",
        failureCode: d.reason_code ?? null,
        limitationsNotice: d.limitations_notice ?? d.message ?? null,
        report: null,
        reportAvailable: false,
        pdfExportEligible: false,
        completionDurationMs: d.completion_duration_ms ?? run.completionDurationMs,
        live: "Stopped with limitations.",
      });
      return {
        ...next,
        focusRequest: { target: "outcome", nonce: state.focusNonce + 1 },
        focusNonce: state.focusNonce + 1,
      };
    }
    case "run_failed": {
      const parsed = RunOutcomePayloadSchema.safeParse(p);
      if (!parsed.success) return state;
      const d = parsed.data;
      const next = updateRun(state, {
        ...base,
        outcome: d.outcome,
        lifecycleState: d.lifecycle_state,
        historyStatus: d.history_status,
        terminal: true,
        conversationStatus: "Failed",
        reasonMessage: d.message ?? d.reason_code ?? "The research run could not continue.",
        failureCode: d.reason_code ?? null,
        failure: { code: d.reason_code, message: d.message ?? "The research run could not continue.", retryAllowed: false },
        report: null,
        reportAvailable: false,
        pdfExportEligible: false,
        completionDurationMs: d.completion_duration_ms ?? run.completionDurationMs,
        live: "Failed.",
      });
      return {
        ...next,
        focusRequest: { target: "outcome", nonce: state.focusNonce + 1 },
        focusNonce: state.focusNonce + 1,
      };
    }
    default:
      return updateRun(state, base);
  }
}

export function deskReducer(state: DeskState, action: DeskAction): DeskState {
  switch (action.type) {
    case "HYDRATE_HISTORY":
      return { ...state, history: action.entries, historyUnavailable: action.unavailable };

    case "SET_FIELD": {
      const composer = { ...state.composer, [action.field]: action.value };
      const fieldErrors = { ...state.fieldErrors };
      delete fieldErrors[action.field];
      const placePrompt = action.field === "place" && action.value.trim().length > 0 ? false : state.placePrompt;
      return { ...state, composer, fieldErrors, placePrompt };
    }

    case "VALIDATION_FAILED": {
      const nonce = state.focusNonce + 1;
      return {
        ...state,
        fieldErrors: action.errors,
        placePrompt: action.placePrompt ?? false,
        focusRequest: { target: action.focus, nonce },
        focusNonce: nonce,
        live:
          action.placePrompt
            ? "Which place is this idea for? Add a place so no default market is assumed."
            : "Some fields need attention before sending.",
      };
    }

    case "ASK_PLACE": {
      const nonce = state.focusNonce + 1;
      return {
        ...state,
        placePrompt: true,
        focusRequest: { target: "place", nonce },
        focusNonce: nonce,
        live: "Which place is this idea for? Add a place so no default market is assumed.",
      };
    }

    case "SUBMIT_START":
      return { ...state, submitting: true, actionError: null, fieldErrors: {}, placePrompt: false };

    case "SUBMIT_FAILED":
      return {
        ...state,
        submitting: false,
        actionError: { kind: "start", code: action.code, message: action.message },
        live: action.message,
      };

    case "CREATE_SUCCESS":
      return {
        ...state,
        view: "conversation",
        run: action.run,
        history: [action.entry, ...state.history.filter((e) => e.capability !== action.entry.capability)],
        submitting: false,
        actionError: null,
        commandPending: null,
        pdfError: null,
        pdfSuccess: null,
        live: "Building your research plan",
      };

    case "EVENT":
      return applyEvent(state, action.event);

    case "STREAM_RECONNECTING":
      if (!state.run || state.run.terminal) return state;
      return updateRun(state, {
        reconnecting: true,
        conversationStatus: "Reconnecting",
        live: "Reconnecting to your research run.",
      });

    case "STREAM_RESUMING":
      if (!state.run || state.run.terminal) return state;
      return updateRun(state, { reconnecting: true, conversationStatus: "Reconnecting", live: "Resuming research." });

    case "STREAM_ERROR": {
      if (!state.run || state.run.terminal) return state;
      const provider = action.code === "provider_unavailable" || action.code === "provider_timeout";
      if (action.code === "interrupted" || action.retryable !== false) {
        return updateRun(state, {
          reconnecting: true,
          streamExhausted: true,
          conversationStatus: "Reconnecting",
          ...(provider ? { providerPaused: true } : {}),
          live: action.message,
        });
      }
      return {
        ...state,
        run: { ...state.run, reconnecting: false, streamExhausted: true, providerPaused: provider },
        actionError: { kind: "stream", code: action.code, message: action.message },
        live: action.message,
      };
    }

    case "COMMAND_START":
      return { ...state, commandPending: action.command, actionError: null };

    case "APPROVE_OK": {
      if (!state.run) return state;
      return updateRun(
        { ...state, commandPending: null, actionError: null },
        {
          lifecycleState: action.result.lifecycle_state,
          historyStatus: action.result.history_status,
          approval: action.result.approval,
          plan: state.run.plan ? { ...state.run.plan, status: "approved" } : state.run.plan,
          live: "Plan approved. Research started.",
        },
      );
    }

    case "REJECT_OK": {
      if (!state.run) return state;
      const nonce = state.focusNonce + 1;
      return {
        ...updateRun(
          { ...state, commandPending: null, actionError: null },
          {
            lifecycleState: "rejected",
            historyStatus: "Rejected",
            approval: action.result.approval,
            plan: state.run.plan ? { ...state.run.plan, status: "rejected" } : state.run.plan,
            terminal: true,
            conversationStatus: "Rejected",
            live: "Plan rejected. Nothing was researched.",
          },
        ),
        focusRequest: { target: "composer", nonce },
        focusNonce: nonce,
      };
    }

    case "RETRY_OK": {
      const inputs = state.run?.inputs ?? {
        idea: state.composer.idea,
        ...(state.composer.objectives ? { objectives: state.composer.objectives } : {}),
        ...(state.composer.constraints ? { constraints: state.composer.constraints } : {}),
        ...(state.composer.place ? { place: state.composer.place } : {}),
      };
      const run = makeRunView({
        capability: action.response.run_id,
        label: action.entry.label,
        inputs,
        lifecycle: action.response.lifecycle_state,
        history: action.response.history_status,
      });
      return {
        ...state,
        view: "conversation",
        run,
        history: [action.entry, ...state.history.filter((e) => e.capability !== action.entry.capability)],
        commandPending: null,
        actionError: null,
        live: "Building your research plan",
      };
    }

    case "COMMAND_FAILED":
      return {
        ...state,
        commandPending: null,
        actionError: { kind: action.kind, code: action.code, message: action.message },
        live: action.message,
      };

    case "STATE_RESTORED":
      return {
        ...state,
        view: "conversation",
        run: action.run,
        actionError: null,
        commandPending: null,
        pdfError: null,
        pdfSuccess: null,
        history: state.history.map((e) => (e.capability === action.entry.capability ? action.entry : e)),
        live: "Opened saved research run.",
      };

    case "REOPEN_FAILED":
      return {
        ...state,
        actionError: { kind: "reopen", code: action.code, message: action.message },
        live: action.message,
      };

    case "EVIDENCE_OK":
      if (!state.run) return state;
      return updateRun(
        { ...state, commandPending: null },
        { evidence: action.items, unresolvedGaps: action.unresolvedGaps, evidenceViewed: true, evidenceError: null },
      );

    case "EVIDENCE_FAILED":
      if (!state.run) return state;
      return updateRun(
        { ...state, commandPending: null, actionError: { kind: "evidence", message: action.message } },
        { evidenceError: action.message, evidenceViewed: true },
      );

    case "PDF_START":
      return { ...state, pdfPending: true, pdfError: null, pdfSuccess: null };

    case "PDF_OK":
      return { ...state, pdfPending: false, pdfError: null, pdfSuccess: `PDF downloaded: ${action.filename}` };

    case "PDF_FAILED":
      return { ...state, pdfPending: false, pdfError: action.message, pdfSuccess: null };

    case "NEW_RESEARCH":
      return {
        ...state,
        view: "new",
        run: null,
        composer: { idea: "", objectives: "", constraints: "", place: "" },
        fieldErrors: {},
        placePrompt: false,
        submitting: false,
        commandPending: null,
        actionError: null,
        pdfPending: false,
        pdfError: null,
        pdfSuccess: null,
        drawerOpen: false,
        live: "New research.",
      };

    case "OPEN_DELETE":
      return { ...state, deleteTarget: action.entry, deleteError: null };

    case "CANCEL_DELETE":
      return { ...state, deleteTarget: null, deleteError: null, deleting: false };

    case "DELETE_START":
      return { ...state, deleting: true, deleteError: null };

    case "DELETE_FAILED":
      return { ...state, deleting: false, deleteError: action.message };

    case "DELETE_SUCCESS": {
      const history = state.history.filter((e) => e.capability !== action.capability);
      const isCurrent = state.run?.capability === action.capability;
      return {
        ...state,
        history,
        deleteTarget: null,
        deleteError: null,
        deleting: false,
        live: "Research run deleted.",
        ...(isCurrent
          ? {
              view: "new" as const,
              run: null,
              composer: { idea: "", objectives: "", constraints: "", place: "" },
              fieldErrors: {},
              placePrompt: false,
              commandPending: null,
              actionError: null,
            }
          : {}),
      };
    }

    case "SET_DRAWER":
      return { ...state, drawerOpen: action.open };

    case "PRIVACY_OPEN":
      return { ...state, privacyOpen: true };

    case "PRIVACY_CLOSE":
      return { ...state, privacyOpen: false };

    case "ANNOUNCE":
      return { ...state, live: action.message };

    case "CLEAR_ACTION_ERROR":
      return { ...state, actionError: null };

    default:
      return state;
  }
}
