/**
 * PDF rendering (W4, BR7): @react-pdf/renderer inside the function, raw bytes
 * streamed back — no share link, never HTML. Short = lighter template,
 * Deep = fuller (BR6.3). All content is the run's own ReportDraft output.
 *
 * Two render-boundary hardenings, both learned from the live loop-back:
 *
 * 1. NO JSX here. Next's app-router build compiles JSX against its vendored
 *    React 19 jsx-runtime, whose elements carry
 *    `Symbol.for("react.transitional.element")`, while @react-pdf's inlined
 *    React-18 reconciler only accepts `Symbol.for("react.element")` — the
 *    mismatch surfaces as minified React error #31 ("objects are not valid
 *    as a React child"). The local `h()` factory emits the classic shape, so
 *    the tree is build-pipeline agnostic.
 *
 * 2. `pdfSafe` keeps text inside WinAnsi (the standard Helvetica encoding):
 *    ASCII + Latin-1 pass through, common typographic glyphs map to ASCII,
 *    everything else (emoji, arrows, CJK) is dropped — hostile model output
 *    can never crash the renderer.
 */
import { createRequire } from "node:module";
import {
  Document,
  Font,
  Page,
  Rect,
  Svg,
  Text,
  View,
  StyleSheet,
  renderToBuffer,
} from "@react-pdf/renderer";
import type { ChartSeries, ReportPayload, Section } from "@/lib/schemas";
import { BENCHMARK_NOTE } from "@/report/templates";
import {
  mapV2ReportToPdfInput,
  type V2PdfDocumentData,
  type V2PdfRenderRequest,
} from "@/report/v2Pdf";
import courier from "pdfkit/standard-fonts/Courier";
import courierBold from "pdfkit/standard-fonts/CourierBold";
import courierBoldOblique from "pdfkit/standard-fonts/CourierBoldOblique";
import courierOblique from "pdfkit/standard-fonts/CourierOblique";
import helvetica from "pdfkit/standard-fonts/Helvetica";
import helveticaBold from "pdfkit/standard-fonts/HelveticaBold";
import helveticaBoldOblique from "pdfkit/standard-fonts/HelveticaBoldOblique";
import helveticaOblique from "pdfkit/standard-fonts/HelveticaOblique";
import symbol from "pdfkit/standard-fonts/Symbol";
import timesRoman from "pdfkit/standard-fonts/TimesRoman";
import timesBold from "pdfkit/standard-fonts/TimesBold";
import timesBoldItalic from "pdfkit/standard-fonts/TimesBoldItalic";
import timesItalic from "pdfkit/standard-fonts/TimesItalic";
import zapfDingbats from "pdfkit/standard-fonts/ZapfDingbats";

/**
 * AFM data for the 14 standard fonts, statically imported so the bundler
 * embeds them in the function bundle (pdfkit's runtime lookup of
 * `./standard-fonts/<Name>` is a dynamic require the file tracer cannot see).
 */
const STD_FONTS: unknown[] = [
  courier, courierBold, courierBoldOblique, courierOblique,
  helvetica, helveticaBold, helveticaBoldOblique, helveticaOblique,
  symbol, timesRoman, timesBold, timesBoldItalic, timesItalic,
  zapfDingbats,
];

type PdfkitWithRegistry = { registerStdFonts?: (...fontData: unknown[]) => void };

let fontsReady: Promise<void> | null = null;

/**
 * Register the standard fonts on every pdfkit module instance the runtime may
 * hold. The CJS (`require` condition) and ESM (`import` condition) entries
 * keep separate registries, and @react-pdf/renderer — external ESM — uses the
 * ESM entry (pdfkit.node.mjs). The bare specifier is imported through a
 * non-analyzable dynamic import so webpack defers to the real ESM loader,
 * whose resolution and module cache match the renderer's exactly.
 */
