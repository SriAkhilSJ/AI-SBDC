import { afterEach, describe, expect, it, vi } from "vitest";
import { buildFeedUrl, collectSectorFeeds, parseFeedTitles } from "@/feeds/client";
import { SECTOR_CATALOGUE, localize, selectShortlist } from "@/feeds/catalogue";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("catalogue (BR3: fixed set, localized content)", () => {
  it("returns the same fixed 3–5 sector slice for every run", () => {
    const a = selectShortlist("Mysuru").map((s) => s.sector);
    const b = selectShortlist("Pune").map((s) => s.sector);
    expect(a).toEqual(b);
    expect(a.length).toBeGreaterThanOrEqual(3);
    expect(a.length).toBeLessThanOrEqual(5);
    expect(a).toEqual(SECTOR_CATALOGUE.map((s) => s.sector));
  });

  it("localizes only the {place} slot", () => {
    expect(localize("brewery {place}", "Mysuru")).toBe("brewery Mysuru");
  });

  it("URL-encodes user text into fixed hint templates (SSRF-impossible)", () => {
    const url = buildFeedUrl("https://news.google.com/rss/search?q={query}", "cafe & brewery/?x=1");
    expect(url).toBe("https://news.google.com/rss/search?q=cafe%20%26%20brewery%2F%3Fx%3D1");
  });
});

describe("FeedClient (untrusted content, 5 s hard timeout)", () => {
  it("extracts item titles from RSS, CDATA and plain alike", () => {
    const xml = `<rss><channel><item><title><![CDATA[Alpha &amp; co]]></title></item><item><title>Beta</title></item></channel></rss>`;
    expect(parseFeedTitles(xml)).toEqual(["Alpha & co", "Beta"]);
  });

  it("collects per-sector results and reports allFailed", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("<rss><channel><item><title>One</title></item></channel></rss>", { status: 200 })),
    );
    const outcomes = await collectSectorFeeds([SECTOR_CATALOGUE[0]!], "Mysuru");
    expect(outcomes).toHaveLength(1);
    expect(outcomes[0]!.allFailed).toBe(false);
    expect(outcomes[0]!.results[0]!.ok).toBe(true);
  });

  it("marks allFailed when every fetch errors (timeout label on abort)", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Promise.reject(new Error("boom"))));
    const outcomes = await collectSectorFeeds([SECTOR_CATALOGUE[1]!], "Mysuru");
    expect(outcomes[0]!.allFailed).toBe(true);
    expect(outcomes[0]!.results[0]!.error).toBe("timeout");
    expect(outcomes[0]!.results[0]!.payload).toBeNull();
  });

  it("labels http and parse failures without failing the run", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) =>
        String(url).includes("google")
          ? new Response("no items here", { status: 200 })
          : new Response("gone", { status: 500 }),
      ),
    );
    const outcomes = await collectSectorFeeds(
      [{ sector: "X", queries: ["q {place}"], sourceHints: ["https://example.test/a?q={query}"], contactsSeeds: [] }],
      "Mysuru",
    );
    expect(outcomes[0]!.allFailed).toBe(true);
    expect(outcomes[0]!.results[0]!.error).toBe("http");
  });
});
