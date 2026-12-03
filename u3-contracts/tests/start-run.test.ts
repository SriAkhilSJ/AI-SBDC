import { describe, expect, it } from "vitest";
import { AcceptedRunSchema, StartRunRequestSchema } from "../src/schemas/start-run";

describe("StartRunRequest schema (US1.1, US1.2, US1.3)", () => {
  it("accepts a valid request with emoji-safe text, a place, and depth short", () => {
    const parsed = StartRunRequestSchema.safeParse({
      text: "A coffee shop idea for Bengaluru — ☕ co-working + roastery 🚀",
      place: "Bengaluru",
      depth: "short",
    });
    expect(parsed.success).toBe(true);
  });

  it("rejects empty and whitespace-only text (empty-input contract, US1.3)", () => {
    expect(StartRunRequestSchema.safeParse({ text: "", place: "Pune", depth: "short" }).success).toBe(false);
    expect(StartRunRequestSchema.safeParse({ text: "   \n\t ", place: "Pune", depth: "deep" }).success).toBe(false);
  });

  it("rejects text over 4000 characters", () => {
    const parsed = StartRunRequestSchema.safeParse({
      text: "x".repeat(4001),
      place: "Pune",
      depth: "short",
    });
    expect(parsed.success).toBe(false);
  });

  it("rejects a missing place — never defaulted server-side (US1.2)", () => {
    const parsed = StartRunRequestSchema.safeParse({ text: "idea", depth: "short" });
    expect(parsed.success).toBe(false);
  });

  it("rejects a missing or unknown depth — required by the OpenAPI contract", () => {
    expect(StartRunRequestSchema.safeParse({ text: "idea", place: "Pune" }).success).toBe(false);
    expect(StartRunRequestSchema.safeParse({ text: "idea", place: "Pune", depth: "medium" }).success).toBe(false);
    expect(StartRunRequestSchema.safeParse({ text: "idea", place: "Pune", depth: "deep" }).success).toBe(true);
  });

  it("rejects an AcceptedRun without a runId (202 body, US1.1)", () => {
    expect(AcceptedRunSchema.safeParse({}).success).toBe(false);
    expect(AcceptedRunSchema.safeParse({ runId: "run_abc123" }).success).toBe(true);
  });

  it("keeps emoji and unicode text intact through validation (US1.1)", () => {
    const text = "ढाबा-style tea stall ✨ in दिल्ली — मसाला चाय";
    const parsed = StartRunRequestSchema.safeParse({ text, place: "Delhi", depth: "short" });
    expect(parsed.success).toBe(true);
    if (parsed.success) expect(parsed.data.text).toBe(text);
  });
});
