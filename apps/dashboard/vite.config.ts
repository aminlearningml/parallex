import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  // While you work on the page: `npm run start` in one window, `npx vite` in another.
  server: { proxy: { "/api": "http://127.0.0.1:4000" } },
  test: { include: ["tests/**/*.test.{ts,tsx}"] },
});
