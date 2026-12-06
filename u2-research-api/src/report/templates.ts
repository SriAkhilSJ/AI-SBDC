/**
 * Curated benchmark templates (re-baseline R2, FR6/FR7): the unit-economics
 * bands and regulatory checklist per catalogue sector. These are STATIC
 * CURATED DATA (India MSME ranges / authorities) — the language model never
 * produces these values (AC6.1.2). Every band carries the honesty note.
 */
import type { ChartSeries, EconomicsBand, RegulationItem } from "@/lib/schemas";

export const BENCHMARK_NOTE = "Curated benchmark ranges (India MSME) — verify locally before planning.";

const COMMON_REGULATION: RegulationItem[] = [
  {
    name: "Udyam MSME registration",
    authority: "Ministry of MSME, Government of India",
    note: "Free online registration; unlocks scheme benefits and priority lending.",
  },
  {
    name: "GST registration",
    authority: "CBIC, Government of India",
    note: "Required above the turnover threshold; voluntary registration helps B2B sales.",
  },
  {
    name: "Trade licence / shop & establishment registration",
    authority: "Local municipal body",
    note: "Municipal corporation or panchayat of the place of business.",
  },
];

export const ECONOMICS_BY_SECTOR: Record<string, EconomicsBand> = {
  "Home-style food service": {
    capex: "INR 1.5-5 lakh (cloud kitchen / tiffin setup)",
    monthlyCost: "INR 80k-2.5 lakh",
    margin: "15-30% gross on orders",
    breakEven: "8-18 months at 40-80 orders per day",
    note: BENCHMARK_NOTE,
    costStructure: [
      { label: "Raw materials", pct: 42 },
      { label: "Labour", pct: 22 },
      { label: "Rent & utilities", pct: 16 },
      { label: "Packaging & delivery", pct: 12 },
      { label: "Other", pct: 8 },
    ],
  },
  "Craft beverage & micro-brewery": {
    capex: "INR 25-60 lakh (micro-brewery setup)",
    monthlyCost: "INR 3-8 lakh",
    margin: "25-40% gross on tap sales",
    breakEven: "24-48 months",
    note: BENCHMARK_NOTE,
    costStructure: [
      { label: "Raw materials", pct: 30 },
      { label: "Labour", pct: 20 },
      { label: "Rent", pct: 18 },
      { label: "Licences & compliance", pct: 12 },
      { label: "Utilities", pct: 12 },
      { label: "Other", pct: 8 },
    ],
  },
  "Metal fabrication & welding": {
    capex: "INR 3-12 lakh (workshop + machines)",
    monthlyCost: "INR 1-3 lakh",
    margin: "20-35% gross on job work",
    breakEven: "12-24 months",
    note: BENCHMARK_NOTE,
    costStructure: [
      { label: "Steel & consumables", pct: 45 },
      { label: "Labour", pct: 24 },
      { label: "Rent & power", pct: 16 },
      { label: "Transport", pct: 8 },
      { label: "Other", pct: 7 },
    ],
  },
  "Organic farming & fresh produce": {
    capex: "INR 1-4 lakh per acre per season",
    monthlyCost: "INR 40k-1.2 lakh",
    margin: "15-30% on direct sales",
    breakEven: "2-4 seasons",
    note: BENCHMARK_NOTE,
    costStructure: [
      { label: "Seeds & inputs", pct: 28 },
      { label: "Labour", pct: 30 },
      { label: "Irrigation & power", pct: 14 },
      { label: "Transport", pct: 12 },
      { label: "Certification", pct: 8 },
      { label: "Other", pct: 8 },
    ],
  },
  "EV two-wheeler sales & service": {
    capex: "INR 8-20 lakh (showroom + workshop)",
    monthlyCost: "INR 1.5-4 lakh",
    margin: "8-18% on sales; 30-50% on service",
    breakEven: "18-36 months",
    note: BENCHMARK_NOTE,
    costStructure: [
      { label: "Inventory", pct: 45 },
      { label: "Rent", pct: 16 },
      { label: "Staff", pct: 18 },
      { label: "Service parts", pct: 12 },
      { label: "Other", pct: 9 },
    ],
  },
};

