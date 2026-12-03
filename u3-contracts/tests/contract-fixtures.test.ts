import { describe, expect, it } from "vitest";
import { StartRunRequestSchema, AcceptedRunSchema } from "../src/schemas/start-run";
import { ProblemEnvelopeSchema, wrapProblem, type ProblemCode } from "../src/schemas/problem";
import { RunEventSchema } from "../src/schemas/events";
import { PdfRequestSchema } from "../src/schemas/pdf";
import { CONTRACT_VERSION } from "../src/index";

/**
 * Integration boundary: the example bodies and error table from
 * `inception/contract-design/contract-summary.md` must parse against the
 * schemas both units import — the single source of the contract.
 */
describe("contract-summary fixtures (key boundary)", () => {
  it("parses the OpenAPI start-run example body", () => {
    const body = { text: "Raw idea text (emoji/unicode-safe) 😀", place: "Bengaluru", depth: "short" };
    expect(StartRunRequestSchema.safeParse(body).success).toBe(true);
  });

  it("parses the OpenAPI 202 AcceptedRun example body", () => {
    expect(AcceptedRunSchema.safeParse({ runId: "run_9f2c" }).success).toBe(true);
  });

  it("maps all four error-table rows to legal envelope codes with their retryable flags", () => {
    const table: Array<{ status: number; envelope: { code: ProblemCode; message: string; retryable: boolean } }> = [
      { status: 400, envelope: { code: "validation", message: "Empty idea text.", retryable: false } },
      { status: 503, envelope: { code: "unavailable", message: "Research is temporarily unavailable.", retryable: false } },
      { status: 503, envelope: { code: "retryable", message: "Please try again.", retryable: true } },
      { status: 200, envelope: { code: "interrupted", message: "The stream stopped early.", retryable: true } },
    ];
    for (const row of table) {
      expect(ProblemEnvelopeSchema.safeParse(row.envelope).success).toBe(true);
      const wire = wrapProblem(row.envelope);
      expect(Object.keys(wire)).toEqual(["error"]);
      expect(wire.error!.retryable).toBe(row.envelope.retryable);
    }
  });

  it("requires seq on every event — entities.md RunEvent governs over the older AsyncAPI block", () => {
    // contract-summary's AsyncAPI example omits seq; the approved functional
    // design makes it required (monotonic resume position).
    expect(RunEventSchema.safeParse({ type: "progress", text: "Collecting sources…" }).success).toBe(false);
    expect(RunEventSchema.safeParse({ type: "progress", seq: 1, text: "Collecting sources…" }).success).toBe(true);
  });

  it("parses the PDF request body (no share-link option exists in the schema)", () => {
    expect(PdfRequestSchema.safeParse({ depth: "deep" }).success).toBe(true);
    // Unknown keys are stripped by default (additive fields stay
    // non-breaking); the schema shape itself offers no share-link field —
    // asserted in pdf.test.ts.
    expect(Object.keys(PdfRequestSchema.shape)).toEqual(["depth"]);
  });

  it("keeps one contract version constant for atomic breaking changes", () => {
    expect(CONTRACT_VERSION).toBe("1.0.0");
  });
});
