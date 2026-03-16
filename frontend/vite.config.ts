import crypto from "node:crypto";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

function faviconCacheBuster(): Plugin {
  const hash = crypto.randomBytes(3).toString("hex").slice(0, 5);
  return {
    name: "favicon-cache-buster",
    transformIndexHtml(html) {
      return html.replace("__FAVICON_HASH__", hash);
    },
  };
}

export default defineConfig({
  plugins: [react(), faviconCacheBuster()],
  test: {
    include: ["tests/unit/**/*.{test,spec}.ts"],
  },
  server: {
    port: 5173,
    proxy: {
      "/api/v1": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
