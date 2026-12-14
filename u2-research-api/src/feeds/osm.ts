/**
 * OpenStreetMap Overpass adapter (re-baseline R2, FR9): the "open geodata"
 * source class — local SUPPLY signals (listed businesses per sector) with a
 * 5 s hard timeout, keyless and free. Failures never fail a run: the result
 * is a FeedResult-shaped record the pipeline already knows how to degrade.
 */
import type { FeedResult } from "@/feeds/client";

export const OVERPASS_TIMEOUT_MS = 5_000;
const OVERPASS_ENDPOINT = "https://overpass-api.de/api/interpreter";

/** Build one Overpass QL script: true count + a small named sample, one request. */
export function buildOverpassQuery(place: string, tags: Array<[string, string]>): string {
  // Sanitize the place for a regex literal: allow only letters, digits, spaces,
  // and a few safe punctuation marks. Everything else (parentheses, pipes,
  // backslashes, brackets, quotes) is stripped so it cannot break or broaden
  // the Overpass query (injection-safe).
  const safePlace = place.replace(/[^A-Za-z0-9 ,.'-]/g, " ").replace(/\s+/g, " ").trim();
  const clauses = tags
    .map(([k, v]) => `(node["${k}"="${v}"](area.a);way["${k}"="${v}"](area.a);)`)
    .join("");
  return (
    `[out:json][timeout:4];` +
    `area["name"~"${safePlace}",i]->.a;` +
    `${clauses};out count;` +
    `${clauses};out tags 6;`
  );
}

function safeNames(elements: Array<{ tags?: Record<string, string> }>): string[] {
  return elements
    .map((e) => e.tags?.["name"])
    .filter((n): n is string => typeof n === "string" && n.trim().length > 0)
    .slice(0, 4);
}

export async function collectOsmSignals(
  place: string,
  tags: Array<[string, string]>,
  timeoutMs = OVERPASS_TIMEOUT_MS,
): Promise<FeedResult> {
  if (tags.length === 0) {
    return { url: OVERPASS_ENDPOINT, ok: false, payload: null, error: "parse", count: 0 };
  }
  const query = buildOverpassQuery(place, tags);
  const url = `${OVERPASS_ENDPOINT}?data=${encodeURIComponent(query)}`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok) {
      return { url, ok: false, payload: null, error: "http", count: 0 };
    }
    const body = (await response.json()) as {
      elements?: Array<{ type?: string; tags?: Record<string, string> }>;
    };
    const elements = Array.isArray(body.elements) ? body.elements : [];
    const total =
      elements
        .filter((e) => e.type === "count")
        .map((e) => Number((e as { tags?: { total?: string } }).tags?.total ?? 0))
        .find((n) => Number.isFinite(n)) ?? 0;
    const names = safeNames(elements.filter((e) => e.type !== "count"));
    const category = tags.map(([k, v]) => `${k}=${v}`).join(" / ");
    // No matched area / no listings is "no signal", not a positive
    // "0 businesses" result: report it as a failed (parse) source so the
    // section degrades and never claims a verified zero.
    if (total === 0 && names.length === 0) {
      return { url, ok: false, payload: null, error: "parse", count: 0 };
    }
    const payload =
      `OpenStreetMap open geodata: ${total} listed businesses near ${place} ` +
      `matching ${category}${names.length > 0 ? ` — sample names: ${names.join(", ")}` : ""}.`;
    return { url, ok: true, payload, error: "none", count: total };
  } catch {
    return { url, ok: false, payload: null, error: "timeout", count: 0 };
  } finally {
    clearTimeout(timer);
  }
}
