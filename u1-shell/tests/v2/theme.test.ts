import { beforeEach, describe, expect, it, vi } from "vitest";
import { THEME_KEY, applyTheme, initTheme, resolveTheme, saveTheme, themeToggleLabel } from "../../src/v2/theme";

beforeEach(() => {
  window.localStorage.clear();
  document.documentElement.removeAttribute("data-theme");
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("theme resolution and persistence", () => {
  it("prefers saved preference over system", () => {
    window.localStorage.setItem(THEME_KEY, "light");
    const mq = vi.fn().mockReturnValue({ matches: true, addEventListener: vi.fn(), removeEventListener: vi.fn() });
    vi.stubGlobal("matchMedia", mq);
    expect(resolveTheme()).toBe("light");
    window.localStorage.setItem(THEME_KEY, "dark");
    mq.mockReturnValue({ matches: true, addEventListener: vi.fn(), removeEventListener: vi.fn() });
    expect(resolveTheme()).toBe("dark");
  });

  it("uses system preference when no saved value exists", () => {
    vi.stubGlobal(
      "matchMedia",
      vi.fn((q: string) => ({ matches: q.includes("light"), addEventListener: vi.fn(), removeEventListener: vi.fn() })),
    );
    expect(resolveTheme()).toBe("light");
    vi.stubGlobal(
      "matchMedia",
      vi.fn((q: string) => ({ matches: q.includes("dark"), addEventListener: vi.fn(), removeEventListener: vi.fn() })),
    );
    expect(resolveTheme()).toBe("dark");
  });

  it("falls back to dark when neither saved nor system preference exists", () => {
    vi.stubGlobal("matchMedia", undefined);
    expect(resolveTheme()).toBe("dark");
    vi.stubGlobal("matchMedia", vi.fn(() => ({ matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn() })));
    expect(resolveTheme()).toBe("dark");
  });

  it("applies data-theme, persists on save, and label reflects current theme", () => {
    applyTheme("dark");
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    expect(themeToggleLabel("dark")).toBe("Switch to light theme");
    expect(themeToggleLabel("light")).toBe("Switch to dark theme");
    saveTheme("light");
    expect(window.localStorage.getItem(THEME_KEY)).toBe("light");
    expect(resolveTheme()).toBe("light");
    applyTheme("light");
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");
  });

  it("initTheme applies theme and reacts to system change only without saved preference", () => {
    const listeners: Array<() => void> = [];
    const mq = {
      matches: false,
      addEventListener: (_: string, fn: () => void) => {
        listeners.push(fn);
      },
      removeEventListener: vi.fn(),
    };
    vi.stubGlobal(
      "matchMedia",
      vi.fn((q: string) => ({ ...mq, matches: q.includes("light") ? mq.matches : false })),
    );
    const cleanup = initTheme();
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    mq.matches = true;
    listeners[0]?.();
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");
    window.localStorage.setItem(THEME_KEY, "dark");
    mq.matches = true;
    listeners[0]?.();
    expect(document.documentElement.getAttribute("data-theme")).toBe("light"); // saved pref wins; listener does not override
    cleanup();
  });

  it("storage failures do not throw", () => {
    const spy = vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("denied");
    });
    expect(resolveTheme()).toBe("dark");
    saveTheme("light");
    spy.mockRestore();
  });
});
