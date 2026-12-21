import jsdoc from "eslint-plugin-jsdoc";
import { ignoredPaths, sourceFiles, typescriptParser } from "./base.js";

const config = [
  {
    ignores: ignoredPaths,
  },
  {
    ...typescriptParser,
    files: sourceFiles,
    plugins: { ...typescriptParser.plugins, jsdoc },
    rules: {
      "jsdoc/require-jsdoc": [
        "error",
        {
          publicOnly: true,
          require: { FunctionDeclaration: true, ClassDeclaration: true },
        },
      ],
      "jsdoc/require-description": "error",
    },
  },
];

export default config;
