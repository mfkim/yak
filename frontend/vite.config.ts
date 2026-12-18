import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

function rewriteMfdsPdfHeaders(
  headers: Record<string, string | string[] | undefined>,
  mode: "inline" | "attachment",
) {
  delete headers["set-cookie"];
  delete headers["x-frame-options"];
  delete headers["content-security-policy"];
  const rawCd = headers["content-disposition"];
  const cdStr = Array.isArray(rawCd) ? rawCd[0] : (rawCd ?? "");
  const fnMatch = cdStr.match(/filename="?([^";]+)"?/i);
  const filename = fnMatch
    ? fnMatch[1].replace(/"/g, "").trim()
    : "mfds-document.pdf";
  headers["content-type"] = "application/pdf";
  headers["content-disposition"] = `${mode}; filename="${filename}"`;
}

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": path.resolve(import.meta.dirname, "./src"),
    },
  },
  server: {
    host: true,
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8080",
        changeOrigin: true,
      },
      "/mfds-pdf/view": {
        target: "https://nedrug.mfds.go.kr",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/mfds-pdf\/view\//, "/pbp/cmn/pdf/"),
        configure: (proxy) => {
          proxy.on("proxyRes", (proxyRes) => {
            rewriteMfdsPdfHeaders(proxyRes.headers, "inline");
          });
        },
      },
      "/mfds-pdf/download": {
        target: "https://nedrug.mfds.go.kr",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/mfds-pdf\/download\//, "/pbp/cmn/pdf/"),
        configure: (proxy) => {
          proxy.on("proxyRes", (proxyRes) => {
            rewriteMfdsPdfHeaders(proxyRes.headers, "attachment");
          });
        },
      },
      "/mfds-img": {
        target: "https://nedrug.mfds.go.kr",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/mfds-img\//, "/pbp/cmn/"),
        configure: (proxy) => {
          proxy.on("proxyRes", (proxyRes) => {
            delete proxyRes.headers["set-cookie"];
          });
        },
      },
      "/healthz": {
        target: "http://127.0.0.1:8080",
        changeOrigin: true,
      },
      "/readyz": {
        target: "http://127.0.0.1:8080",
        changeOrigin: true,
      },
      "/openapi.json": {
        target: "http://127.0.0.1:8080",
        changeOrigin: true,
      },
    },
  },
});
