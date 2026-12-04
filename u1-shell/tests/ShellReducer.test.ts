import { describe, expect, it } from "vitest";
import {
  initialState,
  shellReducer,
  type ShellState,
  type ShellAction,
} from "../src/state/ShellReducer";
import type { ReportPayload, RunEvent } from "../src/lib/contracts";

const report: ReportPayload = {
  runId: "run-1",
  sector: "Tiffin Service",
  trending: "Rising demand",
  problemStatement: "Busy professionals lack affordable home-cooked meals.",
  contacts: [{ name: "Local Help Desk", location: "Indiranagar" }],
  place: "Indiranagar",
  savedAt: "2026-12-03T10:00:00.000Z",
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

function streamingState(): ShellState {
  let s = shellReducer(initialState, { type: "SET_TEXT", text: "tiffin service in Indiranagar" });
  s = shellReducer(s, { type: "SET_PLACE", place: "Indiranagar" });
  s = shellReducer(s, { type: "SUBMIT" });
  s = shellReducer(s, { type: "ACCEPTED" });
  return s;
}

describe("ShellReducer", () => {
  it("walks idle → submitting → streaming → result on a valid complete event", () => {
    let s = shellReducer(initialState, { type: "SET_TEXT", text: "tiffin service in Indiranagar" });
    s = shellReducer(s, { type: "SET_PLACE", place: "Indiranagar" });
    expect(s.phase).toBe("idle");
    s = shellReducer(s, { type: "SUBMIT" });
    expect(s.phase).toBe("submitting");
    expect(s.request).toEqual({
      text: "tiffin service in Indiranagar",
      place: "Indiranagar",
      depth: "short",
    });
    s = shellReducer(s, { type: "ACCEPTED" });
    expect(s.phase).toBe("streaming");
    s = shellReducer(s, {
      type: "EVENT",
      event: { type: "complete", seq: 2, report },
    });
    expect(s.phase).toBe("result");
    expect(s.report?.runId).toBe("run-1");
    expect(s.live).toBe("Research complete.");
  });

  it("rejects invalid submit with an inline hint and stays idle", () => {
    const s = shellReducer(initialState, { type: "SUBMIT" });
    expect(s.phase).toBe("idle");
    expect(s.hint).toBe("Type your business idea first.");
  });

  it("single-flight: SUBMIT is a no-op unless idle", () => {
    const streaming = streamingState();
    const next = shellReducer(streaming, { type: "SUBMIT" });
    expect(next).toBe(streaming);
    expect(next.phase).toBe("streaming");
  });

  it("400 validation returns to the composer with the server message", () => {
    let s = shellReducer(initialState, { type: "SET_TEXT", text: "idea" });
    s = shellReducer(s, { type: "SET_PLACE", place: "Indiranagar" });
    s = shellReducer(s, { type: "SUBMIT" });
    expect(s.phase).toBe("submitting");
    s = shellReducer(s, { type: "SUBMIT_REJECTED", message: "text must be at most 4000 characters" });
    expect(s.phase).toBe("idle");
    expect(s.hint).toBe("text must be at most 4000 characters");
  });

  it("error(unavailable) → degradation block; error(interrupted) → error block", () => {
    let s = streamingState();
    s = shellReducer(s, {
      type: "EVENT",
      event: { type: "error", seq: 3, error: { code: "unavailable", message: "down", retryable: true } },
    });
    expect(s.phase).toBe("degradation");
    expect(s.blockCode).toBe("unavailable");

    let s2 = streamingState();
    s2 = shellReducer(s2, {
      type: "EVENT",
      event: { type: "error", seq: 3, error: { code: "interrupted", message: "stopped", retryable: false } },
    });
    expect(s2.phase).toBe("error");
    expect(s2.blockCode).toBe("interrupted");
  });

  it("RETRY only from error/degradation and re-enters submitting with the same request", () => {
    let s = streamingState();
    s = shellReducer(s, { type: "ERROR", code: "interrupted" });
    s = shellReducer(s, { type: "RETRY" });
    expect(s.phase).toBe("submitting");
    expect(s.request?.text).toBe("tiffin service in Indiranagar");
    // RETRY from result is a no-op
    const resultState = shellReducer(streamingState(), { type: "EVENT", event: { type: "complete", seq: 9, report } });
    expect(shellReducer(resultState, { type: "RETRY" })).toBe(resultState);
  });

  it("result is unreachable without a valid complete payload", () => {
    const s = streamingState();
    // malformed complete (cast through unknown — the StreamConsumer would reject it first)
    const malformed = { type: "complete", seq: 2 } as unknown as RunEvent;
    const next = shellReducer(s, { type: "EVENT", event: malformed });
    expect(next.phase).toBe("streaming"); // no transition to result
    expect(next.report).toBeNull();
  });

  it("ignores unknown event types (NFR4.3)", () => {
    const s = streamingState();
    const unknown = { type: "telemetry", seq: 5 } as unknown as RunEvent;
    expect(shellReducer(s, { type: "EVENT", event: unknown })).toBe(s);
  });

  it("collects progress lines and sections with partial flag", () => {
    let s = streamingState();
    s = shellReducer(s, { type: "EVENT", event: { type: "progress", seq: 1, text: "Scanning feeds…" } });
    s = shellReducer(s, {
      type: "EVENT",
      event: { type: "section", seq: 2, section: { key: "s1", title: "Opportunity", content: "Body one." } },
    });
    s = shellReducer(s, {
      type: "EVENT",
      event: { type: "partial", seq: 3, section: { key: "s2", title: "Risks", content: "Body two.", partial: true } },
    });
    expect(s.progress).toEqual(["Scanning feeds…"]);
    expect(s.sections).toHaveLength(2);
    expect(s.sections[1].partial).toBe(true);
    expect(s.live).toBe("Section complete: Risks");
  });

  it("continuation events with the same key append content", () => {
    let s = streamingState();
    s = shellReducer(s, {
      type: "EVENT",
      event: { type: "section", seq: 1, section: { key: "s1", title: "T", content: "part A ", continuation: "more" } },
    });
    s = shellReducer(s, {
      type: "EVENT",
      event: { type: "section", seq: 2, section: { key: "s1", title: "T", content: "part B", continuation: "none" } },
    });
    expect(s.sections).toHaveLength(1);
    expect(s.sections[0].content).toBe("part A part B");
  });

  it("NEW_RESEARCH clears run state but keeps place and depth", () => {
    let s = streamingState();
    s = shellReducer(s, { type: "EVENT", event: { type: "complete", seq: 4, report } });
    s = shellReducer(s, { type: "NEW_RESEARCH" });
    expect(s.phase).toBe("idle");
    expect(s.report).toBeNull();
    expect(s.place).toBe("Indiranagar");
    expect(s.depth).toBe("short");
    expect(s.text).toBe("");
  });

  it("OPEN_HISTORY loads a saved report read-only", () => {
    const s = shellReducer(initialState, { type: "OPEN_HISTORY", report });
    expect(s.phase).toBe("history");
    expect(s.report?.sector).toBe("Tiffin Service");
  });

  it("ASK_PLACE only applies from idle", () => {
    const s = shellReducer(streamingState(), { type: "ASK_PLACE" } as ShellAction);
    expect(s.placeAsk).toBe(false);
    const idle = shellReducer(initialState, { type: "ASK_PLACE" });
    expect(idle.placeAsk).toBe(true);
    expect(idle.live).toBe("Which place is this for?");
  });

  it("SET_PLACE announces the place", () => {
    const s = shellReducer(initialState, { type: "SET_PLACE", place: "Koramangala" });
    expect(s.place).toBe("Koramangala");
    expect(s.live).toBe("Place set to Koramangala");
  });

  it("delta events type into a live draft that the section event then settles", () => {
    let s = streamingState();
    s = shellReducer(s, {
      type: "EVENT",
      event: { type: "delta", seq: 1, key: "sector-1", title: "Tiffin", text: "Hello " },
    } as ShellAction);
    s = shellReducer(s, {
      type: "EVENT",
      event: { type: "delta", seq: 2, key: "sector-1", title: "Tiffin", text: "world" },
    } as ShellAction);
    expect(s.drafts).toEqual([{ key: "sector-1", title: "Tiffin", text: "Hello world" }]);
    s = shellReducer(s, {
      type: "EVENT",
      event: {
        type: "section",
        seq: 3,
        section: { key: "sector-1", title: "Tiffin", content: "Hello world!" },
      },
    } as ShellAction);
    expect(s.drafts).toEqual([]);
    expect(s.sections).toHaveLength(1);
    expect(s.sections[0].content).toBe("Hello world!");
  });
});
