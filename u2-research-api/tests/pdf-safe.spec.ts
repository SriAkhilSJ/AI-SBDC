import { describe, expect, it } from "vitest";
import { pdfSafe, renderPdf } from "@/report/pdf";
import type { ReportPayload } from "@/lib/schemas";

describe("pdfSafe", () => {
  it("keeps ASCII and Latin-1 untouched", () => {
    expect(pdfSafe("Plain text 42% (café)")).toBe("Plain text 42% (café)");
  });

  it("maps common typographic glyphs to ASCII", () => {
    expect(pdfSafe("a\u2018b\u2019c \u201cd\u201de \u2026 \u2022 \u2192")).toBe("a'b'c \"d\"e ... - ->");
  });

  it("drops emoji and unencodable glyphs without throwing", () => {
    expect(pdfSafe("ok \u{1F389}\u{1F680} done \u26a0")).toBe("ok  done !");
  });
});

describe("renderPdf with hostile model output (live loop-back)", () => {
  const payload: ReportPayload = {
    runId: "r1.test",
    sector: "Tiffin \u{1F468}\u200D\u{1F469}\u200D\u{1F467} delivery",
    trending: "Searches \u2192 up 42% \u2705",
    problemStatement: "Working professionals need \u201creliable meals\u201d \u2014 fast \u{1F680}\u{1F31F}. 需求很大!",
    contacts: [{ name: "Annapurna \u{1F35B}", location: "Mysuru", detail: "call \u260E" }],
    place: "Mysuru",
    savedAt: "2026-12-04T00:00:00.000Z",
  };

  it("renders bytes instead of crashing", async () => {
    const bytes = await renderPdf(payload, [], "short");
    expect(String.fromCharCode(...bytes.slice(0, 5))).toBe("%PDF-");
  });

  it("renders deep with hostile section content", async () => {
    const bytes = await renderPdf(
      payload,
      [{ key: "s1", title: "Notes \u{1F4CA}", content: "bullets \u2022 arrows \u2192 emoji \u{1F44D} end", partial: true }],
      "deep",
    );
    expect(String.fromCharCode(...bytes.slice(0, 5))).toBe("%PDF-");
  });
});
