import react from "@vitejs/plugin-react";
import { lazyPlugins, type UserConfig } from "vite-plus";

// https://vite.dev/config/
export default {
  server: {
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        // Allow the server's 300-second generation deadline to return its error.
        timeout: 330_000,
        proxyTimeout: 330_000
      }
    }
  },
  test: { include: ["src/**/*.test.{ts,tsx}"] },
  plugins: lazyPlugins(() => [react()])
} satisfies UserConfig;
