// StreamView: recap line (keeps focus), progress lines, section cards with
// partial badge, aria-live section-level announcements only.
import { useEffect, useRef } from "react";
import { MarkdownSection } from "./MarkdownSection";
import type { SectionView } from "../state/ShellReducer";

export function StreamView({
  recap,
  progress,
  sections,
}: {
  recap: string;
  progress: string[];
  sections: SectionView[];
}): React.ReactElement {
  const recapRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => {
    recapRef.current?.focus();
  }, []);

  return (
    <section
      className="stream"
      data-testid="stream-region"
      aria-label="Research results"
      aria-live="polite"
      tabIndex={-1}
    >
      <p className="recap" ref={recapRef} tabIndex={-1}>
        {recap}
      </p>
      {progress.map((line, i) => (
        <p className="progress-line" key={`p${i}`}>
          {line}
        </p>
      ))}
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
        </article>
      ))}
    </section>
  );
}
