import { defineConfig } from "vitest/config";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  resolve: {
    alias: {
      "@": path.join(root, "src"),
    },
  },
  esbuild: {
    jsx: "automatic",
  },
  test: {
    environment: "node",
    include: ["tests/**/*.spec.ts", "tests/**/*.spec.tsx"],
    // Never hit the network in tests: ModelGateway/FeedClient fetch is stubbed per suite.
    setupFiles: ["tests/setup.ts"],
    coverage: {
      include: ["src/**"],
      thresholds: {
        lines: 80,
      },
    },
  },
});
