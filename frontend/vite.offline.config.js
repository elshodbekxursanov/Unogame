// Botlar bilan o'ynaladigan, bitta HTML faylga yig'iladigan demo: npm run build:offline
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { viteSingleFile } from "vite-plugin-singlefile";

export default defineConfig({
  plugins: [
    react(),
    viteSingleFile(),
    { name: "offline-html", transformIndexHtml: (h) => h.replace(/<script src="https:\/\/telegram.org[^>]*><\/script>/, "").replace("<title>Karta Jangi</title>", "<title>Karta Jangi Demo</title>") },
  ],
  define: { __OFFLINE__: true },
  build: { outDir: "dist-offline", emptyOutDir: true },
});
