/**
 * Sector planner (FR10, re-spec of BR3.1 — 2026-12-06): the research follows
 * the USER'S IDEA, not a fixed menu. The model proposes 4-5 candidate sector
 * FRAMINGS for the idea; output is sanitized hard (no URLs, no control chars,
 * length caps) and URL templates stay in the catalogue (SSRF rule intact).
 * ANY failure falls back to the fixed catalogue — a run never dies here.
 */
import { callModel } from "@/model/gateway";
import {
  SECTOR_CATALOGUE,
  OSM_CATEGORIES,
  buildSectorSpec,
  type OsmCategory,
} from "@/feeds/catalogue";
import type { SectorSpec } from "@/pipeline/run-store";

const PLAN_SYSTEM =
  "FRAMING_PLAN. You plan research for an aspiring entrepreneur. Given their idea text and place, " +
  "propose 4 to 5 DISTINCT candidate business sector framings that follow THEIR specific idea — " +
  "a protein-snacks idea must get protein/healthy-snacks framings, never unrelated sectors like " +
  "metal fabrication or breweries. Each framing has: a short display name (max 60 characters), " +
  "2-3 English news search queries (do NOT include the place in queries — the system appends it), " +
  "one category from: food, drink, retail, services, manufacturing, construction, agriculture, " +
  "mobility, health, other, and 1-2 contact-search seeds (also without the place). " +
  'Answer with one JSON document only: {"sectors":[{"name":"...","queries":["..."],' +
  '"category":"...","contactSeeds":["..."]}]}';

function sanitize(value: unknown, max: number): string | null {
  if (typeof value !== "string") return null;
  const text = value
    // eslint-disable-next-line no-control-regex
    .replace(/[\u0000-\u001f\u007f<>]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  if (text.length === 0 || /https?:\/\//i.test(text)) return null;
  return text.slice(0, max);
}

/** Defensive parse: valid framings become specs; anything odd is dropped. */
export function parsePlan(raw: string): SectorSpec[] {
  const cleaned = raw.trim().replace(/^```(?:json)?/i, "").replace(/```$/, "").trim();
  let parsed: unknown;
  try {
    parsed = JSON.parse(cleaned);
  } catch {
    return [];
  }
  const list = (parsed as { sectors?: unknown }).sectors;
  if (!Array.isArray(list)) return [];
  const specs: SectorSpec[] = [];
  const seen = new Set<string>();
  for (const entry of list) {
    const item = entry as { name?: unknown; queries?: unknown; category?: unknown; contactSeeds?: unknown };
    const name = sanitize(item.name, 80);
    if (!name || seen.has(name.toLowerCase())) continue;
    const queries = (Array.isArray(item.queries) ? item.queries : [])
      .map((q) => sanitize(q, 100))
      .filter((q): q is string => q !== null)
      .slice(0, 3);
    const seeds = (Array.isArray(item.contactSeeds) ? item.contactSeeds : [])
      .map((s) => sanitize(s, 100))
      .filter((s): s is string => s !== null)
      .slice(0, 2);
    const category = OSM_CATEGORIES.includes(item.category as OsmCategory)
      ? (item.category as OsmCategory)
      : "other";
    seen.add(name.toLowerCase());
    specs.push(buildSectorSpec(name, queries, seeds, category));
  }
  return specs.slice(0, 5);
}

/**
 * Plan candidate sectors around the idea. Falls back to the fixed catalogue
 * (planned: false) on any failure — the run continues either way.
 */
export async function planSectors(
  ideaText: string,
  place: string,
  call: typeof callModel = callModel,
): Promise<{ sectors: SectorSpec[]; planned: boolean }> {
  try {
    const answer = await call({
      messages: [
        { role: "system", content: PLAN_SYSTEM },
        { role: "user", content: `Idea text: ${ideaText.slice(0, 4000)}\nPlace: ${place.slice(0, 120)}` },
      ],
    });
    const sectors = parsePlan(answer.text);
    if (sectors.length >= 3) return { sectors, planned: true };
  } catch {
    // fall through to the catalogue
  }
  return { sectors: [...SECTOR_CATALOGUE], planned: false };
}
