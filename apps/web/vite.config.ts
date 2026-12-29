import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';
import { configDefaults } from 'vitest/config';
import { EDITOR_BUDGET, chunkBudget } from './vite-plugins/chunkBudget.ts';
import { pyodide } from './vite-plugins/pyodide.ts';
import { sharedChunks } from './vite-plugins/sharedChunks.ts';
import { WORKERS, securityHeaders } from './vite-plugins/securityHeaders.ts';

// Ports are fixed and documented in README.md. strictPort fails loudly instead of
// silently moving to another port, which would break the API's CORS allow-list.
export default defineConfig({
  plugins: [react(), tailwindcss(), securityHeaders(), pyodide(), chunkBudget()],
  // The browser tests' server uses its own cache, so it never writes over `pnpm dev`'s.
  cacheDir: process.env.VITE_CACHE_DIR ?? 'node_modules/.vite',
  server: { host: '127.0.0.1', port: 5173, strictPort: true },
  preview: { host: '127.0.0.1', port: 4173, strictPort: true },
  // The Python worker loads Pyodide with import(), so it is built as an ES module. Workers get a
  // folder of their own because they get a stricter policy (securityHeaders.ts).
  worker: {
    format: 'es',
    rolldownOptions: { output: { entryFileNames: `${WORKERS}/[name]-[hash].js` } },
  },
  // Chunk sizes are checked by chunkBudget(), which holds the app's own chunks to 500 kB and
  // the code editor's to more; Vite's single limit is set to the larger one.
  build: {
    chunkSizeWarningLimit: EDITOR_BUDGET / 1000,
    rolldownOptions: { output: { codeSplitting: sharedChunks } },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    restoreMocks: true,
    // Browser tests run with Playwright (pnpm test:e2e), not Vitest.
    exclude: [...configDefaults.exclude, 'e2e/**'],
  },
});
