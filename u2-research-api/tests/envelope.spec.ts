import { describe, expect, it } from "vitest";
import {
  SAFE_COPY,
  problem,
  problemBody,
  unexpectedProblem,
  unknownRunProblem,
} from "@/lib/envelope";
import { ProblemEnvelopeSchema } from "@/lib/schemas";

describe("problem envelope (fixed safe-copy table)", () => {
  it("builds a contract-valid envelope for every code", () => {
    for (const code of ["validation", "unavailable", "retryable", "interrupted"] as const) {
      const envelope = problem(code);
      expect(() => ProblemEnvelopeSchema.parse(envelope)).not.toThrow();
      expect(envelope.message).toBe(SAFE_COPY[code]);
    }
  });

  it("maps retryable flags per the contract error table", () => {
    expect(problem("validation").retryable).toBe(false);
    expect(problem("unavailable").retryable).toBe(false);
    expect(problem("retryable").retryable).toBe(true);
    expect(problem("interrupted").retryable).toBe(true);
  });

  it("wraps REST bodies as { error: … }", () => {
    expect(problemBody("validation")).toEqual({ error: problem("validation") });
  });

  it("maps unexpected exceptions to generic retryable copy (no internals)", () => {
    const envelope = unexpectedProblem();
    expect(envelope.code).toBe("retryable");
    expect(envelope.message).toBe(SAFE_COPY.retryable);
  });

  it("answers unknown runIds with a 404 validation envelope (start a new run)", () => {
    const { body, status } = unknownRunProblem();
    expect(status).toBe(404);
    expect(body.error.code).toBe("validation");
    expect(body.error.retryable).toBe(false);
    expect(() => ProblemEnvelopeSchema.parse(body.error)).not.toThrow();
  });

  it("never lets key-shaped text into an envelope message", () => {
    // The contract schema rejects it; the copy table can't contain it.
    for (const message of Object.values(SAFE_COPY)) {
      expect(message).not.toMatch(/sk-[A-Za-z0-9]{6,}/);
      expect(message).not.toMatch(/[A-Z][A-Z0-9_]*API_KEY/);
    }
  });
});
