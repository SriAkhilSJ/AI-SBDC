import { describe, expect, it } from "vitest";
import { render } from "@testing-library/react";
import { MarkdownSection, sanitizeMarkdown } from "../src/components/MarkdownSection";

describe("MarkdownSection (NFR3.2 XSS corpus)", () => {
  const xssFixtures: Array<[string, string]> = [
    ["script tag", "<script>window.__pwned = true</script>"],
    ["img onerror", '<img src=x onerror="window.__pwned = true">'],
    ["javascript link", "[click](javascript:window.__pwned=true)"],
    ["iframe", '<iframe src="https://evil.example"></iframe>'],
    ["inline style handler", '<p onclick="window.__pwned=true">hi</p>'],
    ["svg onload", '<svg onload="window.__pwned=true"></svg>'],
    [
      "mutation xss",
      "<svg><style><img src=x onerror=window.__pwned=true></style></svg>",
    ],
  ];

  it.each(xssFixtures)("renders inert: %s", (_name, payload) => {
    const html = sanitizeMarkdown(payload);
    expect(html).not.toContain("<script");
    expect(html).not.toContain("onerror");
    expect(html).not.toContain("onclick");
    expect(html).not.toContain("onload");
    expect(html).not.toContain("<iframe");
    expect(html).not.toContain("<svg");
    expect(html).not.toContain("javascript:");
    const { container } = render(<MarkdownSection content={payload} />);
    expect((window as unknown as { __pwned?: boolean }).__pwned).toBeUndefined();
    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("iframe")).toBeNull();
  });

  it("renders allowlist markdown: bold, lists, code", () => {
    const html = sanitizeMarkdown("**bold** and `code`\n\n- one\n- two");
    expect(html).toContain("<strong>bold</strong>");
    expect(html).toContain("<code>code</code>");
    expect(html).toContain("<li>one</li>");
    expect(html).toContain("<li>two</li>");
  });

  it("hardens links with rel/noopener and target _blank", () => {
    const html = sanitizeMarkdown("[docs](https://example.com/page)");
    expect(html).toContain('href="https://example.com/page"');
    expect(html).toContain('rel="noopener noreferrer"');
    expect(html).toContain('target="_blank"');
  });

  it("strips images entirely", () => {
    const html = sanitizeMarkdown('![alt](https://example.com/x.png)');
    expect(html).not.toContain("<img");
    expect(html).not.toContain("example.com/x.png");
  });

  it("removes dangerous hrefs but keeps the link text", () => {
    const html = sanitizeMarkdown('[bad](javascript:alert(1))');
    expect(html).not.toContain("javascript:");
    expect(html).toContain("bad");
  });
});
