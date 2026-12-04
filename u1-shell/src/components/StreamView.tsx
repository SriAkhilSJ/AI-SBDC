// StreamView: assistant-style streaming panel. Live status line (latest
// progress, pulsing), earlier progress faded, section cards stream in with an
// entrance animation. Recap keeps focus for screen-reader continuity.
import { useEffect, useRef } from "react";
import { MarkdownSection } from "./MarkdownSection";
import type { DraftView, SectionView } from "../state/ShellReducer";

export function StreamView({
  recap,
  progress,
  sections,
  drafts,
}: {
  recap: string;
  progress: string[];
  sections: SectionView[];
  drafts: DraftView[];
}): React.ReactElement {
  const recapRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => {
    recapRef.current?.focus();
  }, []);

  const latest = progress.length > 0 ? progress[progress.length - 1] : "Working…";
  const earlier = progress.slice(0, -1);

  return (
    <section
      className="stream"
      data-testid="stream-region"
      aria-label="Research results"
      aria-live="polite"
      tabIndex={-1}
    >
      <div className="assistant-head">
        <span className="avatar" aria-hidden="true">
          S
        </span>
        <span className="assistant-name">SBDC Research</span>
      </div>

      <p className="recap" ref={recapRef} tabIndex={-1}>
        {recap}
      </p>

      <div className="status-line" role="status">
        <span className="pulse-dot" aria-hidden="true" />
        <span className="status-text">{latest}</span>
      </div>

      {earlier.length > 0 && (
        <div className="progress-log">
          {earlier.map((line, i) => (
            <p className="progress-line" key={`p${i}`}>
              {line}
            </p>
          ))}
        </div>
      )}

      {sections.map((s) => (
        <article className="section-card" key={s.key} data-testid={`section-${s.key}`}>
          <h3>
            {s.title}
            {s.partial && (
              <span className="partial-badge" title="Some sources failed for this section">
                ⚠ partial
              </span>
            )}
          </h3>
          <MarkdownSection content={s.content} />
          {(s.citations ?? []).length > 0 && (
            <ul className="citations" data-testid={`citations-${s.key}`}>
              {(s.citations ?? []).map((u) => (
                <li key={u}>{u}</li>
              ))}
            </ul>
          )}
        </article>
      ))}

      {/* Live typing: the model's deltas render here as they arrive. */}
      {drafts.map((d) => (
        <article className="section-card section-draft" key={d.key} data-testid={`draft-${d.key}`}>
          <h3>{d.title}</h3>
          <MarkdownSection content={d.text} />
          <span className="typing-cursor" aria-hidden="true">
            ▍
          </span>
        </article>
      ))}
    </section>
  );
}
