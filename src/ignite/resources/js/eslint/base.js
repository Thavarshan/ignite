import tseslint from "typescript-eslint";

export const sourceFiles = ["**/*.{ts,tsx,mjs}"];

export const ignoredPaths = [
  ".venv/**",
  "site/**",
  "public/**",
  "dist/**",
  "build/**",
  "node_modules/**",
  "coverage/**",
  "playwright-report/**",
  "test-results/**",
];

export const typescriptParser = {
  files: sourceFiles,
  linterOptions: { reportUnusedDisableDirectives: "off" },
  plugins: { "@typescript-eslint": tseslint.plugin },
  languageOptions: {
    parser: tseslint.parser,
    parserOptions: {
      ecmaFeatures: { jsx: true },
    },
  },
};
