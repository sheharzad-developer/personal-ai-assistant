import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// In development the browser only talks to Vite, which forwards /api requests to
// the FastAPI backend (so no CORS setup is needed). Set API_PROXY_TARGET to use a
// backend running somewhere else.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': process.env.API_PROXY_TARGET ?? 'http://127.0.0.1:8000',
    },
  },
})
