import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  GatewayApiError,
  RunGateway,
  downloadBlob,
  newIdempotencyKey,
  runtimeBaseUrl,
} from "../../src/v2/RunGateway";

const CAP = "cap_abcdefghijklmnopqrstuvwxyz0123456789ABCDEFG";
const RUN_STATE = {
  lifecycle_state: "awaiting_approval",
  history_status: "Awaiting approval",
  inputs: { idea: "tiffin service", place: "Mysuru" },
  plan: {
    plan_version: 1,
    status: "awaiting_approval",
    tasks: [
      {
        plan_task_id: "t1",
        title: "Market demand",
        description: "Demand signals",
        capability: "market_intelligence",
        sequence: 1,
      },
    ],
  },
  active: true,
  retry_allowed: false,
  report_available: false,
  pdf_export_eligible: false,
  created_at: "2026-12-17T00:00:00Z",
  updated_at: "2026-12-17T00:00:00Z",
};
const REPORT = {
  report_id: "rep_1",
  outcome: "COMPLETED",
  generated_at: "2026-12-17T00:00:00Z",
  sections: [
    { section_id: "s1", section_type: "verified_findings", content: "Verified", citation_evidence_ids: ["ev1"] },
    { section_id: "s2", section_type: "estimates", content: "Estimates", citation_evidence_ids: [] },
    { section_id: "s3", section_type: "assumptions", content: "Assumptions", citation_evidence_ids: [] },
    { section_id: "s4", section_type: "unknowns_limitations", content: "Unknowns", citation_evidence_ids: [] },
  ],
};
const EVIDENCE = {
  items: [
    {
      evidence_id: "ev1",
      source_url: "https://example.org/report",
      source_title: "Report",
      retrieved_at: "2026-12-17T00:00:00Z",
      excerpt: "Excerpt",
      conflict_status: "none",
    },
  ],
  unresolved_gaps: ["Gap 1"],
};

function jsonResponse(body: unknown, status = 200, headers: Record<string, string> = {}): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json", ...headers },
  });
}

let fetchMock: ReturnType<typeof vi.fn>;

beforeEach(() => {
  fetchMock = vi.fn();
  globalThis.fetch = fetchMock as unknown as typeof fetch;
});

