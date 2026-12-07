
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import path from 'path'

export default defineConfig({
  plugins: [react(), tailwindcss()],

  resolve: {
    alias: {
      '@': path.resolve(import.meta.dirname, './src'),
    },
  },

  define: {
    'process.env.NODE_ENV': JSON.stringify('production'),
  },

  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
      },
    },
  },

  build: {
    lib: {
      entry: path.resolve(import.meta.dirname, 'src/flask-aeroshards.jsx'),
      name: 'EduSwapAeroShards',
      formats: ['iife'],
      fileName: () => 'eduswap-aeroshards.js',
      cssFileName: 'eduswap-aeroshards',
    },
    outDir: '../static/aeroshards',
    emptyOutDir: true,
    rollupOptions: {
      output: {
        inlineDynamicImports: true,
      },
    },
  },
})
