import { describe, expect, it } from "vitest";
import { ContactSchema, ReportPayloadSchema } from "../src/schemas/report";

const base = {
  runId: "run_42",
  sector: "pet care",
  trending: "Local searches for pet grooming rose 18% this quarter.",
  problemStatement: "Working pet owners lack time-efficient grooming options.",
  contacts: [
    { name: "Bengaluru Pet Clinic", location: "Indiranagar", detail: " grooming + daycare" },
  ],
  place: "Bengaluru",
  savedAt: "2026-12-03T08:00:00.000Z",
};

describe("ReportPayload schema (US4.2 persistence, AC3.2.2)", () => {
  it("parses a full report payload", () => {
    expect(ReportPayloadSchema.safeParse(base).success).toBe(true);
  });

  it("allows an empty contacts list — renders the explicit no-contacts text (AC3.2.2)", () => {
    const parsed = ReportPayloadSchema.safeParse({ ...base, contacts: [] });
    expect(parsed.success).toBe(true);
    if (parsed.success) expect(parsed.data.contacts).toEqual([]);
  });

  it("rejects a problemStatement over 4000 characters", () => {
    expect(ReportPayloadSchema.safeParse({ ...base, problemStatement: "x".repeat(4001) }).success).toBe(false);
  });

  it("requires savedAt to be a timestamp", () => {
    expect(ReportPayloadSchema.safeParse({ ...base, savedAt: "yesterday" }).success).toBe(false);
    expect(ReportPayloadSchema.safeParse({ ...base, savedAt: "2026-12-03T08:00:00.000Z" }).success).toBe(true);
  });

  it("rejects a payload missing any required field", () => {
    const { runId: _runId, ...withoutRunId } = base;
    expect(ReportPayloadSchema.safeParse(withoutRunId).success).toBe(false);
    const { sector: _sector, ...withoutSector } = base;
    expect(ReportPayloadSchema.safeParse(withoutSector).success).toBe(false);
  });

  it("keeps contacts place-scoped with optional location and detail", () => {
    expect(ContactSchema.safeParse({ name: "Clinic" }).success).toBe(true);
    expect(ContactSchema.safeParse({ location: "Koramangala" }).success).toBe(false);
    const parsed = ContactSchema.parse({ name: "Clinic", location: "HSR", detail: "weekend hours" });
    expect(parsed.location).toBe("HSR");
    expect(parsed.detail).toBe("weekend hours");
  });
});
