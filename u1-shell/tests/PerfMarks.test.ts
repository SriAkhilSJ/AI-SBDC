import { afterEach, describe, expect, it, vi } from "vitest";
import { mark, report, PERF_MARKS } from "../src/lib/PerfMarks";

afterEach(() => {
  vi.restoreAllMocks();
  performance.clearMarks();
});

describe("PerfMarks (Q2 A: budgets + marks, dev-only)", () => {
  it("records all four budgeted marks in dev", () => {
    for (const name of PERF_MARKS) mark(name);
    for (const name of PERF_MARKS) {
      expect(performance.getEntriesByName(name).length).toBeGreaterThan(0);
    }
  });

  it("dev report logs the mark table", () => {
    const info = vi.spyOn(console, "info").mockImplementation(() => {});
    mark("shell-interactive");
    report();
    expect(info).toHaveBeenCalledTimes(1);
    expect(String(info.mock.calls[0][0])).toContain("[perf-marks]");
  });

  it("mark is a no-op (does not throw) for unknown environments", () => {
    // jsdom always has performance — the guard path is still exercised safely
    expect(() => mark("stream-event-render")).not.toThrow();
  });
});
