/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // The static u1 shell is synced into public/shell at prebuild (scripts/sync-shell.mjs)
  // and served by the catch-all route at the root origin — same-origin contract, one deploy.
  poweredByHeader: false,
};

export default nextConfig;
