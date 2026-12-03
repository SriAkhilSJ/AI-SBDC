// Composer: multiline input (emoji-safe, 4 000 cap, inline hint — no counter),
// place chip / ask field, Research action (single-flight disable), depth default.
import { useRef, useState } from "react";

export function Composer({
  text,
  place,
  placeAsk,
  depth,
  hint,
  disabled,
  onText,
  onDepth,
  onPlace,
  onSubmit,
}: {
  text: string;
  place: string | null;
  placeAsk: boolean;
  depth: "short" | "deep";
  hint: string | null;
  disabled: boolean;
  onText(value: string): void;
  onDepth(value: "short" | "deep"): void;
  onPlace(value: string): void;
  onSubmit(): void;
}): React.ReactElement {
  const askRef = useRef<HTMLInputElement>(null);
  const [askDraft, setAskDraft] = useState("");

  if (placeAsk) {
    return (
      <form
        className="place-ask"
        data-testid="place-ask"
        onSubmit={(e) => {
          e.preventDefault();
          if (askDraft.trim()) onPlace(askDraft.trim());
        }}
      >
        <label htmlFor="place-ask-input">Which place is this for?</label>
        <input
          id="place-ask-input"
          ref={askRef}
          value={askDraft}
          onChange={(e) => setAskDraft(e.target.value)}
          autoFocus
          autoComplete="off"
        />
        <button type="submit">Continue</button>
      </form>
    );
  }

  return (
    <form
      className="composer"
      data-testid="composer"
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit(); // App resolves place (chip / ask field) and privacy-ack
      }}
    >
      {place && (
        <span className="place-chip" data-testid="place-chip">
          {place}
        </span>
      )}
      <textarea
        value={text}
        onChange={(e) => onText(e.target.value)}
        placeholder="Describe your business idea…"
        rows={3}
        aria-label="Business idea"
        onKeyDown={(e) => {
          if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
            e.preventDefault();
            e.currentTarget.form?.requestSubmit();
          }
        }}
      />
      {hint && (
        <p className="hint" role="status">
          {hint}
        </p>
      )}
      <div className="composer-actions">
        <label className="depth">
          Depth
          <select
            data-testid="depth-selector"
            value={depth}
            onChange={(e) => onDepth(e.target.value as "short" | "deep")}
          >
            <option value="short">Short</option>
            <option value="deep">Deep</option>
          </select>
        </label>
        <button
          type="submit"
          className="research-action"
          data-testid="research-submit"
          disabled={disabled}
        >
          {disabled ? "Researching…" : "Research"}
        </button>
      </div>
    </form>
  );
}
