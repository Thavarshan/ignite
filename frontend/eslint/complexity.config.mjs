import { sourceFiles, typescriptParser } from "./base.mjs";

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
    files: sourceFiles,
    rules: {
      complexity: ["error", 10],
      "max-depth": ["error", 4],
    },
  },
];

export default config;
