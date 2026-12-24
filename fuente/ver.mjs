// Abre la web en el navegador tal como se verá publicada. Con doble clic en index.html sale la imagen fija: sin un servidor, los navegadores no dejan leer las imágenes de la escena.
// Uso:  node fuente/ver.mjs        (se cierra con Ctrl+C o cerrando su ventana; para los vuelos, además, node fuente/vuelos/local.mjs)
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { dirname, extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..'), puerto = +(process.env.PORT || 4180);
const tipos = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json', '.avif': 'image/avif', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp4': 'video/mp4', '.webm': 'video/webm' };
const s = http.createServer(async (q, r) => {
  try {
    const p = normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname)).replace(/^([\\/]|\.\.)+/, '') || 'index.html', f = join(raiz, p), tipo = tipos[extname(f)] || 'application/octet-stream';
    if (!f.startsWith(raiz + sep) || p.split(/[\\/]/).some((x) => x.startsWith('.'))) throw 0;
    const b = await readFile(f), m = /^bytes=(\d+)-(\d*)$/.exec(q.headers.range || '');
    if (m) { const a = +m[1], z = Math.min(b.length - 1, m[2] ? +m[2] : b.length - 1); r.writeHead(206, { 'Content-Type': tipo, 'Content-Range': `bytes ${a}-${z}/${b.length}`, 'Accept-Ranges': 'bytes', 'Cache-Control': 'no-store' }); return r.end(b.subarray(a, z + 1)); } // los vídeos se piden a trozos
    r.writeHead(200, { 'Content-Type': tipo, 'Accept-Ranges': 'bytes', 'Cache-Control': 'no-store' }); r.end(b);
  } catch { r.writeHead(404); r.end('No existe'); }
});
const abre = () => { const u = `http://127.0.0.1:${puerto}/`; console.log('Portafolio en', u); if (!process.argv.includes('--sin-abrir')) spawn('cmd', ['/c', 'start', '', u], { stdio: 'ignore' }); };
s.on('error', (e) => { if (e.code === 'EADDRINUSE') { abre(); process.exit(0); } throw e; });
s.listen(puerto, '127.0.0.1', abre);