export const REGULATION_BY_SECTOR: Record<string, RegulationItem[]> = {
  "Home-style food service": [
    { name: "FSSAI food licence", authority: "Food Safety and Standards Authority of India", note: "Basic registration for small operators; state licence above turnover thresholds." },
    ...COMMON_REGULATION,
  ],
  "Craft beverage & micro-brewery": [
    { name: "State excise licence (brewing & sale)", authority: "State Excise Department" },
    { name: "FSSAI food licence", authority: "Food Safety and Standards Authority of India" },
    { name: "Consent to operate (pollution)", authority: "State Pollution Control Board" },
    ...COMMON_REGULATION,
  ],
  "Metal fabrication & welding": [
    { name: "Consent to operate (pollution)", authority: "State Pollution Control Board", note: "Needed for workshops with welding/fumes per state norms." },
    { name: "Factory licence (10+ workers with power)", authority: "Chief Inspector of Factories, State Labour Department" },
    ...COMMON_REGULATION,
  ],
  "Organic farming & fresh produce": [
    { name: "FSSAI licence (if processing/packaging food)", authority: "Food Safety and Standards Authority of India" },
    { name: "Organic certification (optional: NPOP/NOP)", authority: "APEDA / accredited certification body" },
    ...COMMON_REGULATION,
  ],
  "EV two-wheeler sales & service": [
    { name: "Dealer documentation for BIS-compliant e-2W", authority: "Bureau of Indian Standards", note: "Sell only homologated models with valid type-approval." },
    { name: "Battery/e-waste handling registration", authority: "State Pollution Control Board" },
    ...COMMON_REGULATION,
  ],
};

const GENERIC_ECONOMICS: EconomicsBand = {
  capex: "INR 2-10 lakh (small service/trading start)",
  monthlyCost: "INR 60k-2 lakh",
  margin: "15-30% gross",
  breakEven: "12-24 months",
  note: BENCHMARK_NOTE,
  costStructure: [
    { label: "Core inputs/inventory", pct: 40 },
    { label: "Labour", pct: 25 },
    { label: "Rent & utilities", pct: 20 },
    { label: "Other", pct: 15 },
  ],
};

/** Template lookup with a safe generic fallback (never throws). */
export function resolveTemplates(sector: string): {
  economics: EconomicsBand;
  regulation: RegulationItem[];
} {
  return {
    economics: ECONOMICS_BY_SECTOR[sector] ?? GENERIC_ECONOMICS,
    regulation: REGULATION_BY_SECTOR[sector] ?? COMMON_REGULATION,
  };
}

/**
 * Chart 2 — the chosen sector's cost structure, straight from the template
 * (curated data, not model output).
 */
/**
 * Advisor baseline checklist (ReMVP) — curated, like the economics templates:
 * universal truths for an Indian MSME in `place`, used ONLY when the model
 * does not write its own idea-specific steps. The model's checklist wins
 * whenever present; this guarantees the "Your next steps" card always exists.
 */
export function advisorSteps(place: string): string[] {
  return [
    `Talk to 10 target customers in ${place} about their needs, current alternatives and price points.`,
    `Register on Udyam (MSME) — free, online, and it unlocks scheme benefits and priority lending.`,
    "Get the licences in the regulatory checklist above before your first sale.",
    "Run a small price test of your core offer with 20 real buyers before committing to inventory.",
    "List where your customers already look — one online channel plus one local partner — and track repeat orders weekly.",
  ];
}

export function costStructureChart(sector: string): ChartSeries {
  const { economics } = resolveTemplates(sector);
  return {
    id: "chart-cost",
    title: `Typical cost structure — ${sector} (share of monthly cost)`,
    kind: "bar",
    unit: "%",
    series: economics.costStructure.map((b) => ({ label: b.label, value: b.pct })),
  };
}
