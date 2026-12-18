// Focus-trap helpers for modal dialogs and the mobile history drawer.
export const FOCUSABLE_SELECTOR = [
  "a[href]",
  "button:not([disabled])",
  "textarea:not([disabled])",
  "input:not([disabled])",
  "select:not([disabled])",
  "[tabindex]:not([tabindex='-1'])",
].join(",");

export function focusableIn(container: HTMLElement | null): HTMLElement[] {
  if (!container) return [];
  return Array.from(container.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)).filter(
    (el) => !el.hasAttribute("hidden") && el.getAttribute("aria-hidden") !== "true",
  );
}

/** Keep Tab/Shift+Tab inside the container; returns true when handled. */
export function trapTabKey(
  event: KeyboardEvent | React.KeyboardEvent,
  container: HTMLElement | null,
): boolean {
  if (event.key !== "Tab") return false;
  const items = focusableIn(container);
  if (items.length === 0) {
    event.preventDefault();
    return true;
  }
  const first = items[0];
  const last = items[items.length - 1];
  const active = typeof document !== "undefined" ? (document.activeElement as HTMLElement | null) : null;
  const inside = !!active && !!container && container.contains(active);
  if (event.shiftKey) {
    if (!inside || active === first) {
      event.preventDefault();
      last.focus();
      return true;
    }
  } else if (!inside || active === last) {
    event.preventDefault();
    first.focus();
    return true;
  }
  return false;
}

/** Only allow safe http(s) URLs in clickable anchors (blocks javascript:/data:). */
export function safeExternalUrl(value: string): string | null {
  try {
    const url = new URL(value);
    if (url.protocol === "http:" || url.protocol === "https:") return url.toString();
    return null;
  } catch {
    return null;
  }
}
