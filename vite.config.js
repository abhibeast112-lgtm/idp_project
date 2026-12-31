import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Google's sign-in button needs the page's origin, which plain http on localhost otherwise hides.
    headers: { 'Referrer-Policy': 'no-referrer-when-downgrade' },
    proxy: { '/api': 'http://localhost:8000' },
  },
})
