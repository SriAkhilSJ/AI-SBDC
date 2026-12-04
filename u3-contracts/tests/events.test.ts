import { describe, expect, it } from "vitest";
import { RunEventSchema, SectionSchema, type RunEvent } from "../src/schemas/events";
import { ReportPayloadSchema } from "../src/schemas/report";
import { ProblemEnvelopeSchema } from "../src/schemas/problem";

const section = {
  key: "trending",
  title: "Trending signal",
  content: "Remote pet-grooming is rising in Bengaluru.",
};

const report = ReportPayloadSchema.parse({
  runId: "run_1",
  sector: "pet care",
  trending: "Local searches for pet grooming rose 18% this quarter.",
  problemStatement: "Working pet owners lack time-efficient grooming options.",
  contacts: [],
  place: "Bengaluru",
  savedAt: "2026-12-03T08:00:00.000Z",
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
});

describe("RunEvent schema (US2.2, US2.3)", () => {
  it("parses a progress event with inline text", () => {
    const parsed = RunEventSchema.safeParse({ type: "progress", seq: 1, text: "Scanning sources…" });
    expect(parsed.success).toBe(true);
  });

  it("parses a section event carrying a Section", () => {
    const parsed = RunEventSchema.safeParse({ type: "section", seq: 2, section });
    expect(parsed.success).toBe(true);
  });

  it("parses a partial event carrying a Section marked partial", () => {
    const parsed = RunEventSchema.safeParse({
      type: "partial",
      seq: 3,
      section: { ...section, partial: true },
    });
    expect(parsed.success).toBe(true);
  });

  it("parses a complete event carrying the report payload", () => {
    const parsed = RunEventSchema.safeParse({ type: "complete", seq: 4, report });
    expect(parsed.success).toBe(true);
  });

  it("parses an error event carrying a ProblemEnvelope (US2.3)", () => {
    const envelope = { code: "interrupted", message: "The stream stopped early.", retryable: true };
    const parsed = RunEventSchema.safeParse({ type: "error", seq: 4, error: envelope });
    expect(parsed.success).toBe(true);
    expect(ProblemEnvelopeSchema.safeParse(envelope).success).toBe(true);
    if (parsed.success && parsed.data.type === "error") {
      expect(parsed.data.error).toEqual(envelope);
    }
  });

  it("rejects a payload on the wrong variant (discriminated union)", () => {
    expect(RunEventSchema.safeParse({ type: "progress", seq: 1, section }).success).toBe(false);
    expect(RunEventSchema.safeParse({ type: "complete", seq: 1, text: "done" }).success).toBe(false);
  });

  it("requires seq to start at 1 and stay a positive integer", () => {
    expect(RunEventSchema.safeParse({ type: "progress", seq: 0, text: "hi" }).success).toBe(false);
    expect(RunEventSchema.safeParse({ type: "progress", seq: 1.5, text: "hi" }).success).toBe(false);
  });

  it("keeps seq monotonic across a fixture stream (resume position contract)", () => {
    const stream: RunEvent[] = [
      RunEventSchema.parse({ type: "progress", seq: 1, text: "start" }),
      RunEventSchema.parse({ type: "section", seq: 2, section }),
      RunEventSchema.parse({ type: "complete", seq: 3, report }),
    ];
    for (let i = 1; i < stream.length; i++) {
      expect(stream[i]!.seq).toBeGreaterThan(stream[i - 1]!.seq);
    }
    expect(stream[0]!.seq).toBe(1);
  });
});

describe("Section schema (US2.2, 32 KB cap)", () => {
  it("rejects progress text over 500 characters", () => {
    expect(RunEventSchema.safeParse({ type: "progress", seq: 1, text: "x".repeat(501) }).success).toBe(false);
  });

  it("caps section content at 32 768 bytes (32 KB, confirmed)", () => {
    const atCap = "a".repeat(32768);
    const overCap = "a".repeat(32769);
    expect(SectionSchema.safeParse({ ...section, content: atCap }).success).toBe(true);
    expect(SectionSchema.safeParse({ ...section, content: overCap }).success).toBe(false);
  });

  it("counts bytes, not characters, for the 32 KB cap", () => {
    // 'é' is 2 bytes in UTF-8: 20 000 characters = 40 000 bytes > 32 768.
    expect(SectionSchema.safeParse({ ...section, content: "é".repeat(20000) }).success).toBe(false);
  });

  it("keeps continuation: more tied to the same section key", () => {
    const first = SectionSchema.parse({ ...section, continuation: "more" });
    const next = SectionSchema.parse({ ...section, continuation: "none" });
    expect(first.continuation).toBe("more");
    expect(next.key).toBe(first.key);
  });

  it("rejects a section without key, title, or content", () => {
    expect(SectionSchema.safeParse({ title: "t", content: "c" }).success).toBe(false);
    expect(SectionSchema.safeParse({ key: "k", content: "c" }).success).toBe(false);
    expect(SectionSchema.safeParse({ key: "k", title: "t" }).success).toBe(false);
  });

  it("rejects a title over 200 characters", () => {
    expect(SectionSchema.safeParse({ ...section, title: "x".repeat(201) }).success).toBe(false);
  });
});
