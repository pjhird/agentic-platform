import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development, /api/* goes to the local API (uv run uvicorn agentic_api.main:app --reload).
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": { target: "http://localhost:8000", rewrite: (path) => path.replace(/^\/api/, "") },
    },
  },
});
