import { beforeEach, describe, expect, it } from "vitest";
import { HISTORY_KEY, HistoryIndex, ideaLabel } from "../../src/v2/HistoryIndex";

const CAP = "cap_abcdefghijklmnopqrstuvwxyz0123456789ABCDEFG";

beforeEach(() => {
  window.localStorage.clear();
});

describe("HistoryIndex (capability browser-storage exception)", () => {
  it("stores the actual opaque capability with safe label/status metadata and lists newest first", () => {
    const ok = HistoryIndex.saveAll([
      {
        capability: CAP,
        label: "tiffin service",
        status: "Planning",
        createdAt: "2026-12-17T00:00:00Z",
        updatedAt: "2026-12-17T00:00:00Z",
        retryAllowed: true,
      },
      {
        capability: "cap_second_abcdefghijklmnopqrstuvwxyz012345",
        label: "coffee shop",
        status: "Completed",
        createdAt: "2026-12-16T00:00:00Z",
        updatedAt: "2026-12-16T00:00:00Z",
      },
    ]);
    expect(ok).toBe(true);
    const raw = window.localStorage.getItem(HISTORY_KEY)!;
    expect(raw).toContain(CAP);
    expect(raw).not.toContain("Authorization");
    expect(raw).not.toContain("Bearer");
    expect(raw).not.toContain("api_key");
    expect(raw).not.toContain("provider_key");
    const listed = HistoryIndex.list();
    expect(listed.unavailable).toBe(false);
    expect(listed.entries[0].label).toBe("tiffin service");
    expect(listed.entries[1].status).toBe("Completed");
  });

  it("whitelists fields so no unexpected credential/header keys are persisted", () => {
    const sneaky = {
      capability: CAP,
      label: "idea",
      status: "Failed",
      createdAt: "2026-12-17T00:00:00Z",
      updatedAt: "2026-12-17T00:00:00Z",
      Authorization: "Bearer secret",
      apiKey: "sk-1234567890",
      headers: { Authorization: "Bearer secret" },
    };
    HistoryIndex.saveAll([sneaky as never]);
    const raw = window.localStorage.getItem(HISTORY_KEY)!;
    expect(raw).not.toContain("Bearer secret");
    expect(raw).not.toContain("sk-1234567890");
    expect(raw).not.toContain("Authorization");
    expect(raw).not.toContain("headers");
  });

  it("removes an entry only via remove() after delete success", () => {
    HistoryIndex.saveAll([
      { capability: CAP, label: "idea", status: "Completed", createdAt: "a", updatedAt: "a" },
      { capability: "cap_other_abcdefghijklmnopqrstuvwxyz01234567", label: "other", status: "Failed", createdAt: "b", updatedAt: "b" },
    ]);
    HistoryIndex.remove(CAP);
    const listed = HistoryIndex.list();
    expect(listed.entries).toHaveLength(1);
    expect(listed.entries[0].capability).not.toBe(CAP);
    expect(window.localStorage.getItem(HISTORY_KEY)).not.toContain(CAP);
  });

  it("treats corrupt or invalid stored data as unavailable and empty", () => {
    window.localStorage.setItem(HISTORY_KEY, "{not-json");
    expect(HistoryIndex.list()).toEqual({ entries: [], unavailable: true });
    window.localStorage.setItem(HISTORY_KEY, JSON.stringify({ version: 2, entries: [{ capability: "short" }] }));
    expect(HistoryIndex.list().unavailable).toBe(true);
    window.localStorage.setItem(HISTORY_KEY, JSON.stringify({ version: 1, entries: [] }));
    expect(HistoryIndex.list().unavailable).toBe(true);
  });

  it("clear() removes storage and ideaLabel summarizes safely without run IDs", () => {
    HistoryIndex.saveAll([{ capability: CAP, label: "x", status: "Planning", createdAt: "a", updatedAt: "a" }]);
    HistoryIndex.clear();
    expect(window.localStorage.getItem(HISTORY_KEY)).toBeNull();
    expect(ideaLabel("   ")).toBe("Untitled research idea");
    expect(ideaLabel("a".repeat(100)).length).toBeLessThanOrEqual(60);
    expect(ideaLabel("tiffin\n  service")).toBe("tiffin service");
  });
});
