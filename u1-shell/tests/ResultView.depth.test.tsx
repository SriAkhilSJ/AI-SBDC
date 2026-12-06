/**
 * Re-baseline R6 — the depth blocks render in the result view (FR6/FR7/FR4):
 * economics with its honesty label, the regulatory checklist, and charts.
 */
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { ResultView } from "../src/components/ResultView";
import type { ReportPayload } from "../src/lib/contracts";

const report: ReportPayload = {
  runId: "run-1",
  sector: "Home-style food service",
  trending: "Rising demand",
  problemStatement: "Busy professionals lack affordable meals.",
  contacts: [],
  place: "Mysuru",
  savedAt: "2026-12-04T10:00:00.000Z",
  economics: {
    capex: "INR 1.5-5 lakh (cloud kitchen / tiffin setup)",
    monthlyCost: "INR 80k-2.5 lakh",
    margin: "15-30% gross on orders",
    breakEven: "8-18 months at 40-80 orders per day",
    note: "Curated benchmark ranges (India MSME) — verify locally before planning.",
    costStructure: [
      { label: "Raw materials", pct: 42 },
      { label: "Labour", pct: 22 },
    ],
  },
  regulation: [
    { name: "Udyam MSME registration", authority: "Ministry of MSME, Government of India" },
    { name: "GST registration", authority: "CBIC, Government of India" },
    { name: "Trade licence / shop & establishment registration", authority: "Local municipal body" },
  ],
  charts: [
    {
      id: "chart-signals",
      title: "Research signals collected per sector (source items)",
      kind: "bar",
      series: [
        { label: "Home-style food service", value: 15 },
        { label: "Craft beverage & micro-brewery", value: 4 },
      ],
    },
    {
      id: "chart-cost",
      title: "Typical cost structure — Home-style food service",
      kind: "bar",
      unit: "%",
      series: [
        { label: "Raw materials", pct: 42, value: 42 } as { label: string; value: number },
        { label: "Labour", value: 22 },
      ],
    },
  ],
};

function renderResult() {
  return render(
    <ResultView
      report={report}
      sections={[]}
      depth="deep"
      onDepth={() => {}}
      onNewResearch={() => {}}
      onPdfError={() => {}}
      onAnnounce={() => {}}
    />,
  );
}

describe("ResultView depth blocks", () => {
  it("renders the economics band with the benchmark label", () => {
    renderResult();
    const block = screen.getByTestId("economics-block");
    expect(block).toBeInTheDocument();
    expect(block.textContent).toContain("Capex: INR 1.5-5 lakh");
    expect(block.textContent).toContain("verify locally before planning");
  });

  it("renders the regulatory checklist with authorities", () => {
    renderResult();
    const block = screen.getByTestId("regulation-block");
    expect(block).toBeInTheDocument();
    expect(block.textContent).toContain("Udyam MSME registration");
    expect(block.textContent).toContain("Ministry of MSME");
  });

  it("renders both charts with their labels", () => {
    renderResult();
    expect(screen.getByTestId("chart-chart-signals")).toBeInTheDocument();
    expect(screen.getByTestId("chart-chart-cost")).toBeInTheDocument();
    expect(screen.getByText("Research signals collected per sector (source items)")).toBeInTheDocument();
  });
});