function ensureStdFonts(): Promise<void> {
  fontsReady ??= (async () => {
    const candidates: PdfkitWithRegistry[] = [];
    try {
      const req = createRequire(import.meta.url);
      candidates.push(req("pdfkit") as PdfkitWithRegistry);
    } catch {
      /* CJS entry not present in the lambda — the ESM one below is the renderer's path. */
    }
    try {
      const dynamicImport = new Function("u", "return import(u)") as (u: string) => Promise<unknown>;
      candidates.push((await dynamicImport("pdfkit")) as PdfkitWithRegistry);
    } catch {
      /* fall through — registration on whichever instance is reachable */
    }
    for (const instance of candidates) instance.registerStdFonts?.(...STD_FONTS);
    // Warm @react-pdf/font's FontStore explicitly. Its constructor eagerly
    // loads the standard variants via pdfkit and swallows the bundled-mode
    // failure, leaving `data` null; layout then dies in textkit on
    // `null.unitsPerEm`. A later load self-heals through the registry, but
    // only for nodes the asset walk reaches — so warm all variants here.
    for (const fontFamily of ["Helvetica", "Courier", "Times-Roman"]) {
      for (const [fontWeight, fontStyle] of [
        [400, "normal"],
        [700, "normal"],
        [400, "italic"],
        [700, "italic"],
      ] as const) {
        await Font.load({ fontFamily, fontWeight, fontStyle });
      }
    }
  })();
  return fontsReady;
}

const REACT_ELEMENT_TYPE = Symbol.for("react.element");

/** React-18-compatible element factory (see module comment). */
export function h(
  type: unknown,
  props: Record<string, unknown> | null,
  ...children: unknown[]
): Record<string, unknown> {
  const { key = null, ref = null, ...rest } = props ?? {};
  const finalProps: Record<string, unknown> = { ...rest };
  if (children.length === 1) finalProps.children = children[0];
  else if (children.length > 1) finalProps.children = children;
  return {
    $$typeof: REACT_ELEMENT_TYPE,
    type,
    key: key as string | null,
    ref: ref as null,
    props: finalProps,
    _owner: null,
  };
}

const GLYPH_MAP: Record<string, string> = {
  "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u2032": "'",
  "\u201c": '"', "\u201d": '"', "\u201e": '"',
  "\u2013": "-", "\u2014": "-", "\u2015": "-",
  "\u2026": "...", "\u2022": "-", "\u00b7": "-",
  "\u00a0": " ", "\u2007": " ", "\u202f": " ",
  "\u26a0": "!", "\u2611": "v", "\u2713": "v", "\u2714": "v", "\u2705": "v",
  "\u2192": "->", "\u2190": "<-", "\u2194": "<->", "\u21d2": "=>", "\u21d4": "<=>",
  "\u2264": "<=", "\u2265": ">=", "\u2260": "!=",
};

/** WinAnsi-safe text for the standard PDF fonts (see module comment). */
export function pdfSafe(input: string): string {
  let out = "";
  for (const ch of input) {
    const code = ch.codePointAt(0) ?? 0;
    if (ch === "\n" || ch === "\t" || (code >= 0x20 && code <= 0x7e) || (code >= 0xa0 && code <= 0xff)) {
      out += ch;
      continue;
    }
    out += GLYPH_MAP[ch] ?? "";
  }
  return out;
}

const styles = StyleSheet.create({
  page: { padding: "54 60 66 60", fontSize: 10.5, lineHeight: 1.55, fontFamily: "Times-Roman" },
  title: { fontSize: 17, fontWeight: 700, textAlign: "center", marginBottom: 3 },
  subtitle: { fontSize: 12.5, fontWeight: 700, textAlign: "center", marginBottom: 8 },
  meta: { fontSize: 9, textAlign: "center", color: "#444444", marginBottom: 1.5 },
  rule: { borderBottomWidth: 1, borderBottomColor: "#222222", marginTop: 8, marginBottom: 12 },
  h1: { fontSize: 12.5, fontWeight: 700, marginTop: 13, marginBottom: 5 },
  h2: { fontSize: 11, fontWeight: 700, marginTop: 9, marginBottom: 3 },
  body: { marginBottom: 4, textAlign: "justify" },
  caption: { fontSize: 8.5, color: "#444444", marginTop: 3, marginBottom: 8, textAlign: "center" },
  tableCaption: { fontSize: 9, fontWeight: 700, marginTop: 6, marginBottom: 3 },
  row: { flexDirection: "row", borderBottomWidth: 0.5, borderBottomColor: "#999999", paddingVertical: 3 },
  rowHead: { flexDirection: "row", borderBottomWidth: 0.9, borderBottomColor: "#333333", paddingVertical: 3 },
  cellA: { flex: 2, paddingRight: 8, fontSize: 9.5 },
  cellB: { flex: 3, fontSize: 9.5 },
  cellN: { width: 24, fontSize: 9.5 },
  cite: { fontSize: 8.5, color: "#333333", marginBottom: 2 },
  refItem: { fontSize: 8.5, marginBottom: 2 },
  warn: { marginTop: 4, marginBottom: 4, color: "#8a6d00", fontSize: 9 },
  noticeBox: { borderWidth: 1, borderColor: "#8a6d00", backgroundColor: "#fff7df", padding: 8, marginBottom: 10 },
  noticeTitle: { fontSize: 10.5, fontWeight: 700, color: "#6b5200", marginBottom: 2 },
  noticeBody: { fontSize: 9.5, color: "#4d3d00" },
  footer: { position: "absolute", left: 60, right: 60, bottom: 26, textAlign: "center", fontSize: 8, color: "#666666" },
});

