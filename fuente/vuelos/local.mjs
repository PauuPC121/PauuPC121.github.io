// El mismo intermediario, en tu ordenador: node fuente/vuelos/local.mjs  →  http://127.0.0.1:8787
import http from 'node:http'; import w from './worker.js';
http.createServer(async (q, r) => {
  const x = await w.fetch(new Request('http://127.0.0.1/', { method: q.method === 'GET' ? 'GET' : 'POST', headers: { origin: q.headers.origin || '' } }));
  r.writeHead(x.status, Object.fromEntries(x.headers)); r.end(await x.text());
}).listen(8787, '127.0.0.1', () => console.log('Vuelos en http://127.0.0.1:8787'));
