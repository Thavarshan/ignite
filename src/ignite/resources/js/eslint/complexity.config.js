import { ignoredPaths, sourceFiles, typescriptParser } from "./base.js";

const config = [
  {
    ignores: ignoredPaths,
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
