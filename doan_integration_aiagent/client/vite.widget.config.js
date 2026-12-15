import path from 'node:path'
import { defineConfig } from 'vite'

/**
 * Build widget embed bundle to public/widget.js.
 * Run: vite build --config vite.widget.config.js
 */
export default defineConfig({
  root: __dirname,
  build: {
    emptyOutDir: false,
    outDir: 'public',
    rollupOptions: {
      input: path.resolve(__dirname, 'widget/index-embed.js'),
      output: {
        entryFileNames: 'widget.js',
        format: 'iife',
        inlineDynamicImports: true,
      },
    },
    minify: true,
    sourcemap: false,
  },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
})
