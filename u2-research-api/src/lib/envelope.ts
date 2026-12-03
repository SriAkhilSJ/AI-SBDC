/**
 * Problem envelope construction (BR5.2–5.3, NFR4.2 / NFR4.1 of NFR Design).
 * Every non-2xx response and every SSE `error` event is built here, from a
 * fixed safe-copy table — never from exception text, provider bodies, or
 * anything that could carry key material. The contract schema's
 * forbidden-pattern refine is the belt under these braces.
 */
import {
  ProblemEnvelopeSchema,
  wrapProblem,
  type ProblemCode,
  type ProblemEnvelope,
} from "@sbdc/contracts";

/** Fixed user-facing copy per code. Plain language; safe to show the user. */
export const SAFE_COPY: Record<ProblemCode, string> = {
  validation:
    "Some details in your request are missing or invalid. Please check and try again.",
  unavailable: "Research is temporarily unavailable.",
  retryable: "Research hit a temporary snag. Please retry.",
  interrupted: "Research was interrupted before it finished.",
};

/** Retryable flag implied by each code (contract error table). */
const RETRYABLE: Record<ProblemCode, boolean> = {
  validation: false,
  unavailable: false,
  retryable: true,
  interrupted: true,
};

/** HTTP status implied by each code for REST responses. */
const HTTP_STATUS: Record<ProblemCode, number> = {
  validation: 400,
  unavailable: 503,
  retryable: 503,
  interrupted: 503,
};

export class ProblemError extends Error {
  readonly envelope: ProblemEnvelope;
  readonly status: number;

  constructor(code: ProblemCode, status?: number) {
    super(SAFE_COPY[code]);
    this.name = "ProblemError";
    this.envelope = problem(code);
    this.status = status ?? HTTP_STATUS[code];
  }
}

/** Build a validated envelope from the fixed table. */
export function problem(code: ProblemCode, retryable?: boolean): ProblemEnvelope {
  const envelope: ProblemEnvelope = {
    code,
    message: SAFE_COPY[code],
    retryable: retryable ?? RETRYABLE[code],
  };
  // Belt: a copy-table change that breaks the contract fails here, loudly.
  return ProblemEnvelopeSchema.parse(envelope);
}

/**
 * Generic envelope for unexpected exceptions: fixed copy, no stack, no
 * provider body, never the key (NFR4.2 "unexpected exceptions map to generic
 * retryable").
 */
export function unexpectedProblem(): ProblemEnvelope {
  return problem("retryable");
}

/** Wire shape for REST: `{ error: { code, message, retryable } }`. */
export function problemBody(code: ProblemCode, retryable?: boolean): { error: ProblemEnvelope } {
  return wrapProblem(problem(code, retryable));
}

/**
 * Unknown/expired runId (contract: stream 404 → Problem; BR7.2 pdf dead runId
 * → Problem). No `not_found` code exists, so this is `validation` semantics:
 * the client's fix is to start a new run, not to retry.
 */
export function unknownRunProblem(): { body: { error: ProblemEnvelope }; status: number } {
  return {
    body: {
      error: {
        code: "validation",
        message: "That research run is no longer available. Start a new research to continue.",
        retryable: false,
      },
    },
    status: 404,
  };
}
