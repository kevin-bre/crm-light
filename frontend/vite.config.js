import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    // Forward API calls to FastAPI so the browser only talks to one address.
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
