// Une la escena, Three.js y las capturas de las pantallas en un solo archivo: ../escena.js
// Antes: npm install (dentro de fuente/). Uso: node fuente/construir.mjs
import { build } from 'esbuild';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { statSync } from 'node:fs';
const aqui = dirname(fileURLToPath(import.meta.url)), sal = join(aqui, '..', 'escena.js');
await build({
  stdin: { contents: "import { crear } from './escena.js'; window.Escena = { crear };", resolveDir: aqui },
  outfile: sal, bundle: true, minify: true, format: 'iife', target: 'es2022', legalComments: 'none',
  loader: { '.webp': 'dataurl', '.woff2': 'dataurl' },
  nodePaths: process.env.NODE_PATH ? [process.env.NODE_PATH] : [], logLevel: 'warning',
});
console.log('escena.js', Math.round(statSync(sal).size / 1024), 'KB');
