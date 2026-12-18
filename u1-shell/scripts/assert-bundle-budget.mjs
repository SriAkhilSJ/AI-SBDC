// BundleBudget (NFR1.2): initial JS/CSS referenced from index.html must stay <= 150 KB gzip.
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

const BUDGET = 150 * 1024;
const dist = fileURLToPath(new URL("../dist/", import.meta.url));
const html = readFileSync(join(dist, "index.html"), "utf8");

// Entry assets: module scripts and stylesheets referenced by index.html.
const refs = [...html.matchAll(/(?:src|href)="\/(assets\/[^"]+)"/g)].map((m) => m[1]);
if (refs.length === 0) {
  console.error("BundleBudget: no /assets/ references found in dist/index.html");
  process.exit(1);
}

let total = 0;
for (const ref of refs) {
  const file = join(dist, ref);
  const gz = gzipSync(readFileSync(file)).length;
  total += gz;
  console.log(`BundleBudget: ${ref} ${gz} bytes gzip`);
}

// Safety: if the entry graph ever misses dynamically-imported chunks, account for all assets too.
const assetsDir = join(dist, "assets");
for (const name of readdirSync(assetsDir)) {
  const p = join(assetsDir, name);
  if (!statSync(p).isFile()) continue;
  if (refs.includes(`assets/${name}`)) continue;
  // Count only JS/CSS beyond the entry as additional budget usage (code-split safety margin).
  if (/\.(js|css)$/.test(name)) {
    const gz = gzipSync(readFileSync(p)).length;
    total += gz;
    console.log(`BundleBudget: assets/${name} (split) ${gz} bytes gzip`);
  }
}

console.log(`BundleBudget: total ${total} bytes gzip (budget ${BUDGET})`);
if (total > BUDGET) {
  console.error(`BundleBudget FAILED: ${total} > ${BUDGET}`);
  process.exit(1);
}
console.log("BundleBudget: OK");
