import json from "@rollup/plugin-json";
import resolve from "@rollup/plugin-node-resolve";
import terser from "@rollup/plugin-terser";
import typescript from "@rollup/plugin-typescript";

export default {
  input: "src/index.ts",
  output: {
    file: "../custom_components/houselore/frontend/houselore-cards.js",
    format: "es",
    sourcemap: false,
  },
  plugins: [json(), resolve(), typescript(), terser({ format: { comments: false } })],
};
