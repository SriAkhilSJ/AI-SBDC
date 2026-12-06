import { describe, expect, it } from "vitest";
import { CAPS, RateLimiter } from "@/ratelimit/bucket";

describe("RateLimiter (in-memory per-instance buckets, BR5.5)", () => {
  it("passes calls under the cap", () => {
    const limiter = new RateLimiter();
    for (let i = 0; i < CAPS.run.limit; i++) {
      expect(limiter.overCap("ip-a", "run", 1_000)).toBe(false);
    }
  });

  it("flags the call that exceeds the cap", () => {
    const limiter = new RateLimiter();
    for (let i = 0; i < CAPS.run.limit; i++) limiter.overCap("ip-a", "run", 1_000);
    expect(limiter.overCap("ip-a", "run", 1_000)).toBe(true);
  });

  it("resets after the window rolls", () => {
    const limiter = new RateLimiter();
    for (let i = 0; i < CAPS.request.limit; i++) limiter.overCap("ip-b", "request", 0);
    expect(limiter.overCap("ip-b", "request", 0)).toBe(true);
    expect(limiter.overCap("ip-b", "request", CAPS.request.windowMs + 1)).toBe(false);
  });

  it("keeps request and run buckets independent", () => {
    const limiter = new RateLimiter();
    for (let i = 0; i < CAPS.request.limit; i++) limiter.overCap("ip-c", "request", 5);
    expect(limiter.overCap("ip-c", "request", 5)).toBe(true);
    expect(limiter.overCap("ip-c", "run", 5)).toBe(false);
  });
});
