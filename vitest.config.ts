import react from "@vitejs/plugin-react";
import path from "node:path";
import { defineConfig } from "vitest/config";

const webRoot = path.resolve(import.meta.dirname, "src/ignite/resources/js");

const shared = {
  environment: "jsdom",
  setupFiles: [path.join(webRoot, "tests/support/setup.ts")],
  env: { VITE_API_URL: "http://api.test" },
};

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { "@": webRoot },
  },
  test: {
    projects: [
      {
        extends: true,
        test: {
          ...shared,
          name: "unit",
          include: ["src/ignite/resources/js/tests/unit/**/*.test.{ts,tsx}"],
        },
      },
      {
        extends: true,
        test: {
          ...shared,
          name: "integration",
          include: [
            "src/ignite/resources/js/tests/integration/**/*.test.{ts,tsx}",
          ],
        },
      },
    ],
    coverage: {
      provider: "v8",
      include: ["src/ignite/resources/js/**/*.{ts,tsx}"],
      exclude: [
        "src/ignite/resources/js/tests/**",
        "src/ignite/resources/js/main.tsx",
      ],
      reporter: ["text", "html", "lcov"],
      reportsDirectory: "coverage/frontend",
      thresholds: {
        lines: 95,
        functions: 95,
        branches: 95,
        statements: 95,
      },
    },
  },
});
