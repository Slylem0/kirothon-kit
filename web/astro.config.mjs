import { defineConfig } from "astro/config";

export default defineConfig({
  devToolbar: { enabled: false },
  // Everything in files: the security policy of the site blocks inline code and styles.
  build: { inlineStylesheets: "never" },
  // `npm run dev` gets its data from `./kirothon demo`, running in another terminal.
  vite: {
    build: { assetsInlineLimit: 0 },
    server: { proxy: { "/api": "http://127.0.0.1:4321", "/config.json": "http://127.0.0.1:4321" }, port: 3000 },
  },
});
