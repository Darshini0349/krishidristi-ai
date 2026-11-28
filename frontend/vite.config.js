import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev: React on :5173 (also reachable from a phone on the same Wi-Fi), API calls go to FastAPI on :8000.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:8000" } },
  build: {
    rollupOptions: {
      output: { manualChunks: { react: ["react", "react-dom", "react-router-dom"], map: ["leaflet", "react-leaflet"], charts: ["recharts"] } },
    },
  },
});
