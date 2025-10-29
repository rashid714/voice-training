import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // route model synthesis requests to the Python backend (FastAPI)
      '/api/synthesize-model': {
        target: 'http://localhost:3002',
        changeOrigin: true,
        secure: false,
      },
      '/api': {
        target: 'http://localhost:3001',
        changeOrigin: true,
        secure: false,
      },
      '/local_storage': {
        target: 'http://localhost:3001/local_storage',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/local_storage/, ''),
      }
    }
  },
  optimizeDeps: {
    exclude: ['lucide-react'],
  },
});
