// PlaceResolver: place comes from the user's input text when specified —
// never assumed, never defaulted server-side (product rule / US1.2).

export type PlaceResolution = { kind: "place"; place: string } | { kind: "ask" };

const PLACE_PATTERNS: RegExp[] = [
  /\b(?:in|near|around|for)\s+([A-Za-z][A-Za-z\u00C0-\u024F'’.\- ]{1,40}?)(?=\s*[.!?]|$)/i,
  /\b(?:in|near|around)\s+([A-Za-z][A-Za-z\u00C0-\u024F'’.\- ]{1,40})/i,
];

/** Common noise words that must not be mistaken for a locality. */
const STOP = new Set([
  "the",
  "a",
  "an",
  "my",
  "your",
  "this",
  "that",
  "india",
  "business",
  "area",
  "market",
]);

export function resolvePlace(text: string): PlaceResolution {
  for (const pattern of PLACE_PATTERNS) {
    const match = text.match(pattern);
    if (match?.[1]) {
      const candidate = match[1].trim().replace(/\s+/g, " ");
      const firstWord = candidate.split(" ")[0]?.toLowerCase() ?? "";
      if (candidate.length >= 2 && !STOP.has(firstWord)) {
        return { kind: "place", place: titleCase(candidate) };
      }
    }
  }
  return { kind: "ask" };
}

function titleCase(value: string): string {
  return value
    .split(" ")
    .map((w) => (w.length > 0 ? w[0].toUpperCase() + w.slice(1) : w))
    .join(" ");
}
