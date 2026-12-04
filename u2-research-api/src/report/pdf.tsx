/**
 * PDF rendering (W4, BR7): @react-pdf/renderer inside the function, raw bytes
 * streamed back — no share link, never HTML. Short = lighter template,
 * Deep = fuller (BR6.3). All content is the run's own ReportDraft output.
 *
 * Text is passed through `pdfSafe` at the render boundary: the standard-font
 * Helvetica encoding is WinAnsi and throws on glyphs it cannot encode (emoji,
 * arrows, CJK — common in model output). `pdfSafe` keeps ASCII + Latin-1,
 * maps a small set of typographic characters to ASCII equivalents, and drops
 * the rest, so a hostile or emoji-laden payload can never crash the renderer.
 */
import { Document, Page, Text, View, StyleSheet, renderToBuffer } from "@react-pdf/renderer";
import type { ReportPayload, Section } from "@/lib/schemas";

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
  meta: { marginBottom: 4 },
  section: { marginTop: 10 },
  warn: { marginTop: 8, color: "#8a6d00" },
});

export function buildPdfDocument(payload: ReportPayload, sections: Section[], depth: "short" | "deep") {
  return (
    <Document title={pdfSafe(`SBDC research — ${payload.sector}`)} author="AI SBDC">
      <Page size="A4" style={styles.page}>
        <Text style={styles.title}>SBDC Sector Research</Text>
        <Text style={styles.meta}>{pdfSafe(`Place: ${payload.place}`)}</Text>
        <Text style={styles.meta}>{pdfSafe(`Saved: ${payload.savedAt}`)}</Text>
        <Text style={styles.meta}>Depth: {depth === "deep" ? "Deep analysis" : "Short brief"}</Text>

        <Text style={styles.h2}>Recommendation</Text>
        <Text>{pdfSafe(payload.sector)}</Text>

        <Text style={styles.h2}>Trending signal</Text>
        <Text>{pdfSafe(payload.trending)}</Text>

        <Text style={styles.h2}>Problem statement</Text>
        <Text>{pdfSafe(payload.problemStatement)}</Text>

        <Text style={styles.h2}>Contacts</Text>
        {payload.contacts.length === 0 ? (
          <Text>No place-scoped contacts were found in the sources for this run.</Text>
        ) : (
          payload.contacts.map((contact, index) => (
            <Text key={index}>
              {pdfSafe(
                `- ${contact.name}${contact.location ? ` — ${contact.location}` : ""}${contact.detail ? ` (${contact.detail})` : ""}`,
              )}
            </Text>
          ))
        )}

        {depth === "deep" && sections.length > 0 ? (
          <View>
            <Text style={styles.h2}>Sector notes</Text>
            {sections.map((section, index) => (
              <View key={index} style={styles.section} wrap>
                <Text style={styles.h2}>{pdfSafe(section.title)}</Text>
                {section.partial ? <Text style={styles.warn}>! Some sources failed - treat as incomplete.</Text> : null}
                <Text>{pdfSafe(section.content)}</Text>
              </View>
            ))}
          </View>
        ) : null}
      </Page>
    </Document>
  );
}

export async function renderPdf(
  payload: ReportPayload,
  sections: Section[],
  depth: "short" | "deep",
): Promise<Uint8Array> {
  return renderToBuffer(buildPdfDocument(payload, sections, depth));
}
