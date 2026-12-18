/**
 * U5 C-10 V2 report-to-PDF schema and pure payload mapper.
 *
 * Rationale: the Vercel-side V2 endpoint is internal-only and stateless. It
 * strictly validates the C-10 V2PdfRenderRequest payload (four report
 * sections, citations, optional limitations notice, depth) and maps it to the
 * V2 input branch of the existing React PDF renderer without inventing V1
 * curated-template fields or fabricating missing content.
 */
import { z } from "zod";

export const V2_SECTION_TYPES = [
  "verified_findings",
  "estimates",
  "assumptions",
  "unknowns_limitations",
] as const;

export type V2SectionType = (typeof V2_SECTION_TYPES)[number];

export const V2_SECTION_TITLES: Record<V2SectionType, string> = {
  verified_findings: "Verified findings",
  estimates: "Estimates",
  assumptions: "Assumptions",
  unknowns_limitations: "Unknowns & limitations",
};

export const V2_OUTCOME_LABELS = {
  COMPLETED: "Completed",
  COMPLETED_WITH_LIMITATIONS: "Completed with limitations",
} as const;

const isoDateTime = z.string().datetime({ offset: true });

export const V2PdfCitationSchema = z
  .object({
    evidence_id: z.string().min(1),
    source_url: z.string().url(),
    source_title: z.string(),
    retrieved_at: isoDateTime,
    excerpt: z.string(),
    raw_excerpt: z.string().optional(),
    metadata: z.record(z.unknown()).optional(),
  })
  .strict();

export const V2PdfSectionSchema = z
  .object({
    section_id: z.string().min(1),
    section_type: z.enum(V2_SECTION_TYPES),
    content: z.string().min(1),
    citation_evidence_ids: z.array(z.string()),
  })
  .strict();

export const V2PdfRenderRequestSchema = z
  .object({
    run_id: z.string().min(1),
    report_id: z.string().min(1),
    outcome: z.enum(["COMPLETED", "COMPLETED_WITH_LIMITATIONS"]),
    generated_at: isoDateTime,
    limitations_notice: z.string().optional(),
    sections: z.array(V2PdfSectionSchema).length(4),
    citations: z.array(V2PdfCitationSchema),
    depth: z.enum(["short", "deep"]).default("deep"),
  })
  .strict()
  .superRefine((value, ctx) => {
    const seenTypes = new Set(value.sections.map((section) => section.section_type));
    if (seenTypes.size !== V2_SECTION_TYPES.length) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["sections"],
        message: "sections must contain each of the four required section types exactly once",
      });
    }
    if (
      value.outcome === "COMPLETED_WITH_LIMITATIONS" &&
      (!value.limitations_notice || value.limitations_notice.trim().length === 0)
    ) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["limitations_notice"],
        message: "a completed-with-limitations report requires its limitations notice",
      });
    }
    const citationIds = new Set<string>();
    for (const citation of value.citations) {
      if (citationIds.has(citation.evidence_id)) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["citations"],
          message: "citation evidence_id values must be unique",
        });
        break;
      }
      citationIds.add(citation.evidence_id);
    }
    value.sections.forEach((section, index) => {
      for (const evidenceId of section.citation_evidence_ids) {
        if (!citationIds.has(evidenceId)) {
          ctx.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["sections", index, "citation_evidence_ids"],
            message: "section citation references an unknown citation evidence_id",
          });
        }
      }
    });
  });

export type V2PdfCitation = z.infer<typeof V2PdfCitationSchema>;
export type V2PdfSection = z.infer<typeof V2PdfSectionSchema>;
export type V2PdfRenderRequest = z.infer<typeof V2PdfRenderRequestSchema>;

export interface V2MappedSection {
  key: V2SectionType;
  title: string;
  content: string;
  citationMarkers: number[];
}

export interface V2MappedCitation {
  number: number;
  evidenceId: string;
  sourceTitle: string;
  sourceUrl: string;
  retrievedAt: string;
  excerpt: string;
  rawExcerpt?: string;
  metadata?: Record<string, unknown>;
}

export interface V2PdfDocumentData {
  reportId: string;
  outcome: V2PdfRenderRequest["outcome"];
  outcomeLabel: string;
  generatedAt: string;
  depth: "short" | "deep";
  limitationsNotice?: string;
  sections: V2MappedSection[];
  citations: V2MappedCitation[];
}

/** Pure V2 payload -> renderer input mapping; never adds V1 template fields. */
export function mapV2ReportToPdfInput(payload: V2PdfRenderRequest): V2PdfDocumentData {
  const refIndex = new Map<string, number>();
  const citations: V2MappedCitation[] = payload.citations.map((citation, index) => {
    const number = index + 1;
    if (!refIndex.has(citation.evidence_id)) refIndex.set(citation.evidence_id, number);
    const mapped: V2MappedCitation = {
      number,
      evidenceId: citation.evidence_id,
      sourceTitle: citation.source_title,
      sourceUrl: citation.source_url,
      retrievedAt: citation.retrieved_at,
      excerpt: citation.excerpt,
    };
    if (citation.raw_excerpt !== undefined) mapped.rawExcerpt = citation.raw_excerpt;
    if (citation.metadata !== undefined) mapped.metadata = citation.metadata;
    return mapped;
  });

  const sectionsByType = new Map(payload.sections.map((section) => [section.section_type, section]));
  const sections: V2MappedSection[] = V2_SECTION_TYPES.map((sectionType) => {
    const section = sectionsByType.get(sectionType);
    if (!section) {
      // Schema validation guarantees all four sections exist; this guard prevents silent fabrication.
      throw new Error("missing required V2 report section");
    }
    const markers = section.citation_evidence_ids
      .map((evidenceId) => refIndex.get(evidenceId))
      .filter((value): value is number => typeof value === "number");
    return {
      key: sectionType,
      title: V2_SECTION_TITLES[sectionType],
      content: section.content,
      citationMarkers: markers,
    };
  });

  const data: V2PdfDocumentData = {
    reportId: payload.report_id,
    outcome: payload.outcome,
    outcomeLabel: V2_OUTCOME_LABELS[payload.outcome],
    generatedAt: payload.generated_at,
    depth: payload.depth,
    sections,
    citations,
  };
  if (payload.limitations_notice !== undefined) {
    data.limitationsNotice = payload.limitations_notice;
  }
  return data;
}
