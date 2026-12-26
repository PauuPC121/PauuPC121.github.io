// Une la escena y Three.js en ../escena.js, y deja las capturas de las pantallas en ../capas/pantallas/ (se publican las dos cosas juntas)
// Antes: npm install (dentro de fuente/). Uso: node fuente/construir.mjs
import { build } from 'esbuild';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { statSync, readdirSync, unlinkSync } from 'node:fs';
const aqui = dirname(fileURLToPath(import.meta.url)), sal = join(aqui, '..', 'escena.js');
const { metafile } = await build({
  metafile: true,
  stdin: { contents: "import { crear } from './escena.js'; window.Escena = { crear };", resolveDir: aqui },
  outfile: sal, bundle: true, minify: true, format: 'iife', target: 'es2022', legalComments: 'none',
  loader: { '.webp': 'file', '.woff2': 'dataurl' }, assetNames: 'capas/pantallas/[name]-[hash]',
  nodePaths: process.env.NODE_PATH ? [process.env.NODE_PATH] : [], logLevel: 'warning',
});
{ const van = new Set(Object.keys(metafile.outputs).map((f) => f.split('/').pop())), d = join(aqui, '..', 'capas', 'pantallas'); for (const f of readdirSync(d)) if (/^[\w-]+-[A-Z0-9]{8}\.webp$/.test(f) && !van.has(f)) unlinkSync(join(d, f)); } // las de compilaciones anteriores
console.log('escena.js', Math.round(statSync(sal).size / 1024), 'KB');
