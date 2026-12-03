import { describe, expect, it } from "vitest";
import { codeFromStatus, routeProblem } from "../src/lib/DegradationRouter";
import { PROBLEM_CODES } from "../src/lib/contracts";

describe("DegradationRouter (contract error table → fixed copy)", () => {
  it.each(PROBLEM_CODES)("maps %s to a safe block with an action", (code) => {
    const copy = routeProblem(code);
    expect(copy.title.length).toBeGreaterThan(0);
    expect(copy.body.length).toBeGreaterThan(0);
    expect(copy.action.length).toBeGreaterThan(0);
    expect(["error", "degradation"]).toContain(copy.variant);
    // never raw internals
    expect(copy.body).not.toMatch(/sk-[A-Za-z0-9]/);
    expect(copy.body).not.toMatch(/ModelGateway/i);
    expect(copy.body).not.toMatch(/at\s+[\w.]+\s+\(/);
  });

  it("uses degradation variants for unavailable/retryable only", () => {
    expect(routeProblem("unavailable").variant).toBe("degradation");
    expect(routeProblem("retryable").variant).toBe("degradation");
    expect(routeProblem("interrupted").variant).toBe("error");
    expect(routeProblem("validation").variant).toBe("error");
  });

  it("copies match the confirmed product wording", () => {
    expect(routeProblem("unavailable").title).toBe("Research is temporarily unavailable.");
    expect(routeProblem("retryable").title).toBe("Taking longer than usual to wake up…");
  });

  it("maps HTTP statuses to codes when no envelope exists", () => {
    expect(codeFromStatus(400)).toBe("validation");
    expect(codeFromStatus(503)).toBe("unavailable");
    expect(codeFromStatus(429)).toBe("retryable");
    expect(codeFromStatus(500)).toBe("retryable");
    expect(codeFromStatus(404)).toBe("retryable");
  });
});
