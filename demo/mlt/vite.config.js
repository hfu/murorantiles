import { defineConfig, searchForWorkspaceRoot } from 'vite';
import wasm from 'vite-plugin-wasm';
import { fileURLToPath } from 'node:url';

const workspace = fileURLToPath(new URL('../../', import.meta.url));
const decoder = 'https://cdn.jsdelivr.net/npm/@maplibre/mlt-wasm@0.4.0/pkg/mlt_wasm_bg.wasm';

export default defineConfig(({ command, mode }) => {
  const pages = mode === 'pages';
  return {
    base: './',
    define: {
      __ASSETS__: JSON.stringify(command === 'serve' ? '/@fs' + workspace + 'build/mlt-v2/' : './data/'),
      __PAGES__: JSON.stringify(pages),
      __WORKER__: JSON.stringify(command === 'serve' ? '/node_modules/maplibre-gl/dist/maplibre-gl-worker.mjs' : '')
    },
    plugins: [wasm(), ...(pages ? [{
      name: 'cdn-decoder',
      generateBundle(_options, bundle) {
        for (const name of Object.keys(bundle)) {
          if (name.endsWith('.wasm')) delete bundle[name];
        }
      }
    }] : [])],
    experimental: pages ? {
      renderBuiltUrl(filename) {
        if (filename.endsWith('.wasm')) return { runtime: JSON.stringify(decoder) };
      }
    } : undefined,
    optimizeDeps: { exclude: ['@maplibre/mlt-wasm'] },
    server: { fs: { allow: [searchForWorkspaceRoot(workspace)] } },
    build: {
      target: 'esnext',
      ...(pages ? {
        outDir: '../../docs/mlt',
        emptyOutDir: false,
        rollupOptions: { external: /^(maplibre-gl$|three(?:\/|$))/ }
      } : {})
    }
  };
});
