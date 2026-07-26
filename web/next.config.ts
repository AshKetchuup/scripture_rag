import type { NextConfig } from "next";

const backend = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // Emits .next/standalone with a self-contained server.js and only the node_modules
  // it actually imports — the difference between a ~250 MB and a ~1.5 GB container.
  output: "standalone",
  // Next gzips proxied responses, which buffers `text/event-stream` into a single
  // chunk — the chat then jumps straight to the finished answer. It ignores the
  // endpoint's `X-Accel-Buffering: no`, and compression cannot be disabled per
  // route, so it goes off entirely. Nothing here is large enough to miss it.
  compress: false,
  async rewrites() {
    // Same-origin `/api/*` -> FastAPI, so the browser needs no backend origin.
    return [{ source: "/api/:path*", destination: `${backend}/:path*` }];
  },
};

export default nextConfig;
