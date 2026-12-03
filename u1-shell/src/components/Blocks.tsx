// One error pattern product-wide (FD W6): ErrorBlock / DegradationBlock /
// RetryButton — role="alert", focus to the Retry control, fixed copy.
import { useEffect, useRef } from "react";
import { routeProblem, type BlockCopy } from "../lib/DegradationRouter";
import type { ProblemCode } from "../lib/contracts";

export function ErrorBlock({
  code,
  onRetry,
}: {
  code: ProblemCode;
  onRetry(): void;
}): React.ReactElement {
  const copy: BlockCopy = routeProblem(code);
  const retryRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    retryRef.current?.focus();
  }, [code]);
  return (
    <div
      className={`block block-${copy.variant}`}
      role="alert"
      data-testid={copy.variant === "degradation" ? "degradation-block" : "error-block"}
    >
      <h2>{copy.title}</h2>
      <p>{copy.body}</p>
      <button type="button" className="retry" data-testid="retry-button" ref={retryRef} onClick={onRetry}>
        {copy.action}
      </button>
    </div>
  );
}
