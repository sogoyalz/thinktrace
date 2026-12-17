import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';
import { configDefaults } from 'vitest/config';

// Ports are fixed and documented in README.md. strictPort fails loudly instead of
// silently moving to another port, which would break the API's CORS allow-list.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { host: '127.0.0.1', port: 5173, strictPort: true },
  preview: { host: '127.0.0.1', port: 4173, strictPort: true },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    restoreMocks: true,
    // Browser tests run with Playwright (pnpm test:e2e), not Vitest.
    exclude: [...configDefaults.exclude, 'e2e/**'],
  },
});
