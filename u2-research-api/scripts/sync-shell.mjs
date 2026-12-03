/**
 * Build-time sync of the u1 shell into this app's static surface (Q4 A, one
 * Vercel project, same-origin): copies u1-shell/dist into public/shell, which
 * the catch-all route serves at the root origin. Missing dist is a warning in
 * dev (API-only), a hard error on CI (the pipeline builds u1 first).
 */
import { cpSync, existsSync, mkdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, "..");
const dist = path.join(root, "..", "u1-shell", "dist");
const target = path.join(root, "public", "shell");

if (existsSync(dist)) {
  mkdirSync(path.dirname(target), { recursive: true });
  cpSync(dist, target, { recursive: true });
  console.log(`sync-shell: copied u1-shell/dist -> public/shell`);
} else if (process.env.CI) {
  console.error("sync-shell: u1-shell/dist missing on CI — build u1 first (cicd-pipeline stage 5).");
  process.exit(1);
} else {
  console.warn("sync-shell: u1-shell/dist missing — serving API only (build u1 to include the shell).");
}
