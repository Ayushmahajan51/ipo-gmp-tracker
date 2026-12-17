import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// In development the React app calls /api/... on its own origin and Vite forwards it to
// Django, so no CORS setup is needed locally. In production VITE_API_URL points at Render.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8020',
    },
  },
})
