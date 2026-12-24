/* El QR que convierte un móvil en mando de la ciudad: lo usan index.html (la pantalla) y mando.html (el mando).
   Los dos entran en la misma sala de fuente/vuelos/worker.js, que solo pasa mensajes cortos de uno a otro y no guarda nada. */
window.Mando = (function () {
  'use strict';
  /* ---------- código QR: modo byte, corrección M, versiones 1 a 6 (hasta 106 letras) */
  var V = [0, [16, 10, 1, 0], [28, 16, 1, 18], [44, 26, 1, 22], [64, 18, 2, 26], [86, 24, 2, 30], [108, 16, 4, 34]], EXP = [], LOG = []; // datos, corrección por bloque, bloques, centro de la marca pequeña
  for (var i = 0, x = 1; i < 255; i++) { EXP[i] = x; LOG[x] = i; x <<= 1; if (x > 255) x ^= 285; }
  function mul(a, b) { return a && b ? EXP[(LOG[a] + LOG[b]) % 255] : 0; }
  function corrige(d, n) {
    var g = [1], r = new Array(n).fill(0), i, j; for (i = 0; i < n; i++) { g.push(0); for (j = g.length - 1; j > 0; j--) g[j] = g[j - 1] ^ mul(g[j], EXP[i]); g[0] = mul(g[0], EXP[i]); } g.reverse(); // de mayor a menor grado
    d.forEach(function (b) { var f = b ^ r.shift(); r.push(0); for (var k = 0; k < n; k++) r[k] ^= mul(g[k + 1], f); }); return r;
  }
  function qr(txt) { // → filas de 0 y 1
    var B = Array.from(new TextEncoder().encode(txt)), v = 1; while (v < 7 && V[v][0] - 2 < B.length) v++; if (v > 6) throw new Error('texto largo');
    var nd = V[v][0], ne = V[v][1], nb = V[v][2], N = 17 + 4 * v, bits = [], M = [], F = [], i, j, k; function pon(val, n) { for (var q = n - 1; q >= 0; q--) bits.push(val >> q & 1); }
    pon(4, 4); pon(B.length, 8); B.forEach(function (b) { pon(b, 8); }); pon(0, Math.min(4, nd * 8 - bits.length)); while (bits.length % 8) bits.push(0); for (i = 0; bits.length < nd * 8; i++) pon(i % 2 ? 17 : 236, 8);
    var D = []; for (i = 0; i < nd; i++) D.push(parseInt(bits.slice(i * 8, i * 8 + 8).join(''), 2));
    var L = nd / nb, bl = [], ec = [], sale = []; for (i = 0; i < nb; i++) { bl.push(D.slice(i * L, i * L + L)); ec.push(corrige(bl[i], ne)); } for (j = 0; j < L; j++) for (i = 0; i < nb; i++) sale.push(bl[i][j]); for (j = 0; j < ne; j++) for (i = 0; i < nb; i++) sale.push(ec[i][j]);
    for (i = 0; i < N; i++) { M.push(new Array(N).fill(0)); F.push(new Array(N).fill(0)); } function fija(y, x, c) { if (y >= 0 && x >= 0 && y < N && x < N) { M[y][x] = c ? 1 : 0; F[y][x] = 1; } }
    [[3, 3], [3, N - 4], [N - 4, 3]].forEach(function (c) { for (var y = -4; y < 5; y++) for (var x = -4; x < 5; x++) { var r = Math.max(Math.abs(x), Math.abs(y)); fija(c[0] + y, c[1] + x, r !== 2 && r !== 4); } });
    if (V[v][3]) for (i = -2; i < 3; i++) for (j = -2; j < 3; j++) fija(V[v][3] + i, V[v][3] + j, Math.max(Math.abs(i), Math.abs(j)) !== 1);
    for (i = 8; i < N - 8; i++) { fija(6, i, i % 2 === 0); fija(i, 6, i % 2 === 0); }
    function formato(m) { var d = m, r = d, k; /* M = 00 */ for (k = 0; k < 10; k++) r = r << 1 ^ (r >> 9) * 1335; var f = (d << 10 | r) ^ 21522; for (k = 0; k < 15; k++) { var b = f >> k & 1; if (k < 6) fija(k, 8, b); else if (k < 8) fija(k + 1, 8, b); else fija(N - 15 + k, 8, b); if (k < 8) fija(8, N - 1 - k, b); else if (k === 8) fija(8, 7, b); else fija(8, 14 - k, b); } fija(N - 8, 8, 1); }
    formato(0); var b = 0, sube = true; for (var c = N - 1; c > 0; c -= 2) { if (c === 6) c--; for (i = 0; i < N; i++) { var y = sube ? N - 1 - i : i; for (j = 0; j < 2; j++) if (!F[y][c - j]) { M[y][c - j] = b < sale.length * 8 ? sale[b >> 3] >> (7 - b % 8) & 1 : 0; b++; } } sube = !sube; }
    var REG = [function (y, x) { return (y + x) % 2; }, function (y) { return y % 2; }, function (y, x) { return x % 3; }, function (y, x) { return (y + x) % 3; }, function (y, x) { return ((y >> 1) + Math.floor(x / 3)) % 2; }, function (y, x) { return y * x % 2 + y * x % 3; }, function (y, x) { return (y * x % 2 + y * x % 3) % 2; }, function (y, x) { return ((y + x) % 2 + y * x % 3) % 2; }];
    function pena(Q) { var s = 0, neg = 0; for (var e = 0; e < 2; e++) for (var a = 0; a < N; a++) { var run = 0, ant = -1, lin = ''; for (var q = 0; q < N; q++) { var h = e ? Q[q][a] : Q[a][q]; if (!e) neg += h; if (h === ant) { run++; if (run === 5) s += 3; else if (run > 5) s++; } else { run = 1; ant = h; } lin += h; } s += 40 * (lin.split(/(?=10111010000|00001011101)/).length - 1); } for (a = 1; a < N; a++) for (q = 1; q < N; q++) if (Q[a][q] === Q[a - 1][q] && Q[a][q] === Q[a][q - 1] && Q[a][q] === Q[a - 1][q - 1]) s += 3; return s + 10 * Math.floor(Math.abs(neg / N / N * 100 - 50) / 5); }
    var mejor = null, menos = 1e9, base = M; for (k = 0; k < 8; k++) { M = base.map(function (f) { return f.slice(); }); for (i = 0; i < N; i++) for (j = 0; j < N; j++) if (!F[i][j] && !REG[k](i, j)) M[i][j] ^= 1; formato(k); var p = pena(M); if (p < menos) { menos = p; mejor = M; } } return mejor;
  }
  function dibuja(txt) { // SVG de una sola pieza, con su margen
    var Q = qr(txt), N = Q.length, d = ''; Q.forEach(function (f, y) { for (var x = 0; x < N; x++) if (f[x]) { var a = x; while (f[x + 1]) x++; d += 'M' + (a + 3) + ' ' + (y + 3) + 'h' + (x - a + 1) + 'v1h-' + (x - a + 1) + 'z'; } });
    return '<svg viewBox="0 0 ' + (N + 6) + ' ' + (N + 6) + '" shape-rendering="crispEdges" aria-hidden="true"><path fill="#12141c" d="' + d + '"/></svg>';
  }

  /* ---------- la sala */
  function letras(a) { return btoa(String.fromCharCode.apply(null, a)).replace(/\+/g, '-').replace(/\//g, '_'); }
  function secreto() { return letras(crypto.getRandomValues(new Uint8Array(18))); }
  /** La clave de la sala, que va en el QR: la huella del secreto. El secreto no sale de la pantalla, y sin él el servicio no deja entrar como pantalla. */
  function clave(s) { return crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)).then(function (h) { return letras(new Uint8Array(h).slice(0, 12)); }); }
  /** papel: 'pantalla' (con su secreto) o 'mando'. al(mensaje) recibe objetos; estado(true|false) dice si hay conexión. Se vuelve a conectar sola. */
  function sala(url, id, papel, al, estado, secreto) {
    var ws = null, fin = false, espera = 900, late = 0, vivo = 0;
    function abre() {
      if (fin) return; try { ws = new WebSocket(url + id + '?p=' + papel + (secreto ? '&s=' + secreto : '')); } catch (e) { return; }
      ws.onopen = function () { espera = 900; vivo = Date.now(); estado(true); clearInterval(late); late = setInterval(function () { if (Date.now() - vivo > 70000) return ws.close(); if (ws.readyState === 1) ws.send('ping'); }, 25000); };
      ws.onmessage = function (e) { vivo = Date.now(); if (e.data === 'pong') return; var m; try { m = JSON.parse(e.data); } catch (x) { return; } if (m && typeof m === 'object') al(m); };
      ws.onclose = function (e) { clearInterval(late); estado(false); if (e.code === 4000) fin = true; /* la misma sala se ha abierto en otra pestaña */ if (!fin) setTimeout(abre, espera = Math.min(60000, espera * 2)); };
    }
    abre(); document.addEventListener('visibilitychange', function () { if (!document.hidden && !fin && ws && ws.readyState === 3) { espera = 900; abre(); } });
    return { manda: function (m) { if (ws && ws.readyState === 1) ws.send(JSON.stringify(m)); }, cierra: function () { fin = true; if (ws) ws.close(); } };
  }
  /* ---------- épocas. Las pasadas son el año del Catastro; las futuras, una mezcla de las transformaciones de fuente/revolucion.js */
  var HOY = 2026, FUTURO = [[2090, { futuro: .45 }], [2130, { futuro: .75 }], [2230, { futuro: 1 }], [2420, { futuro: 1, selva: .5 }], [2800, { futuro: 1, flor: .8 }], [1e9, { selva: 1, flor: .6 }]];
  function anio(frase) { // el año del que habla una frase, si habla de alguno
    var f = frase.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''), n = f.match(/(?:^|[^\d.,])(1[5-9]\d\d|[2-9]\d\d\d)(?![\d]|[.,]\d)/);
    if (n) return ajusta(+n[1]); if (/\b(hace|fa) (un siglo|cien|100|un segle|cent)\b|\b(a (century|hundred years)|100 years) ago\b/.test(f)) return HOY - 100;
    if (/\b(antigua|antigu\w*|antany|antic|antiga|pasado|passat|epoca de mis abuelos|old times|olden|the past|long ago)\b/.test(f)) return 1900; return null;
  }
  function ajusta(y) { y = Math.round(+y); return !(y > 0) ? null : y < 1850 ? 1850 : Math.abs(y - HOY) < 3 ? HOY : Math.min(9999, y); }
  function futuro(y) { return Object.assign({}, FUTURO.filter(function (f) { return y < f[0]; })[0][1]); }
  return { qr: qr, dibuja: dibuja, secreto: secreto, clave: clave, sala: sala, anio: anio, ajusta: ajusta, futuro: futuro, HOY: HOY };
})();
