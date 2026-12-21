import security from "eslint-plugin-security";
import { ignoredPaths, typescriptParser } from "./base.js";

const failOnWarnings = Object.fromEntries(
  Object.keys(security.configs.recommended.rules).map((rule) => [
    rule,
    "error",
  ]),
);

const config = [
  {
    ignores: [...ignoredPaths, "src/ignite/resources/js/tests/**"],
  },
  {
    ...typescriptParser,
    files: ["src/ignite/resources/js/**/*.{ts,tsx}"],
    plugins: {
      ...typescriptParser.plugins,
      security: security.configs.recommended.plugins.security,
    },
    rules: failOnWarnings,
  },
];

export default config;