/** Horizontal bar chart as SVG vector figures (FR4 "graphs"). */
function barChart(chart: ChartSeries) {
  const max = Math.max(1, ...chart.series.map((s) => s.value));
  const rowH = 19;
  const height = chart.series.length * rowH + 4;
  return h(
    Svg,
    { width: 440, height },
    ...chart.series.flatMap((s, i) => [
      h(
        Text,
        { x: 0, y: i * rowH + 12, fontSize: 7.5, fill: "#222222" },
        pdfSafe(s.label.length > 30 ? `${s.label.slice(0, 28)}..` : s.label),
      ),
      h(Rect, {
        x: 185,
        y: i * rowH + 3,
        width: Math.max(2, Math.round((225 * s.value) / max)),
        height: 11,
        fill: "#1f4e79",
      }),
      h(Text, { x: 418, y: i * rowH + 12, fontSize: 7.5, fill: "#222222" }, String(s.value)),
    ]),
  );
}

function twoColRow(a: string, b: string, head = false) {
  return h(
    View,
    { style: head ? styles.rowHead : styles.row },
    h(Text, { style: styles.cellA }, pdfSafe(a)),
    h(Text, { style: styles.cellB }, pdfSafe(b)),
  );
}

/**
 * Research-paper document (the person's bar: "the PDF should look like a
 * research paper"): title block, abstract, numbered sections, figure/table
 * captions, per-section source markers, numbered references, page footer.
 */
