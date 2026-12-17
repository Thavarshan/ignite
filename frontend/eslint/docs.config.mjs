import jsdoc from "eslint-plugin-jsdoc";
import { sourceFiles, typescriptParser } from "./base.mjs";

const config = [
  {
    ignores: [".next/**", "out/**", "build/**", "node_modules/**"],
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
