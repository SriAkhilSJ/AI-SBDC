import { beforeEach, describe, expect, it, vi } from "vitest";
import { HistoryStore, HISTORY_CAP, HISTORY_KEY, HISTORY_VERSION } from "../src/lib/HistoryStore";
import type { ReportPayload } from "../src/lib/contracts";

function makeReport(runId: string, savedAt = "2026-12-03T10:00:00.000Z"): ReportPayload {
  return {
    runId,
    sector: `Sector ${runId}`,
    trending: "up",
    problemStatement: "Problem",
    contacts: [],
    place: "Indiranagar",
    savedAt,
    economics: {
      capex: "INR 2-5 lakh",
      monthlyCost: "INR 1-2 lakh",
      margin: "20-30%",
      breakEven: "12 months",
      note: "Curated benchmark ranges (India MSME) - verify locally before planning.",
      costStructure: [
        { label: "Inputs", pct: 60 },
        { label: "Labour", pct: 40 },
      ],
    },
    regulation: [
      { name: "Udyam MSME registration", authority: "Ministry of MSME" },
      { name: "GST registration", authority: "CBIC" },
      { name: "Trade licence", authority: "Local municipal body" },
    ],
    charts: [
      {
        id: "chart-signals",
        title: "Research signals collected per sector (source items)",
        kind: "bar",
        series: [
          { label: "Alpha", value: 2 },
          { label: "Beta", value: 1 },
        ],
      },
      {
        id: "chart-cost",
        title: "Typical cost structure",
        kind: "bar",
        series: [
          { label: "Inputs", value: 60 },
          { label: "Labour", value: 40 },
        ],
      },
    ],
  };
}

beforeEach(() => {
  window.localStorage.clear();
  vi.restoreAllMocks();
});

describe("HistoryStore", () => {
  it("saves a versioned record and lists it newest-first", () => {
    const r1 = makeReport("a", "2026-12-03T09:00:00.000Z");
    const r2 = makeReport("b", "2026-12-03T11:00:00.000Z");
    expect(HistoryStore.save(r1)).toEqual({ ok: true });
    expect(HistoryStore.save(r2)).toEqual({ ok: true });
    const list = HistoryStore.list();
    expect(list.map((m) => m.runId)).toEqual(["b", "a"]);
    const raw = JSON.parse(window.localStorage.getItem(HISTORY_KEY) ?? "[]");
    expect(raw[0].version).toBe(HISTORY_VERSION);
  });

  it("caps at 50 and evicts the oldest silently", () => {
    for (let i = 0; i < HISTORY_CAP + 5; i++) {
      HistoryStore.save(makeReport(`run-${i}`, `2026-12-03T10:${String(i % 60).padStart(2, "0")}:00.000Z`));
    }
    const list = HistoryStore.list();
    expect(list).toHaveLength(HISTORY_CAP);
    expect(list.some((m) => m.runId === "run-0")).toBe(false);
    expect(list.some((m) => m.runId === `run-${HISTORY_CAP + 4}`)).toBe(true);
  });

  it("migrates v0 records forward and discards unknown versions", () => {
    window.localStorage.setItem(
      HISTORY_KEY,
      JSON.stringify([
        { report: makeReport("v0-record") }, // v0: no version field
        { version: 99, savedAt: "2026-12-03T10:00:00.000Z", report: makeReport("future") },
        { version: 1, savedAt: "2026-12-03T10:00:00.000Z", report: makeReport("current") },
        { version: 1, savedAt: "not-a-date", report: makeReport("corrupt") },
      ]),
    );
    const ids = HistoryStore.list().map((m) => m.runId);
    expect(ids).toContain("v0-record");
    expect(ids).toContain("current");
    expect(ids).not.toContain("future");
    expect(ids).not.toContain("corrupt");
  });

  it("discards a corrupt blob instead of rendering it (NFR3.4)", () => {
    window.localStorage.setItem(HISTORY_KEY, "{definitely not json");
    expect(HistoryStore.list()).toEqual([]);
    expect(HistoryStore.unavailable()).toBe(true);
    // composer-independent: store still works after
    expect(HistoryStore.save(makeReport("fresh"))).toEqual({ ok: true });
    expect(HistoryStore.unavailable()).toBe(false);
  });

  it("non-array blob marks unavailable", () => {
    window.localStorage.setItem(HISTORY_KEY, JSON.stringify({ hacked: true }));
    expect(HistoryStore.unavailable()).toBe(true);
    expect(HistoryStore.list()).toEqual([]);
  });

  it("quota exceeded: evicts oldest then retries", () => {
    HistoryStore.save(makeReport("old-1", "2026-12-03T08:00:00.000Z"));
    HistoryStore.save(makeReport("old-2", "2026-12-03T09:00:00.000Z"));
    const original = Storage.prototype.setItem;
    let calls = 0;
    Storage.prototype.setItem = vi.fn(function (this: Storage, k: string, v: string) {
      calls++;
      if (calls === 1) {
        const err = new DOMException("quota", "QuotaExceededError");
        throw err;
      }
      return original.call(this, k, v);
    }) as typeof Storage.prototype.setItem;
    const result = HistoryStore.save(makeReport("new"));
    expect(result).toEqual({ ok: true });
    Storage.prototype.setItem = original;
  });

  it("save dedupes by runId (re-download replaces)", () => {
    HistoryStore.save(makeReport("dup"));
    HistoryStore.save(makeReport("dup"));
    expect(HistoryStore.list()).toHaveLength(1);
  });

  it("get returns the payload for a runId", () => {
    HistoryStore.save(makeReport("find-me"));
    expect(HistoryStore.get("find-me")?.sector).toBe("Sector find-me");
    expect(HistoryStore.get("missing")).toBeNull();
  });
});
