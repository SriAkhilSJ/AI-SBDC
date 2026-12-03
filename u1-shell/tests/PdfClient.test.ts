import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { downloadPdf } from "../src/lib/PdfClient";

const originalFetch = globalThis.fetch;

beforeEach(() => {
  vi.restoreAllMocks();
});

afterEach(() => {
  globalThis.fetch = originalFetch;
});

describe("PdfClient", () => {
  it("POSTs {depth} and saves the returned PDF bytes", async () => {
    // string body: jsdom's Blob lacks .stream() which undici's Response needs
    globalThis.fetch = vi.fn(async () =>
      new Response("%PDF-1.4", {
        status: 200,
        headers: { "content-type": "application/pdf" },
      }),
    ) as unknown as typeof fetch;

    const createObjectURL = vi.fn(() => "blob:mock");
    const revokeObjectURL = vi.fn();
    Object.assign(URL, { createObjectURL, revokeObjectURL });
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});

    const outcome = await downloadPdf("run-7", "deep");
    expect(outcome).toEqual({ ok: true, filename: "sbdc-report-run-7.pdf" });
    expect(globalThis.fetch).toHaveBeenCalledWith(
      "/api/runs/run-7/pdf",
      expect.objectContaining({ method: "POST", body: JSON.stringify({ depth: "deep" }) }),
    );
    expect(click).toHaveBeenCalledTimes(1);
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:mock");
  });

  it("maps a 503 Problem envelope to unavailable", async () => {
    globalThis.fetch = vi.fn(async () =>
      Response.json(
        { error: { code: "unavailable", message: "Research is temporarily unavailable.", retryable: true } },
        { status: 503 },
      ),
    ) as unknown as typeof fetch;
    const outcome = await downloadPdf("run-7", "short");
    expect(outcome).toEqual({ ok: false, code: "unavailable" });
  });

  it("maps a network failure to retryable", async () => {
    globalThis.fetch = vi.fn(async () => {
      throw new Error("offline");
    }) as unknown as typeof fetch;
    const outcome = await downloadPdf("run-7", "short");
    expect(outcome).toEqual({ ok: false, code: "retryable" });
  });

  it("rejects a non-PDF response", async () => {
    globalThis.fetch = vi.fn(
      async () => new Response("<html>nope</html>", { status: 200, headers: { "content-type": "text/html" } }),
    ) as unknown as typeof fetch;
    const outcome = await downloadPdf("run-7", "short");
    expect(outcome).toEqual({ ok: false, code: "retryable" });
  });
});
