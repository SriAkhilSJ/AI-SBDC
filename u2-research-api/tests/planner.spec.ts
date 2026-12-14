/**
 * Sector planner (FR10, re-spec BR3.1): research follows the USER'S IDEA,
 * not a fixed menu — with hard sanitization and a never-fail fallback.
 */
import { describe, expect, it, vi } from "vitest";
import { planSectors, parsePlan } from "@/pipeline/planner";
import { SECTOR_CATALOGUE } from "@/feeds/catalogue";

const planJson = JSON.stringify({
  sectors: [
    { name: "High-protein packaged snacks", queries: ["protein snacks", "healthy snacking"], category: "food", contactSeeds: ["protein snack startup"] },
    { name: "Healthy vending & corporate snack supply", queries: ["healthy vending offices"], category: "retail", contactSeeds: ["vending operator"] },
    { name: "Functional foods & protein supplements", queries: ["protein supplement store"], category: "health", contactSeeds: ["supplement brand"] },
    { name: "Cloud-kitchen healthy snacking", queries: ["cloud kitchen snacks"], category: "food", contactSeeds: ["cloud kitchen"] },
  ],
});

const ok = (text: string) => ({ text, usage: { prompt_tokens: 1, completion_tokens: 1 }, retries: 0 });

describe("sector planner (FR10 — research follows the user's idea)", () => {
  it("frames candidate sectors around the idea text, never the fixed menu", async () => {
    const call = vi.fn(async () => ok(planJson));
    const { sectors, planned } = await planSectors("protein-preserved healthy snacks", "Whitefield", call as never);
    expect(planned).toBe(true);
    expect(sectors).toHaveLength(4);
    const names = sectors.map((s) => s.sector).join(" | ");
    expect(names.toLowerCase()).toMatch(/protein|snack/);
    expect(names).not.toMatch(/Metal fabrication|brewery|EV two-wheeler/);
    // Wire safety: {place} slots + fixed URL templates + a mapped OSM class.
    expect(sectors[0]!.queries[0]).toContain("{place}");
    expect(sectors[0]!.sourceHints[0]).toContain("{query}");
    expect(sectors[0]!.osmTags?.length).toBeGreaterThan(0);
    // The idea text itself reached the model.
    expect(JSON.stringify(call.mock.calls[0])).toContain("protein-preserved healthy snacks");
  });

  it("falls back to the fixed catalogue on garbage — a run never dies here", async () => {
    const call = vi.fn(async () => ok("not json at all"));
    const { sectors, planned } = await planSectors("anything", "anywhere", call as never);
    expect(planned).toBe(false);
    expect(sectors.map((s) => s.sector)).toEqual(SECTOR_CATALOGUE.map((s) => s.sector));
  });

  it("needs at least three framings to override the menu", async () => {
    const call = vi.fn(async () => ok(JSON.stringify({ sectors: [{ name: "Only one", queries: ["q"], category: "food" }] })));
    const { planned } = await planSectors("x", "y", call as never);
    expect(planned).toBe(false);
  });

  it("sanitizes hostile framing output (no URLs, no markup, capped names)", () => {
    const specs = parsePlan(
      JSON.stringify({
        sectors: [
          { name: "<script>alert(1)</script> protein snacks", queries: ["http://evil.example", "protein snacks"], category: "food", contactSeeds: [] },
          { name: "x".repeat(200), queries: [], category: "nonsense", contactSeeds: [] },
          { name: "Valid sector", queries: ["q1"], category: "health", contactSeeds: ["s1"] },
        ],
      }),
    );
    expect(specs).toHaveLength(3);
    expect(specs[0]!.sector).not.toContain("<");
    expect(specs[0]!.queries.some((q) => q.includes("http"))).toBe(false);
    expect(specs[1]!.sector.length).toBeLessThanOrEqual(80);
  });

  it("drops duplicate framings and caps the list at five", () => {
    const dup = {
      sectors: Array.from({ length: 8 }, (_, i) => ({
        name: i < 4 ? "Protein snacks" : `Distinct sector ${i}`,
        queries: ["q"],
        category: "food",
      })),
    };
    const specs = parsePlan(JSON.stringify(dup));
    expect(specs.length).toBeLessThanOrEqual(5);
    expect(new Set(specs.map((s) => s.sector.toLowerCase())).size).toBe(specs.length);
  });
});
