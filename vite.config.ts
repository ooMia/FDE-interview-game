import { type UserConfig } from "vite-plus";

export default {
  staged: { "*": "vp check --fix" },
  lint: {
    plugins: ["react", "typescript", "oxc"],
    jsPlugins: [{ name: "vite-plus", specifier: "vite-plus/oxlint-plugin" }],
    rules: {
      "react/rules-of-hooks": "error",
      "react/only-export-components": ["warn", { allowConstantExport: true }],
      "vite-plus/prefer-vite-plus-imports": "error"
    },
    options: { typeAware: true, typeCheck: true },
    ignorePatterns: ["apps/interview/tests/practice"]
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
        "unknown"
      ]
    },
    endOfLine: "lf",
    semi: true,
    singleQuote: false,
    tabWidth: 2,
    trailingComma: "none",
    sortPackageJson: { sortScripts: true },
    ignorePatterns: ["pnpm-lock.yaml", "*.{css,html}"]
  }
} satisfies UserConfig;
