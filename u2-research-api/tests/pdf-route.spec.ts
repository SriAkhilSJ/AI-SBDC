/**
 * Unit tests — PDF route glue (attachment naming, validation, body handling).
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { POST } from "../app/api/runs/[runId]/pdf/route";
import { createRun, resetStore } from "@/pipeline/run-store";
import { SECTOR_CATALOGUE } from "@/feeds/catalogue";

vi.mock("@/report/pdf", () => ({
  renderPdf: vi.fn(async () => new Uint8Array([0x25, 0x50, 0x44, 0x46])),
  buildPdfDocument: vi.fn(),
}));

beforeEach(() => resetStore());

describe("pdf route glue", () => {
  it("names the attachment after the run", async () => {
    const record = createRun("run-z", { text: "t", place: "Mysuru", depth: "short" }, [...SECTOR_CATALOGUE]);
    record.draft = {
      runId: "run-z",
      sector: SECTOR_CATALOGUE[0]!.sector,
      trending: "t",
      problemStatement: "p",
      contacts: [],
      place: "Mysuru",
      savedAt: new Date().toISOString(),
    };
    const res = await POST(
      new NextRequest("http://localhost/api/runs/run-z/pdf", {
        method: "POST",
        body: JSON.stringify({ depth: "short" }),
        headers: { "content-type": "application/json" },
      }),
      { params: Promise.resolve({ runId: "run-z" }) },
    );
    expect(res.headers.get("content-disposition")).toContain(`sbdc-research-run-z.pdf`);
  });

  it("400s malformed JSON", async () => {
    const res = await POST(
      new NextRequest("http://localhost/api/runs/run-z/pdf", {
        method: "POST",
        body: "{{{",
        headers: { "content-type": "application/json" },
      }),
      { params: Promise.resolve({ runId: "run-z" }) },
    );
    expect(res.status).toBe(400);
  });
});
