// DegradationRouter: contract Problem code → block variant + copy.
// One error pattern product-wide (FD W6); copy is fixed — never raw text.
import type { ProblemCode } from "./contracts";

export interface BlockCopy {
  variant: "error" | "degradation";
  title: string;
  body: string;
  action: string;
}

const TABLE: Record<ProblemCode, BlockCopy> = {
  unavailable: {
    variant: "degradation",
    title: "Research is temporarily unavailable.",
    body: "The service can't run research right now. Nothing was lost — your text is still here.",
    action: "Try again",
  },
  retryable: {
    variant: "degradation",
    title: "Taking longer than usual to wake up…",
    body: "Free hosting cold starts happen. Retry in a moment and the run will pick up.",
    action: "Retry",
  },
  interrupted: {
    variant: "error",
    title: "The research run was interrupted.",
    body: "The stream stopped before a complete report arrived. Nothing was saved. Your text is still here.",
    action: "Try again",
  },
  validation: {
    variant: "error",
    title: "That request wasn't valid.",
    body: "Check your text and place, then submit again.",
    action: "Try again",
  },
};

export function routeProblem(code: ProblemCode): BlockCopy {
  return TABLE[code];
}

/** Map an HTTP status to a problem code when the body has no envelope. */
export function codeFromStatus(status: number): ProblemCode {
  if (status === 400) return "validation";
  if (status === 503) return "unavailable";
  if (status === 429 || status >= 500) return "retryable";
  return "retryable";
}
