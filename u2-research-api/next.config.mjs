/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // The static u1 shell is synced into public/shell at prebuild (scripts/sync-shell.mjs)
  // and served by the catch-all route at the root origin — same-origin contract, one deploy.
  poweredByHeader: false,
  // The root catch-all reads public/shell with dynamic fs calls, so the file
  // tracer can't see them: without an explicit include the Vercel lambda ships
  // without the shell and serves the API-only notice (live-smoke loop-back).
  outputFileTracingIncludes: {
    "/[[...path]]": ["./public/shell/**/*"],
    "/": ["./public/shell/**/*"],
  },
  // @react-pdf/renderer loads pdfkit's standard-font AFM files from its package
  // directory at render time; bundling pdfkit breaks that lookup. Keep the
  // renderer stack external so it resolves from traced node_modules (live
  // smoke loop-back: "Cannot load the standard font Helvetica...").
  serverExternalPackages: ["@react-pdf/renderer", "pdfkit"],
};

export default nextConfig;
