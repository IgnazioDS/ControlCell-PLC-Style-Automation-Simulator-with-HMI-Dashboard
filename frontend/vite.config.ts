import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const apiTarget = process.env.VITE_API_PROXY || "http://127.0.0.1:8000";

// Dev-server proxy: the HMI talks to same-origin /api and /ws, and Vite
// forwards to the FastAPI backend. In production, serve the built assets
// behind the same reverse proxy as the API.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // The repo path contains a ":" (PATH separator), which breaks Vite's
    // fs-allow path comparison; strict mode misclassifies the project's own
    // files as outside the allow list. Dev-only server, local traffic.
    fs: { strict: false },
    proxy: {
      "/api": { target: apiTarget, changeOrigin: true },
      "/ws": { target: apiTarget, ws: true },
    },
  },
});
