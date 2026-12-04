/**
 * BDD regression scenario — Build-and-Test loop-back 1 (SHELL-HOST):
 * production `next start` must serve u1's synced shell from `<cwd>/public/shell`
 * (never from the compiled module directory), with the
 * infrastructure-specification cache rules and SPA fallback. Deterministic on
 * CI (where `public/shell` is not committed) and locally (after sync).
 */
import { afterEach, describe, expect, it } from "vitest";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { GET, findShellRoot, shellResponse } from "../app/[[...path]]/route";

const temps: string[] = [];

function tempShell(): string {
  const dir = mkdtempSync(path.join(tmpdir(), "shell-host-"));
  temps.push(dir);
  mkdirSync(path.join(dir, "public", "shell", "assets"), { recursive: true });
  writeFileSync(path.join(dir, "public", "shell", "index.html"), "<!doctype html><title>shell</title>");
  writeFileSync(path.join(dir, "public", "shell", "assets", "index-abcdefgh12.js"), "console.log(1)");
  return dir;
}

afterEach(() => {
  while (temps.length) rmSync(temps.pop() as string, { recursive: true, force: true });
});

describe("shell hosting (loop-back 1 regression — SHELL-HOST)", () => {
  it("finds the shell at <cwd>/public/shell and returns null when absent (production-safe root)", () => {
    const dir = tempShell();
    expect(findShellRoot(dir)).toBe(path.join(dir, "public", "shell"));
    const empty = mkdtempSync(path.join(tmpdir(), "shell-empty-"));
    temps.push(empty);
    expect(findShellRoot(empty)).toBeNull();
  });

  it("serves hashed assets as immutable and HTML as no-cache (infrastructure-specification cache rules)", async () => {
    const dir = tempShell();
    const root = findShellRoot(dir) as string;
    const asset = shellResponse(root, "assets/index-abcdefgh12.js") as Response;
    expect(await asset.text()).toBe("console.log(1)");
    expect(asset.headers.get("cache-control")).toBe("public, max-age=31536000, immutable");
    const html = shellResponse(root, "") as Response;
    expect(html.headers.get("cache-control")).toBe("no-cache");
    expect(html.headers.get("content-type")).toBe("text/html; charset=utf-8");
    // Consume the body: shellResponse streams from disk, and an unread body's
    // async open would land after afterEach deletes the tmpdir (uncaught ENOENT).
    expect(await html.text()).toContain("<title>shell</title>");
  });

  it("falls back to index.html for unknown paths (SPA behaviour)", async () => {
    const dir = tempShell();
    const res = shellResponse(findShellRoot(dir) as string, "no/such/page") as Response;
    expect(await res.text()).toContain("<title>shell</title>");
  });

  it("GET / serves the synced shell when present at cwd, else the fallback notice (deterministic both ways)", async () => {
    const res = await GET(new Request("http://test/"), { params: Promise.resolve({ path: [] }) });
    const body = await res.text();
    if (findShellRoot() !== null) {
      expect(body).toContain("<!doctype html>");
      expect(res.headers.get("cache-control")).toBe("no-cache");
    } else {
      expect(body).toContain("The shell is served here once u1-shell is built and synced");
    }
  });
});
