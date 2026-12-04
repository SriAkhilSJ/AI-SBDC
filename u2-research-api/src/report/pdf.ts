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
  page: { padding: 32, fontSize: 11, lineHeight: 1.5 },
  title: { fontSize: 20, marginBottom: 12 },
  h2: { fontSize: 14, marginTop: 14, marginBottom: 6 },
  chartTitle: { fontSize: 11, marginTop: 8, marginBottom: 2, fontWeight: 700 },
  cite: { marginTop: 2, fontSize: 8, color: "#555" },
  meta: { marginBottom: 4 },
  section: { marginTop: 10 },
  warn: { marginTop: 8, color: "#8a6d00" },
});

/** Horizontal bar chart as pure SVG vector primitives (FR4 "graphs"). */
function barChart(chart: ChartSeries) {
  const max = Math.max(1, ...chart.series.map((s) => s.value));
  const rowH = 20;
  const height = chart.series.length * rowH + 4;
  return h(
    Svg,
    { width: 480, height },
    ...chart.series.flatMap((s, i) => [
      h(
        Text,
        { x: 0, y: i * rowH + 13, fontSize: 8, fill: "#222222" },
        pdfSafe(s.label.length > 30 ? `${s.label.slice(0, 28)}..` : s.label),
      ),
      h(Rect, {
        x: 190,
        y: i * rowH + 4,
        width: Math.max(2, Math.round((250 * s.value) / max)),
        height: 12,
        fill: "#2f6f4f",
      }),
      h(Text, { x: 452, y: i * rowH + 13, fontSize: 8, fill: "#222222" }, String(s.value)),
    ]),
  );
}

export function buildPdfDocument(payload: ReportPayload, sections: Section[], depth: "short" | "deep") {
  const contactLines =
    payload.contacts.length === 0
      ? [h(Text, null, "No place-scoped contacts were found in the sources for this run.")]
      : payload.contacts.map((contact, index) =>
          h(
            Text,
            { key: String(index) },
            pdfSafe(
              `- ${contact.name}${contact.location ? ` — ${contact.location}` : ""}${contact.detail ? ` (${contact.detail})` : ""}`,
            ),
          ),
        );

  const deepNotes =
    depth === "deep" && sections.length > 0
      ? [
          h(
            View,
            null,
            h(Text, { style: styles.h2 }, "Sector notes"),
            ...sections.map((section, index) =>
              h(
                View,
                { key: String(index), style: styles.section, wrap: true },
                h(Text, { style: styles.h2 }, pdfSafe(section.title)),
                section.partial ? h(Text, { style: styles.warn }, "! Some sources failed - treat as incomplete.") : null,
                h(Text, null, pdfSafe(section.content)),
                ...(section.citations ?? []).map((url, ci) =>
                  h(Text, { key: `c-${ci}`, style: styles.cite }, pdfSafe(`Source: ${url}`)),
                ),
              ),
            ),
          ),
        ]
      : [];

  return h(
    Document,
    { title: pdfSafe(`SBDC research — ${payload.sector}`), author: "AI SBDC" },
    h(
      Page,
      { size: "A4", style: styles.page },
      h(Text, { style: styles.title }, "SBDC Sector Research"),
      h(Text, { style: styles.meta }, pdfSafe(`Place: ${payload.place}`)),
      h(Text, { style: styles.meta }, pdfSafe(`Saved: ${payload.savedAt}`)),
      h(Text, { style: styles.meta }, `Depth: ${depth === "deep" ? "Deep analysis" : "Short brief"}`),
      h(Text, { style: styles.h2 }, "Recommendation"),
      h(Text, null, pdfSafe(payload.sector)),
      h(Text, { style: styles.h2 }, "Trending signal"),
      h(Text, null, pdfSafe(payload.trending)),
      h(Text, { style: styles.h2 }, "Problem statement"),
      h(Text, null, pdfSafe(payload.problemStatement)),
      h(Text, { style: styles.h2 }, "Research charts"),
      ...payload.charts.flatMap((chart) => [
        h(Text, { key: `${chart.id}-t`, style: styles.chartTitle }, pdfSafe(chart.title)),
        barChart(chart),
      ]),
      h(Text, { style: styles.h2 }, "Unit economics (curated benchmark)"),
      h(Text, null, pdfSafe(`Capex: ${payload.economics.capex}`)),
      h(Text, null, pdfSafe(`Monthly cost: ${payload.economics.monthlyCost}`)),
      h(Text, null, pdfSafe(`Margin: ${payload.economics.margin}`)),
      h(Text, null, pdfSafe(`Break-even: ${payload.economics.breakEven}`)),
      h(Text, { style: styles.warn }, pdfSafe(payload.economics.note)),
      h(Text, { style: styles.h2 }, "Regulatory checklist"),
      ...payload.regulation.map((item, index) =>
        h(
          Text,
          { key: `reg-${index}` },
          pdfSafe(`- ${item.name} — ${item.authority}${item.note ? ` (${item.note})` : ""}`),
        ),
      ),
      h(Text, { style: styles.h2 }, "Contacts"),
      ...contactLines,
      ...deepNotes,
      h(Text, { style: styles.h2 }, "Sources used"),
      ...(sections.flatMap((s) => s.citations ?? []).length > 0
        ? sections
            .flatMap((s) => s.citations ?? [])
            .slice(0, 24)
            .map((url, index) => h(Text, { key: `src-${index}`, style: styles.cite }, pdfSafe(`- ${url}`)))
        : [h(Text, { key: "src-none", style: styles.cite }, "No source URLs were recorded for this run.")]),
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
