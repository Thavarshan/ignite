import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import path from "node:path";
import { defineConfig, loadEnv } from "vite";

import { securityHeaders } from "./src/ignite/resources/js/lib/security-headers.ts";

const DEFAULT_API_URL = "http://127.0.0.1:8000";

function responseHeaders(
  apiUrl: string,
  production: boolean,
): Record<string, string> {
  return Object.fromEntries(
    securityHeaders({ apiUrl, production }).map(({ key, value }) => [
      key,
      value,
    ]),
  );
}

export default defineConfig(({ mode }) => {
  const env: Record<string, string | undefined> = loadEnv(
    mode,
    import.meta.dirname,
    "VITE_",
  );
  const configuredApiUrl = (
    process.env.VITE_API_URL ??
    env.VITE_API_URL ??
    ""
  ).trim();
  const apiUrl = configuredApiUrl || DEFAULT_API_URL;
  const production = mode === "production";
  const headers = responseHeaders(apiUrl, production);

  return {
    root: path.resolve(import.meta.dirname, "src/ignite/resources/js"),
    envDir: import.meta.dirname,
    plugins: [react(), tailwindcss()],
    resolve: {
      alias: {
        "@": path.resolve(import.meta.dirname, "src/ignite/resources/js"),
      },
    },
    server: {
      port: 3000,
      strictPort: true,
      headers,
    },
    preview: {
      port: 3000,
      strictPort: true,
      headers,
    },
    build: {
      outDir: path.resolve(import.meta.dirname, "public"),
      emptyOutDir: true,
    },
  };
});
