/**
 * The fixed sector catalogue (BR3.1–3.2, Q1 A): the SET is compiled into the
 * service and identical across runs; only queries/content localize to the
 * user's `place`. Display names come from here, never from the model.
 * `sourceHints` are fixed-URL templates — FeedClient interpolates only the
 * URL-encoded place/query into `{query}` slots (SSRF-impossible: no user URL
 * is ever fetched).
 */
import type { SectorSpec } from "@/pipeline/run-store";

const NEWS_RSS = (query: string): string =>
  `https://news.google.com/rss/search?q=${query}&hl=en-IN&gl=IN&ceid=IN:en`;

/** The catalogue slice: 5 sectors at the person's granularity (cafe/brewery/metal). */
export const SECTOR_CATALOGUE: SectorSpec[] = [
  {
    sector: "Home-style food service",
    queries: ["home food tiffin service {place}", "cloud kitchen {place}"],
    sourceHints: [NEWS_RSS("{query}")],
    contactsSeeds: ["tiffin service startup {place}", "cloud kitchen {place}"],
    osmTags: [["amenity", "restaurant"], ["cuisine", "indian"]],
  },
  {
    sector: "Craft beverage & micro-brewery",
    queries: ["brewery {place}", "craft beverage startup {place}"],
    sourceHints: [NEWS_RSS("{query}")],
    contactsSeeds: ["brewery {place}", "beverage startup {place}"],
    osmTags: [["amenity", "bar"], ["craft", "brewery"]],
  },
  {
    sector: "Metal fabrication & welding",
    queries: ["metal fabrication {place}", "welding workshop {place}"],
    sourceHints: [NEWS_RSS("{query}")],
    contactsSeeds: ["fabrication workshop {place}", "steelworks MSME {place}"],
    osmTags: [["craft", "metal_construction"], ["craft", "welder"]],
  },
  {
    sector: "Organic farming & fresh produce",
    queries: ["organic farming {place}", "fresh produce startup {place}"],
    sourceHints: [NEWS_RSS("{query}")],
    contactsSeeds: ["organic farm {place}", "agri startup {place}"],
    osmTags: [["shop", "farm"], ["craft", "gardener"]],
  },
  {
    sector: "EV two-wheeler sales & service",
    queries: ["EV two wheeler {place}", "electric scooter service {place}"],
    sourceHints: [NEWS_RSS("{query}")],
    contactsSeeds: ["EV dealer {place}", "electric scooter startup {place}"],
    osmTags: [["amenity", "charging_station"], ["shop", "motorcycle"]],
  },
];

/**
 * The per-run slice: the whole catalogue, localized. Identical across runs by
 * design (BR3.1) — a slice function exists so tests can pass smaller fixed
 * slices without changing production behaviour.
 */
export function selectShortlist(_place: string): SectorSpec[] {
  return [...SECTOR_CATALOGUE];
}

/** Interpolate the place into a query template ({place} slot, URL-encoded at fetch time). */
export function localize(template: string, place: string): string {
  return template.replaceAll("{place}", place);
}

// —— Idea-driven sector planning (FR10, re-spec of BR3.1) ————————————
// The model proposes sector FRAMINGS for the user's idea; the URL templates
// stay fixed here (SSRF rule intact — only {query} slots are interpolated).

export type OsmCategory =
  | "food" | "drink" | "retail" | "services" | "manufacturing"
  | "construction" | "agriculture" | "mobility" | "health" | "other";

export const OSM_CATEGORIES: OsmCategory[] = [
  "food", "drink", "retail", "services", "manufacturing",
  "construction", "agriculture", "mobility", "health", "other",
];

export const OSM_CATEGORY_TAGS: Record<OsmCategory, Array<[string, string]>> = {
  food: [["amenity", "restaurant"], ["shop", "bakery"]],
  drink: [["amenity", "cafe"], ["amenity", "bar"]],
  retail: [["shop", "supermarket"], ["shop", "convenience"]],
  services: [["office", "company"], ["craft", "electrician"]],
  manufacturing: [["craft", "metal_construction"], ["craft", "welder"]],
  construction: [["shop", "hardware"], ["craft", "carpenter"]],
  agriculture: [["shop", "farm"], ["craft", "gardener"]],
  mobility: [["shop", "motorcycle"], ["amenity", "charging_station"]],
  health: [["amenity", "pharmacy"], ["amenity", "clinic"]],
  other: [["shop", "supermarket"]],
};

/** Build a SectorSpec from a planner framing (fixed URL templates, {query} slots). */
export function buildSectorSpec(
  name: string,
  queries: string[],
  contactSeeds: string[],
  category: OsmCategory,
): SectorSpec {
  const q = queries.length > 0 ? queries : [name];
  return {
    sector: name,
    queries: q.map((s) => `${s} {place}`),
    sourceHints: q.map(() => NEWS_RSS("{query}")),
    contactsSeeds: (contactSeeds.length > 0 ? contactSeeds : [`${name} startup`]).map((s) => `${s} {place}`),
    osmTags: OSM_CATEGORY_TAGS[category] ?? OSM_CATEGORY_TAGS.other,
  };
}
