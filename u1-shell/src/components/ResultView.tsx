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

      <section className="charts" data-testid="charts-block" aria-label="Research charts">
        {report.charts.map((chart) => (
          <figure key={chart.id} data-testid={`chart-${chart.id}`}>
            <figcaption>{chart.title}</figcaption>
            <ul className="chart-bars">
              {chart.series.map((s) => (
                <li key={s.label}>
                  <span className="chart-label">{s.label}</span>
                  <span className="chart-track">
                    <span
                      className="chart-fill"
                      style={{
                        width: `${Math.max(2, Math.round((100 * s.value) / Math.max(1, ...chart.series.map((x) => x.value))))}%`,
                      }}
                    />
                  </span>
                  <span className="chart-value">
                    {s.value}
                    {chart.unit ? ` ${chart.unit}` : ""}
                  </span>
                </li>
              ))}
            </ul>
          </figure>
        ))}
      </section>

      <section className="economics" data-testid="economics-block" aria-label="Unit economics">
        <h3>Unit economics (curated benchmark)</h3>
        <ul>
          <li>
            <strong>Capex:</strong> {report.economics.capex}
          </li>
          <li>
            <strong>Monthly cost:</strong> {report.economics.monthlyCost}
          </li>
          <li>
            <strong>Margin:</strong> {report.economics.margin}
          </li>
          <li>
            <strong>Break-even:</strong> {report.economics.breakEven}
          </li>
        </ul>
        <p className="benchmark-note">{report.economics.note}</p>
      </section>

      <section className="regulation" data-testid="regulation-block" aria-label="Regulatory checklist">
        <h3>Regulatory checklist</h3>
        <ul>
          {report.regulation.map((r, i) => (
            <li key={`${r.name}-${i}`}>
              <strong>{r.name}</strong>
              <span className="loc"> — {r.authority}</span>
              {r.note && <div className="detail">{r.note}</div>}
            </li>
          ))}
        </ul>
      </section>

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
