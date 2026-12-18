// HistoryIndex: same-origin browser-storage index for V2 runs.
// SECURITY EXCEPTION (contract C-01, NFR1.5 / U1 NFR R-02): stores the actual
// opaque bearer run capability SOLELY so the owner can reopen/reconcile their
// runs. Only same-origin localStorage; no provider credentials, no raw
// Authorization headers, no cookies; capabilities are never rendered, logged,
// placed in URLs, or transmitted anywhere except Authorization Bearer to the
// runtime origin. Entries are removed only after POST /runs/delete returns 200.
import { z } from "zod";
import type { HistoryStatus } from "./contracts";

export const HISTORY_KEY = "sbdc.v2.history";
const VERSION = 2;

export const HISTORY_STATUS_LABELS: HistoryStatus[] = [
  "Planning",
  "Awaiting approval",
  "In progress",
  "Completed",
  "Completed with limitations",
  "Stopped with limitations",
  "Failed",
  "Rejected",
];

export const HistoryEntrySchema = z.object({
  capability: z.string().min(20).max(512),
  label: z.string().min(1).max(160),
  status: z.enum([
    "Planning",
    "Awaiting approval",
    "In progress",
    "Completed",
    "Completed with limitations",
    "Stopped with limitations",
    "Rejected",
    "Failed",
  ]),
  createdAt: z.string(),
  updatedAt: z.string(),
  retryAllowed: z.boolean().optional(),
});

export type HistoryEntry = z.infer<typeof HistoryEntrySchema>;

const StoredSchema = z.object({
  version: z.literal(VERSION),
  entries: z.array(HistoryEntrySchema),
});

function storage(): Storage | null {
  try {
    const s = window.localStorage;
    return s ?? null;
  } catch {
    return null;
  }
}

export function ideaLabel(idea: string): string {
  const clean = idea.replace(/\s+/g, " ").trim();
  if (clean.length === 0) return "Untitled research idea";
  return clean.length > 60 ? `${clean.slice(0, 57).trimEnd()}…` : clean;
}

export const HistoryIndex = {
  list(): { entries: HistoryEntry[]; unavailable: boolean } {
    const s = storage();
    if (!s) return { entries: [], unavailable: true };
    let raw: string | null;
    try {
      raw = s.getItem(HISTORY_KEY);
    } catch {
      return { entries: [], unavailable: true };
    }
    if (raw === null) return { entries: [], unavailable: false };
    try {
      const parsed: unknown = JSON.parse(raw);
      const stored = StoredSchema.safeParse(parsed);
      if (!stored.success) return { entries: [], unavailable: true };
      const entries = stored.data.entries
        .slice()
        .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
      return { entries, unavailable: false };
    } catch {
      return { entries: [], unavailable: true };
    }
  },

  saveAll(entries: HistoryEntry[]): boolean {
    const s = storage();
    if (!s) return false;
    try {
      // Pick only schema fields explicitly so nothing unexpected (headers,
      // credentials, raw request bodies) can ever land in storage.
      const safe = entries.map((e) => ({
        capability: e.capability,
        label: e.label,
        status: e.status,
        createdAt: e.createdAt,
        updatedAt: e.updatedAt,
        ...(typeof e.retryAllowed === "boolean" ? { retryAllowed: e.retryAllowed } : {}),
      }));
      s.setItem(HISTORY_KEY, JSON.stringify({ version: VERSION, entries: safe }));
      return true;
    } catch {
      return false;
    }
  },

  remove(capability: string): void {
    const { entries } = HistoryIndex.list();
    HistoryIndex.saveAll(entries.filter((e) => e.capability !== capability));
  },

  clear(): void {
    const s = storage();
    try {
      s?.removeItem(HISTORY_KEY);
    } catch {
      /* ignore */
    }
  },
};
