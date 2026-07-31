import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // api.js używa ścieżek względnych (patrz komentarz tam) - w dev serwerze
    // Vite (port 5173) trzeba je jawnie przekierować do backendu na 8000.
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: './src/setupTests.js',
    globals: true,
  },
})
