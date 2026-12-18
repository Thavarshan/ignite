import security from "eslint-plugin-security";
import { typescriptParser } from "./base.mjs";

const failOnWarnings = Object.fromEntries(
  Object.keys(security.configs.recommended.rules).map((rule) => [
    rule,
    "error",
  ]),
);

const config = [
  {
    ignores: [
      ".next/**",
      "out/**",
      "build/**",
      "node_modules/**",
      "coverage/**",
      "playwright-report/**",
      "test-results/**",
    ],
  },
  {
    ...typescriptParser,
    files: ["src/**/*.{ts,tsx}"],
    plugins: {
      ...typescriptParser.plugins,
      security: security.configs.recommended.plugins.security,
    },
    rules: failOnWarnings,
  },
];

export default config;
