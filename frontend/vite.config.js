import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  devtools: {
    // Remove this `apply` property to enable devtools for build as well
    apply: 'serve',
  },
  plugins: [react()],
  server: {
    port: 5173,
    // In development, forward API calls to the Docker containers,
    // so the browser sees one address and no CORS setup is needed.
    proxy: {
      '/api': 'http://localhost:8000',
      '/model': {
        target: 'http://localhost:8001',
        rewrite: (path) => path.replace(/^\/model/, ''),
      },
    },
  },
})
