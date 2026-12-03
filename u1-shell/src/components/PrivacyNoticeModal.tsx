// Privacy notice (FD W6 / NFR3): short modal before the first run.
// Escape closes; focus returns to the trigger (checklist).
import { useEffect, useRef } from "react";

export const PRIVACY_ACK_KEY = "sbdc.privacy.ack";

export function PrivacyNoticeModal({
  onAck,
  onCancel,
}: {
  onAck(): void;
  onCancel(): void;
}): React.ReactElement {
  const confirmRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    confirmRef.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onCancel();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onCancel]);

  return (
    <div className="modal-overlay" role="presentation">
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="privacy-title"
        data-testid="privacy-notice"
      >
        <h2 id="privacy-title">Before your first run</h2>
        <p>
          The text you type is sent to generate your report. It is not stored on our servers —
          reports are saved only in this browser (up to 50, newest kept). No accounts, no
          tracking.
        </p>
        <div className="modal-actions">
          <button type="button" ref={confirmRef} onClick={onAck} data-testid="privacy-ack">
            Got it — start research
          </button>
          <button type="button" onClick={onCancel}>
            Not now
          </button>
        </div>
      </div>
    </div>
  );
}
