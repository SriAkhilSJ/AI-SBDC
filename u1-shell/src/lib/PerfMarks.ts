// PerfMarks (Q2 A): User Timing marks at the four budgeted points; dev-only
// console report; production calls are no-ops. No shipped UI.

export const PERF_MARKS = [
  "stream-event-render",
  "shell-interactive",
  "history-read",
  "history-save",
] as const;

export type PerfMarkName = (typeof PERF_MARKS)[number];

const isDev = (): boolean => {
  try {
    return import.meta.env.DEV === true;
  } catch {
    return true;
  }
};

export function mark(name: PerfMarkName): void {
  if (!isDev()) return;
  try {
    performance.mark(name);
  } catch {
    /* marks are best-effort observability */
  }
}

/** Dev-only console report of the marks recorded so far (Q2 A). */
export function report(): void {
  if (!isDev()) return;
  try {
    const rows = PERF_MARKS.map((name) => {
      const entries = performance.getEntriesByName(name);
      const last = entries[entries.length - 1];
      return { mark: name, at: last ? Math.round(last.startTime) : null };
    });
    console.info("[perf-marks]", rows);
  } catch {
    /* best-effort */
  }
}
