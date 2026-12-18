import { typescriptParser } from "./base.mjs";

const layers = {
  lib: ["pages", "components", "contexts", "hooks"],
  hooks: ["pages", "components"],
  contexts: ["pages", "components"],
  components: ["pages"],
};

function restricted(forbidden) {
  return {
    "no-restricted-imports": [
      "error",
      {
        patterns: forbidden.map((layer) => ({
          group: [`@/${layer}/**`, `**/${layer}/**`],
          message: `Layer ${layer} must not be imported from here.`,
        })),
      },
    ],
  };
}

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
  ...Object.entries(layers).map(([layer, forbidden]) => ({
    ...typescriptParser,
    files: [`src/${layer}/**/*.{ts,tsx}`],
    rules: restricted(forbidden),
  })),
];

export default config;
