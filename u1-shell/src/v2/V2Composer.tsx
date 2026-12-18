// S1/S2/S2A composer: visible labels, field-level validation, place-required
// prompt (never assumes a default market), disabled while a run is active.
import type { RefObject } from "react";
import type { FieldErrors, FieldName } from "./ResearchDeskReducer";

export function V2Composer({
  idea,
  objectives,
  constraints,
  place,
  errors,
  placePrompt,
  disabled,
  disabledReason,
  submitting,
  onField,
  onSubmit,
  ideaRef,
  placeRef,
}: {
  idea: string;
  objectives: string;
  constraints: string;
  place: string;
  errors: FieldErrors;
  placePrompt: boolean;
  disabled: boolean;
  disabledReason: string | null;
  submitting: boolean;
  onField(field: FieldName, value: string): void;
  onSubmit(): void;
  ideaRef: RefObject<HTMLTextAreaElement>;
  placeRef: RefObject<HTMLInputElement>;
}): React.ReactElement {
  const describedBy = (field: FieldName, helpId: string): string =>
    errors[field] ? `${helpId} v2-${field}-error` : helpId;

  return (
    <div className="v2-dock">
      <form
        id="v2-composer"
        className="v2-composer"
        data-testid="composer"
        aria-label="Business idea, objectives, constraints, and place"
        onSubmit={(e) => {
          e.preventDefault();
          onSubmit();
        }}
      >
        {disabledReason && (
          <p className="v2-composer-locked" role="status" data-testid="composer-disabled-reason">
            <span aria-hidden="true">⏳ </span>
            {disabledReason}
          </p>
        )}
        {placePrompt && (
          <p className="v2-place-prompt" role="status" data-testid="place-prompt">
            <span aria-hidden="true">📍 </span>
            Which place is this idea for? Add a place so no default market is assumed.
          </p>
        )}

        <div className="v2-field">
          <label htmlFor="v2-idea">Business idea *</label>
          <textarea
            id="v2-idea"
            ref={ideaRef}
            data-testid="idea-input"
            value={idea}
            disabled={disabled}
            rows={2}
            placeholder="Describe your idea..."
            aria-required="true"
            aria-invalid={errors.idea ? "true" : undefined}
            aria-describedby={describedBy("idea", "v2-idea-help")}
            onChange={(e) => onField("idea", e.target.value)}
          />
          <p className="v2-help" id="v2-idea-help">
            1–4,000 characters. Required.
          </p>
          {errors.idea && (
            <p className="v2-field-error" id="v2-idea-error" role="alert" data-testid="idea-error">
              <span aria-hidden="true">⚠ </span>
              {errors.idea}
            </p>
          )}
        </div>

        <div className="v2-field-row">
          <div className="v2-field">
            <label htmlFor="v2-objectives">Objectives (optional)</label>
            <textarea
              id="v2-objectives"
              data-testid="objectives-input"
              value={objectives}
              disabled={disabled}
              rows={2}
              placeholder="What do you want to learn or achieve?"
              aria-invalid={errors.objectives ? "true" : undefined}
              aria-describedby={describedBy("objectives", "v2-objectives-help")}
              onChange={(e) => onField("objectives", e.target.value)}
            />
            <p className="v2-help" id="v2-objectives-help">
              Up to 1,000 characters.
            </p>
            {errors.objectives && (
              <p className="v2-field-error" id="v2-objectives-error" role="alert" data-testid="objectives-error">
                <span aria-hidden="true">⚠ </span>
                {errors.objectives}
              </p>
            )}
          </div>
          <div className="v2-field">
            <label htmlFor="v2-constraints">Constraints (optional)</label>
            <textarea
              id="v2-constraints"
              data-testid="constraints-input"
              value={constraints}
              disabled={disabled}
              rows={2}
              placeholder="Budget, timeline, location limits..."
              aria-invalid={errors.constraints ? "true" : undefined}
              aria-describedby={describedBy("constraints", "v2-constraints-help")}
              onChange={(e) => onField("constraints", e.target.value)}
            />
            <p className="v2-help" id="v2-constraints-help">
              Up to 2,000 characters.
            </p>
            {errors.constraints && (
              <p className="v2-field-error" id="v2-constraints-error" role="alert" data-testid="constraints-error">
                <span aria-hidden="true">⚠ </span>
                {errors.constraints}
              </p>
            )}
          </div>
        </div>

        <div className="v2-field-row v2-field-row-bottom">
          <div className="v2-field">
            <label htmlFor="v2-place">Place (optional)</label>
            <input
              id="v2-place"
              ref={placeRef}
              data-testid="place-input"
              type="text"
              value={place}
              disabled={disabled}
              placeholder="e.g. Mysuru, India"
              autoComplete="off"
              aria-invalid={errors.place ? "true" : undefined}
              aria-describedby={describedBy("place", "v2-place-help")}
              onChange={(e) => onField("place", e.target.value)}
            />
            <p className="v2-help" id="v2-place-help">
              e.g. Mysuru, India — up to 200 characters. Required before research; never assumed.
            </p>
            {errors.place && (
              <p className="v2-field-error" id="v2-place-error" role="alert" data-testid="place-error">
                <span aria-hidden="true">⚠ </span>
                {errors.place}
              </p>
            )}
          </div>
          <button
            type="submit"
            className="v2-button v2-button-primary v2-send"
            data-testid="research-submit"
            disabled={disabled || submitting}
          >
            {submitting ? "Starting…" : "Send"}
          </button>
        </div>
      </form>
    </div>
  );
}
