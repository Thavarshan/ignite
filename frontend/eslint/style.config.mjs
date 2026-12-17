import { sourceFiles, typescriptParser } from "./base.mjs";

const config = [
  {
    ignores: [".next/**", "out/**", "build/**", "node_modules/**"],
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
