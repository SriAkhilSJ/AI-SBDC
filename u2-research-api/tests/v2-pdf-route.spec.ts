/**
 * U5 C-10 Vercel-side V2 PDF endpoint tests: internal auth, strict 2 MiB body,
 * payload validation, V2 mapper, route dispatch, renderer failures, and no
 * secret/raw-run-id leakage. V1 /api/report/pdf behavior remains untouched.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { v2ReportPdf } from "@/http/handlers";
import { mapV2ReportToPdfInput, V2PdfRenderRequestSchema } from "@/report/v2Pdf";

vi.mock("@/report/pdf", () => ({
  renderPdf: vi.fn(async () => new Uint8Array([0x25, 0x50, 0x44, 0x46])),
  buildPdfDocument: vi.fn(),
  renderV2Pdf: vi.fn(async () => new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d, 0x31, 0x2e, 0x34])),
}));

const SECRET = "v2-pdf-internal-secret-sentinel-never-leak";
const RUN_ID = "run_raw_capability_sentinel_never_log";

function validPayload(overrides: Record<string, unknown> = {}) {
  return {
    run_id: RUN_ID,
    report_id: "rep_123",
    outcome: "COMPLETED_WITH_LIMITATIONS",
    generated_at: "2026-12-17T10:00:00+00:00",
    limitations_notice: "This report includes limitations that are disclosed below.",
    sections: [
      {
        section_id: "sec_v",
        section_type: "verified_findings",
        content: "Verified finding.\nSecond line.",
        citation_evidence_ids: ["ev_a", "ev_b"],
      },
      {
        section_id: "sec_e",
        section_type: "estimates",
        content: "Estimated statement.",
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
        content: "Unknown timeline.",
        citation_evidence_ids: ["ev_b"],
      },
    ],
    citations: [
      {
        evidence_id: "ev_a",
        source_url: "https://example.org/a",
        source_title: "Source A",
        retrieved_at: "2026-12-16T09:00:00+00:00",
        excerpt: "Excerpt A.",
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
    depth: "short",
    ...overrides,
  };
}

function request(body: unknown, token?: string, rawBody?: string): NextRequest {
  const headers: Record<string, string> = { "content-type": "application/json" };
  if (token !== undefined) headers["x-sbdc-internal-token"] = token;
  return new NextRequest("http://localhost/api/v2/report/pdf", {
    method: "POST",
    body: rawBody !== undefined ? rawBody : JSON.stringify(body),
    headers,
  });
}

beforeEach(() => {
  process.env.SBDC_PDF_ADAPTER_SECRET = SECRET;
  vi.clearAllMocks();
});

describe("C-10 v2ReportPdf auth and validation", () => {
  it("rejects missing, wrong, and unconfigured tokens with 401 unauthorized_caller and never renders", async () => {
    const { renderV2Pdf } = await import("@/report/pdf");
    for (const token of [undefined, "wrong-secret", ""]) {
      const res = await v2ReportPdf(request(validPayload(), token));
      expect(res.status).toBe(401);
      const body = await res.json();
      expect(body.error.code).toBe("unauthorized_caller");
      expect(body.error.retryable).toBe(false);
      expect(JSON.stringify(body)).not.toContain(SECRET);
    }
    delete process.env.SBDC_PDF_ADAPTER_SECRET;
    const unconfigured = await v2ReportPdf(request(validPayload(), SECRET));
    expect(unconfigured.status).toBe(401);
    expect(vi.mocked(renderV2Pdf)).not.toHaveBeenCalled();
  });

  it("renders a valid V2 payload as application/pdf bytes and logs no secret or raw run id", async () => {
    const { renderV2Pdf } = await import("@/report/pdf");
    const logged: string[] = [];
    const spy = vi.spyOn(console, "log").mockImplementation((message: string) => {
      logged.push(String(message));
    });
    const payload = validPayload();
    const res = await v2ReportPdf(request(payload, SECRET));
    expect(res.status).toBe(200);
    expect(res.headers.get("content-type")).toBe("application/pdf");
    expect(res.headers.get("content-disposition")).toContain('filename="sbdc-research-report.pdf"');
    const bytes = new Uint8Array(await res.arrayBuffer());
    expect(Array.from(bytes.slice(0, 5))).toEqual([0x25, 0x50, 0x44, 0x46, 0x2d]);
    expect(vi.mocked(renderV2Pdf)).toHaveBeenCalledTimes(1);
    expect(vi.mocked(renderV2Pdf)).toHaveBeenCalledWith(
      expect.objectContaining({
        report_id: "rep_123",
        outcome: "COMPLETED_WITH_LIMITATIONS",
        depth: "short",
      }),
    );
    const logs = logged.join("\n");
    expect(logs).not.toContain(SECRET);
    expect(logs).not.toContain(RUN_ID);
    spy.mockRestore();
  });

  it("defaults depth to deep when omitted", async () => {
    const { renderV2Pdf } = await import("@/report/pdf");
    const payload = validPayload();
    delete (payload as Record<string, unknown>).depth;
    const res = await v2ReportPdf(request(payload, SECRET));
    expect(res.status).toBe(200);
    expect(vi.mocked(renderV2Pdf)).toHaveBeenCalledWith(expect.objectContaining({ depth: "deep" }));
  });

  it("400s malformed JSON and 413s bodies over 2 MiB before schema parsing", async () => {
    const malformed = await v2ReportPdf(request(null, SECRET, "{{{"));
    expect(malformed.status).toBe(400);
    expect((await malformed.json()).error.code).toBe("validation_error");

    const oversized = await v2ReportPdf(
      request(null, SECRET, JSON.stringify({ ...validPayload(), padding: "x".repeat(2 * 1024 * 1024 + 10) })),
    );
    expect(oversized.status).toBe(413);
    expect((await oversized.json()).error.code).toBe("validation_error");
  });

  it("422s schema violations without invoking the renderer", async () => {
    const { renderV2Pdf } = await import("@/report/pdf");
    const duplicateSections = validPayload().sections.map((s) => ({
      ...s,
      section_type: "verified_findings",
    }));
    const invalidCases = [
      { ...validPayload(), extra_v1_field: "sector" },
      { ...validPayload(), sections: validPayload().sections.slice(0, 3) },
      { ...validPayload(), sections: duplicateSections },
      { ...validPayload(), limitations_notice: "" },
      { ...validPayload(), outcome: "STOPPED_WITH_LIMITATIONS" },
      {
        ...validPayload(),
        sections: validPayload().sections.map((s, i) =>
          i === 0 ? { ...s, citation_evidence_ids: ["ev_missing"] } : s,
        ),
      },
      {
        ...validPayload(),
        citations: [{ ...validPayload().citations[0], source_url: "not-a-url" }],
      },
    ];
    for (const body of invalidCases) {
      const res = await v2ReportPdf(request(body, SECRET));
      expect(res.status).toBe(422);
      expect((await res.json()).error.code).toBe("validation_error");
    }
    expect(vi.mocked(renderV2Pdf)).not.toHaveBeenCalled();
  });
});

describe("C-10 v2ReportPdf renderer failure", () => {
  it("returns 503 pdf_unavailable with retry and never false-success bytes", async () => {
    const { renderV2Pdf } = await import("@/report/pdf");
    vi.mocked(renderV2Pdf).mockRejectedValueOnce(new Error("renderer crash"));
    const failed = await v2ReportPdf(request(validPayload(), SECRET));
    expect(failed.status).toBe(503);
    const error = (await failed.json()).error;
    expect(error.code).toBe("pdf_unavailable");
    expect(error.retryable).toBe(true);
    expect(error.recovery_action).toBe("retry");
    expect(failed.headers.get("content-type")).not.toContain("application/pdf");

    vi.mocked(renderV2Pdf).mockResolvedValueOnce(new Uint8Array([0x3c, 0x68, 0x74, 0x6d, 0x6c]));
    const nonPdf = await v2ReportPdf(request(validPayload(), SECRET));
    expect(nonPdf.status).toBe(503);
    expect((await nonPdf.json()).error.code).toBe("pdf_unavailable");
  });
});

describe("V2 mapper and route dispatch", () => {
  it("maps V2 sections to fixed titles, markers, references, and limitations notice with no V1 fields", () => {
    const parsed = V2PdfRenderRequestSchema.parse(validPayload());
    const mapped = mapV2ReportToPdfInput(parsed);
    expect(mapped.outcomeLabel).toBe("Completed with limitations");
    expect(mapped.limitationsNotice).toContain("limitations");
    expect(mapped.sections.map((s) => s.title)).toEqual([
      "Verified findings",
      "Estimates",
      "Assumptions",
      "Unknowns & limitations",
    ]);
    expect(mapped.sections[0]?.citationMarkers).toEqual([1, 2]);
    expect(mapped.sections[3]?.citationMarkers).toEqual([2]);
    expect(mapped.citations).toHaveLength(2);
    expect(mapped.citations[1]).toMatchObject({
      number: 2,
      evidenceId: "ev_b",
      sourceUrl: "https://example.org/b",
      rawExcerpt: "Raw excerpt B.",
      metadata: { publisher: "Example" },
    });
    expect(JSON.stringify(mapped)).not.toContain("economics");
    expect(JSON.stringify(mapped)).not.toContain("regulation");
  });

  it("dispatches POST /api/v2/report/pdf through the single Vercel API route while V1 route stays wired", async () => {
    const route = await import("../app/api/[[...path]]/route");
    const headers = { "content-type": "application/json", "x-sbdc-internal-token": SECRET };
    const v2 = await route.POST(
      new NextRequest("http://localhost/api/v2/report/pdf", {
        method: "POST",
        body: JSON.stringify(validPayload()),
        headers,
      }),
      { params: Promise.resolve({}) },
    );
    expect(v2.status).toBe(200);
    expect(v2.headers.get("content-type")).toBe("application/pdf");

    const v1 = await route.POST(
      new NextRequest("http://localhost/api/report/pdf", {
        method: "POST",
        body: JSON.stringify({ sections: [], depth: "short" }),
        headers: { "content-type": "application/json" },
      }),
      { params: Promise.resolve({}) },
    );
    expect(v1.status).toBe(400);
    expect((await v1.json()).error.code).toBe("validation");
  });
});
