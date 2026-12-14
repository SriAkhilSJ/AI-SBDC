import { describe, expect, it } from "vitest";
import { buildOverpassQuery } from "@/feeds/osm";

describe("OSM Overpass adapter", () => {
  it("sanitizes the place before interpolating (no query injection)", () => {
    const q = buildOverpassQuery('My)(place"|\\[x]', [["amenity", "cafe"]]);
    // The place lands inside the area regex literal: that value must carry no
    // character that could break or broaden the query.
    const m = q.match(/area\["name"~"([^"]*)",i\]/);
    const place = m?.[1] ?? "";
    expect(place.length).toBeGreaterThan(0);
    expect(place).not.toMatch(/[()|[\]\\]/);
    expect(place).toContain("My place");
    // The tag clause is intact.
    expect(q).toContain('node["amenity"="cafe"]');
  });
});