export function buildPdfDocument(payload: ReportPayload, sections: Section[], depth: "short" | "deep") {
  // Numbered references (research-paper style), deduped across sections.
  const refIndex = new Map<string, number>();
  for (const section of sections) {
    for (const url of section.citations ?? []) {
      if (!refIndex.has(url)) refIndex.set(url, refIndex.size + 1);
    }
  }
  const markers = (section: Section): string => {
    const ids = (section.citations ?? []).map((u) => refIndex.get(u)).filter((n): n is number => !!n);
    return ids.length > 0 ? ` (see ${ids.map((n) => `[${n}]`).join(", ")})` : "";
  };

  const figureNo = { n: 0 };
  const figure = (chart: ChartSeries) => {
    figureNo.n += 1;
    return [
      h(Text, { key: `${chart.id}-cap`, style: styles.tableCaption }, pdfSafe(`Figure ${figureNo.n}. ${chart.title}`)),
      barChart(chart),
    ];
  };

  const abstract =
    `This report evaluates ${new Set(sections.map((s) => s.key)).size} candidate business sectors for an aspiring ` +
    `entrepreneur in ${pdfSafe(payload.place)}, and recommends ${pdfSafe(payload.sector)}. ` +
    `Trending signal: ${pdfSafe(payload.trending)} ${pdfSafe(payload.problemStatement)}`;

  const contactLines =
    payload.contacts.length === 0
      ? [h(Text, { key: "c0", style: styles.body }, "No place-scoped contacts were found in the sources for this run.")]
      : payload.contacts.map((contact, index) =>
          h(
            Text,
            { key: `c${index}`, style: styles.body },
            pdfSafe(
              `- ${contact.name}${contact.location ? ` — ${contact.location}` : ""}${contact.detail ? ` (${contact.detail})` : ""}`,
            ),
          ),
        );

  return h(
    Document,
    { title: pdfSafe(`Sector Selection Research Report — ${payload.sector}`), author: "AI-SBDC Research" },
    h(
      Page,
      { size: "A4", style: styles.page },
      // —— Title block ——
      h(Text, { style: styles.title }, "Sector Selection Research Report"),
      h(Text, { style: styles.subtitle }, pdfSafe(`${payload.sector} in ${payload.place}`)),
      h(Text, { style: styles.meta }, "AI-SBDC Research | SBDC-style small business sector analysis"),
      h(Text, { style: styles.meta }, pdfSafe(`Depth: ${depth === "deep" ? "Deep analysis" : "Short brief"} | ${payload.savedAt}`)),
      h(View, { style: styles.rule }),

      // —— Abstract ——
      h(Text, { style: styles.body }, h(Text, { style: { fontWeight: 700 } }, "Abstract. "), abstract),

      // —— 1. Introduction ——
      h(Text, { style: styles.h1 }, "1. Introduction"),
      h(
        Text,
        { style: styles.body },
        pdfSafe(
          `Selecting the right business sector is the first decision an aspiring entrepreneur faces. ` +
            `This study was commissioned for ${payload.place} and evaluates candidate sectors from live, ` +
            `place-scoped public sources, with the goal of one actionable recommendation. Monetary figures ` +
            `in this report are curated India MSME benchmark ranges (Section 5), not model estimates.`,
        ),
      ),

      // —— 2. Data and Methodology ——
      h(Text, { style: styles.h1 }, "2. Data and Methodology"),
      h(
        Text,
        { style: styles.body },
        pdfSafe(
          `Research drew on two free source classes: (a) news and trend headlines via Google News RSS ` +
            `queries scoped to ${payload.place}; (b) open geodata business listings via OpenStreetMap ` +
            `Overpass. Each sector's analysis is synthesized from these snippets; every section lists its ` +
            `sources in the References. Sections marked "partial" had failing sources and should be ` +
            `treated as incomplete.`,
        ),
      ),
      ...figure(payload.charts[0] ?? { id: "chart-signals", title: "Research signals", kind: "bar", series: [] }),

      // —— 3. Sector Analysis ——
      h(Text, { style: styles.h1 }, "3. Sector Analysis"),
      ...sections.map((section, index) =>
        h(
          View,
          { key: `s${index}`, wrap: true },
          h(Text, { style: styles.h2 }, pdfSafe(`3.${index + 1} ${section.title}`)),
          section.partial
            ? h(Text, { style: styles.warn }, "! Some sources failed - treat this section as incomplete.")
            : null,
          h(Text, { style: styles.body }, pdfSafe(section.content) + markers(section)),
        ),
      ),

      // —— 4. Findings ——
      h(Text, { style: styles.h1 }, "4. Findings"),
      h(Text, { style: styles.h2 }, "4.1 Trending signal"),
      h(Text, { style: styles.body }, pdfSafe(payload.trending)),
      h(Text, { style: styles.h2 }, "4.2 Problem statement"),
      h(Text, { style: styles.body }, pdfSafe(payload.problemStatement)),

      // —— 5. Unit Economics ——
      h(Text, { style: styles.h1 }, "5. Unit Economics"),
      h(Text, { style: styles.tableCaption }, pdfSafe(`Table 1. Unit-economics benchmark — ${payload.sector}`)),
      twoColRow("Parameter", "Benchmark range", true),
      twoColRow("Start-up capital (capex)", payload.economics.capex),
      twoColRow("Monthly operating cost", payload.economics.monthlyCost),
      twoColRow("Gross margin", payload.economics.margin),
      twoColRow("Break-even", payload.economics.breakEven),
      ...figure(payload.charts[1] ?? { id: "chart-cost", title: "Typical cost structure", kind: "bar", series: [] }),
      h(Text, { style: styles.warn }, pdfSafe(payload.economics.note)),

      // —— 6. Regulatory Compliance ——
      h(Text, { style: styles.h1 }, "6. Regulatory Compliance"),
      h(Text, { style: styles.tableCaption }, pdfSafe(`Table 2. Licensing and compliance checklist — ${payload.sector}`)),
      h(
        View,
        { style: styles.rowHead },
        h(Text, { style: styles.cellN }, "#"),
        h(Text, { style: styles.cellA }, "Requirement"),
        h(Text, { style: styles.cellB }, "Authority"),
      ),
      ...payload.regulation.map((item, index) =>
        h(
          View,
          { key: `r${index}`, style: styles.row },
          h(Text, { style: styles.cellN }, String(index + 1)),
          h(Text, { style: styles.cellA }, pdfSafe(item.name)),
          h(Text, { style: styles.cellB }, pdfSafe(item.authority)),
        ),
      ),

      // —— 7. Local Contacts ——
      h(Text, { style: styles.h1 }, "7. Local Contacts"),
      ...contactLines,

      // —— 8. References ——
      h(Text, { style: styles.h1 }, "8. References"),
      ...(refIndex.size > 0
        ? [...refIndex.entries()].map(([url, n]) =>
            h(Text, { key: `ref${n}`, style: styles.refItem }, pdfSafe(`[${n}] ${url}`)),
          )
        : [h(Text, { key: "ref0", style: styles.refItem }, "No source URLs were recorded for this run.")]),

      // —— 9. Executive Summary (professional SBDC upgrade) ——
      ...(depth === "deep" && payload.executiveSummary
        ? [
            h(Text, { style: styles.h1 }, "9. Executive Summary"),
            h(Text, { style: styles.body }, pdfSafe(payload.executiveSummary)),
          ]
        : []),
      // —— 10. Industry & Market Analysis ——
      ...(depth === "deep" && payload.industryAnalysis
        ? [
            h(Text, { style: styles.h1 }, "10. Industry & Market Analysis"),
            h(Text, { style: styles.body }, pdfSafe(payload.industryAnalysis)),
          ]
        : []),
      // —— 11. TAM / SAM / SOM ——
      ...(depth === "deep" && payload.tamSamSom
        ? [
            h(Text, { style: styles.h1 }, "11. TAM / SAM / SOM"),
            twoColRow("TAM (total addressable market)", payload.tamSamSom.tam, true),
            twoColRow("SAM (serviceable addressable market)", payload.tamSamSom.sam),
            twoColRow("SOM (serviceable obtainable market)", payload.tamSamSom.som),
            h(Text, { style: styles.warn }, pdfSafe(payload.tamSamSom.note)),
          ]
        : []),
      // —— 12. Customer Segmentation ——
      ...(depth === "deep" && payload.customerSegments && payload.customerSegments.length > 0
        ? [
            h(Text, { style: styles.h1 }, "12. Customer Segmentation"),
            h(
              View,
              { style: styles.rowHead },
              h(Text, { style: styles.cellA }, "Segment"),
              h(Text, { style: styles.cellB }, "Profile / need / channel / WTP"),
            ),
            ...payload.customerSegments.map((seg: any, i: number) =>
              h(
                View,
                { key: `seg${i}`, style: styles.row },
                h(Text, { style: styles.cellA }, pdfSafe(seg.segment)),
                h(Text, { style: styles.cellB }, pdfSafe(`${seg.profile} | Need: ${seg.need} | Channel: ${seg.channel} | WTP: ${seg.wtp}`)),
              ),
            ),
          ]
        : []),
      // —— 13. SWOT Analysis ——
      ...(depth === "deep" && payload.swot
        ? [
            h(Text, { style: styles.h1 }, "13. SWOT Analysis"),
            twoColRow("Strengths", payload.swot.strengths.join("; "), true),
            twoColRow("Weaknesses", payload.swot.weaknesses.join("; ")),
            twoColRow("Opportunities", payload.swot.opportunities.join("; ")),
            twoColRow("Threats", payload.swot.threats.join("; ")),
          ]
        : []),
      // —— 14. Business Model ——
      ...(depth === "deep" && payload.businessModel
        ? [
            h(Text, { style: styles.h1 }, "14. Business Model"),
            h(Text, { style: styles.body }, pdfSafe(payload.businessModel)),
          ]
        : []),
      // —— 15. Financial Projections (3-year) ——
      ...(depth === "deep" && payload.financialProjection && payload.financialProjection.length > 0
        ? [
            h(Text, { style: styles.h1 }, "15. Financial Projections (3-year, INR lakh)"),
            h(
              View,
              { style: styles.rowHead },
              h(Text, { style: styles.cellA }, "Line item"),
              ...payload.financialProjection.map((y: { year: string; units: number; revenue: number; cogs: number; grossProfit: number; expenses: number; netProfit: number; netMargin: string }, i: number) => h(Text, { key: `yh${i}`, style: { flex: 1, fontSize: 9, fontWeight: 700 } }, pdfSafe(y.year))),
            ),
            h(
              View,
              { style: styles.row },
              h(Text, { style: styles.cellA }, "Units sold"),
              ...payload.financialProjection.map((y: any, i: number) => h(Text, { key: `yu${i}`, style: { flex: 1, fontSize: 9 } }, String(y.units))),
            ),
            h(
              View,
              { style: styles.row },
              h(Text, { style: styles.cellA }, "Revenue"),
              ...payload.financialProjection.map((y: any, i: number) => h(Text, { key: `yr${i}`, style: { flex: 1, fontSize: 9 } }, y.revenue.toFixed(1))),
            ),
            h(
              View,
              { style: styles.row },
              h(Text, { style: styles.cellA }, "COGS"),
              ...payload.financialProjection.map((y: any, i: number) => h(Text, { key: `yc${i}`, style: { flex: 1, fontSize: 9 } }, y.cogs.toFixed(1))),
            ),
            h(
              View,
              { style: styles.row },
              h(Text, { style: styles.cellA }, "Gross profit"),
              ...payload.financialProjection.map((y: any, i: number) => h(Text, { key: `yg${i}`, style: { flex: 1, fontSize: 9 } }, y.grossProfit.toFixed(1))),
            ),
            h(
              View,
              { style: styles.row },
              h(Text, { style: styles.cellA }, "Expenses"),
              ...payload.financialProjection.map((y: any, i: number) => h(Text, { key: `ye${i}`, style: { flex: 1, fontSize: 9 } }, y.expenses.toFixed(1))),
            ),
            h(
              View,
              { style: styles.row },
              h(Text, { style: styles.cellA }, "Net profit"),
              ...payload.financialProjection.map((y: any, i: number) => h(Text, { key: `yn${i}`, style: { flex: 1, fontSize: 9 } }, y.netProfit.toFixed(1))),
            ),
            h(
              View,
              { style: styles.row },
              h(Text, { style: styles.cellA }, "Net margin"),
              ...payload.financialProjection.map((y: any, i: number) => h(Text, { key: `ym${i}`, style: { flex: 1, fontSize: 9 } }, pdfSafe(y.netMargin))),
            ),
            h(Text, { style: styles.warn }, pdfSafe(BENCHMARK_NOTE)),
          ]
        : []),
      // —— 16. Implementation Roadmap ——
      ...(depth === "deep" && payload.roadmap && payload.roadmap.length > 0
        ? [
            h(Text, { style: styles.h1 }, "16. Implementation Roadmap (90-day)"),
            h(
              View,
              { style: styles.rowHead },
              h(Text, { style: { width: 50, fontSize: 9, fontWeight: 700 } }, "Weeks"),
              h(Text, { style: { flex: 2, fontSize: 9, fontWeight: 700 } }, "Milestone"),
              h(Text, { style: { flex: 3, fontSize: 9, fontWeight: 700 } }, "Deliverable"),
            ),
            ...payload.roadmap.map((item: any, i: number) =>
              h(
                View,
                { key: `rm${i}`, style: styles.row },
                h(Text, { style: { width: 50, fontSize: 9 } }, pdfSafe(item.weeks)),
                h(Text, { style: { flex: 2, fontSize: 9 } }, pdfSafe(item.milestone)),
                h(Text, { style: { flex: 3, fontSize: 9 } }, pdfSafe(item.deliverable)),
              ),
            ),
          ]
        : []),

      // —— Footer ——
      h(Text, {
        style: styles.footer,
        render: ({ pageNumber }: { pageNumber: number }) =>
          pdfSafe(`AI-SBDC Sector Research — ${payload.place} | Page ${String(pageNumber)}`),
      }),
    ),
  ) as never;
}

