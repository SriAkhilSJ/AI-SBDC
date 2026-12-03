// HistoryStore: localStorage only (FD Q2 A / Q4 A). Index/payload split,
// cap 50 with silent eviction, versioned records, migrate-forward,
// validate-on-read (NFR3.4), quota path (NFR4.2 / RES1).
import { ReportPayloadSchema, type ReportPayload } from "./contracts";
import { mark } from "./PerfMarks";

export const HISTORY_KEY = "sbdc.history";
export const HISTORY_VERSION = 1;
export const HISTORY_CAP = 50;

interface HistoryRecordV1 {
  version: 1;
  savedAt: string;
  report: ReportPayload;
}

export type HistoryRecord = HistoryRecordV1;

export interface HistoryMeta {
  runId: string;
  sector: string;
  place: string;
  savedAt: string;
}

export type SaveResult = { ok: true } | { ok: false; reason: "quota" | "unavailable" };

function isRecordV1(value: unknown): value is HistoryRecordV1 {
  if (typeof value !== "object" || value === null) return false;
  const v = value as Record<string, unknown>;
  if (v.version !== HISTORY_VERSION) return false;
  if (typeof v.savedAt !== "string" || Number.isNaN(Date.parse(v.savedAt))) return false;
  return ReportPayloadSchema.safeParse(v.report).success;
}

/** Known-version migration chain: v0 (no version) → v1. Unknown → null (discard). */
function migrate(raw: unknown): HistoryRecord | null {
  if (raw === null || typeof raw !== "object") return null;
  const v = raw as Record<string, unknown>;
  if (v.version === HISTORY_VERSION) return isRecordV1(raw) ? raw : null;
  if (v.version === undefined) {
    // v0: { report } only
    const candidate: HistoryRecordV1 = {
      version: HISTORY_VERSION,
      savedAt: new Date().toISOString(),
      report: v.report as ReportPayload,
    };
    return isRecordV1(candidate) ? candidate : null;
  }
  return null; // future/unknown versions: discard (never render unvalidated)
}

function readRaw(): string | null {
  return window.localStorage.getItem(HISTORY_KEY);
}

function parseAll(): { records: HistoryRecord[]; corrupt: boolean } {
  const raw = readRaw();
  if (raw === null) return { records: [], corrupt: false };
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return { records: [], corrupt: true };
  }
  if (!Array.isArray(parsed)) return { records: [], corrupt: true };
  const records: HistoryRecord[] = [];
  for (const entry of parsed) {
    const migrated = migrate(entry);
    if (migrated) records.push(migrated);
    // failures are discarded silently (NFR3.4)
  }
  return { records, corrupt: false };
}

function writeAll(records: HistoryRecord[]): void {
  window.localStorage.setItem(HISTORY_KEY, JSON.stringify(records));
}

export const HistoryStore = {
  /** Metadata index for the sidebar, newest first. */
  list(): HistoryMeta[] {
    markHistoryRead();
    const { records } = parseAll();
    return records
      .slice()
      .sort((a, b) => b.savedAt.localeCompare(a.savedAt))
      .map((r) => ({
        runId: r.report.runId,
        sector: r.report.sector,
        place: r.report.place,
        savedAt: r.savedAt,
      }));
  },

  get(runId: string): ReportPayload | null {
    const { records } = parseAll();
    const found = records.find((r) => r.report.runId === runId);
    return found ? found.report : null;
  },

  /** Save-on-complete only (callers enforce). Newest first, cap 50, silent eviction. */
  save(report: ReportPayload): SaveResult {
    const savedAt = new Date().toISOString();
    const record: HistoryRecord = {
      version: HISTORY_VERSION,
      savedAt,
      report: { ...report, savedAt },
    };
    let records: HistoryRecord[];
    try {
      records = parseAll().records.filter((r) => r.report.runId !== record.report.runId);
      records.unshift(record);
      if (records.length > HISTORY_CAP) records = records.slice(0, HISTORY_CAP);
      try {
        writeAll(records);
      } catch (e) {
        if (isQuota(e) && records.length > 1) {
          // RES1: evict oldest, retry once
          records = records.slice(0, HISTORY_CAP - 1);
          writeAll(records);
        } else {
          return { ok: false, reason: "quota" };
        }
      }
      markHistorySave();
      return { ok: true };
    } catch {
      return { ok: false, reason: "unavailable" };
    }
  },

  /** True when the stored blob is unreadable (sidebar degrades; composer unaffected). */
  unavailable(): boolean {
    const raw = readRaw();
    if (raw === null) return false;
    try {
      const parsed = JSON.parse(raw);
      return !Array.isArray(parsed);
    } catch {
      return true;
    }
  },
};

function isQuota(e: unknown): boolean {
  return (
    e instanceof DOMException &&
    (e.name === "QuotaExceededError" || e.name === "NS_ERROR_DOM_QUOTA_REACHED")
  );
}

function markHistoryRead(): void {
  mark("history-read");
}

function markHistorySave(): void {
  mark("history-save");
}
