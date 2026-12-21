import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  // En desarrollo y en la vista previa del build, /api se reenvía a Flask (un solo origen).
  server: { proxy: { "/api": "http://localhost:5000" } },
  preview: { proxy: { "/api": "http://localhost:5000" } },
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: ["./src/test/setup.js"],
    css: false,
  },
});
