// ResultView: recommendation card, contacts (explicit no-contacts text),
// depth selector for PDF, Download + New research actions.
import { useState } from "react";
import { MarkdownSection } from "./MarkdownSection";
import { downloadPdf } from "../lib/PdfClient";
import type { ProblemCode, ReportPayload } from "../lib/contracts";

export function ResultView({
  report,
  depth,
  onDepth,
  onNewResearch,
  onPdfError,
  onAnnounce,
}: {
  report: ReportPayload;
  depth: "short" | "deep";
  onDepth(value: "short" | "deep"): void;
  onNewResearch(): void;
  onPdfError(code: ProblemCode): void;
  onAnnounce(message: string): void;
}): React.ReactElement {
  const [downloading, setDownloading] = useState(false);

  return (
    <section className="result" data-testid="result-view">
      <article className="recommendation" data-testid="recommendation-card">
        <h2>{report.sector}</h2>
        <p className="trending">{report.trending}</p>
        <MarkdownSection content={report.problemStatement} />
      </article>

      <section className="contacts" data-testid="contacts-list" aria-label="Local contacts">
        <h3>Local help</h3>
        {report.contacts.length === 0 ? (
          <p className="no-contacts">No place-scoped contacts found for this run.</p>
        ) : (
          <ul>
            {report.contacts.map((c, i) => (
              <li key={`${c.name}-${i}`}>
                <strong>{c.name}</strong>
                {c.location && <span className="loc"> — {c.location}</span>}
                {c.detail && <div className="detail">{c.detail}</div>}
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="result-actions">
        <label className="depth">
          PDF depth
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
          type="button"
          data-testid="download-pdf"
          disabled={downloading}
          onClick={async () => {
            setDownloading(true); // synchronous pending (NFR1.4)
            try {
              const outcome = await downloadPdf(report.runId, depth);
              if (outcome.ok) onAnnounce("Report saved to your device");
              else onPdfError(outcome.code);
            } finally {
              setDownloading(false);
            }
          }}
        >
          {downloading ? "Preparing…" : "Download PDF"}
        </button>
        <button type="button" data-testid="new-research" onClick={onNewResearch}>
          New research
        </button>
      </div>
    </section>
  );
}