describe("RunGateway (C-01/S-01 client)", () => {
  it("runtimeBaseUrl defaults to /api/v2 and strips trailing slash", () => {
    expect(runtimeBaseUrl()).toBe("/api/v2");
  });

  it("createRun posts V2 body with Idempotency-Key and no capability/URL leakage", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        {
          run_id: CAP,
          lifecycle_state: "planning",
          history_status: "Planning",
          created_at: "2026-12-17T00:00:00Z",
        },
        201,
      ),
    );
    const gw = new RunGateway("/api/v2/");
    const res = await gw.createRun(
      { idea: "tiffin service in Mysuru", objectives: "   ", constraints: "budget 2 lakh", place: "Mysuru" },
      { idempotencyKey: "11111111-1111-4111-8111-111111111111" },
    );
    expect(res.run_id).toBe(CAP);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/v2/runs");
    expect(init.method).toBe("POST");
    expect(init.headers["Idempotency-Key"]).toBe("11111111-1111-4111-8111-111111111111");
    expect(init.headers.Authorization).toBeUndefined();
    expect(init.headers.Authorization ?? "").not.toContain(CAP);
    expect(url).not.toContain(CAP);
    const body = JSON.parse(init.body);
    expect(body).toEqual({
      idea: "tiffin service in Mysuru",
      constraints: "budget 2 lakh",
      place: "Mysuru",
    });
    expect(JSON.stringify(init)).not.toContain("Authorization");
  });

  it("createRun maps 422 field errors and safe envelopes", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        {
          error: {
            code: "validation_error",
            message: "Add a place.",
            retryable: false,
            fields: [{ field: "place", code: "place_required", message: "Which place is this idea for?" }],
          },
        },
        422,
      ),
    );
    const gw = new RunGateway("/api/v2");
    await expect(gw.createRun({ idea: "tea stall" })).rejects.toMatchObject({
      code: "validation_error",
      message: "Add a place.",
      fields: [{ field: "place", code: "place_required" }],
    });
  });

  it("falls back to status-derived safe error when body is not an envelope", async () => {
    fetchMock.mockResolvedValueOnce(new Response("boom", { status: 500 }));
    const gw = new RunGateway("/api/v2");
    await expect(gw.getState(CAP)).rejects.toMatchObject({
      code: "internal_error",
      retryable: true,
      status: 500,
    });
  });

  it("maps network failure to retryable provider_unavailable", async () => {
    fetchMock.mockRejectedValueOnce(new Error("ECONNRESET"));
    const gw = new RunGateway("/api/v2");
    const err = await gw.getState(CAP).catch((e) => e);
    expect(err).toBeInstanceOf(GatewayApiError);
    expect(err.code).toBe("provider_unavailable");
    expect(err.retryable).toBe(true);
  });

  it("run-scoped reads send capability ONLY as Authorization Bearer to runtime base", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse(RUN_STATE))
      .mockResolvedValueOnce(jsonResponse(REPORT))
      .mockResolvedValueOnce(jsonResponse(EVIDENCE));
    const gw = new RunGateway("https://runtime.example/api/v2", fetchMock as unknown as typeof fetch);
    const st = await gw.getState(CAP);
    expect(st.lifecycle_state).toBe("awaiting_approval");
    const report = await gw.getReport(CAP);
    expect(report.sections).toHaveLength(4);
    const ev = await gw.getEvidence(CAP);
    expect(ev.unresolved_gaps).toEqual(["Gap 1"]);
    for (const call of fetchMock.mock.calls) {
      const [url, init] = call;
      expect(String(url)).toMatch(/^https:\/\/runtime\.example\/api\/v2\/runs\/(state|report|evidence)$/);
      expect(String(url)).not.toContain(CAP);
      expect(init.headers.Authorization).toBe(`Bearer ${CAP}`);
      expect(JSON.stringify(init.body ?? "")).not.toContain(CAP);
    }
  });

  it("approve/reject/retry/delete send Idempotency-Key + Bearer and parse results", async () => {
    fetchMock
      .mockResolvedValueOnce(
        jsonResponse({
          lifecycle_state: "executing",
          history_status: "In progress",
          approval: { decision: "approved", decided_at: "2026-12-17T00:00:00Z", plan_version: 1 },
        }),
      )
      .mockResolvedValueOnce(
        jsonResponse({
          lifecycle_state: "rejected",
          history_status: "Rejected",
          approval: { decision: "rejected", decided_at: "2026-12-17T00:00:00Z", plan_version: 1 },
        }),
      )
      .mockResolvedValueOnce(
        jsonResponse(
          {
            run_id: "new_capability_abcdefghijklmnopqrstuvwxyz012345",
            lifecycle_state: "planning",
            history_status: "Planning",
            created_at: "2026-12-17T00:00:00Z",
            retry_of_failed_attempt: true,
          },
          201,
        ),
      )
      .mockResolvedValueOnce(
        jsonResponse({ status: "deleted", deleted_categories: ["run", "report"], deleted_at: "2026-12-17T00:00:00Z" }),
      );
    const gw = new RunGateway("/api/v2");
    const approve = await gw.approvePlan(CAP, 1);
    expect(approve.approval.decision).toBe("approved");
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v2/runs/plan/approve");
    expect(fetchMock.mock.calls[0][1].headers.Authorization).toBe(`Bearer ${CAP}`);
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ plan_version: 1 });
    expect(fetchMock.mock.calls[0][1].headers["Idempotency-Key"]).toBeTruthy();

    const reject = await gw.rejectPlan(CAP);
    expect(reject.approval.decision).toBe("rejected");
    expect(fetchMock.mock.calls[1][0]).toBe("/api/v2/runs/plan/reject");
    expect(fetchMock.mock.calls[1][1].headers.Authorization).toBe(`Bearer ${CAP}`);

    const retry = await gw.retryRun(CAP);
    expect(retry.run_id).toContain("new_capability");
    expect(fetchMock.mock.calls[2][0]).toBe("/api/v2/runs/retry");
    expect(fetchMock.mock.calls[2][1].headers.Authorization).toBe(`Bearer ${CAP}`);

    const deleted = await gw.deleteRun(CAP);
    expect(deleted.status).toBe("deleted");
    expect(fetchMock.mock.calls[3][0]).toBe("/api/v2/runs/delete");
    expect(fetchMock.mock.calls[3][1].headers.Authorization).toBe(`Bearer ${CAP}`);

    for (const [url, init] of fetchMock.mock.calls) {
      expect(String(url)).not.toContain(CAP);
      expect(String(init.body ?? "")).not.toContain(CAP);
    }
  });

  it("approvePlan omits optional body when no plan version supplied", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse({
        lifecycle_state: "executing",
        history_status: "In progress",
        approval: { decision: "approved", decided_at: "2026-12-17T00:00:00Z", plan_version: 1 },
      }),
    );
    const gw = new RunGateway("/api/v2");
    await gw.approvePlan(CAP);
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({});
  });

  it("deleteRun surfaces 503 deletion_incomplete retryable error", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        {
          error: {
            code: "deletion_incomplete",
            message: "Deletion incomplete. Retry to finish cleanup.",
            retryable: true,
            recovery_action: "retry_delete",
          },
        },
        503,
      ),
    );
    const gw = new RunGateway("/api/v2");
    await expect(gw.deleteRun(CAP, { idempotencyKey: "k1" })).rejects.toMatchObject({
      code: "deletion_incomplete",
      retryable: true,
    });
  });

  it("exportPdf posts report_id with Bearer and returns bytes on application/pdf", async () => {
    const blob = new Blob(["%PDF-1.7"], { type: "application/pdf" });
    fetchMock.mockResolvedValueOnce(
      new Response(blob, {
        status: 200,
        headers: {
          "content-type": "application/pdf",
          "content-disposition": 'attachment; filename="sbdc-research-report.pdf"',
        },
      }),
    );
    const gw = new RunGateway("/api/v2");
    const out = await gw.exportPdf(CAP, "rep_1", { idempotencyKey: "key-1" });
    expect(out.ok).toBe(true);
    expect(out.filename).toBe("sbdc-research-report.pdf");
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/v2/runs/pdf-export");
    expect(init.method).toBe("POST");
    expect(init.headers.Authorization).toBe(`Bearer ${CAP}`);
    expect(init.headers["Idempotency-Key"]).toBe("key-1");
    expect(JSON.parse(init.body)).toEqual({ report_id: "rep_1", depth: "deep" });
    expect(url).not.toContain(CAP);
  });

  it("exportPdf never lets a capability-bearing filename through and treats wrong content-type as failure", async () => {
    fetchMock
      .mockResolvedValueOnce(
        new Response(new Blob(["%PDF"], { type: "application/pdf" }), {
          status: 200,
          headers: { "content-type": "application/pdf", "content-disposition": `attachment; filename="${CAP}.pdf"` },
        }),
      )
      .mockResolvedValueOnce(new Response("not pdf", { status: 200, headers: { "content-type": "text/html" } }))
      .mockResolvedValueOnce(
        jsonResponse(
          { error: { code: "pdf_unavailable", message: "PDF unavailable.", retryable: true } },
          503,
        ),
      )
      .mockRejectedValueOnce(new Error("offline"));
    const gw = new RunGateway("/api/v2");
    const first = await gw.exportPdf(CAP, "rep_1");
    expect(first.ok).toBe(true);
    expect(first.filename).toBe("sbdc-research-report.pdf");
    expect(first.filename).not.toContain(CAP);

    const second = await gw.exportPdf(CAP, "rep_1");
    expect(second.ok).toBe(false);
    expect(second.error?.code).toBe("pdf_unavailable");
    const third = await gw.exportPdf(CAP, "rep_1");
    expect(third.ok).toBe(false);
    expect(third.error?.message).toBe("PDF unavailable.");
    const fourth = await gw.exportPdf(CAP, "rep_1");
    expect(fourth.ok).toBe(false);
  });

  it("downloadBlob clicks a temporary anchor with object URL and revokes it", () => {
    const createObjectURL = vi.fn(() => "blob:test");
    const revokeObjectURL = vi.fn();
    const origCreate = URL.createObjectURL;
    const origRevoke = URL.revokeObjectURL;
    URL.createObjectURL = createObjectURL as unknown as typeof URL.createObjectURL;
    URL.revokeObjectURL = revokeObjectURL as unknown as typeof URL.revokeObjectURL;
    const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    try {
      downloadBlob(new Blob(["x"]), "sbdc-research-report.pdf");
      expect(createObjectURL).toHaveBeenCalled();
      expect(clickSpy).toHaveBeenCalled();
      expect(revokeObjectURL).toHaveBeenCalledWith("blob:test");
    } finally {
      URL.createObjectURL = origCreate;
      URL.revokeObjectURL = origRevoke;
      clickSpy.mockRestore();
    }
  });

  it("newIdempotencyKey returns unique non-empty UUIDs", () => {
    const a = newIdempotencyKey();
    const b = newIdempotencyKey();
    expect(a).not.toBe(b);
    expect(a.length).toBeGreaterThan(20);
  });
});
