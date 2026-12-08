/**
 * Contract re-exports and the small helpers the pipeline shares. The contract
 * package (`@sbdc/contracts`, u3-contracts) owns the wire shapes — this module
 * never re-specifies them (contract ownership rule).
 */
export {
  StartRunRequestSchema,
  AcceptedRunSchema,
  SectionSchema,
  RunEventSchema,
  ReportPayloadSchema,
  ContactSchema,
  EconomicsBandSchema,
  RegulationItemSchema,
  ChartSeriesSchema,
  TamSamSomSchema,
  CustomerSegmentSchema,
  SwotSchema,
  YearProjectionSchema,
  RoadmapItemSchema,
  PdfRequestSchema,
  ProblemEnvelopeSchema,
  wrapProblem,
  SECTION_CONTENT_MAX_BYTES,
  PDF_CONTENT_TYPE,
  PROBLEM_CODES,
  STREAM_ERROR_CODES,
  SSE_EVENT_TYPES,
  CONTRACT_VERSION,
  type StartRunRequest,
  type AcceptedRun,
  type Section,
  type RunEvent,
  type ReportPayload,
  type Contact,
  type EconomicsBand,
  type RegulationItem,
  type ChartSeries,
  type TamSamSom,
  type CustomerSegment,
  type Swot,
  type YearProjection,
  type RoadmapItem,
  type PdfRequest,
  type ProblemEnvelope,
  type ProblemCode,
  type StreamErrorCode,
} from "@sbdc/contracts";

/** UTF-8 byte length helper (section cap enforcement, BR8.2). */
export function utf8Bytes(value: string): number {
  return new TextEncoder().encode(value).length;
}
