// ResultView (ReMVP): the case-file tail — summary brief, evidence blocks,
// advisor checklist ("Your next steps"), and download actions. Download is
// STATELESS (PdfClient posts this report + the streamed sections); Print is
// the guaranteed fallback. Rendered BELOW the streamed research notes, which
// never unmount — the document only grows.
import { useState } from "react";
import { MarkdownSection } from "./MarkdownSection";
import { downloadReportPdf, printCaseFile } from "../lib/PdfClient";
import type { ProblemCode, ReportPayload, Section } from "../lib/contracts";

export function ResultView({
  report,
  sections,
  depth,
  onDepth,
  onNewResearch,
  onPdfError,
  onAnnounce,
}: {
  report: ReportPayload;
  sections: Array<Pick<Section, "key" | "title" | "content"> & Partial<Pick<Section, "partial" | "citations">>>;
  depth: "short" | "deep";
  onDepth(value: "short" | "deep"): void;
  onNewResearch(): void;
  onPdfError(code: ProblemCode): void;
  onAnnounce(message: string): void;
}): React.ReactElement {
  const [downloading, setDownloading] = useState(false);

  return (
    <section className="result case-file" data-testid="result-view">
      <p className="case-file-head" data-testid="case-file-head">
        Business case file · {report.place} · {new Date(report.savedAt).toLocaleDateString()}
      </p>
      <article className="recommendation" data-testid="recommendation-card">
        <h2>{report.sector}</h2>
        <p className="trending">{report.trending}</p>
        <MarkdownSection content={report.problemStatement} />
      </article>

      {report.executiveSummary && (
        <section className="executive-summary" data-testid="exec-summary-block">
          <h3>Executive summary</h3>
          <p>{report.executiveSummary}</p>
        </section>
      )}

      {report.industryAnalysis && (
        <section className="industry-analysis" data-testid="industry-block">
          <h3>Industry &amp; market analysis</h3>
          <p>{report.industryAnalysis}</p>
        </section>
      )}

      {report.tamSamSom && (
        <section className="tam-sam-som" data-testid="tam-block" aria-label="TAM SAM SOM">
          <h3>TAM / SAM / SOM</h3>
          <ul>
            <li><strong>TAM:</strong> {report.tamSamSom.tam}</li>
            <li><strong>SAM:</strong> {report.tamSamSom.sam}</li>
            <li><strong>SOM:</strong> {report.tamSamSom.som}</li>
          </ul>
          <p className="benchmark-note">{report.tamSamSom.note}</p>
        </section>
      )}

      {(report.customerSegments?.length ?? 0) > 0 && (
        <section className="customer-segments" data-testid="segments-block" aria-label="Customer segments">
          <h3>Customer segmentation</h3>
          <ul>
            {report.customerSegments!.map((s, i) => (
              <li key={`seg-${i}`}>
                <strong>{s.segment}</strong> — {s.profile} · Need: {s.need} · Channel: {s.channel} · WTP: {s.wtp}
              </li>
            ))}
          </ul>
        </section>
      )}

      {report.swot && (
        <section className="swot" data-testid="swot-block" aria-label="SWOT">
          <h3>SWOT analysis</h3>
          <ul>
            <li><strong>Strengths:</strong> {report.swot.strengths.join("; ")}</li>
            <li><strong>Weaknesses:</strong> {report.swot.weaknesses.join("; ")}</li>
            <li><strong>Opportunities:</strong> {report.swot.opportunities.join("; ")}</li>
            <li><strong>Threats:</strong> {report.swot.threats.join("; ")}</li>
          </ul>
        </section>
      )}

      {report.businessModel && (
        <section className="business-model" data-testid="business-model-block">
          <h3>Business model</h3>
          <p>{report.businessModel}</p>
        </section>
      )}

      {(report.nextSteps?.length ?? 0) > 0 && (
        <section className="next-steps" data-testid="next-steps-block">
          <h3>Your next steps</h3>
          <ol>
            {report.nextSteps!.map((step, i) => (
              <li key={`step-${i}`}>{step}</li>
            ))}
          </ol>
        </section>
      )}

      {(report.financialProjection?.length ?? 0) > 0 && (
        <section className="financial-projection" data-testid="finance-block" aria-label="Financial projections">
          <h3>Financial projections (3-year, INR lakh)</h3>
          <table>
            <thead>
              <tr>
                <th>Line</th>
                {report.financialProjection!.map((y) => (
                  <th key={y.year}>{y.year}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Units</td>
                {report.financialProjection!.map((y) => (
                  <td key={`u-${y.year}`}>{y.units}</td>
                ))}
              </tr>
              <tr>
                <td>Revenue</td>
                {report.financialProjection!.map((y) => (
                  <td key={`r-${y.year}`}>{y.revenue.toFixed(1)}</td>
                ))}
              </tr>
              <tr>
                <td>COGS</td>
                {report.financialProjection!.map((y) => (
                  <td key={`c-${y.year}`}>{y.cogs.toFixed(1)}</td>
                ))}
              </tr>
              <tr>
                <td>Gross profit</td>
                {report.financialProjection!.map((y) => (
                  <td key={`g-${y.year}`}>{y.grossProfit.toFixed(1)}</td>
                ))}
              </tr>
              <tr>
                <td>Expenses</td>
                {report.financialProjection!.map((y) => (
                  <td key={`e-${y.year}`}>{y.expenses.toFixed(1)}</td>
                ))}
              </tr>
              <tr>
                <td>Net profit</td>
                {report.financialProjection!.map((y) => (
                  <td key={`n-${y.year}`}>{y.netProfit.toFixed(1)}</td>
                ))}
              </tr>
              <tr>
                <td>Net margin</td>
                {report.financialProjection!.map((y) => (
                  <td key={`m-${y.year}`}>{y.netMargin}</td>
                ))}
              </tr>
            </tbody>
          </table>
          <p className="benchmark-note">Curated benchmark ranges (India MSME) — verify locally before planning.</p>
        </section>
      )}

      {(report.roadmap?.length ?? 0) > 0 && (
        <section className="roadmap" data-testid="roadmap-block" aria-label="Implementation roadmap">
          <h3>Implementation roadmap (90-day)</h3>
          <ul>
            {report.roadmap!.map((r, i) => (
              <li key={`rm-${i}`}>
                <strong>Weeks {r.weeks}:</strong> {r.milestone} — {r.deliverable}
              </li>
            ))}
          </ul>
        </section>
      )}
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
              const outcome = await downloadReportPdf(report, sections, depth);
              if (outcome.ok) onAnnounce("Case file saved to your device");
              else onPdfError(outcome.code);
            } finally {
              setDownloading(false);
            }
          }}
        >
          {downloading ? "Preparing…" : "Download PDF"}
        </button>
        <button
          type="button"
          data-testid="print-case"
          onClick={() => printCaseFile()}
        >
          Print / Save as PDF
        </button>
        <button type="button" data-testid="new-research" onClick={onNewResearch}>
          New research
        </button>
      </div>
    </section>
  );
}
