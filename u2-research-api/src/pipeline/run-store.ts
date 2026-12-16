/**
 * The in-memory run store (entities.md ResearchRun; BR6.5 — the server
 * persists nothing). Runs live in a Map for the life of the instance; a cold
 * start loses in-flight runs, which is legal (client never saves failures).
 */
import type { ReportPayload, RunEvent, StartRunRequest, Section } from "@/lib/schemas";

export type RunState = "created" | "streaming" | "complete" | "interrupted" | "failed";

export interface SectorSpec {
  sector: string;
  queries: string[];
  sourceHints: string[];
  contactsSeeds: string[];
  /** OpenStreetMap tag unions [key, value] for the local-supply source class (FR9). */
  osmTags?: Array<[string, string]>;
}

export interface RunRecord {
  runId: string;
  state: RunState;
  request: StartRunRequest;
  shortlist: SectorSpec[];
  seq: number;
  events: RunEvent[];
  sections: Section[];
  draft: ReportPayload | null;
  partialKeys: Set<string>;
  startedAt: string;
  endedAt: string | null;
  listeners: Set<(event: RunEvent) => void>;
  modelRetries: number;
  feedDead: number;
  feedRetried: number;
  /** Heartbeat updated on every emitted event / keepalive tick (mobile reconnect). */
  lastBeat?: number;
  /** Generation counter: a restarted pipeline invalidates any stale runner. */
  pipelineGen?: number;
  /** Promise of the currently running pipeline (or undefined). */
  pipelinePromise?: Promise<void>;
}

type Store = Map<string, RunRecord>;
const globalForStore = globalThis as unknown as { __sbdcRunStore?: Store };
const store: Store = (globalForStore.__sbdcRunStore ??= new Map());

export function createRun(runId: string, request: StartRunRequest, shortlist: SectorSpec[]): RunRecord {
  const record: RunRecord = {
    runId,
    state: "created",
    request,
    shortlist,
    seq: 0,
    events: [],
    sections: [],
    draft: null,
    partialKeys: new Set(),
    startedAt: new Date().toISOString(),
    endedAt: null,
    listeners: new Set(),
    modelRetries: 0,
    feedDead: 0,
    feedRetried: 0,
  };
  store.set(runId, record);
  return record;
}

export function getRun(runId: string): RunRecord | undefined {
  return store.get(runId);
}

export function allRuns(): RunRecord[] {
  return [...store.values()];
}

/** Assign the next monotonic seq and append the event (BR2.1). */
export type WithoutSeq<T> = T extends unknown ? Omit<T, "seq"> : never;

export function appendEvent(
  record: RunRecord,
  event: WithoutSeq<RunEvent> & { seq?: number },
): RunEvent {
  record.seq += 1;
  const full = { ...event, seq: record.seq } as RunEvent;
  record.events.push(full);
  for (const listener of record.listeners) listener(full);
  return full;
}

export function setState(record: RunRecord, state: RunState): void {
  record.state = state;
  if (state === "complete" || state === "interrupted" || state === "failed") {
    record.endedAt = new Date().toISOString();
  }
}

export function isTerminal(state: RunState): boolean {
  return state === "complete" || state === "interrupted" || state === "failed";
}

/** Convenience for tests and the pdf route. */
export function resetStore(): void {
  store.clear();
}
