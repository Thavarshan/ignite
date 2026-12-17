import tseslint from "typescript-eslint";

export const sourceFiles = ["**/*.{ts,tsx,mjs}"];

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
