import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const api = (port: number) => ({
  target: `http://127.0.0.1:${port}`,
  rewrite: (path: string) => path.replace(/^\/api/, ""),
});

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/api/auth": api(8010),
      "/api/users": api(8010),
      "/api/patients": api(8011),
      "/api/appointments": api(8012),
      "/api/medical-records": api(8013),
      "/api/notifications": api(8014),
    },
  },
  test: {
    environment: "node",
    include: ["tests/**/*.test.ts"],
  },
});
