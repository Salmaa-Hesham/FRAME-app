import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': { target: 'http://127.0.0.1:8001' },
      '/admin': { target: 'http://127.0.0.1:8001' },
      '/static': { target: 'http://127.0.0.1:8001' },
      '/healthz': { target: 'http://127.0.0.1:8001' },
      '/readyz': { target: 'http://127.0.0.1:8001' },
    },
  },
})
