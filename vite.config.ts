import { defineConfig } from "vite-plus";

export default defineConfig({
  staged: {
    "*": "vp check --no-fmt --fix",
  },
  lint: {
    jsPlugins: [{ name: "vite-plus", specifier: "vite-plus/oxlint-plugin" }],
    rules: { "vite-plus/prefer-vite-plus-imports": "error" },
    options: { typeAware: true, typeCheck: true },
    ignorePatterns: [
      "apps/interview/tests/practice"
    ]
  },
 // https://oxc.rs/docs/guide/usage/formatter/sorting.html
  fmt: {
    sortImports: {
      groups: [
        "type-import",
        ["value-builtin", "value-external"],
        "type-internal",
        "value-internal",
        ["type-parent", "type-sibling", "type-index"],
        ["value-parent", "value-sibling", "value-index"],
        "unknown",
      ],
    },
    endOfLine: "lf",
    semi: true,
    singleQuote: false,
    tabWidth: 2,
    trailingComma: "es5",
    printWidth: 80,
    astroAllowShorthand: true,
    sortPackageJson: {
      sortScripts: true,
    },
    ignorePatterns: [
      "pnpm-lock.yaml",
      "*.{css,ts,tsx,toml,html,md,mjs,js,json}"
    ],
  },
});
