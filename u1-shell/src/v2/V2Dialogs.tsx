// S15 delete confirmation dialog + S16 first-run privacy notice modal.
// Both use role="dialog" aria-modal="true", labelled headings, focus trap,
// Escape/close handling, and explicit focus return managed by the parent.
import { useEffect, useRef } from "react";
import { trapTabKey } from "./focus";

export function PrivacyNoticeDialog({
  open,
  onAck,
  onClose,
}: {
  open: boolean;
  onAck(): void;
  onClose(): void;
}): React.ReactElement | null {
  const dialogRef = useRef<HTMLDivElement>(null);
  const ackRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    ackRef.current?.focus();
    const onKey = (e: KeyboardEvent): void => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
        return;
      }
      trapTabKey(e, dialogRef.current);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div className="v2-modal-overlay" data-testid="privacy-overlay">
      <div
        className="v2-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="v2-privacy-title"
        aria-describedby="v2-privacy-desc"
        data-testid="privacy-notice"
        ref={dialogRef}
      >
        <div className="v2-modal-head">
          <h2 id="v2-privacy-title">Before you start</h2>
          <button
            type="button"
            className="v2-icon-button"
            aria-label="Close"
            data-testid="privacy-close"
            onClick={onClose}
          >
            ×
          </button>
        </div>
        <p id="v2-privacy-desc" data-testid="privacy-disclosure">
          AI-SBDC stores your idea, research output, evidence, and approval state on its server
          (PostgreSQL) and sends relevant research text to external AI and public-web providers to
          run the research. Research runs remain until you delete them; you can delete a run from
          Research history.
        </p>
        <div className="v2-modal-actions">
          <button type="button" className="v2-button v2-button-primary" ref={ackRef} onClick={onAck} data-testid="privacy-ack">
            I understand
          </button>
        </div>
      </div>
    </div>
  );
}

export function DeleteRunDialog({
  runLabel,
  deleting,
  error,
  onCancel,
  onConfirm,
}: {
  runLabel: string;
  deleting: boolean;
  error: string | null;
  onCancel(): void;
  onConfirm(): void;
}): React.ReactElement {
  const dialogRef = useRef<HTMLDivElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    // Initial focus on Cancel/heading — never autofocus the destructive action.
    cancelRef.current?.focus();
    const onKey = (e: KeyboardEvent): void => {
      if (e.key === "Escape") {
        e.preventDefault();
        if (!deleting) onCancel();
        return;
      }
      trapTabKey(e, dialogRef.current);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [deleting, onCancel]);

  return (
    <div className="v2-modal-overlay" data-testid="delete-overlay">
      <div
        className="v2-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="v2-delete-title"
        aria-describedby="v2-delete-desc"
        data-testid="delete-dialog"
        ref={dialogRef}
      >
        <div className="v2-modal-head">
          <h2 id="v2-delete-title">Delete this research run?</h2>
          <button
            type="button"
            className="v2-icon-button"
            aria-label="Close"
            data-testid="delete-close"
            disabled={deleting}
            onClick={onCancel}
          >
            ×
          </button>
        </div>
        <p id="v2-delete-desc">
          This permanently deletes this run and its evidence, approval state, checkpoints, and
          stored artifacts. It cannot be undone.
        </p>
        <p className="v2-delete-label" data-testid="delete-run-label">
          Run: {runLabel}
        </p>
        {error && (
          <p className="v2-alert v2-alert-error" role="alert" data-testid="delete-error">
            <span aria-hidden="true">⚠ </span>
            {error}
          </p>
        )}
        <div className="v2-modal-actions">
          <button
            type="button"
            className="v2-button"
            ref={cancelRef}
            disabled={deleting}
            onClick={onCancel}
            data-testid="delete-cancel"
          >
            Cancel
          </button>
          <button
            type="button"
            className="v2-button v2-button-danger"
            disabled={deleting}
            onClick={onConfirm}
            data-testid="delete-confirm"
          >
            <span aria-hidden="true">🗑 </span>
            {deleting ? "Deleting…" : "Delete run"}
          </button>
        </div>
      </div>
    </div>
  );
}
