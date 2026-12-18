import type { NextConfig } from "next";

import { securityHeaders } from "./src/lib/security-headers";

const DEFAULT_API_URL = "http://127.0.0.1:8000";
const configuredApiUrl = process.env.NEXT_PUBLIC_API_URL?.trim() ?? "";

const nextConfig: NextConfig = {
  headers: () =>
    Promise.resolve([
      {
        source: "/:path*",
        headers: securityHeaders({
          apiUrl:
            configuredApiUrl.length > 0 ? configuredApiUrl : DEFAULT_API_URL,
          production: process.env.NODE_ENV === "production",
        }),
      },
    ]),
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
