import path from 'node:path';

import { defineConfig } from 'vite';
import vueDevTools from 'vite-plugin-vue-devtools';

import tailwindcss from '@tailwindcss/vite';
import vue from '@vitejs/plugin-vue';

// Explicit frontend hosts, including Docker-host access for storefront widget assets.
const allowedHosts = [
  'host.docker.internal',
  'client-chatbot.hoangg04.io.vn',
  'api-chatbot.hoangg04.io.vn',
  'model-chatbot.hoangg04.io.vn',
  '.hoangg04.io.vn',
]

// Inside Docker the CWD is /app; also respect explicit env flags.
// This ensures polling is always active on Docker+Windows bind mounts.
const isDocker = process.cwd() === '/app'
const polling =
  isDocker ||
  process.env.CHOKIDAR_USEPOLLING === 'true' ||
  process.env.VITE_WATCH_POLLING === 'true'

/** Dev: proxy /api → backend so widget can use same-origin `/api/v1` (no CORS). Docker: set VITE_DEV_PROXY_TARGET=http://backend:8000 */
const devProxyTarget =
  process.env.VITE_DEV_PROXY_TARGET || 'http://127.0.0.1:8000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue(), process.env.VITE_ENABLE_VUE_DEVTOOLS === 'true' && vueDevTools(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    host: true,
    port: 3000,
    strictPort: true,
    allowedHosts,
    // Docker + Windows bind mounts: restrict watcher to ./src only and use
    // polling to avoid EIO i/o errors when chokidar tries to stat /app root.
    // Docker + Windows bind mounts: usePolling bypasses inotify/FSEvents
    // entirely, which prevents the EIO i/o error on /app root stat.
    watch: polling
      ? { usePolling: true, interval: 1000, binaryInterval: 3000 }
      : undefined,
    proxy: {
      '/api': {
        target: devProxyTarget,
        changeOrigin: true,
        ws: true,
      },
    },
  },
  preview: {
    host: true,
    port: 4173,
    strictPort: true,
    allowedHosts,
  },
})
