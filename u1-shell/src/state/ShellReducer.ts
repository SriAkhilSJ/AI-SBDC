// ShellReducer: the single authority over run state (NFR4.1).
// - single-flight: SUBMIT only from idle
// - result only on a validated `complete` event carrying a ReportPayload
// - error/degradation states never render as finished
// - save-on-complete is App-side, driven by entering `result`
import type { ProblemCode, ReportPayload, RunEvent, Section } from "../lib/contracts";

export type Phase =
  | "idle"
  | "submitting"
  | "streaming"
  | "result"
  | "history"
  | "error"
  | "degradation";

export interface SectionView {
  key: string;
  title: string;
  content: string;
  partial: boolean;
  /** true while the previous event for this key declared continuation "more" */
  more: boolean;
  /** Source URLs used for this section (FR8). */
  citations?: string[];
}

/** A section still being typed by the model (live `delta` buffer). */
export interface DraftView {
  key: string;
  title: string;
  text: string;
}

export interface ShellState {
  phase: Phase;
  text: string;
  place: string | null;
  placeAsk: boolean;
  depth: "short" | "deep";
  hint: string | null;
  recap: string;
  progress: string[];
  sections: SectionView[];
  drafts: DraftView[];
  report: ReportPayload | null;
  blockCode: ProblemCode | null;
  live: string;
  announcedSections: number;
  saveNotice: string | null;
  historyTick: number;
  request: { text: string; place: string; depth: "short" | "deep" } | null;
}

export type ShellAction =
  | { type: "SET_TEXT"; text: string }
  | { type: "SET_DEPTH"; depth: "short" | "deep" }
  | { type: "SET_PLACE"; place: string }
  | { type: "ASK_PLACE" }
  | { type: "SUBMIT" }
  | { type: "SUBMIT_REJECTED"; message: string }
  | { type: "ACCEPTED" }
  | { type: "EVENT"; event: RunEvent }
  | { type: "ERROR"; code: ProblemCode }
  | { type: "RETRY" }
  | { type: "OPEN_HISTORY"; report: ReportPayload }
  | { type: "NEW_RESEARCH" }
  | { type: "SAVE_FAILED"; reason: string }
  | { type: "HISTORY_SAVED" }
  | { type: "ANNOUNCE"; message: string }
  | { type: "CLEAR_NOTICE" };

export const initialState: ShellState = {
  phase: "idle",
  text: "",
  place: null,
  placeAsk: false,
  depth: "short",
  hint: null,
  recap: "",
  progress: [],
  sections: [],
  drafts: [],
  report: null,
  blockCode: null,
  live: "",
  announcedSections: 0,
  saveNotice: null,
  historyTick: 0,
  request: null,
};

export function isValidInput(text: string, place: string | null): string | null {
  if (text.trim().length === 0) return "Type your business idea first.";
  if (text.length > 4000) return "Keep it under 4000 characters.";
  if (!place || place.trim().length === 0) return "Tell us which place this is for.";
  return null;
}

function upsertSection(sections: SectionView[], section: Section): SectionView[] {
  const incoming: SectionView = {
    key: section.key,
    title: section.title,
    content: section.content,
    partial: section.partial === true,
    more: section.continuation === "more",
    citations: section.citations && section.citations.length > 0 ? section.citations : undefined,
  };
  const idx = sections.findIndex((s) => s.key === section.key);
  if (idx === -1) return [...sections, incoming];
  const existing = sections[idx];
  const merged: SectionView = {
    key: existing.key,
    title: incoming.title || existing.title,
    // append when the previous same-key event declared continuation "more"
    content: existing.more ? existing.content + incoming.content : incoming.content,
    partial: existing.partial || incoming.partial,
    more: incoming.more,
    citations: incoming.citations ?? existing.citations,
  };
  const next = sections.slice();
  next[idx] = merged;
  return next;
}

