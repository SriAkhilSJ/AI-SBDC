// Composer: chat-style input dock (emoji-safe, 4 000 cap, inline hint — no
// counter), place chip / ask field, Research send action (single-flight
// disable), depth default. Dock stays pinned to the bottom of the feed.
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
      <div className="dock">
        <form
          className="place-ask"
          data-testid="place-ask"
          onSubmit={(e) => {
            e.preventDefault();
            if (askDraft.trim()) onPlace(askDraft.trim());
          }}
        >
          <label htmlFor="place-ask-input">Which place is this for?</label>
          <div className="place-ask-row">
            <input
              id="place-ask-input"
              ref={askRef}
              value={askDraft}
              onChange={(e) => setAskDraft(e.target.value)}
              autoFocus
              autoComplete="off"
            />
            <button type="submit">Continue</button>
          </div>
        </form>
      </div>
    );
  }

  return (
    <div className="dock">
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
        <div className="composer-row">
          <textarea
            value={text}
            onChange={(e) => onText(e.target.value)}
            placeholder="Describe your business idea — mention the place…"
            rows={2}
            aria-label="Business idea"
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
                e.preventDefault();
                e.currentTarget.form?.requestSubmit();
              }
            }}
          />
          <button
            type="submit"
            className="research-action"
            data-testid="research-submit"
            disabled={disabled}
            aria-label="Research"
          >
            <span className="send-glyph" aria-hidden="true">
              ↑
            </span>
            {disabled ? "Researching…" : "Research"}
          </button>
        </div>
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
          <span className="dock-note">Ctrl + Enter to send</span>
        </div>
      </form>
    </div>
  );
}
