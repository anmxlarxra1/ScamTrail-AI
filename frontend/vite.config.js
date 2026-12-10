import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // Same-origin API in every launcher mode: the browser only ever talks to the UI origin, `/api` is proxied.
  server: {
    port: 5173, host: "localhost", strictPort: true,
    proxy: { "/api": process.env.DEMO_API_TARGET || "http://127.0.0.1:8000" },
  },
  // Public demo: one origin for UI + API (`/api` proxied to the backend), tunnel hosts allowed.
  preview: {
    port: 5173,
    allowedHosts: process.env.DEMO_PUBLIC ? true : undefined,
    proxy: { "/api": process.env.DEMO_API_TARGET || "http://127.0.0.1:8000" },
  },
  build: {
    rollupOptions: {
      output: { manualChunks: { charts: ["recharts"], vendor: ["react", "react-dom", "react-router-dom"] } },
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/test/setup.js",
  },
});
