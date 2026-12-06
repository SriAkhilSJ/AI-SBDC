/**
 * In-memory per-instance rate buckets (BR5.5, SEC5/6): 30 requests/minute
 * general + 3 runs/minute research, keyed by client IP. Best-effort by design —
 * counters reset on instance cold start (honestly documented, no shared store,
 * zero-storage mandate).
 */

export type BucketKind = "request" | "run";

export const CAPS: Record<BucketKind, { limit: number; windowMs: number }> = {
  request: { limit: 30, windowMs: 60_000 },
  run: { limit: 3, windowMs: 60_000 },
};

interface BucketState {
  windowStart: number;
  count: number;
}

export class RateLimiter {
  private readonly buckets = new Map<string, BucketState>();

  /** Consume one unit; returns true when over cap (caller maps to 429). */
  overCap(key: string, kind: BucketKind, now: number = Date.now()): boolean {
    const cap = CAPS[kind];
    const mapKey = `${kind}:${key}`;
    const state = this.buckets.get(mapKey);
    if (state === undefined || now - state.windowStart >= cap.windowMs) {
      this.buckets.set(mapKey, { windowStart: now, count: 1 });
      return false;
    }
    state.count += 1;
    return state.count > cap.limit;
  }
}

// One limiter per instance (HMR-safe).
const globalForLimiter = globalThis as unknown as { __sbdcLimiter?: RateLimiter };
export const rateLimiter: RateLimiter = (globalForLimiter.__sbdcLimiter ??= new RateLimiter());
