// Theme resolution (FR12 / NFR6 / design-system-mapping):
// saved preference -> system prefers-color-scheme -> dark fallback.
export const THEME_KEY = "sbdc.theme";
export type Theme = "light" | "dark";

function safeStored(): string | null {
  try {
    return window.localStorage.getItem(THEME_KEY);
  } catch {
    return null;
  }
}

function systemTheme(): Theme | null {
  try {
    if (typeof window.matchMedia !== "function") return null;
    const mq = window.matchMedia("(prefers-color-scheme: light)");
    if (mq && mq.matches) return "light";
    const dark = window.matchMedia("(prefers-color-scheme: dark)");
    if (dark && dark.matches) return "dark";
    return null;
  } catch {
    return null;
  }
}

export function resolveTheme(stored: string | null = safeStored()): Theme {
  if (stored === "light" || stored === "dark") return stored;
  return systemTheme() ?? "dark";
}

export function applyTheme(theme: Theme, root: HTMLElement = document.documentElement): void {
  root.setAttribute("data-theme", theme);
}

export function saveTheme(theme: Theme): void {
  try {
    window.localStorage.setItem(THEME_KEY, theme);
  } catch {
    /* storage unavailable: in-memory toggle still applies */
  }
}

export function themeToggleLabel(current: Theme): string {
  return current === "dark" ? "Switch to light theme" : "Switch to dark theme";
}

/** Apply resolved theme before paint; watch system changes when no saved pref. */
export function initTheme(): () => void {
  let current = resolveTheme();
  applyTheme(current);
  const cleanups: Array<() => void> = [];
  try {
    if (typeof window.matchMedia === "function") {
      const mq = window.matchMedia("(prefers-color-scheme: light)");
      const onChange = (): void => {
        if (safeStored() !== "light" && safeStored() !== "dark") {
          current = resolveTheme();
          applyTheme(current);
        }
      };
      if (typeof mq?.addEventListener === "function") {
        mq.addEventListener("change", onChange);
        cleanups.push(() => mq.removeEventListener("change", onChange));
      }
    }
  } catch {
    /* ignore */
  }
  return () => cleanups.forEach((fn) => fn());
}
