import { describe, expect, it } from "vitest";
import { resolvePlace } from "../src/lib/PlaceResolver";

describe("PlaceResolver (place-from-input, never assumed)", () => {
  it("extracts an explicit place from 'in <place>'", () => {
    expect(resolvePlace("I want to start a tiffin service in Indiranagar")).toEqual({
      kind: "place",
      place: "Indiranagar",
    });
  });

  it("extracts a multi-word place after 'near'", () => {
    const r = resolvePlace("coffee shop near Koramangala 5th Block");
    expect(r.kind).toBe("place");
    if (r.kind === "place") expect(r.place).toContain("Koramangala");
  });

  it("asks when no place is specified (never defaults)", () => {
    expect(resolvePlace("how do I start a small business?")).toEqual({ kind: "ask" });
  });

  it("asks on whitespace-only or empty input", () => {
    expect(resolvePlace("   ")).toEqual({ kind: "ask" });
    expect(resolvePlace("")).toEqual({ kind: "ask" });
  });

  it("does not treat generic nouns as places", () => {
    expect(resolvePlace("a business in the market")).toEqual({ kind: "ask" });
  });
});
