import { describe, expect, it } from "vitest";
import {
  chunkSection,
  parseRecommendation,
  recommendationPrompt,
  ReportValidationError,
  sectionPrompt,
  sectionTitle,
} from "@/report/builder";
import { SECTION_CONTENT_MAX_BYTES, utf8Bytes } from "@/lib/schemas";

const SPEC = {
  sector: "Home-style food service",
  queries: ["tiffin {place}"],
  sourceHints: [],
  contactsSeeds: [],
};

describe("ReportBuilder", () => {
  it("deep prompt differs materially from short (US4.1: both length and structure)", () => {
    const short = sectionPrompt(SPEC, "Mysuru", "my idea", "short", "src");
    const deep = sectionPrompt(SPEC, "Mysuru", "my idea", "deep", "src");
    expect(deep[1]!.content).not.toBe(short[1]!.content);
    expect(deep[1]!.content.length).toBeGreaterThan(short[1]!.content.length * 2);
    expect(deep[1]!.content).toContain("VALIDATION");
    expect(deep[1]!.content).toContain("COMPETITION");
    expect(short[1]!.content).not.toContain("VALIDATION");
  });
  it("passes small content through as one chunk", () => {
    const chunks = chunkSection("k", "Title", "short body", false);
    expect(chunks).toHaveLength(1);
    expect(chunks[0]!.continuation).toBe("none");
    expect(chunks[0]!.partial).toBeUndefined();
  });

  it("chunks large content within the 32 KB cap with continuation:more", () => {
    const big = "x".repeat(SECTION_CONTENT_MAX_BYTES * 2 + 100);
    const chunks = chunkSection("k", "Title", big, true);
    expect(chunks.length).toBeGreaterThan(1);
    for (const chunk of chunks) expect(utf8Bytes(chunk.content)).toBeLessThanOrEqual(SECTION_CONTENT_MAX_BYTES);
    expect(chunks[0]!.continuation).toBe("more");
    expect(chunks.at(-1)!.continuation).toBe("none");
    expect(chunks[0]!.partial).toBe(true);
  });

  it("parses a model recommendation into a validated payload", () => {
    const raw = JSON.stringify({
      sector: "Home-style food service",
      trending: "Tiffin subscriptions are hot",
      problemStatement: "Reliable daily meals lack an easy discovery channel.",
      contacts: [{ name: "FreshKart", location: "Mysuru", detail: "seed stage" }, { name: "" }],
    });
    const payload = parseRecommendation(raw, "run-1", "Mysuru", [SPEC.sector, "Other"]);
    expect(payload.sector).toBe("Home-style food service");
    expect(payload.contacts).toHaveLength(1);
    expect(payload.place).toBe("Mysuru");
    expect(() => new Date(payload.savedAt).toISOString()).not.toThrow();
  });

  it("coerces an unknown sector to the catalogue and survives fences", () => {
    const raw = "```json\n" + JSON.stringify({ sector: "Invented", trending: "t", problemStatement: "p", contacts: [] }) + "\n```";
    const payload = parseRecommendation(raw, "run-1", "Mysuru", [SPEC.sector]);
    expect(payload.sector).toBe(SPEC.sector);
  });

  it("carries a sanitized advisor checklist (ReMVP nextSteps)", () => {
    const raw = JSON.stringify({
      sector: SPEC.sector,
      trending: "t",
      problemStatement: "p",
      contacts: [],
      nextSteps: ["Talk to 10 target customers in Mysuru", "<script>bad</script> skip", "", Array.from({ length: 8 }, () => "x".repeat(220))].flat().slice(0, 9),
    });
    const payload = parseRecommendation(raw, "run-1", "Mysuru", [SPEC.sector]);
    expect(payload.nextSteps?.[0]).toBe("Talk to 10 target customers in Mysuru");
    expect(payload.nextSteps!.every((s) => s.length <= 200 && !s.includes("<"))).toBe(true);
    expect(payload.nextSteps!.length).toBeLessThanOrEqual(6);
    // Absent checklist → curated advisor baseline (card always exists).
    const without = parseRecommendation(JSON.stringify({ sector: SPEC.sector, trending: "t", problemStatement: "p", contacts: [] }), "run-1", "Mysuru", [SPEC.sector]);
    expect(without.nextSteps).toHaveLength(5);
    expect(without.nextSteps!.join(" ")).toContain("Mysuru");
  });

  it("raises ReportValidationError on unparseable output (never a malformed complete)", () => {
    expect(() => parseRecommendation("not json at all", "run-1", "Mysuru", [SPEC.sector])).toThrow(ReportValidationError);
  });

  it("builds depth-shaped, place-localized prompts", () => {
    const short = sectionPrompt(SPEC, "Mysuru", "my idea", "short", "snips");
    const deep = sectionPrompt(SPEC, "Mysuru", "my idea", "deep", "snips");
    expect(short[1]!.content).toContain("Mysuru");
    expect(short[1]!.content).toContain("concise");
    expect(deep[1]!.content).toContain("SBDC-grade");
    expect(deep[1]!.content).toContain("DEMAND");
    expect(deep[1]!.content).toContain("COMPETITION");
    const rec = recommendationPrompt("Mysuru", "my idea", "notes", "seeds");
    expect(rec[0]!.content).toContain("JSON object");
    expect(sectionTitle(SPEC, "Mysuru")).toContain("Mysuru");
  });
});
