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
};

export default nextConfig;
