import { describe, expect, it } from "vitest";
import { h, pdfSafe, renderPdf } from "@/report/pdf";
import type { ReportPayload } from "@/lib/schemas";

describe("h() element factory (build-pipeline agnostic)", () => {
  it("emits the classic React-18 element symbol the react-pdf reconciler accepts", () => {
    const el = h("Text", { style: { x: 1 } }, "hello") as { $$typeof: symbol; props: { children: unknown } };
    expect(el.$$typeof).toBe(Symbol.for("react.element"));
    expect(el.$$typeof).not.toBe(Symbol.for("react.transitional.element"));
    expect(el.props.children).toBe("hello");
  });
});

describe("pdfSafe", () => {
  it("keeps ASCII and Latin-1 untouched", () => {
    expect(pdfSafe("Plain text 42% (café)")).toBe("Plain text 42% (café)");
  });

  it("maps common typographic glyphs to ASCII", () => {
    expect(pdfSafe("a\u2018b\u2019c \u201cd\u201de \u2026 \u2022 \u2192")).toBe("a'b'c \"d\"e ... - ->");
  });

  it("drops emoji and unencodable glyphs without throwing", () => {
    expect(pdfSafe("ok \u{1F389}\u{1F680} done \u26a0")).toBe("ok  done !");
  });
});

describe("renderPdf with hostile model output (live loop-back)", () => {
  const payload: ReportPayload = {
    runId: "r1.test",
    sector: "Tiffin \u{1F468}\u200D\u{1F469}\u200D\u{1F467} delivery",
    trending: "Searches \u2192 up 42% \u2705",
    problemStatement: "Working professionals need \u201creliable meals\u201d \u2014 fast \u{1F680}\u{1F31F}. 需求很大!",
    contacts: [{ name: "Annapurna \u{1F35B}", location: "Mysuru", detail: "call \u260E" }],
    place: "Mysuru",
    savedAt: "2026-12-04T00:00:00.000Z",
  economics: {
    capex: "INR 2-5 lakh",
    monthlyCost: "INR 1-2 lakh",
    margin: "20-30%",
    breakEven: "12 months",
    note: "Curated benchmark ranges (India MSME) - verify locally before planning.",
    costStructure: [
      { label: "Inputs", pct: 60 },
      { label: "Labour", pct: 40 },
    ],
  },
  regulation: [
    { name: "Udyam MSME registration", authority: "Ministry of MSME" },
    { name: "GST registration", authority: "CBIC" },
    { name: "Trade licence", authority: "Local municipal body" },
  ],
  charts: [
    {
      id: "chart-signals",
      title: "Research signals collected per sector (source items)",
      kind: "bar",
      series: [
        { label: "Alpha", value: 2 },
        { label: "Beta", value: 1 },
      ],
    },
    {
      id: "chart-cost",
      title: "Typical cost structure",
      kind: "bar",
      series: [
        { label: "Inputs", value: 60 },
        { label: "Labour", value: 40 },
      ],
    },
  ],
  };

  it("renders bytes instead of crashing", async () => {
    const bytes = await renderPdf(payload, [], "short");
    expect(String.fromCharCode(...bytes.slice(0, 5))).toBe("%PDF-");
  });

  it("renders deep with hostile section content", async () => {
    const bytes = await renderPdf(
      payload,
      [{ key: "s1", title: "Notes \u{1F4CA}", content: "bullets \u2022 arrows \u2192 emoji \u{1F44D} end", partial: true }],
      "deep",
    );
    expect(String.fromCharCode(...bytes.slice(0, 5))).toBe("%PDF-");
  });
});
