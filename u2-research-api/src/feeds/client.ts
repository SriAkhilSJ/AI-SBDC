/**
 * FeedClient (logical-components boundary): fetches the catalogue's public
 * feed templates with a 5 s hard timeout per feed (NFR1.2 / Q1 A), in
 * parallel per run. Returns LABELLED UNTRUSTED content — nothing downstream
 * treats feed text as trusted (BR6.3 note; rendering-side sanitization is
 * u1's boundary). Failures never fail the run: they mark sections partial
 * (BR4.2).
 */
import { localize } from "@/feeds/catalogue";
import { collectOsmSignals } from "@/feeds/osm";
import type { SectorSpec } from "@/pipeline/run-store";

export const FEED_TIMEOUT_MS = 5_000;

export interface FeedResult {
  url: string;
  ok: boolean;
  payload: string | null;
  error: "timeout" | "http" | "parse" | "none";
  /** Real signal count behind the payload (news titles / OSM listings) — chart data. */
  count?: number;
}

/** Build the concrete fetch URL from a hint template (URL-encoded interpolation only). */
export function buildFeedUrl(hintTemplate: string, query: string): string {
  return hintTemplate.replaceAll("{query}", encodeURIComponent(query));
}

/** Minimal RSS item-title extraction (no XML dependency; regex over <item>…<title>). */
export function parseFeedTitles(xml: string): string[] {
  const titles: string[] = [];
  const items = xml.split("<item").slice(1);
  for (const item of items.slice(0, 8)) {
    const match = /<title(?:\s[^>]*)?>([\s\S]*?)<\/title>/i.exec(item);
    if (match?.[1]) {
      const text = match[1]
        .replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1")
        .replace(/&amp;/g, "&")
        .replace(/&lt;/g, "<")
        .replace(/&gt;/g, ">")
        .replace(/&#39;/g, "'")
        .replace(/&quot;/g, '"')
        .trim();
      if (text) titles.push(text);
    }
  }
  return titles;
}

async function fetchOne(url: string, timeoutMs: number): Promise<FeedResult> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok) return { url, ok: false, payload: null, error: "http" };
    const body = await response.text();
    const titles = parseFeedTitles(body);
    if (titles.length === 0) return { url, ok: false, payload: null, error: "parse", count: 0 };
    return { url, ok: true, payload: titles.join(" | "), error: "none", count: titles.length };
  } catch {
    // Abort (timeout) and network failures share one honest label.
    return { url, ok: false, payload: null, error: "timeout" };
  } finally {
    clearTimeout(timer);
  }
}

export interface SectorFeedOutcome {
  sector: string;
  results: FeedResult[];
  allFailed: boolean;
}

/**
 * Fetch every hint of every sector in parallel (Promise.allSettled), each with
 * the hard per-feed timeout. `allFailed` drives the `partial` label (BR4.2).
 */
export async function collectSectorFeeds(
  shortlist: SectorSpec[],
  place: string,
  timeoutMs: number = FEED_TIMEOUT_MS,
): Promise<SectorFeedOutcome[]> {
  return Promise.all(
    shortlist.map(async (spec): Promise<SectorFeedOutcome> => {
      const urls = spec.sourceHints.map((hint) => buildFeedUrl(hint, localize(spec.queries[0] ?? spec.sector, place)));
      const results = await Promise.allSettled(urls.map((url) => fetchOne(url, timeoutMs)));
      const settled = results.map((r) =>
        r.status === "fulfilled" ? r.value : { url: "unknown", ok: false, payload: null, error: "http" as const },
      );
      // Second source class (FR9): OpenStreetMap open geodata for local SUPPLY
      // signals. The adapter was previously imported but never called, while the
      // report claimed Overpass was used — wire it in so the claim is true. Its
      // own 5 s timeout and failure degrade exactly like an RSS feed.
      if (spec.osmTags && spec.osmTags.length > 0) {
        settled.push(await collectOsmSignals(place, spec.osmTags, timeoutMs));
      }
      return {
        sector: spec.sector,
        results: settled,
        allFailed: settled.every((r) => !r.ok),
      };
    }),
  );
}
