/**
 * PDF rendering (W4, BR7): @react-pdf/renderer inside the function, raw bytes
 * streamed back — no share link, never HTML. Short = lighter template,
 * Deep = fuller (BR6.3). All content is the run's own ReportDraft output.
 */
import { Document, Page, Text, View, StyleSheet, renderToBuffer } from "@react-pdf/renderer";
import type { ReportPayload, Section } from "@/lib/schemas";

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
    <Document title={`SBDC research — ${payload.sector}`} author="AI SBDC">
      <Page size="A4" style={styles.page}>
        <Text style={styles.title}>SBDC Sector Research</Text>
        <Text style={styles.meta}>Place: {payload.place}</Text>
        <Text style={styles.meta}>Saved: {payload.savedAt}</Text>
        <Text style={styles.meta}>Depth: {depth === "deep" ? "Deep analysis" : "Short brief"}</Text>

        <Text style={styles.h2}>Recommendation</Text>
        <Text>{payload.sector}</Text>

        <Text style={styles.h2}>Trending signal</Text>
        <Text>{payload.trending}</Text>

        <Text style={styles.h2}>Problem statement</Text>
        <Text>{payload.problemStatement}</Text>

        <Text style={styles.h2}>Contacts</Text>
        {payload.contacts.length === 0 ? (
          <Text>No place-scoped contacts were found in the sources for this run.</Text>
        ) : (
          payload.contacts.map((contact, index) => (
            <Text key={index}>
              • {contact.name}
              {contact.location ? ` — ${contact.location}` : ""}
              {contact.detail ? ` (${contact.detail})` : ""}
            </Text>
          ))
        )}

        {depth === "deep" && sections.length > 0 ? (
          <View>
            <Text style={styles.h2}>Sector notes</Text>
            {sections.map((section, index) => (
              <View key={index} style={styles.section} wrap>
                <Text style={styles.h2}>{section.title}</Text>
                {section.partial ? <Text style={styles.warn}>⚠ Some sources failed — treat as incomplete.</Text> : null}
                <Text>{section.content}</Text>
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
