import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

const backend = process.env.VITE_BACKEND_ORIGIN ?? 'http://127.0.0.1:8000';
const allowedHosts = process.env.VITE_ALLOWED_HOSTS?.split(',').map((host) => host.trim()).filter(Boolean);

export default defineConfig({
  plugins: [react()],
  server: {
    ...(allowedHosts?.length ? { allowedHosts } : {}),
    proxy: {
      '/api': { target: backend, changeOrigin: true },
      '/public': { target: backend, changeOrigin: true }
    }
  },
  test: {
    include: ['src/**/*.test.{ts,tsx}'],
    environment: 'jsdom',
    globals: true,
    setupFiles: ['src/test/setup.ts'],
    exclude: ['e2e/**', 'node_modules/**']
  }
});
