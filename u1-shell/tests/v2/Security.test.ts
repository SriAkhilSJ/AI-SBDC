import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { focusableIn, safeExternalUrl, trapTabKey } from "../../src/v2/focus";

const src = (rel: string): string => readFileSync(resolve(process.cwd(), rel), "utf8");

describe("CSP and XSS-safe frontend controls", () => {
  it("index.html declares a strict CSP and loads no third-party scripts/fonts/frames", () => {
    const html = src("index.html");
    expect(html).toContain('http-equiv="Content-Security-Policy"');
    expect(html).toContain("default-src 'self'");
    expect(html).toContain("script-src 'self'");
    expect(html).toContain("style-src 'self'");
    expect(html).toContain("object-src 'none'");
    expect(html).toContain("base-uri 'self'");
    expect(html).toContain("frame-ancestors 'none'");
    expect(html).toContain("form-action 'self'");
    expect(html).not.toMatch(/<script[^>]+src=["']https?:/i);
    expect(html).not.toMatch(/fonts\.googleapis|fonts\.gstatic|googletagmanager|google-analytics/i);
    expect(html).not.toMatch(/<iframe/i);
  });

  it("V2 frontend never uses HTML injection sinks or unsafe dynamic HTML", () => {
    const files = [
      "src/v2/ResearchDeskUI.tsx",
      "src/v2/V2Shell.tsx",
      "src/v2/V2Composer.tsx",
      "src/v2/V2Conversation.tsx",
      "src/v2/V2Dialogs.tsx",
      "src/v2/RunGateway.ts",
      "src/v2/SseClient.ts",
      "src/v2/HistoryIndex.ts",
      "src/v2/focus.ts",
    ];
    for (const f of files) {
      const text = src(f);
      expect(text).not.toContain("dangerouslySetInnerHTML");
      expect(text).not.toMatch(/\.innerHTML\s*=/);
      expect(text).not.toContain("document.write");
      expect(text).not.toMatch(/\beval\s*\(/);
      expect(text).not.toMatch(/new Function\s*\(/);
    }
  });

  it("safeExternalUrl allows only http(s) and blocks script/data schemes", () => {
    expect(safeExternalUrl("https://example.org/a")).toBe("https://example.org/a");
    expect(safeExternalUrl("http://example.org")).toBe("http://example.org/");
    expect(safeExternalUrl("javascript:alert(1)")).toBeNull();
    expect(safeExternalUrl("data:text/html,<script>alert(1)</script>")).toBeNull();
    expect(safeExternalUrl("vbscript:msgbox(1)")).toBeNull();
    expect(safeExternalUrl("not a url")).toBeNull();
  });

  it("components/evidence links render only sanitized URLs and never raw Authorization values", () => {
    const conversation = src("src/v2/V2Conversation.tsx");
    expect(conversation).toContain("safeExternalUrl(");
    expect(conversation).toContain('rel="noopener noreferrer"');
    const gateway = src("src/v2/RunGateway.ts");
    // Capability is attached in exactly one place: Authorization Bearer.
    expect(gateway).toMatch(/Authorization:\s*`Bearer \$\{capability\}`/);
    expect(gateway).not.toMatch(/[?&](run_id|capability|token)=/);
    const sse = src("src/v2/SseClient.ts");
    expect(sse).toContain("Authorization: `Bearer ${opts.capability}`");
    expect(sse).not.toContain("?capability=");
    expect(sse).not.toContain("run_id=${");
  });
});

describe("focus trap utilities", () => {
  it("focusableIn skips disabled/hidden controls and trapTabKey wraps at ends", () => {
    const container = document.createElement("div");
    container.innerHTML =
      '<button id="a">A</button><button id="b" disabled>B</button><input id="c" /><button id="d">D</button>';
    document.body.appendChild(container);
    const items = focusableIn(container);
    expect(items.map((e) => e.id)).toEqual(["a", "c", "d"]);
    const first = container.querySelector<HTMLElement>("#a")!;
    const last = container.querySelector<HTMLElement>("#d")!;
    last.focus();
    const forward = new KeyboardEvent("keydown", { key: "Tab", cancelable: true });
    expect(trapTabKey(forward, container)).toBe(true);
    expect(forward.defaultPrevented).toBe(true);
    expect(document.activeElement).toBe(first);
    const backward = new KeyboardEvent("keydown", { key: "Tab", shiftKey: true, cancelable: true });
    expect(trapTabKey(backward, container)).toBe(true);
    expect(document.activeElement).toBe(last);
    const otherKey = new KeyboardEvent("keydown", { key: "Escape" });
    expect(trapTabKey(otherKey, container)).toBe(false);
    container.remove();
  });

  it("trapTabKey handles empty containers safely", () => {
    const empty = document.createElement("div");
    const ev = new KeyboardEvent("keydown", { key: "Tab", cancelable: true });
    expect(trapTabKey(ev, empty)).toBe(true);
    expect(ev.defaultPrevented).toBe(true);
  });
});
