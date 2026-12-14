/**
 * Re-baseline R6 — CONTENT assertions for AC4.2.1/AC6.x: the PDF document
 * model must contain the analysis, chart labels, economics, checklist and
 * citations. Download-plumbing alone must never satisfy these ACs again.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Svg } from "@react-pdf/renderer";
import { runPipeline } from "@/pipeline/orchestrator";
import { createRun, resetStore } from "@/pipeline/run-store";
import { SECTOR_CATALOGUE } from "@/feeds/catalogue";
import { buildPdfDocument } from "@/report/pdf";
import { buildReportExtras, parseRecommendation } from "@/report/builder";

vi.mock("@/feeds/client", () => ({
  FEED_TIMEOUT_MS: 5000,
  collectSectorFeeds: vi.fn(),
  buildFeedUrl: vi.fn(),
  parseFeedTitles: vi.fn(() => []),
}));
vi.mock("@/model/gateway", async (importOriginal) => {
  const original = await importOriginal<typeof import("@/model/gateway")>();
  return { ...original, callModel: vi.fn() };
});

const { collectSectorFeeds } = await import("@/feeds/client");
const { callModel } = await import("@/model/gateway");

const recommendationJson = JSON.stringify({
  sector: SECTOR_CATALOGUE[0]!.sector,
  trending: "Home tiffin subscriptions are the hot signal",
  problemStatement: "Reliable home-style food lacks a discovery channel in the user's place.",
  contacts: [{ name: "Tiffinly", location: "Mysuru", detail: "seed" }],
});

/** Extract all text nodes from the @react-pdf document tree. */
function extractText(node: unknown): string {
  if (node === null || node === undefined || node === false) return "";
  if (typeof node === "string" || typeof node === "number") return String(node);
  const el = node as { props?: { children?: unknown } };
  const children = el.props?.children;
  if (Array.isArray(children)) return children.map(extractText).join("\n");
  return extractText(children);
}

function countType(node: unknown, type: unknown): number {
  if (node === null || node === undefined || typeof node !== "object") return 0;
  const el = node as { type?: unknown; props?: { children?: unknown } };
  const children = el.props?.children;
  const self = el.type === type ? 1 : 0;
  const kids = Array.isArray(children) ? children.map((c) => countType(c, type)).reduce((a, b) => a + b, 0) : countType(children, type);
  return self + kids;
}

beforeEach(() => {
  resetStore();
  vi.mocked(collectSectorFeeds).mockImplementation(async (shortlist: Array<{ sector: string }>) =>
    shortlist.map((spec, index) => ({
      sector: spec.sector,
      results: [
        { url: `https://news.example/${index}`, ok: true, payload: "Demand for home food is rising", error: "none", count: 3 },
        { url: "https://overpass.example/x", ok: true, payload: "12 listed businesses", error: "none", count: 12 },
      ],
      allFailed: false,
    })),
  );
  vi.mocked(callModel).mockImplementation(async (call: { messages: Array<{ content: string }> }) => ({
    text: call.messages.some((m) => m.content.includes("JSON object"))
      ? recommendationJson
      : "Demand looks steady with room for a differentiated entrant.",
    usage: { prompt_tokens: 1, completion_tokens: 1 },
    retries: 0,
  }));
});
afterEach(() => vi.clearAllMocks());

describe("PDF content (AC4.2.1 — content assertions, re-baseline R3/R6)", () => {
  it("renders >=2 charts, economics, checklist, section analysis and citations", async () => {
    const run = createRun(
      "run-depth",
      { text: "tiffin service", place: "Mysuru", depth: "deep" },
      [...SECTOR_CATALOGUE],
    );
    await runPipeline(run);
    expect(run.draft).not.toBeNull();

    const doc = buildPdfDocument(run.draft!, run.sections, "deep");
    const text = extractText(doc);

    // Research-paper structure (the person's bar: "look like damn research papers").
    expect(text).toContain("Sector Selection Research Report");
    expect(text).toContain("Abstract.");
    expect(text).toContain("1. Introduction");
    expect(text).toContain("2. Data and Methodology");
    expect(text).toContain("3. Sector Analysis");
    expect(text).toContain("4. Findings");
    expect(text).toContain("8. References");

    // AC4.2.1: figures with captions.
    expect(countType(doc, Svg)).toBeGreaterThanOrEqual(2);
    expect(text).toContain("Figure 1.");
    expect(text).toContain("Figure 2.");
    expect(text).toContain("Research signals collected per sector");
    expect(text).toContain("Typical cost structure");

    // AC6.1.1: Table 1 economics + honesty label.
    expect(text).toContain("Table 1.");
    expect(text).toContain("Start-up capital (capex)");
    expect(text).toContain("INR 1.5-5 lakh"); // template value for the chosen sector
    expect(text).toContain("verify locally before planning");

    // AC6.2.1: Table 2 checklist with authorities.
    expect(text).toContain("Table 2.");
    expect(text).toContain("Udyam MSME registration");
    expect(text).toContain("Ministry of MSME");

    // AC6.3.2: numbered references carry the citations.
    expect(text).toContain("[1] https://news.example/0");

    // Section analysis present with per-section source markers.
    expect(text).toContain("3.1 Home-style food service");
    expect(text).toContain("(see [1]");
  });

  it("AC6.1.2: economics values never come from the model", () => {
    // The model tries to smuggle its own economics; only known keys are read.
    const smuggled = JSON.stringify({
      sector: SECTOR_CATALOGUE[0]!.sector,
      trending: "T",
      problemStatement: "P",
      economics: { capex: "ONE BILLION DOLLARS" },
      contacts: [],
    });
    const payload = parseRecommendation(smuggled, "run-x", "Mysuru", [SECTOR_CATALOGUE[0]!.sector], []);
    expect(payload.economics.capex).not.toBe("ONE BILLION DOLLARS");
    expect(payload.economics.capex).toContain("lakh");
    expect(payload.economics.note).toContain("Curated benchmark");
  });

  it("charts carry real run data (per-sector signal counts from sources)", () => {
    const extras = buildReportExtras("Home-style food service", [
      {
        sector: "Home-style food service",
        results: [{ url: "u", ok: true, payload: "x", error: "none", count: 5 }],
        allFailed: false,
      },
      {
        sector: "Craft beverage & micro-brewery",
        results: [{ url: "u", ok: true, payload: "x", error: "none", count: 2 }],
        allFailed: false,
      },
    ]);
    expect(extras.charts).toHaveLength(2);
    const signals = extras.charts[0]!;
    expect(signals.series).toEqual([
      { label: "Home-style food service", value: 5 },
      { label: "Craft beverage & micro-brewery", value: 2 },
    ]);
  });
});
