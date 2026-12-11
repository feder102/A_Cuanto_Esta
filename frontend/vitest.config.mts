import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

const root = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  // tsconfig usa jsx: "preserve" (lo compila Next); para los tests hay que transformarlo
  oxc: { jsx: { runtime: "automatic" } },
  resolve: { alias: { "@": path.resolve(root, "src") } },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
