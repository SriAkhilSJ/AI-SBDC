// MarkdownSection (Q1 A): markdown render → DOMPurify allowlist → single
// sanctioned innerHTML use — only on sanitized output (NFR3.2).
import { useMemo } from "react";
import { marked } from "marked";
import DOMPurify from "dompurify";

const ALLOWED_TAGS = [
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
  "p",
  "br",
  "strong",
  "em",
  "u",
  "s",
  "code",
  "pre",
  "ul",
  "ol",
  "li",
  "a",
  "blockquote",
  "hr",
];

let hooksInstalled = false;
function ensureHooks(): void {
  if (hooksInstalled) return;
  hooksInstalled = true;
  DOMPurify.addHook("afterSanitizeAttributes", (node) => {
    if (node.tagName === "A") {
      const href = node.getAttribute("href") ?? "";
      if (/^(https?:|mailto:)/i.test(href)) {
        node.setAttribute("rel", "noopener noreferrer");
        node.setAttribute("target", "_blank");
      } else {
        node.removeAttribute("href");
        node.removeAttribute("target");
      }
    }
  });
}

export function sanitizeMarkdown(source: string): string {
  ensureHooks();
  const raw = marked.parse(source, { async: false }) as string;
  return DOMPurify.sanitize(raw, {
    ALLOWED_TAGS,
    ALLOWED_ATTR: ["href"],
    ALLOW_DATA_ATTR: false,
  });
}

export function MarkdownSection({ content }: { content: string }): React.ReactElement {
  const html = useMemo(() => sanitizeMarkdown(content), [content]);
  // The ONE sanctioned innerHTML: output of DOMPurify only (NFR3.2).
  return <div className="md" dangerouslySetInnerHTML={{ __html: html }} />;
}
