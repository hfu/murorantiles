import { defineConfig, searchForWorkspaceRoot } from 'vite';
import wasm from 'vite-plugin-wasm';
import { fileURLToPath } from 'node:url';

const workspace = fileURLToPath(new URL('../../', import.meta.url));
export default defineConfig(({ command }) => ({
  define: { __ASSETS__: JSON.stringify(command === 'serve' ? '/@fs' + workspace + 'build/mlt-v2/' : './data/') },
  plugins: [wasm()],
  optimizeDeps: { exclude: ['@maplibre/mlt-wasm'] },
  server: { fs: { allow: [searchForWorkspaceRoot(workspace)] } },
  worker: { format: 'es' },
  build: { target: 'esnext' }
}));
