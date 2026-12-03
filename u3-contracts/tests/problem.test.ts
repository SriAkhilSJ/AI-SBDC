import { describe, expect, it } from "vitest";
import {
  PROBLEM_CODES,
  ProblemEnvelopeSchema,
  STREAM_ERROR_CODES,
  wrapProblem,
} from "../src/schemas/problem";

describe("ProblemEnvelope schema (US6.2, US6.3)", () => {
  it("restricts code to the four envelope codes", () => {
    for (const code of PROBLEM_CODES) {
      expect(ProblemEnvelopeSchema.safeParse({ code, message: "m", retryable: false }).success).toBe(true);
    }
    expect(ProblemEnvelopeSchema.safeParse({ code: "rate_limited", message: "m", retryable: false }).success).toBe(false);
  });

  it("restricts stream-error codes to the unavailable/retryable/interrupted subset (US6.2)", () => {
    for (const code of STREAM_ERROR_CODES) {
      expect(ProblemEnvelopeSchema.safeParse({ code, message: "m", retryable: true }).success).toBe(true);
    }
    // `validation` is a REST 400 code, never a stream-error event code.
    expect(STREAM_ERROR_CODES).not.toContain("validation");
  });

  it("caps message at 500 plain-language characters", () => {
    expect(ProblemEnvelopeSchema.safeParse({ code: "retryable", message: "x".repeat(501), retryable: true }).success).toBe(false);
    expect(ProblemEnvelopeSchema.safeParse({ code: "retryable", message: "Research is temporarily unavailable.", retryable: false }).success).toBe(true);
  });

  it("rejects a message that leaks the key or internals (US6.3, NFR3.1)", () => {
    expect(ProblemEnvelopeSchema.safeParse({ code: "unavailable", message: "key sk-abc1234567 rejected", retryable: false }).success).toBe(false);
    expect(ProblemEnvelopeSchema.safeParse({ code: "unavailable", message: "ModelGateway failed to load", retryable: false }).success).toBe(false);
    expect(ProblemEnvelopeSchema.safeParse({ code: "unavailable", message: "OPENAI_API_KEY is unset", retryable: false }).success).toBe(false);
    expect(ProblemEnvelopeSchema.safeParse({ code: "unavailable", message: "at ModelGateway.call (gateway.ts:42)", retryable: false }).success).toBe(false);
  });

  it("requires the boolean retryable flag", () => {
    expect(ProblemEnvelopeSchema.safeParse({ code: "retryable", message: "m" }).success).toBe(false);
    expect(ProblemEnvelopeSchema.safeParse({ code: "retryable", message: "m", retryable: true }).success).toBe(true);
  });

  it("wraps into the { error: {...} } wire shape with no extra fields", () => {
    const wire = wrapProblem({ code: "unavailable", message: "Research is temporarily unavailable.", retryable: false });
    expect(wire).toEqual({
      error: { code: "unavailable", message: "Research is temporarily unavailable.", retryable: false },
    });
    expect(Object.keys(wire.error!).sort()).toEqual(["code", "message", "retryable"]);
  });
});