export async function renderPdf(
  payload: ReportPayload,
  sections: Section[],
  depth: "short" | "deep",
): Promise<Uint8Array> {
  await ensureStdFonts();
  return renderToBuffer(buildPdfDocument(payload, sections, depth) as never);
}

/**
 * V2 report document (C-10): same @react-pdf/renderer capability and page
 * styles as the preserved V1 renderer, driven only by the V2 four-section
 * payload, citations, and limitations notice. No V1 curated-template fields
 * are read or fabricated.
 */
export function buildV2PdfDocument(data: V2PdfDocumentData) {
  const noticeNodes =
    data.limitationsNotice !== undefined
      ? [
          h(
            View,
            { key: "v2-notice", style: styles.noticeBox },
            h(Text, { style: styles.noticeTitle }, "Limitations notice"),
            h(Text, { style: styles.noticeBody }, pdfSafe(data.limitationsNotice)),
          ),
        ]
      : [];

  const sectionNodes = data.sections.map((section, index) => {
    const markers =
      section.citationMarkers.length > 0
        ? ` (see ${section.citationMarkers.map((n) => `[${n}]`).join(", ")})`
        : "";
    return h(
      View,
      { key: `v2-s${index}`, wrap: true },
      h(Text, { style: styles.h1 }, pdfSafe(section.title)),
      h(Text, { style: styles.body }, pdfSafe(section.content) + markers),
    );
  });

  const referenceNodes =
    data.citations.length > 0
      ? [
          h(Text, { key: "v2-refh", style: styles.h1 }, "Evidence references"),
          ...data.citations.map((citation) =>
            h(
              View,
              { key: `v2-ref${citation.number}`, wrap: true },
              h(
                Text,
                { style: styles.refItem },
                pdfSafe(`[${citation.number}] ${citation.sourceTitle}`),
              ),
              h(
                Text,
                { style: styles.cite },
                pdfSafe(`${citation.sourceUrl} | retrieved ${citation.retrievedAt}`),
              ),
              h(Text, { style: styles.cite }, pdfSafe(`Excerpt: ${citation.excerpt}`)),
              ...(citation.rawExcerpt !== undefined
                ? [h(Text, { style: styles.cite }, pdfSafe(`Raw excerpt: ${citation.rawExcerpt}`))]
                : []),
              ...(citation.metadata !== undefined
                ? [
                    h(
                      Text,
                      { style: styles.cite },
                      pdfSafe(`Metadata: ${JSON.stringify(citation.metadata)}`),
                    ),
                  ]
                : []),
            ),
          ),
        ]
      : [h(Text, { key: "v2-refnone", style: styles.refItem }, "No evidence references were recorded for this report.")];

  return h(
    Document,
    { title: "AI-SBDC Research Report", author: "AI-SBDC Research" },
    h(
      Page,
      { size: "A4", style: styles.page },
      h(Text, { style: styles.title }, "AI-SBDC Research Report"),
      h(Text, { style: styles.subtitle }, pdfSafe(`Outcome: ${data.outcomeLabel}`)),
      h(
        Text,
        { style: styles.meta },
        pdfSafe(
          `Generated: ${data.generatedAt} | Depth: ${data.depth === "deep" ? "Deep analysis" : "Short brief"}`,
        ),
      ),
      h(View, { style: styles.rule }),
      ...noticeNodes,
      ...sectionNodes,
      ...referenceNodes,
      h(Text, {
        style: styles.footer,
        render: ({ pageNumber }: { pageNumber: number }) =>
          pdfSafe(`AI-SBDC V2 Research Report | Page ${String(pageNumber)}`),
      }),
    ),
  ) as never;
}

export async function renderV2Pdf(payload: V2PdfRenderRequest): Promise<Uint8Array> {
  await ensureStdFonts();
  const data = mapV2ReportToPdfInput(payload);
  return renderToBuffer(buildV2PdfDocument(data) as never);
}
