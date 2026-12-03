import { describe, expect, it } from "vitest";
import { PDF_CONTENT_TYPE, PdfRequestSchema } from "../src/schemas/pdf";

describe("PdfRequest schema and PDF response contract (US4.2)", () => {
  it("accepts depth short", () => {
    expect(PdfRequestSchema.safeParse({ depth: "short" }).success).toBe(true);
  });

  it("accepts depth deep", () => {
    expect(PdfRequestSchema.safeParse({ depth: "deep" }).success).toBe(true);
  });

  it("rejects a missing depth", () => {
    expect(PdfRequestSchema.safeParse({}).success).toBe(false);
  });

  it("rejects any depth outside the enum", () => {
    expect(PdfRequestSchema.safeParse({ depth: "medium" }).success).toBe(false);
  });

  it("declares the PDF response as application/pdf bytes with no share-link field", () => {
    expect(PDF_CONTENT_TYPE).toBe("application/pdf");
    // The request body carries only `depth` — no share link can be requested or produced.
    expect(Object.keys(PdfRequestSchema.shape)).toEqual(["depth"]);
  });
});
