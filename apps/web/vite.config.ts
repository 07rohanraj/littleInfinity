import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const apiTarget = process.env.LI_E2E_API_ORIGIN ?? "http://127.0.0.1:8000";
const parsedTarget = new URL(apiTarget);
if (parsedTarget.protocol !== "http:" || parsedTarget.hostname !== "127.0.0.1"
    || parsedTarget.username || parsedTarget.password || parsedTarget.pathname !== "/"
    || parsedTarget.search || parsedTarget.hash) throw new Error("API proxy must use loopback HTTP");

// Dev server only; production builds served by API per architecture plan.
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": {
        target: apiTarget,
        // Preserve the browser authority so the API can enforce same-origin.
        changeOrigin: false,
      },
    },
  },
  preview: { host: "127.0.0.1", port: 4173, strictPort: true },
});
