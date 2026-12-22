import { defineConfig } from 'vite';
import { resolve } from 'node:path';

const page = (n: string) => resolve(import.meta.dirname, `${n}.html`);
export default defineConfig({
  base: './',
  server: { host: true, port: 5173, proxy: { '/ws': { target: 'ws://localhost:8787', ws: true }, '/api': 'http://localhost:8787' } },
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 1500,
    rollupOptions: { input: { main: page('index'), ...(process.env.LAB ? { lab: page('lab') } : { viewer: page('viewer') }) } },
  },
});
