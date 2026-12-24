// Fachadas de Barcelona dibujadas a mano: cada lámina son 4 vanos × 4 plantas y se repite por las paredes de explora.js.
// Dos lienzos: el color y qué es cada cosa (0 = pared, que toma el color de la finca; medio = color propio; 1 = cristal).
export const LAMINAS = 11, LADO = 512;
const C = LADO / 4; // píxeles de un vano (3,2 m) y de una planta

/** Devuelve los píxeles RGBA de todas las láminas seguidas, con la fila 0 abajo. */
export function fachadas() {
  const nuevo = () => { const c = document.createElement('canvas'); c.width = c.height = LADO; return c.getContext('2d', { willReadFrequently: true }); };
  const x = nuevo(), m = nuevo(), sal = new Uint8Array(LADO * LADO * 4 * LAMINAS); let s = 1;
  const az = () => { s = (s * 16807) % 2147483647; return s / 2147483647; }, uno = (l) => l[Math.floor(az() * l.length)];
  let ox = 0, oy = 0;
  const r = (a, b, w, h, c, q = 128) => { x.fillStyle = c; x.fillRect(ox + a, oy + b, w, h); if (q !== null) { m.fillStyle = `rgb(${q} ${q} ${q})`; m.fillRect(ox + a, oy + b, w, h); } };
  const som = (a, b, w, h, k) => r(a, b, w, h, `rgb(10 12 20 / ${k})`, null), raya = (a, b, w, h, paso, k) => { for (let i = 0; i < h; i += paso) som(a, b + i, w, 1, k); };
  const PARED = '#bababa', CLARO = '#d6d6d6', VIDRIO = ['#232a30', '#2b343b', '#1d2226', '#303a40'], MADERA = ['#4c5a49', '#5d4a37', '#6e6a5e', '#3f4d55', '#7a6b52', '#d9d5ca'];
  function cristal(a, b, w, h, hojas = 2, marco = '#e2ded4') {
    r(a, b, w, h, uno(VIDRIO), 255); if (az() < .45) { const k = w * (.25 + az() * .3); r(az() < .5 ? a : a + w - k, b + 2, k, h - 2, uno(['#8f8a7d', '#a39c8c', '#77746c']), 190); }
    r(a, b, w, 3, marco); r(a, b, 3, h, marco); r(a + w - 3, b, 3, h, marco); for (let i = 1; i < hojas; i++) r(a + w * i / hojas - 1.5, b, 3, h, marco); som(a, b, w, 9, .5); som(a, b, 5, h, .32);
  }
  function enrollable(a, b, w, h, k) { if (k < .05) return; r(a, b, w, h * k, uno(['#b7b0a1', '#8f7b62', '#cfcabd', '#6d7a72', '#a59a86'])); raya(a, b, w, h * k, 4, .22); som(a, b, w, 6, .3); som(a, b + h * k, w, 3, .4); }
  function barandilla(a, w, alto = 37) { x.globalAlpha = .82; for (let i = 0; i <= w; i += 4) r(a + i, C - alto, 1.5, alto, '#24231f', null); x.globalAlpha = 1; r(a, C - alto - 1, w, 2.5, '#26251f'); r(a, C - 7, w, 7, CLARO, 0); som(a, C - 9, w, 2, .3); }
  function vuelo(a, w) { som(a, 0, w, 16, .34); som(a + 4, 16, w - 4, 7, .16); } // sombra del balcón de arriba
  function balconera(a, w, h, puertas = true) {
    const y = C - h; r(a - 6, y - 7, w + 12, h + 7, CLARO, 0); som(a - 6, y - 9, w + 12, 2, .25); cristal(a, y, w, h);
    if (puertas) { const k = az(), c = uno(MADERA), l = w * .5; if (k < .62) { const ab = k < .3 ? .5 : .28; [[a, l * ab * 2], [a + w - l * ab * 2, l * ab * 2]].forEach(([p, q]) => { r(p, y + 2, q, h - 2, c); raya(p, y + 2, q, h - 2, 4, .28); som(p + q - 2, y + 2, 2, h, .3); }); } else if (k < .8) enrollable(a, y, w, h, .25 + az() * .6); }
  }
  const estilo = [
    () => { vuelo(18, 92); balconera(42, 44, 95); barandilla(20, 88); }, // Eixample: balconera con persianas de librillo
    (i, j) => { const todo = j === 1 || j === 3; vuelo(todo ? 0 : 14, todo ? C : 100); balconera(38, 52, 98); if (todo) barandilla(0, C, 38); else barandilla(18, 92); if (j === 2) { r(0, 0, C, 5, CLARO, 0); som(0, 5, C, 3, .3); } },
    () => { const w = 46, h = 60, a = 41, y = 34; r(a - 5, y - 5, w + 10, h + 12, CLARO, 0); cristal(a, y, w, h); enrollable(a, y, w, h, az() < .7 ? az() * .9 : 0); r(a - 7, y + h + 2, w + 14, 5, CLARO, 0); som(a - 7, y + h + 7, w + 14, 4, .3); if (az() < .16) { r(a + w + 8, y + 40, 22, 17, '#d5d5d0'); som(a + w + 10, y + 43, 11, 11, .4); } },
    (i) => { r(4, 30, C - 8, C - 30, '#6b675f'); som(4, 30, C - 8, 34, .55); cristal(20, 44, 66, C - 44, 3, '#cfccc4'); som(4, 44, C - 8, C - 44, .22); const t = az(); if (t < .5) { const c = uno(['#3d6b49', '#b8692f', '#cdbd92', '#8f3b2c', '#4a7a58']); r(4, 26, C - 8, 40, c); if (az() < .5) for (let k = 0; k < C - 8; k += 14) r(4 + k, 26, 7, 40, '#ded6c2'); som(4, 60, C - 8, 6, .3); } r(0, C - 40, C, 40, i % 2 ? CLARO : '#c9c4ba', i % 2 ? 0 : 60); som(0, C - 42, C, 3, .35); r(0, 0, C, 7, PARED, 0); som(0, 7, C, 10, .25); }, // terrazas de los sesenta con toldos
    () => { r(0, 0, C, C, uno(['#a5694b', '#a86d50', '#a06448'])); for (let k = 0; k < C; k += 5) som(0, k, C, 1, .10); r(0, C - 7, C, 7, CLARO, 0); const a = 32, w = 64, y = 32, h = 58; cristal(a, y, w, h, 2, '#e8e6e0'); enrollable(a, y, w, h, az() < .75 ? az() * .95 : 0); r(a - 3, y + h, w + 6, 5, '#d8d3c8'); som(a, y + h + 5, w, 4, .28); if (az() < .2) { r(a + w + 4, 74, 20, 16, '#dcdcd7'); som(a + w + 6, 76, 10, 11, .4); } },
    (i) => { r(0, 0, C, 6, CLARO, 0); som(0, 6, C, 2, .3); if ((i + Math.floor(az() * 3)) % 3) { cristal(10, 24, C - 20, C - 30, 2, '#5a5d60'); if (az() < .5) { const k = 34 + az() * 30; r(10, 24, k, C - 30, uno(['#c9c4b8', '#9c978c', '#b7a88f'])); for (let q = 0; q < k; q += 5) som(10 + q, 24, 1.5, C - 30, .25); } } else { cristal(44, 34, 40, 62, 1, '#5a5d60'); } },
    () => { r(0, 0, C, C, '#2f3f49', 255); r(0, C - 24, C, 24, '#56636a', 150); for (let k = 0; k < C; k += 32) r(k, 0, 2.5, C, '#8f989c'); r(0, C - 26, C, 2.5, '#8f989c'); r(0, 0, C, 2, '#8f989c'); if (az() < .4) r(Math.floor(az() * 4) * 32 + 3, 3, 29, 30 + az() * 60, '#76827f', 200); },
    (i, j) => { r(0, C - 5, C, 5, CLARO, 0); if (j % 2) { r(8, 26, C - 16, 42, '#39464c', 230); for (let k = 8; k <= C - 8; k += 18.6) r(k, 26, 2, 42, '#7d8488'); r(8, 46, C - 16, 2, '#7d8488'); som(8, 26, C - 16, 6, .4); } },
    (i, j) => { // planta baja: tienda, persiana metálica, portal y taller
      r(0, 0, C, 12, CLARO, 0); som(0, 12, C, 3, .35);
      if (j === 0) { r(6, 18, C - 12, 22, uno(['#2d3a55', '#7c2b22', '#1f4a3a', '#c9a23f', '#ececec', '#222222'])); r(20, 25, 60, 7, '#f1ede2'); cristal(6, 42, C - 12, C - 42, 3, '#3c3e40'); if (az() < .5) { r(2, 40, C - 4, 24, uno(['#3f6b4a', '#a34a2a', '#d8cba8', '#2f4766'])); som(2, 60, C - 4, 8, .4); } }
      else if (j === 1) { r(10, 22, C - 20, C - 22, uno(['#8d9296', '#a3a59f', '#74797c'])); raya(10, 22, C - 20, C - 22, 5, .25); if (az() < .6) r(26, 70, 60, 26, uno(['#5c7d9a', '#9a5c78', '#7d9a5c', '#b58a3c'])); som(10, 22, C - 20, 8, .45); }
      else if (j === 2) { r(34, 26, 60, C - 26, CLARO, 0); r(40, 32, 48, C - 32, uno(['#4a3323', '#5b4029', '#33413a'])); r(63, 32, 2, C - 32, '#1f1712'); r(44, 38, 16, 34, '#28323a', 240); r(68, 38, 16, 34, '#28323a', 240); som(40, 32, 48, 10, .45); }
      else { cristal(24, 44, 80, 44, 3, '#4a4c4e'); for (let k = 24; k < 104; k += 7) r(k, 44, 1.6, 44, '#2b2b2a'); }
    },
    (i) => { vuelo(0, C); r(5, 34, C - 10, C - 40, '#e4e1d8'); const n = 4, w = (C - 22) / n; for (let k = 0; k < n; k++) { r(11 + k * w, 40, w - 4, 44, uno(VIDRIO), 250); r(11 + k * w, 88, w - 4, 26, '#cfcbbf'); } som(5, 34, C - 10, 8, .4); r(0, C - 6, C, 6, CLARO, 0); if (i === 2 && az() < .7) for (let k = 0; k < 5; k++) r(14 + k * 20, 92, 13, 22, uno(['#e8e6e0', '#5c7fa3', '#a34a4a', '#d9c98f'])); }, // galerías de los patios
    () => { if (az() < .3) r(az() * 60, az() * 60, 30 + az() * 40, 20 + az() * 40, uno(['#c4c4c4', '#a9a9a9', '#b0b0b0']), 0); if (az() < .4) som(az() * C, 0, 3 + az() * 6, C, .10); }, // medianera
  ];
  for (let l = 0; l < LAMINAS; l++) {
    ox = oy = 0; x.fillStyle = PARED; x.fillRect(0, 0, LADO, LADO); m.fillStyle = '#000'; m.fillRect(0, 0, LADO, LADO);
    for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) { ox = i * C; oy = j * C; x.save(); m.save(); for (const k of [x, m]) { k.beginPath(); k.rect(ox, oy, C, C); k.clip(); } estilo[l](i, j); x.restore(); m.restore(); }
    const a = x.getImageData(0, 0, LADO, LADO).data, b = m.getImageData(0, 0, LADO, LADO).data;
    for (let f = 0; f < LADO; f++) for (let c = 0; c < LADO; c++) { const p = (f * LADO + c) * 4, q = (l * LADO * LADO + (LADO - 1 - f) * LADO + c) * 4, g = b[p] < 100 ? (az() - .5) * 9 : 0; sal[q] = a[p] + g; sal[q + 1] = a[p + 1] + g; sal[q + 2] = a[p + 2] + g; sal[q + 3] = b[p]; }
  }
  return sal;
}
