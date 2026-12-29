import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Inside Docker (docker compose --profile frontend) Django is reached by its service name,
// and Windows folders mounted into Linux need polling to notice saved files.
const apiTarget = process.env.VITE_PROXY_TARGET ?? 'http://localhost:8000'
const modelTarget = process.env.VITE_MODEL_PROXY_TARGET ?? 'http://localhost:8001'

// https://vite.dev/config/
export default defineConfig({
  devtools: {
    // Remove this `apply` property to enable devtools for build as well
    apply: 'serve',
  },
  plugins: [react()],
  build: {
    // The satellite map (maplibre-gl, ~1 MB) is its own chunk, loaded only on the public page.
    chunkSizeWarningLimit: 1200,
  },
  test: {
    environment: 'jsdom',
    globals: true,
    include: ['tests/**/*.test.{js,jsx}'],
    setupFiles: 'tests/setup.js',
    // jsdom has no storage for a page without an address
    environmentOptions: { jsdom: { url: 'http://localhost' } },
  },
  server: {
    port: 5173,
    watch: process.env.VITE_USE_POLLING === 'true' ? { usePolling: true, interval: 300 } : {},
    // In development, forward API calls to the Docker containers,
    // so the browser sees one address and no CORS setup is needed.
    proxy: {
      '/api': apiTarget,
      '/model': {
        target: modelTarget,
        rewrite: (path) => path.replace(/^\/model/, ''),
      },
    },
  },
})
