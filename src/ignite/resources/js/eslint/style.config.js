import { ignoredPaths, sourceFiles, typescriptParser } from "./base.js";

const config = [
  {
    ignores: ignoredPaths,
  },
  {
    ...typescriptParser,
    files: sourceFiles,
    rules: {
      "max-len": [
        "error",
        {
          code: 80,
          ignoreStrings: true,
          ignoreTemplateLiterals: true,
          ignoreRegExpLiterals: true,
          ignoreUrls: true,
        },
      ],
    },
  },
];

export default config;