export function shellReducer(state: ShellState, action: ShellAction): ShellState {
  switch (action.type) {
    case "SET_TEXT":
      return { ...state, text: action.text, hint: null };

    case "SET_DEPTH":
      return { ...state, depth: action.depth };

    case "SET_PLACE":
      return {
        ...state,
        place: action.place,
        placeAsk: false,
        hint: null,
        live: `Place set to ${action.place}`,
      };

    case "ASK_PLACE":
      if (state.phase !== "idle") return state;
      return { ...state, placeAsk: true, hint: null, live: "Which place is this for?" };

    case "SUBMIT": {
      if (state.phase !== "idle") return state; // single-flight guard
      const invalid = isValidInput(state.text, state.place);
      if (invalid) return { ...state, hint: invalid };
      return {
        ...state,
        phase: "submitting",
        hint: null,
        saveNotice: null,
        blockCode: null,
        progress: [],
        sections: [],
        report: null,
        announcedSections: 0,
        recap: state.text.trim(),
        request: { text: state.text, place: state.place as string, depth: state.depth },
        live: "",
      };
    }

    case "SUBMIT_REJECTED":
      // Whole-request reject stays in the composer (contract: 400 validation).
      if (state.phase !== "submitting") return state;
      return { ...state, phase: "idle", hint: action.message };

    case "ACCEPTED":
      if (state.phase !== "submitting") return state;
      return { ...state, phase: "streaming", live: "Research started." };

    case "EVENT": {
      if (state.phase !== "streaming") return state;
      const event = action.event;
      switch (event.type) {
        case "progress":
          return { ...state, progress: [...state.progress, event.text] };
        case "delta": {
          // Live typing buffer: append the model's streamed increment.
          const idx = state.drafts.findIndex((d) => d.key === event.key);
          const drafts =
            idx === -1
              ? [...state.drafts, { key: event.key, title: event.title, text: event.text }]
              : state.drafts.map((d, i) => (i === idx ? { ...d, text: d.text + event.text } : d));
          return { ...state, drafts };
        }
        case "section":
        case "partial": {
          const sections = upsertSection(state.sections, event.section);
          return {
            ...state,
            sections,
            // The validated section replaces the typed draft for this key.
            drafts: state.drafts.filter((d) => d.key !== event.section.key),
            live: `Section complete: ${event.section.title}`,
          };
        }
        case "complete": {
          // Terminal-event gate: only a valid ReportPayload reaches `result`.
          if (!event.report || typeof event.report !== "object") return state;
          return {
            ...state,
            phase: "result",
            report: event.report,
            blockCode: null,
            live: "Research complete.",
          };
        }
        case "error":
          return applyError(state, event.error.code);
        default:
          return state; // unknown event types are ignored (NFR4.3)
      }
    }

    case "ERROR":
      if (state.phase !== "streaming" && state.phase !== "submitting") return state;
      return applyError(state, action.code);

    case "RETRY":
      if (state.phase !== "error" && state.phase !== "degradation") return state;
      return {
        ...state,
        phase: "submitting",
        blockCode: null,
        hint: null,
        progress: [],
        sections: [],
        announcedSections: 0,
        live: "",
        request: state.request
          ? { ...state.request }
          : { text: state.text, place: state.place as string, depth: state.depth },
      };

    case "OPEN_HISTORY":
      return {
        ...state,
        phase: "history",
        report: action.report,
        // A restored case file is the report only — clear any previous run's
        // streamed notes so they can never bleed into the restored view/PDF.
        sections: [],
        drafts: [],
        progress: [],
        recap: "",
        live: "Opened a saved case file.",
      };

    case "NEW_RESEARCH":
      return {
        ...initialState,
        place: state.place,
        depth: state.depth,
        live: "New research.",
      };

    case "SAVE_FAILED":
      return { ...state, saveNotice: action.reason, historyTick: state.historyTick + 1 };

    case "HISTORY_SAVED":
      return { ...state, saveNotice: null, historyTick: state.historyTick + 1 };

    case "ANNOUNCE":
      return { ...state, live: action.message };

    case "CLEAR_NOTICE":
      return { ...state, saveNotice: null };

    default:
      return state;
  }
}

function applyError(state: ShellState, code: ProblemCode): ShellState {
  const phase: Phase = code === "unavailable" || code === "retryable" ? "degradation" : "error";
  const live =
    code === "unavailable"
      ? "Research is temporarily unavailable."
      : code === "retryable"
        ? "Taking longer than usual."
        : "The research run was interrupted.";
  return { ...state, phase, blockCode: code, live };
}
