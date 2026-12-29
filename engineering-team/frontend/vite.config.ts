import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import { COLOURS } from "./src/themes.ts";

// Serves (dev) and emits (build) Pico's colour themes as /pico/<colour>.css, so index.html can
// pick the stored theme before first paint and the theme menu can swap it at runtime, offline.
function picoThemes(): Plugin {
  const dir = join(dirname(createRequire(import.meta.url).resolve("@picocss/pico/package.json")), "css");
  const css = (c: string) => readFileSync(join(dir, c === "azure" ? "pico.min.css" : `pico.${c}.min.css`), "utf8");
  return {
    name: "pico-themes",
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const m = req.url?.match(/^\/pico\/([a-z]+)\.css$/);
        if (!m || !COLOURS.includes(m[1])) return next();
        res.setHeader("Content-Type", "text/css");
        res.end(css(m[1]));
      });
    },
    generateBundle() {
      for (const c of COLOURS) this.emitFile({ type: "asset", fileName: `pico/${c}.css`, source: css(c) });
    },
  };
}

export default defineConfig({
  plugins: [react(), picoThemes()],
  server: { proxy: { "/api": "http://127.0.0.1:8765" } },
});
