/**
 * U5 C-10 real renderer integration: the V2 input branch of the existing
 * @react-pdf/renderer module produces application/pdf bytes from a four-section
 * V2 payload without any V1 curated-template fields.
 */
import { describe, expect, it } from "vitest";
import { renderV2Pdf } from "@/report/pdf";
import { V2PdfRenderRequestSchema } from "@/report/v2Pdf";

function payload(outcome: "COMPLETED" | "COMPLETED_WITH_LIMITATIONS") {
  return {
    run_id: "run_v2_render",
    report_id: "rep_v2_render",
    outcome,
    generated_at: "2026-12-17T10:00:00+00:00",
    ...(outcome === "COMPLETED_WITH_LIMITATIONS"
      ? { limitations_notice: "This report includes limitations disclosed below." }
      : {}),
    sections: [
      {
        section_id: "sec_v",
        section_type: "verified_findings",
        content: "Verified finding with citation [Citations: ev_a].",
        citation_evidence_ids: ["ev_a"],
      },
      {
        section_id: "sec_e",
        section_type: "estimates",
        content: "Market size is estimated. [Basis: Limited data.]",
        citation_evidence_ids: [],
      },
      {
        section_id: "sec_a",
        section_type: "assumptions",
        content: "No assumptions were recorded.",
        citation_evidence_ids: [],
      },
      {
        section_id: "sec_u",
        section_type: "unknowns_limitations",
        content: "Unknown regulatory timeline.",
        citation_evidence_ids: ["ev_b"],
      },
    ],
    citations: [
      {
        evidence_id: "ev_a",
        source_url: "https://example.org/a",
        source_title: "Source A \u{1F4CA}",
        retrieved_at: "2026-12-16T09:00:00+00:00",
        excerpt: "Excerpt A \u2192 verified.",
      },
      {
        evidence_id: "ev_b",
        source_url: "https://example.org/b",
        source_title: "Source B",
        retrieved_at: "2026-12-16T09:01:00+00:00",
        excerpt: "Excerpt B.",
        raw_excerpt: "Raw excerpt B.",
        metadata: { publisher: "Example" },
      },
    ],
    depth: "deep",
  };
}

describe("renderV2Pdf (existing React PDF renderer V2 branch)", () => {
  it("renders real application/pdf bytes for COMPLETED_WITH_LIMITATIONS with notice", async () => {
    const parsed = V2PdfRenderRequestSchema.parse(payload("COMPLETED_WITH_LIMITATIONS"));
    const bytes = await renderV2Pdf(parsed);
    expect(bytes.byteLength).toBeGreaterThan(500);
    expect(String.fromCharCode(...bytes.slice(0, 5))).toBe("%PDF-");
  }, 30_000);

  it("renders real application/pdf bytes for COMPLETED without a limitations notice", async () => {
    const parsed = V2PdfRenderRequestSchema.parse(payload("COMPLETED"));
    const bytes = await renderV2Pdf(parsed);
    expect(bytes.byteLength).toBeGreaterThan(500);
    expect(String.fromCharCode(...bytes.slice(0, 5))).toBe("%PDF-");
  }, 30_000);
});
