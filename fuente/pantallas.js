// Lo que se ve en cada pantalla del escritorio. Cada función dibuja en un canvas 2D que luego se usa como textura.
import { CanvasTexture, SRGBColorSpace, LinearMipmapLinearFilter, LinearFilter } from 'three';

const SERIF = '"Cormorant Garamond", Georgia, serif';
const SANS = '"Instrument Sans", system-ui, sans-serif';
const MONO = 'ui-monospace, "Cascadia Mono", Consolas, Menlo, monospace';
const lim = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const suave = (x) => { x = lim(x); return x * x * (3 - 2 * x); };

const LEE = !navigator.userAgentData; // en Chrome el lienzo vive en la gráfica y subirlo no cuesta; en los demás se deja como estaba
export class Pantalla {
  constructor(w, h, aniso) {
    this.c = document.createElement('canvas');
    this.c.width = w; this.c.height = h; this.w = w; this.h = h;
    this.x = this.c.getContext('2d', { willReadFrequently: LEE });
    this.t = new CanvasTexture(this.c);
    this.t.colorSpace = SRGBColorSpace; this.t.flipY = false; this.t.anisotropy = aniso;
    this.t.minFilter = LinearMipmapLinearFilter; this.t.magFilter = LinearFilter;
    this.clave = null;
  }
  // Solo se redibuja cuando cambia la clave.
  pinta(clave, fn) {
    if (clave === this.clave) return;
    this.clave = clave;
    this.x.setTransform(1, 0, 0, 1, 0, 0); this.x.globalAlpha = 1; this.x.filter = 'none';
    fn(this.x, this.w, this.h);
    this.t.needsUpdate = true;
  }
}

function caja(x, a, b, w, h, r) { x.beginPath(); x.roundRect(a, b, w, h, r); }
function lineas(x, txt, ancho) {
  const out = []; let l = '';
  for (const p of String(txt).split(' ')) { const n = l ? l + ' ' + p : p; if (x.measureText(n).width > ancho && l) { out.push(l); l = p; } else l = n; }
  if (l) out.push(l);
  return out;
}
function parrafo(x, txt, a, b, ancho, alto, max = 9) {
  const ls = lineas(x, txt, ancho).slice(0, max);
  ls.forEach((l, i) => x.fillText(l, a, b + i * alto));
  return b + ls.length * alto;
}
function portada(x, img, w, h, y0 = 0) { x.drawImage(img, 0, y0, w, w * img.height / img.width); }

// Portada tipográfica para los proyectos que no tienen una captura pública.
export function rotulo(x, w, h, { titulo, linea, tono }) {
  const v = h > w, g = x.createLinearGradient(0, 0, w * .4, h);
  g.addColorStop(0, `hsl(${tono} 34% 13%)`); g.addColorStop(1, `hsl(${tono} 40% 4%)`);
  x.fillStyle = g; x.fillRect(0, 0, w, h);
  const r = x.createRadialGradient(w * .8, h * .12, 0, w * .8, h * .12, Math.max(w, h) * .7);
  r.addColorStop(0, `hsl(${tono} 75% 62% / .42)`); r.addColorStop(1, `hsl(${tono} 75% 50% / 0)`);
  x.fillStyle = r; x.fillRect(0, 0, w, h);
  const m = w * .09; let f = w * (v ? .17 : .118);
  x.font = `600 ${f}px ${SERIF}`;
  const a = x.measureText(titulo).width; if (a > w - 2 * m) { f *= (w - 2 * m) / a; x.font = `600 ${f}px ${SERIF}`; }
  x.fillStyle = '#fff'; x.textBaseline = 'alphabetic';
  const y = h * (v ? .52 : .56);
  x.fillText(titulo, m, y);
  x.font = `400 ${w * (v ? .058 : .031)}px ${SANS}`; x.fillStyle = `hsl(${tono} 30% 84%)`;
  parrafo(x, linea, m, y + w * (v ? .115 : .065), w - 2 * m, w * (v ? .084 : .046), 7);
}

export function movil(x, w, h, I, pos, hora) {
  x.fillStyle = '#0b0b0c'; x.fillRect(0, 0, w, h);
  const top = h * .052;
  for (let i = 0; i < 3; i++) {
    const d = i - pos; if (Math.abs(d) >= 1) continue;
    x.save(); x.translate(d * w, top); x.globalAlpha = 1 - Math.abs(d) * .35;
    portada(x, I['vekral_' + i], w, h); x.restore();
  }
  x.fillStyle = '#0b0b0c'; x.fillRect(0, 0, w, top);
  barraMovil(x, w, h, hora, '#fff');
  const y = h * .972;
  for (let i = 0; i < 3; i++) {
    const s = 1 - lim(Math.abs(i - pos));
    x.fillStyle = `rgb(255 190 84 / ${.25 + .75 * s})`; caja(x, w / 2 + (i - 1) * w * .062 - w * (.011 + .013 * s), y, w * (.022 + .026 * s), w * .016, 9); x.fill();
  }
}
export function barraMovil(x, w, h, hora, c) {
  x.fillStyle = c; x.font = `600 ${w * .046}px ${SANS}`; x.textBaseline = 'middle';
  x.fillText(hora, w * .085, h * .029);
  x.fillStyle = '#000'; caja(x, w * .37, h * .014, w * .26, h * .029, 40); x.fill();
  x.strokeStyle = c; x.lineWidth = 3; caja(x, w * .82, h * .0215, w * .078, h * .0155, 7); x.stroke();
  x.fillStyle = c; caja(x, w * .829, h * .0258, w * .046, h * .0068, 3); x.fill();
}

// MindAI, el diario: las dos pantallas que mejor lo explican, copiadas de la app de iOS (tema de día, «Papel y Pino») con sus colores, textos y letra.
// Medidas en puntos de su captura (721 × 1568). a = { hoja 0..1 (0 escribir, 1 calendario), elige, valor, letras, pulsa, dias }
const FRA = '"Fraunces MindAI", Georgia, serif', PINO = '#2e5a4d', TINTA = '#1d221f', FLOJA = '#565e59', BORDE = '#7a7367';
const FAMILIA = [['#a86b12', '#f6e6c3'], ['#2f8065', '#d6ebe2'], ['#735aa6', '#e7e1f1'], ['#43699a', '#dbe4f0'], ['#b0502f', '#f4ddd3'], ['#80786a', '#e8e3db']], BARRA = ['#c9ddd3', '#94bba9', '#5c8e7a', '#2e5a4d'];
const MIND = {
  es: { nueva: 'Nueva entrada', guarda: 'Guardar', tipos: ['Emoción', 'Pensamiento', 'Suceso'], que: '¿Qué sientes?', fam: 'Por familias', ayuda: 'Si te sirve para empezar:', dudas: ['¿Qué te ha pesado hoy?', '¿Qué ha ido mejor de lo esperado?'], hueco: 'Escribe lo que quieras', texto: 'He dormido bien y he salido a andar.',
    emo: [['calma', 1], ['alegría', 0], ['gratitud', 0], ['alivio', 1], ['esperanza', 0], ['ansiedad', 2], ['miedo', 2], ['tristeza', 3], ['soledad', 3], ['cansancio', 3], ['enfado', 4], ['frustración', 4], ['culpa', 3], ['vergüenza', 2], ['sorpresa', 5]],
    cal: 'Calendario', modos: ['Emoción', 'Intensidad'], mes: 'Diciembre de 2026', dias: ['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom'], color: 'Color: la emoción más frecuente del día', fams: ['Alegría', 'Calma', 'Miedo', 'Tristeza', 'Enfado', 'Sorpresa y otras'], barra: 'Barra: número de entradas', tabs: ['Hoy', 'Calendario', 'Preparar', 'Ajustes'] },
  en: { nueva: 'New entry', guarda: 'Save', tipos: ['Emotion', 'Thought', 'Event'], que: 'What do you feel?', fam: 'By family', ayuda: 'If it helps you start:', dudas: ['What weighed on you today?', 'What went better than expected?'], hueco: 'Write whatever you like', texto: 'I slept well and went for a walk.',
    emo: [['calm', 1], ['joy', 0], ['gratitude', 0], ['relief', 1], ['hope', 0], ['anxiety', 2], ['fear', 2], ['sadness', 3], ['loneliness', 3], ['tiredness', 3], ['anger', 4], ['frustration', 4], ['guilt', 3], ['shame', 2], ['surprise', 5]],
    cal: 'Calendar', modos: ['Emotion', 'Intensity'], mes: 'December 2026', dias: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'], color: "Colour: the day's most frequent emotion", fams: ['Joy', 'Calm', 'Fear', 'Sadness', 'Anger', 'Surprise and others'], barra: 'Bar: number of entries', tabs: ['Today', 'Calendar', 'Prepare', 'Settings'] },
};
const DIAS = [1, 0, 3, 1, 1, 0, 2, 3, 1, 0, 0, 1, 5, 4, 1, 3, 1, 0, 0, 1, 2, 1, 0, 1], CUANTAS = [1, 2, 1, 0, 1, 2, 3, 1, 0, 1, 2, 0, 1, 2, 1, 0, 0, 2, 3, 1, 1, 0, 1, 0]; // datos de muestra: familia y número de entradas de cada día
function papelMind(x) { x.fillStyle = '#f6f2ec'; x.fillRect(0, 0, 721, 1568); for (const [a, b, r, c] of [[180, 620, 560, '223 233 227'], [600, 820, 520, '240 232 208']]) { const g = x.createRadialGradient(a, b, 0, a, b, r); g.addColorStop(0, `rgb(${c} / .85)`); g.addColorStop(1, `rgb(${c} / 0)`); x.fillStyle = g; x.fillRect(0, 0, 721, 1568); } }
function letra(x, t, a, b, f, c, al = 'left') { x.font = f; x.fillStyle = c; x.textAlign = al; x.textBaseline = 'middle'; x.fillText(t, a, b); x.textAlign = 'left'; }
function salvavidas(x, a, b, r) { x.strokeStyle = '#9b3d27'; x.lineWidth = 3.4; for (const q of [r, r * .48]) { x.beginPath(); x.arc(a, b, q, 0, 7); x.stroke(); } x.beginPath(); for (let i = 0; i < 4; i++) for (const d of [-.26, .26]) { const w = Math.PI / 4 + i * Math.PI / 2 + d; x.moveTo(a + Math.cos(w) * r * .5, b + Math.sin(w) * r * .5); x.lineTo(a + Math.cos(w) * r * .96, b + Math.sin(w) * r * .96); } x.stroke(); }
function redondoMind(x, a, b, w, h) { x.save(); x.shadowColor = 'rgb(40 34 24 / .13)'; x.shadowBlur = 16; x.shadowOffsetY = 5; x.fillStyle = '#fbf8f3'; caja(x, a, b, w, h, h / 2); x.fill(); x.restore(); x.strokeStyle = '#d3ccc0'; x.lineWidth = 1.4; x.stroke(); }
function segmentos(x, y, T, n) { x.strokeStyle = BORDE; x.lineWidth = 2; caja(x, 29, y, 663, 85, 42); x.stroke(); const w = 663 / T.length; x.fillStyle = '#dfe9e3'; x.strokeStyle = PINO; caja(x, 36, y + 7, w - 6, 71, 35); x.fill(); x.stroke(); T.forEach((t, i) => letra(x, t, 29 + w * (i + .5), y + 43, `600 25px ${SANS}`, i === n ? TINTA : FLOJA, 'center')); }
function escribirMind(x, T, a) {
  x.fillStyle = '#bdbab4'; x.fillRect(0, 0, 721, 1568); x.save(); caja(x, 0, 111, 721, 1600, 62); x.clip(); papelMind(x);
  redondoMind(x, 28, 139, 80, 80); x.strokeStyle = PINO; x.lineWidth = 4; x.lineCap = 'round'; x.beginPath(); x.moveTo(54, 166); x.lineTo(82, 193); x.moveTo(82, 166); x.lineTo(54, 193); x.stroke(); x.lineCap = 'butt';
  letra(x, T.nueva, 130, 181, `500 37px ${FRA}`, TINTA); redondoMind(x, 436, 139, 257, 80); if (a.pulsa) { x.fillStyle = `rgb(46 90 77 / ${.22 * a.pulsa})`; caja(x, 520, 145, 168, 68, 34); x.fill(); } salvavidas(x, 479, 180, 19); letra(x, T.guarda, 672, 181, `600 30px ${SANS}`, PINO, 'right');
  segmentos(x, 266, T.tipos, 0); letra(x, T.que, 29, 438, `600 30px ${SANS}`, TINTA); letra(x, T.fam, 692, 438, `600 25px ${SANS}`, PINO, 'right');
  x.font = `600 25px ${SANS}`; const lw = x.measureText(T.fam).width; x.strokeStyle = PINO; x.lineWidth = 2.4; for (let i = 0; i < 7; i++) { const w = i * Math.PI / 3, r = i < 6 ? 9.4 : 0; x.beginPath(); x.arc(692 - lw - 31 + Math.cos(w) * r, 438 + Math.sin(w) * r, 3.7, 0, 7); x.stroke(); }
  let cx = 29, cy = 512; T.emo.forEach(([t, f], i) => { x.font = `600 25px ${SANS}`; const w = 71 + x.measureText(t).width; if (cx + w > 693) { cx = 29; cy += 86; } const s = i === 0 ? a.elige : 0;
    caja(x, cx, cy, w, 66, 33); if (s) { x.globalAlpha = s; x.fillStyle = FAMILIA[f][1]; x.fill(); x.globalAlpha = 1; } x.strokeStyle = s > .5 ? FAMILIA[f][0] : BORDE; x.lineWidth = s > .5 ? 2.6 : 1.8; x.stroke(); x.fillStyle = FAMILIA[f][0]; x.beginPath(); x.arc(cx + 28, cy + 33, 7.2, 0, 7); x.fill(); letra(x, t, cx + 50, cy + 34, `600 25px ${SANS}`, TINTA); cx += w + 15; });
  const y = cy + 122, m = 145 * a.elige; x.globalAlpha = a.elige; letra(x, T.emo[0][0], 29, y, `600 25px ${SANS}`, TINTA); letra(x, String(Math.round(a.valor)), 692, y, `500 39px ${FRA}`, TINTA, 'right');
  const px = 29 + 663 * a.valor / 10; x.fillStyle = '#c3bfb2'; caja(x, 29, y + 61, 663, 11, 6); x.fill(); x.fillStyle = FAMILIA[1][0]; caja(x, 29, y + 61, px - 29, 11, 6); x.fill(); x.fillStyle = '#fff'; x.strokeStyle = FAMILIA[1][0]; x.lineWidth = 3.4; x.beginPath(); x.arc(px, y + 66, 19.5, 0, 7); x.fill(); x.stroke(); x.globalAlpha = 1;
  const z = y + 24 + m; letra(x, T.ayuda, 29, z, `500 23px ${SANS}`, FLOJA); T.dudas.forEach((t, i) => { x.strokeStyle = BORDE; x.lineWidth = 1.8; caja(x, 29, z + 31 + i * 100, 663, 85, 22); x.stroke(); letra(x, t, 57, z + 74 + i * 100, `400 27px ${SANS}`, TINTA); });
  x.fillStyle = 'rgb(235 229 220 / .8)'; caja(x, 29, z + 232, 663, 420, 22); x.fill(); x.stroke(); letra(x, a.letras ? T.texto.slice(0, a.letras) : T.hueco, 57, z + 277, `400 30px ${SANS}`, a.letras ? TINTA : FLOJA);
  if (a.letras) { x.font = `400 30px ${SANS}`; const c = 60 + x.measureText(T.texto.slice(0, a.letras)).width; x.fillStyle = PINO; x.fillRect(c, z + 259, 3, 36); }
  x.restore();
}
const PESTANA = [(x) => { x.arc(0, 0, 8, 0, 7); for (let i = 0; i < 8; i++) { const w = i * Math.PI / 4; x.moveTo(Math.cos(w) * 13, Math.sin(w) * 13); x.lineTo(Math.cos(w) * 18, Math.sin(w) * 18); } }, null, (x) => { x.roundRect(-18, -16, 36, 26, 5); x.moveTo(-9, 10); x.lineTo(-9, 18); x.lineTo(0, 10); x.moveTo(-9, -7); x.lineTo(9, -7); x.moveTo(-9, 0); x.lineTo(4, 0); }, (x) => { for (let i = 0; i <= 48; i++) { const w = i / 48 * Math.PI * 2, r = 14.6 + 2.6 * Math.tanh(3 * Math.cos(w * 8)); x[i ? 'lineTo' : 'moveTo'](Math.cos(w) * r, Math.sin(w) * r); } x.moveTo(6, 0); x.arc(0, 0, 6, 0, 7); }];
function calendarioMind(x, T, a) {
  papelMind(x); redondoMind(x, 28, 111, 80, 80); x.strokeStyle = PINO; x.lineWidth = 4.2; x.lineCap = 'round'; x.beginPath(); x.arc(65, 148, 14, 0, 7); x.moveTo(75.5, 158.5); x.lineTo(86, 169); x.stroke(); x.lineCap = 'butt';
  letra(x, T.cal, 360, 152, `500 37px ${FRA}`, TINTA, 'center'); redondoMind(x, 613, 111, 80, 80); salvavidas(x, 653, 151, 19); segmentos(x, 237, T.modos, 0);
  x.save(); x.shadowColor = 'rgb(40 34 24 / .16)'; x.shadowBlur = 34; x.shadowOffsetY = 14; x.fillStyle = 'rgb(240 238 231 / .92)'; caja(x, 29, 367, 663, 685, 42); x.fill(); x.restore(); x.strokeStyle = '#dcd7cc'; x.lineWidth = 2; x.stroke();
  x.lineWidth = 3.4; x.strokeStyle = PINO; x.beginPath(); x.moveTo(104, 426); x.lineTo(92, 438); x.lineTo(104, 450); x.stroke(); x.strokeStyle = '#bcb8ae'; x.beginPath(); x.moveTo(616, 426); x.lineTo(628, 438); x.lineTo(616, 450); x.stroke();
  letra(x, T.mes, 360, 438, `500 36px ${FRA}`, TINTA, 'center'); T.dias.forEach((t, i) => letra(x, t, 97 + i * 87.6, 505, `500 23px ${SANS}`, FLOJA, 'center'));
  for (let d = 1; d <= 31; d++) { const c = d % 7, X = 97 + c * 87.6, Y = 571 + Math.floor(d / 7) * 100.5, f = DIAS[d - 1], n = CUANTAS[d - 1], s = d <= 24 ? lim(a.dias - d + 1) : 0, hoy = d === 24;
    caja(x, X - 39, Y - 34, 78, 70, 18); x.fillStyle = 'rgb(255 253 249 / .55)'; if (d < 25) x.fill(); if (s) { x.globalAlpha = s; x.fillStyle = FAMILIA[f][1]; x.fill(); x.fillStyle = BARRA[n]; caja(x, X - 18, Y + 43, 36, 7, 4); x.fill(); x.globalAlpha = 1; }
    if (hoy) { caja(x, X - 39, Y - 34, 78, 70, 18); x.strokeStyle = PINO; x.lineWidth = 4; x.stroke(); } letra(x, String(d), X, Y + 1, `${hoy ? 700 : 500} 27px ${SANS}`, d > 24 ? '#a5a297' : TINTA, 'center'); }
  letra(x, T.color, 29, 1112, `500 23px ${SANS}`, FLOJA); let cx = 29, cy = 1168; T.fams.forEach((t, i) => { x.font = `500 23px ${SANS}`; const w = 66 + x.measureText(t).width; if (cx + w > 700 || i === 4) { cx = 29; cy = 1218; } caja(x, cx, cy - 13, 27, 27, 7); x.fillStyle = FAMILIA[i][1]; x.fill(); x.strokeStyle = FAMILIA[i][0]; x.lineWidth = 2; x.stroke(); letra(x, t, cx + 36, cy + 1, `500 23px ${SANS}`, TINTA); cx += w; });
  letra(x, T.barra, 29, 1275, `500 23px ${SANS}`, FLOJA); ['1–2', '3–4', '5–7', '8+'].forEach((t, i) => { x.fillStyle = BARRA[i]; caja(x, 29 + i * 109, 1327, 35, 7, 4); x.fill(); letra(x, t, 72 + i * 109, 1331, `500 23px ${SANS}`, TINTA); });
  x.save(); x.shadowColor = 'rgb(40 34 24 / .18)'; x.shadowBlur = 30; x.shadowOffsetY = 10; x.fillStyle = '#faf8f4'; caja(x, 29, 1386, 663, 113, 56); x.fill(); x.restore(); x.fillStyle = '#e9eeea'; caja(x, 201, 1396, 159, 92, 46); x.fill(); x.strokeStyle = '#d5ddd7'; x.lineWidth = 2; x.stroke();
  T.tabs.forEach((t, i) => { const X = 119 + i * 161, on = i === 1; x.save(); x.translate(X, 1428); x.strokeStyle = x.fillStyle = on ? PINO : '#5d6460'; x.lineWidth = 3; x.lineJoin = 'round'; x.lineCap = 'round'; if (on) { caja(x, -17, -16, 34, 32, 6); x.fill(); x.fillStyle = '#e9eeea'; x.fillRect(-13, -6, 26, 18); x.fillStyle = PINO; for (let k = 0; k < 12; k++) x.fillRect(-10.5 + (k % 4) * 6, -3 + Math.floor(k / 4) * 5.2, 3, 3); } else { x.beginPath(); PESTANA[i](x); x.stroke(); } x.restore(); letra(x, t, X, 1467, `600 21px ${SANS}`, on ? PINO : '#5d6460', 'center'); });
}
export function mindai(x, w, h, lang, a, hora) {
  const T = MIND[lang === 'en' ? 'en' : 'es']; x.save(); x.scale(w / 721, h / 1568);
  if (a.hoja < 1) escribirMind(x, T, a); if (a.hoja > 0) { x.globalAlpha = 1; if (a.hoja < 1) { x.save(); x.beginPath(); x.rect(0, 1568 * (1 - a.hoja), 721, 1568); x.clip(); x.translate(0, 1568 * (1 - a.hoja) * .25); } calendarioMind(x, T, a); if (a.hoja < 1) x.restore(); }
  x.restore(); barraMovil(x, w, h, hora, '#111');
}
/** Qué se ve en cada momento (T en segundos): se elige una emoción, se gradúa, se escribe, se guarda y el mes se va coloreando. */
export function pasoMind(T) {
  const t = T % 16, r = (v, n = 20) => Math.round(v * n) / n;
  return { hoja: r(suave((t - 7.4) / .55) - suave((t - 15.4) / .55), 30), elige: r(suave((t - .9) / .35)), valor: r(5 + 3 * suave((t - 1.9) / 1.1), 12), letras: Math.floor(lim((t - 3.5) / 2.9) * 36), pulsa: r(suave((t - 6.8) / .15) - suave((t - 7.2) / .3), 10), dias: r(lim((t - 8.1) / 3.2) * 24, 4) };
}

// Un paseo real por PromptNow, con capturas de la web: portada, categorías, una pregunta que se responde y el repaso. q = 0..1
const RATON = [[0, 900, 620], [.13, 1396, 40], [.17, 1396, 40], [.30, 470, 420], [.35, 470, 420], [.42, 640, 520], [.62, 700, 540], [.70, 846, 626], [.74, 846, 626], [.90, 980, 560], [1, 980, 560]], PULSA = [.15, .335, .725];
export function monitor(x, w, h, I, q) {
  const esc = (n, a, b) => suave((q - a) / .03) * (b == null ? 1 : 1 - suave((q - b) / .03)); x.fillStyle = '#f7f5f2'; x.fillRect(0, 0, w, h);
  const z = 1 + .42 * suave((q - .37) / .07); x.save(); x.translate(w / 2, h / 2); x.scale(z, z); x.translate(-w / 2, -(h / 2 + (420 - h / 2) * (z - 1) / .42)); // al llegar a las preguntas se acerca, para que se lean
  const pone = (img, a, dy = 0) => { if (a <= 0) return; x.globalAlpha = a; portada(x, img, w, h, dy * (1 - a)); x.globalAlpha = 1; };
  if (q < .19) pone(I.pn_inicio, 1); pone(I.pn_categorias, esc(1, .155, .37), 26); pone(I.pn_pregunta, esc(1, .34, .77), 26);
  const n = lim((q - .43) / .22); if (n > 0 && q < .77) { x.save(); x.beginPath(); x.rect(497, 438, 24 + 540 * n, 130); x.clip(); x.drawImage(I.pn_respuesta, 497, 438, 606, 130); x.restore(); }
  pone(I.pn_repaso, esc(1, .73), 26);
  let i = 1; while (i < RATON.length - 1 && q > RATON[i][0]) i++; const [t0, x0, y0] = RATON[i - 1], [t1, x1, y1] = RATON[i], k = suave((q - t0) / (t1 - t0)), mx = x0 + (x1 - x0) * k, my = y0 + (y1 - y0) * k;
  for (const p of PULSA) { const d = Math.abs(q - p) / .014; if (d < 1) { x.strokeStyle = `rgb(124 58 237 / ${.7 * (1 - d)})`; x.lineWidth = 5; x.beginPath(); x.arc(mx, my, 14 + 24 * (1 - d), 0, 7); x.stroke(); } }
  flecha(x, mx, my, 1.25); x.restore();
}
function flecha(x, a, b, k) {
  x.save(); x.translate(a, b); x.scale(k, k); x.shadowColor = 'rgb(0 0 0 / .35)'; x.shadowBlur = 8; x.shadowOffsetY = 3; x.fillStyle = '#111'; x.strokeStyle = '#fff'; x.lineWidth = 2.6; x.lineJoin = 'round';
  x.beginPath(); x.moveTo(0, 0); x.lineTo(0, 27); x.lineTo(6.5, 21); x.lineTo(11, 31); x.lineTo(16, 28.8); x.lineTo(11.6, 19); x.lineTo(20, 19); x.closePath(); x.stroke(); x.shadowColor = 'transparent'; x.fill(); x.restore();
}

export function portatil(x, w, h, img, y0 = 0) { x.fillStyle = '#fff'; x.fillRect(0, 0, w, h); portada(x, img, w, h, y0); }

// El correo que escribe quien visita la web, en directo.
export function correo(x, w, h, m, T, cursor) {
  x.fillStyle = '#0d0e12'; x.fillRect(0, 0, w, h);
  const g = x.createRadialGradient(w * .5, 0, 0, w * .5, 0, w * .8); g.addColorStop(0, '#262a36'); g.addColorStop(1, '#0d0e1200');
  x.fillStyle = g; x.fillRect(0, 0, w, h);
  const a = w * .09, b = h * .085, cw = w - 2 * a, ch = h * .85;
  x.save(); x.shadowColor = '#000'; x.shadowBlur = 80; x.shadowOffsetY = 30; x.fillStyle = '#f4f3f0'; caja(x, a, b, cw, ch, 22); x.fill(); x.restore();
  const m1 = a + 48; let y = b + 74;
  x.textBaseline = 'alphabetic'; x.fillStyle = '#17181c'; x.font = `600 46px ${SERIF}`; x.fillText(T.asunto, m1, y); y += 34;
  const fila = (k, v) => {
    x.strokeStyle = '#d9d7d1'; x.lineWidth = 2; x.beginPath(); x.moveTo(m1, y); x.lineTo(a + cw - 48, y); x.stroke();
    x.font = `400 27px ${SANS}`; x.fillStyle = '#8b8a86'; x.fillText(k, m1, y + 42);
    x.fillStyle = '#17181c'; x.font = `500 27px ${SANS}`; x.save(); x.beginPath(); x.rect(m1 + 130, y, cw - 226, 60); x.clip(); x.fillText(v, m1 + 130, y + 42); x.restore(); y += 62;
  };
  fila(T.para, 'Pau'); fila(T.de, [m.name, m.email].filter(Boolean).join('  ')); fila(T.motivo, m.reason || '');
  x.beginPath(); x.moveTo(m1, y); x.lineTo(a + cw - 48, y); x.stroke(); y += 58;
  x.font = `400 32px ${SANS}`; x.fillStyle = '#17181c';
  const alto = 45, caben = Math.floor((b + ch - y - 18) / alto);
  let ls = []; String(m.message || '').split('\n').forEach((p) => { ls = ls.concat(p ? lineas(x, p, cw - 96) : ['']); });
  if (!ls.length) ls = [''];
  ls = ls.slice(-caben);
  ls.forEach((l, i) => x.fillText(l, m1, y + i * alto));
  if (cursor) { const l = ls[ls.length - 1]; x.fillStyle = '#c98a2b'; x.fillRect(m1 + x.measureText(l).width + 4, y + (ls.length - 1) * alto - 29, 4, 38); }
}

// TPV: tres años de trabajo cobrados línea a línea. Cada tecla lleva el color de su área, el mismo que su línea del tique. q = 0..1
const AREA = { Flutter: 0, Dart: 0, Angular: 1, TypeScript: 1, Nx: 1, Java: 2, Grails: 2, MySQL: 2, Liquibase: 2 }, TINTE = ['#3ecfb0', '#ff8a70', '#ece6dc', '#a8a29b'];
export function tpv(x, w, h, T, q) {
  const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#232224'); g.addColorStop(1, '#151416'); x.fillStyle = g; x.fillRect(0, 0, w, h);
  const m = 34; x.textBaseline = 'middle'; x.fillStyle = '#fbf9f4'; caja(x, m, 27, 46, 46, 13); x.fill(); // tique dentro del distintivo
  x.fillStyle = '#1c1b1d'; x.beginPath(); x.moveTo(m + 13, 37); x.lineTo(m + 33, 37); x.lineTo(m + 33, 63); x.lineTo(m + 29.7, 60); x.lineTo(m + 26.4, 63); x.lineTo(m + 23, 60); x.lineTo(m + 19.7, 63); x.lineTo(m + 16.4, 60); x.lineTo(m + 13, 63); x.closePath(); x.fill(); x.fillStyle = '#fbf9f4'; x.fillRect(m + 17, 43, 12, 3); x.fillRect(m + 17, 50, 8, 3);
  x.fillStyle = '#fff'; x.font = `600 35px ${SANS}`; x.fillText(T.titulo, m + 64, 51); x.textAlign = 'right'; x.font = `500 27px ${SANS}`; x.fillStyle = '#b8b3ad'; x.fillText(T.fechas, w - m, 51); x.textAlign = 'left';
  const cols = 3, hu = 16, gy = 102, gw = (w * .595 - m - 2 * hu) / cols, gh = (h - gy - m - 3 * hu) / 4;
  T.stack.forEach((s, i) => {
    const c = TINTE[AREA[s] ?? 3], cx = m + (i % cols) * (gw + hu), cy = gy + Math.floor(i / cols) * (gh + hu), an = i === T.stack.length - 1 ? gw + (cols - 1 - i % cols) * (gw + hu) : gw, on = lim(q * (T.stack.length + 1) - i), p = on > 0 && on < 1 ? Math.sin(on * Math.PI) : 0;
    x.save(); if (p) { x.translate(cx + an / 2, cy + gh / 2); x.scale(1 - .035 * p, 1 - .035 * p); x.translate(-cx - an / 2, -cy - gh / 2); }
    x.fillStyle = '#302e31'; caja(x, cx, cy, an, gh, 18); x.fill(); x.save(); caja(x, cx, cy, an, gh, 18); x.clip(); x.globalAlpha = on >= 1 ? .26 : .85 * p + .10; x.fillStyle = c; x.fillRect(cx, cy, an, gh); x.globalAlpha = 1; x.fillRect(cx, cy, 8, gh); x.restore();
    x.fillStyle = '#fff'; x.font = `600 30px ${SANS}`; x.fillText(s, cx + 30, cy + gh - 36);
    if (on >= 1) { x.fillStyle = c; x.beginPath(); x.arc(cx + an - 34, cy + 34, 16, 0, 7); x.fill(); x.strokeStyle = '#151416'; x.lineWidth = 4.5; x.lineCap = x.lineJoin = 'round'; x.beginPath(); x.moveTo(cx + an - 41, cy + 35); x.lineTo(cx + an - 36, cy + 40); x.lineTo(cx + an - 27, cy + 29); x.stroke(); }
    x.restore();
  });
  // el tique
  const tx = w * .622, tw = w - tx - m, th = h - gy - m, pie = 112, papel = th - pie - hu;
  x.fillStyle = '#fbf9f4'; x.beginPath(); x.roundRect(tx, gy, tw, papel - 12, [18, 18, 0, 0]); x.fill(); x.beginPath(); x.moveTo(tx, gy + papel - 13); for (let i = 0, n = 22; i <= n; i++) x.lineTo(tx + tw * i / n, gy + papel - (i % 2 ? 0 : 13)); x.closePath(); x.fill();
  let y = gy + 58; T.lineas.forEach((l, i) => {
    const a = suave((q - .15 - i * .24) / .06); if (a > 0) { x.globalAlpha = a; x.fillStyle = i === 2 ? '#8d867c' : TINTE[i]; /* el crema no se ve sobre el papel */ x.beginPath(); x.arc(tx + 38, y, 10, 0, 7); x.fill(); x.fillStyle = '#1c1b1d'; let f = 31; x.font = `600 ${f}px ${SANS}`; const an = x.measureText(l).width, cabe = tw - 62 - 26; if (an > cabe) x.font = `600 ${f * cabe / an}px ${SANS}`; x.fillText(l, tx + 62, y + 1); x.globalAlpha = 1; }
    y += 46; x.strokeStyle = '#d8d3c8'; x.lineWidth = 2.5; x.setLineDash([7, 7]); x.beginPath(); x.moveTo(tx + 26, y); x.lineTo(tx + tw - 26, y); x.stroke(); x.setLineDash([]); y += 46;
  });
  codigo(x, tx + 28, gy + papel - 118, tw - 56, 74);
  const co = q > .86, py = gy + th - pie; x.fillStyle = co ? '#3ecfb0' : '#353336'; caja(x, tx, py, tw, pie, 20); x.fill(); x.fillStyle = co ? '#1c1b1d' : '#b8b3ad'; x.font = `600 38px ${SANS}`; x.fillText(T.total, tx + 30, py + pie / 2 + 1);
  if (co) { x.textAlign = 'right'; x.font = `600 48px ${SANS}`; x.fillText(T.anios, tx + tw - 30, py + pie / 2 + 1); x.textAlign = 'left'; } x.textBaseline = 'alphabetic';
}

export function lector(x, w, h, q, ok) {
  x.fillStyle = '#08131a'; x.fillRect(0, 0, w, h);
  x.fillStyle = '#eef4f7'; caja(x, w * .09, h * .10, w * .82, h * .46, 14); x.fill();
  codigo(x, w * .16, h * .16, w * .68, h * .34);
  x.fillStyle = 'rgb(255 60 40 / .85)'; x.fillRect(w * .09, h * (.12 + .42 * q), w * .82, 5);
  x.fillStyle = ok ? '#7ee2b8' : '#39505c'; x.beginPath(); x.arc(w / 2, h * .76, w * .13, 0, 7); x.fill();
  x.strokeStyle = '#08131a'; x.lineWidth = 9; x.lineCap = 'round'; x.beginPath(); x.moveTo(w * .44, h * .762); x.lineTo(w * .485, h * .795); x.lineTo(w * .565, h * .725); x.stroke();
}
function codigo(x, a, b, w, h) {
  let p = a, i = 7; x.fillStyle = '#0a0a0c';
  while (p < a + w) { i = (i * 73 + 41) % 101; const g = 2 + i % 4 * 2; x.fillRect(p, b, Math.min(g, a + w - p), h); p += g + 3 + i % 3 * 2; }
}
export function etiqueta(x, w, h) {
  x.fillStyle = '#efece4'; x.fillRect(0, 0, w, h);
  x.fillStyle = '#0a0a0c'; x.font = `600 ${h * .25}px ${SANS}`; x.textBaseline = 'alphabetic'; x.fillText('Pau', w * .07, h * .29);
  x.font = `500 ${h * .13}px ${SANS}`; x.fillText('Barcelona', w * .07, h * .46);
  codigo(x, w * .07, h * .56, w * .86, h * .34);
}
// Reloj de mesa: la temperatura que hace ahora en Barcelona.
export function reloj(x, w, h, grados) {
  x.fillStyle = '#050608'; x.fillRect(0, 0, w, h);
  x.fillStyle = '#ffb45e'; x.shadowColor = '#ff8a2b'; x.shadowBlur = 22; x.textAlign = 'center'; x.textBaseline = 'middle';
  x.font = `600 ${h * .80}px ${SANS}`; x.fillText(grados || 'BCN', w * (grados ? .53 : .5), h * .54); x.shadowBlur = 0; x.textAlign = 'left';
}

// Reloj de Vekral: su esfera y, al rato, el aviso real de la app del cliente cuando acaba el descanso entre series.
const MARCA = ['M0 2.4Q0 0 1.73 1.66L17.27 16.51Q19 18.17 19 20.57L19 60.77Q19 63.17 17.27 61.51L1.73 46.66Q0 45 0 42.6ZM24 25.36Q24 22.96 25.73 24.62L41.27 39.47Q43 41.13 43 43.53L43 83.73Q43 86.13 41.27 84.47L25.73 69.62Q24 67.96 24 65.56Z',
  'M48 48.31Q48 45.91 49.73 47.57L55.77 53.34Q57.5 55 59.23 53.34L65.27 47.57Q67 45.91 67 48.31L67 88.51Q67 90.91 65.27 92.57L59.23 98.34Q57.5 100 55.77 98.34L49.73 92.57Q48 90.91 48 88.51ZM72 43.53Q72 41.13 73.73 39.47L89.27 24.62Q91 22.96 91 25.36L91 65.56Q91 67.96 89.27 69.62L73.73 84.47Q72 86.13 72 83.73ZM96 20.57Q96 18.17 97.73 16.51L113.27 1.66Q115 0 115 2.4L115 42.6Q115 45 113.27 46.66L97.73 61.51Q96 63.17 96 60.77Z'];
function marca(x, a, b, ancho) { x.save(); x.translate(a, b); x.scale(ancho / 115, ancho / 115); x.fillStyle = '#fff'; x.fill(new Path2D(MARCA[0])); x.fillStyle = '#ffc568'; x.fill(new Path2D(MARCA[1])); x.restore(); }
export function pulsera(x, w, h, { hora, dia, seg, q, T }) {
  x.fillStyle = '#000'; x.fillRect(0, 0, w, h); x.textBaseline = 'alphabetic';
  if (q < 1) {
    x.save(); x.globalAlpha = 1 - q; x.translate(0, -q * h * .12);
    x.lineWidth = w * .022; x.strokeStyle = '#2a2a2d'; caja(x, w * .045, w * .045, w * .91, h - w * .09, w * .20); x.stroke();
    const L = 2 * (w * .91 + h - w * .09) - (8 - 2 * Math.PI) * w * .20; x.strokeStyle = '#ffc568'; x.lineCap = 'round'; x.setLineDash([L * seg / 60 + .01, L]); caja(x, w * .045, w * .045, w * .91, h - w * .09, w * .20); x.stroke(); x.setLineDash([]);
    x.textAlign = 'center'; x.fillStyle = '#ffc568'; x.font = `600 ${w * .105}px ${SANS}`; x.fillText(dia, w / 2, h * .27);
    x.fillStyle = '#fff'; x.font = `600 ${w * .315}px ${SANS}`; x.fillText(hora, w / 2, h * .575); marca(x, w * .40, h * .68, w * .20); x.textAlign = 'left'; x.restore();
  }
  if (q > 0) {
    x.save(); x.globalAlpha = q; x.translate(0, (1 - q) * h * .5);
    x.fillStyle = '#1b1b1e'; caja(x, w * .035, h * .17, w * .93, h * .80, w * .12); x.fill();
    x.fillStyle = '#0b0b0b'; caja(x, w * .085, h * .055, w * .235, w * .235, w * .06); x.fill(); x.strokeStyle = '#3a3a3e'; x.lineWidth = 2; x.stroke(); marca(x, w * .13, h * .055 + w * .058, w * .145);
    x.fillStyle = '#ffc568'; x.font = `600 ${w * .092}px ${SANS}`; x.fillText('Vekral', w * .365, h * .265);
    x.fillStyle = '#fff'; x.font = `600 ${w * .142}px ${SANS}`; const y = parrafo(x, T.titulo, w * .095, h * .445, w * .82, w * .155, 2);
    x.fillStyle = '#b9b9c0'; x.font = `400 ${w * .107}px ${SANS}`; parrafo(x, T.texto, w * .095, y + h * .015, w * .82, w * .128, 2); x.restore();
  }
}

// El panel del entrenador en el MacBook: escribe la rutina a la izquierda y a la derecha le llegan las series que su cliente va marcando. q = 0..1
const MENU = [['Clientes', (x) => { x.arc(-3, -4, 4.2, 0, 7); x.moveTo(-11, 9); x.quadraticCurveTo(-10, 2, -3, 2); x.quadraticCurveTo(4, 2, 5, 9); x.moveTo(5, -8); x.quadraticCurveTo(9, -4, 5, 0); x.moveTo(8, 3); x.quadraticCurveTo(11, 5, 11.5, 9); }],
  ['Agenda', (x) => { x.roundRect(-9, -8, 18, 17, 3); x.moveTo(-9, -2); x.lineTo(9, -2); x.moveTo(-4, -11); x.lineTo(-4, -6); x.moveTo(4, -11); x.lineTo(4, -6); }],
  ['Ejercicios', (x) => { x.moveTo(-5, 0); x.lineTo(5, 0); x.roundRect(-9, -6, 4, 12, 1.5); x.roundRect(5, -6, 4, 12, 1.5); x.moveTo(-12, -3); x.lineTo(-12, 3); x.moveTo(12, -3); x.lineTo(12, 3); }],
  ['Recetas', (x) => { x.moveTo(-6, -10); x.lineTo(-6, 10); x.moveTo(-10, -10); x.lineTo(-10, -4); x.quadraticCurveTo(-6, 1, -2, -4); x.lineTo(-2, -10); x.moveTo(6, 10); x.lineTo(6, -10); x.quadraticCurveTo(11, -6, 10, 2); x.lineTo(6, 2); }],
  ['Plantillas', (x) => { x.roundRect(-9, -9, 18, 6, 1.5); x.roundRect(-9, 1, 8, 8, 1.5); x.roundRect(3, 1, 6, 8, 1.5); }],
  ['Ajustes', (x) => { x.arc(0, 0, 3.4, 0, 7); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, c = Math.cos(a), s = Math.sin(a); x.moveTo(c * 7, s * 7); x.lineTo(c * 10.5, s * 10.5); } x.moveTo(7, 0); x.arc(0, 0, 7, 0, 7); }]];
const PLAN = [['1', '8', '80'], ['2', '8', '80'], ['3', '6', '82,5'], ['4', '6', '82,5']], HECHO = [['8 × 80 kg', '18:04', .14], ['8 × 80 kg', '18:07', .36], ['6 × 82,5 kg', 'ahora', .60]];
export function entrenador(x, w, h0, q) {
  const k = w / 1280, tapa = 32 * k, h = h0 - tapa; x.fillStyle = '#1d1c1a'; x.fillRect(0, 0, w, tapa); x.fillStyle = '#000'; x.beginPath(); x.roundRect(w / 2 - 82 * k, -20 * k, 164 * k, 20 * k + tapa, 11 * k); x.fill(); // franja de arriba con la muesca de la cámara
  x.save(); x.translate(0, tapa); x.scale(k, k); const W = 1280, H = h / k, ORO = '#ffc568', GR = '#b3b3b3', TE = '#8a8a8a', LI = '#2a2a2a', L = (n, p, c) => { x.font = `${p} ${n}px ${SANS}`; x.fillStyle = c; };
  x.fillStyle = '#0b0b0b'; x.fillRect(0, 0, W, H); x.textBaseline = 'middle'; x.lineCap = x.lineJoin = 'round';
  // barra lateral
  x.fillStyle = LI; x.fillRect(232, 0, 1, H); x.fillRect(0, 78, 232, 1); marca(x, 24, 24, 32); L(23, 700, ORO); x.fillText('Vekral', 68, 40);
  MENU.forEach(([n, ic], i) => { const y = 118 + i * 50; if (!i) { x.fillStyle = '#1f1f1f'; caja(x, 14, y - 22, 204, 44, 12); x.fill(); } x.save(); x.translate(42, y); x.strokeStyle = i ? GR : ORO; x.lineWidth = 1.9; x.beginPath(); ic(x); x.stroke(); x.restore(); L(17, 600, i ? GR : '#fff'); x.fillText(n, 68, y + 1); });
  x.fillStyle = LI; x.fillRect(0, H - 104, 232, 1); x.fillStyle = '#151515'; caja(x, 14, H - 88, 204, 70, 12); x.fill(); x.strokeStyle = LI; x.lineWidth = 1; x.stroke(); L(17, 600, '#fff'); x.fillText('Estudio Norte', 30, H - 64); L(14, 400, GR); x.fillText('Titular', 30, H - 40);
  // cabecera del cliente
  const a = 272, an = W - a - 40; L(16, 400, TE); x.fillText('Clientes  /', a, 44); L(16, 400, GR); x.fillText('Lucía Martín', a + 86, 44); L(38, 700, '#fff'); x.fillText('Lucía Martín', a, 88);
  let tx = a; ['Resumen', 'Rutina', 'Dieta', 'Periodización', 'Progreso', 'Llamadas'].forEach((t, i) => { L(17, 600, i === 1 ? '#fff' : GR); x.fillText(t, tx + 4, 142); const m = x.measureText(t).width; if (i === 1) { x.fillStyle = ORO; x.fillRect(tx - 4, 163, m + 16, 3); } tx += m + 34; }); x.fillStyle = LI; x.fillRect(a, 166, an, 1);
  // las dos mitades: lo que escribe y lo que le llega
  const y0 = 196, alto = H - y0 - 36, aw = (an - 20) / 2; [0, 1].forEach((i) => { x.fillStyle = '#151515'; caja(x, a + i * (aw + 20), y0, aw, alto, 18); x.fill(); x.strokeStyle = LI; x.lineWidth = 1; x.stroke(); });
  const b = a + 26, c = a + aw + 46, bw = aw - 52; L(15, 400, TE); x.fillText('Rutina · Torso A', b, y0 + 34); x.fillText('Lo que ha hecho hoy', c, y0 + 34); L(28, 600, '#fff'); x.fillText('Press banca', b, y0 + 72); x.fillText('Press banca', c, y0 + 72);
  L(15, 400, TE); x.fillText('Serie', b, y0 + 118); x.textAlign = 'right'; x.fillText('Reps', b + bw * .62, y0 + 118); x.fillText('Kg', b + bw, y0 + 118); x.textAlign = 'left';
  const va = HECHO.filter((e) => q > e[2]).length;
  PLAN.forEach((f, i) => { const y = y0 + 162 + i * 53, on = i === va; if (on) { x.fillStyle = '#1f1f1f'; caja(x, b - 12, y - 25, bw + 24, 50, 12); x.fill(); } L(23, on ? 600 : 500, on ? ORO : '#dcdcdc'); x.fillText(f[0], b, y); x.textAlign = 'right'; x.fillText(f[1], b + bw * .62, y); x.fillText(f[2], b + bw, y); x.textAlign = 'left'; });
  x.fillStyle = '#0b0b0b'; caja(x, b - 8, y0 + 386, bw + 16, 64, 12); x.fill(); L(17, 400, GR); x.textBaseline = 'alphabetic'; parrafo(x, 'Pausa de un segundo en el pecho en la primera serie', b + 10, y0 + 424, bw - 16, 25, 1); x.textBaseline = 'middle';
  x.fillStyle = ORO; x.beginPath(); x.arc(b + 4, y0 + alto - 32, 5, 0, 7); x.fill(); L(16, 400, GR); x.fillText('Guardado · Lucía ya lo tiene', b + 20, y0 + alto - 31);
  HECHO.forEach(([t, cu, en], i) => { const s = suave((q - en) / .05); if (s <= 0) return; const y = y0 + 108 + i * 82 + (1 - s) * 18, ya = i === va - 1; x.globalAlpha = s; x.fillStyle = ya ? '#1f1f1f' : '#151515'; caja(x, c - 8, y, bw + 16, 68, 14); x.fill(); x.strokeStyle = ya ? 'rgb(255 197 104 / .7)' : LI; x.lineWidth = ya ? 1.8 : 1.2; x.stroke();
    x.strokeStyle = ORO; x.lineWidth = 3; x.beginPath(); x.moveTo(c + 10, y + 34); x.lineTo(c + 17, y + 41); x.lineTo(c + 30, y + 26); x.stroke(); L(20, 400, TE); x.fillText(String(i + 1), c + 46, y + 35); L(23, 600, ya ? '#fff' : '#dcdcdc'); x.fillText(t, c + 70, y + 35); x.textAlign = 'right'; L(18, 500, ya ? ORO : TE); x.fillText(ya && i < 2 ? 'ahora' : cu, c + bw - 6, y + 35); x.textAlign = 'left'; x.globalAlpha = 1; });
  L(16, 400, TE); x.fillText(`Serie ${va + 1} pendiente`, c, y0 + 126 + va * 82); x.restore(); x.textBaseline = 'alphabetic';
}

// Radar: los aviones de verdad alrededor de Barcelona, con el norte arriba. giro = rumbo del barrido en grados.
const COSTA = [[40.72, .87], [41.05, 1.06], [41.11, 1.26], [41.16, 1.47], [41.21, 1.73], [41.235, 1.82], [41.265, 1.98], [41.285, 2.08], [41.31, 2.15], [41.38, 2.19], [41.45, 2.26], [41.53, 2.45], [41.61, 2.66], [41.67, 2.79], [41.72, 2.93], [41.85, 3.13], [41.95, 3.22]];
export const ALCANCE = 60; // km hasta el borde
const REACTOR = new Path2D('M0-1C.09-1 .13-.82 .13-.62L.13-.3 .95 .22 .95 .4 .13 .14 .1 .62 .36 .82 .36 .96 0 .84-.36 .96-.36 .82-.1 .62-.13 .14-.95 .4-.95 .22-.13-.3-.13-.62C-.13-.82-.09-1 0-1Z');
export function radar(x, w, h, { giro, aviones, rumbo, sin, vivo, dos }) {
  const c = w / 2, R = w * .475, G = Math.PI / 180, en = (az, km) => [c + R * km / ALCANCE * Math.sin(az * G), c - R * km / ALCANCE * Math.cos(az * G)];
  const g = x.createRadialGradient(c, c, 0, c, c, w * .5); g.addColorStop(0, '#07311c'); g.addColorStop(.8, '#041d11'); g.addColorStop(1, '#020c07'); x.fillStyle = g; x.fillRect(0, 0, w, h);
  x.fillStyle = 'rgb(120 255 170 / .07)'; x.beginPath(); x.moveTo(c, c); x.arc(c, c, R, (rumbo - 24 - 90) * G, (rumbo + 24 - 90) * G); x.fill(); // hacia donde mira la ventana
  if (giro != null && x.createConicGradient) { const k = x.createConicGradient((giro - 90) * G, c, c); k.addColorStop(0, 'rgb(90 255 150 / 0)'); k.addColorStop(.76, 'rgb(90 255 150 / 0)'); k.addColorStop(.9, 'rgb(90 255 150 / .08)'); k.addColorStop(1, 'rgb(90 255 150 / .34)'); x.fillStyle = k; x.beginPath(); x.arc(c, c, R, 0, 7); x.fill(); } else if (giro != null) for (let i = 0; i < 26; i++) { x.fillStyle = `rgb(90 255 150 / ${.30 * (1 - i / 26) ** 1.7})`; x.beginPath(); x.moveTo(c, c); x.arc(c, c, R, (giro - 90 - (i + 1) * 3) * G, (giro - 90 - i * 3) * G); x.fill(); }
  x.strokeStyle = 'rgb(95 235 145 / .42)'; x.lineWidth = w * .0045; for (const k of [20, 40, 60]) { x.beginPath(); x.arc(c, c, R * k / ALCANCE, 0, 7); x.stroke(); }
  x.beginPath(); x.moveTo(c - R, c); x.lineTo(c + R, c); x.moveTo(c, c - R); x.lineTo(c, c + R); x.strokeStyle = 'rgb(95 235 145 / .22)'; x.stroke();
  x.save(); x.beginPath(); x.arc(c, c, R, 0, 7); x.clip(); x.strokeStyle = 'rgb(140 255 180 / .85)'; x.lineWidth = w * .008; x.lineJoin = 'round'; x.beginPath();
  COSTA.forEach(([la, lo], i) => { const X = c + R * (lo - 2.16406) * 83.4 / ALCANCE, Y = c - R * (la - 41.40686) * 111.3 / ALCANCE; i ? x.lineTo(X, Y) : x.moveTo(X, Y); }); x.stroke(); x.restore();
  if (giro != null) { const [a, b] = en(giro, ALCANCE); x.strokeStyle = '#c9ffdc'; x.lineWidth = w * .008; x.beginPath(); x.moveTo(c, c); x.lineTo(a, b); x.stroke(); }
  x.textBaseline = 'middle'; let puesto = false;
  for (const p of aviones) {
    if (p.km > ALCANCE * .985) continue; const [a, b] = en(p.az, p.km), hace = giro == null ? 0 : ((giro - p.az) % 360 + 360) % 360, v = .42 + .58 * Math.exp(-hace / 110);
    x.save(); x.translate(a, b); x.rotate(p.rumbo * G); x.fillStyle = `rgb(255 226 130 / ${v})`; x.shadowColor = '#ffd76a'; x.shadowBlur = w * .02 * v; const e = w * .036; x.scale(e, e); x.fill(REACTOR); x.shadowBlur = 0; for (let j = 1; j < 5; j++) { x.globalAlpha = .5 - .1 * j; x.beginPath(); x.arc(0, 1.1 + j * .62, .13, 0, 7); x.fill(); } x.restore();
    if (!puesto && p.nombre) { puesto = true; x.font = `600 ${w * .062}px ${SANS}`; const t = p.nombre, an = x.measureText(t).width, d = a > c + R * .42 || (a < c && a > c - R * .42) ? -an - w * .045 : w * .045; x.fillStyle = 'rgb(2 14 8 / .62)'; caja(x, a + d - w * .012, b - w * .04, an + w * .024, w * .08, w * .015); x.fill(); x.fillStyle = '#ffeab0'; x.fillText(t, a + d, b + w * .004); }
  }
  x.fillStyle = '#eafff1'; x.beginPath(); x.arc(c, c, w * .011, 0, 7); x.fill();
  x.textAlign = 'center'; x.font = `600 ${w * .058}px ${SANS}`; const t = sin || vivo, an = x.measureText(t).width, y = c + R * .72; x.fillStyle = 'rgb(2 14 8 / .72)'; caja(x, c - an / 2 - w * .045, y - w * .042, an + w * .075, w * .084, w * .042); x.fill();
  x.fillStyle = sin ? '#8fb89d' : '#eafff1'; x.fillText(t, c + w * .012, y + w * .004); if (!sin) { x.fillStyle = dos ? '#ff4b3e' : '#7a201a'; x.beginPath(); x.arc(c - an / 2 - w * .018, y, w * .0125, 0, 7); x.fill(); } x.textAlign = 'left';
}
// La ficha que lleva debajo: el vuelo más cercano, con sus datos de ahora mismo.
export function radarFicha(x, w, h, v, T) {
  x.fillStyle = '#0a0703'; x.fillRect(0, 0, w, h); x.fillStyle = '#ffb648'; x.shadowColor = '#ff8a1c'; x.shadowBlur = h * .05; x.textBaseline = 'middle'; const m = w * .045;
  if (!v) { x.textAlign = 'center'; x.font = `600 ${h * .27}px ${MONO}`; x.fillText(T.sin, w / 2, h / 2); x.textAlign = 'left'; x.shadowBlur = 0; return; }
  const cabe = (t, f, p, an) => { x.font = `${p} ${f}px ${MONO}`; const r = x.measureText(t).width; if (r > an) x.font = `${p} ${f * an / r}px ${MONO}`; };
  cabe(v.vuelo, h * .34, 700, w * .42); x.fillText(v.vuelo, m, h * .28); x.textAlign = 'right'; cabe(v.linea, h * .20, 500, w * .44); x.fillText(v.linea, w - m, h * .29); x.textAlign = 'left';
  x.globalAlpha = .3; x.fillRect(m, h * .52, w - 2 * m, h * .012); x.globalAlpha = 1; const t = [v.alto, v.vel, v.dist]; cabe(t.join('  '), h * .215, 600, w - 2 * m); t.forEach((d, i) => { x.textAlign = ['left', 'center', 'right'][i]; x.fillText(d, [m, (w + x.measureText(t[0]).width - x.measureText(t[2]).width) / 2, w - m][i], h * .755); }); x.textAlign = 'left'; x.shadowBlur = 0;
}

// Escritorio retro original: cielo degradado y colinas, igual que la versión XP de la web.
const RETRO = '"Trebuchet MS", Tahoma, sans-serif';
export function crt(x, w, h, T, fase, k) {
  if (fase === 'arranque') {
    x.fillStyle = '#000'; x.fillRect(0, 0, w, h);
    const g = x.createLinearGradient(0, h * .34, 0, h * .50); g.addColorStop(.2, '#fff'); g.addColorStop(.52, '#9fc3ff'); g.addColorStop(.54, '#4f86e8'); g.addColorStop(1, '#cfe2ff');
    x.fillStyle = g; x.font = `700 124px ${RETRO}`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('Pau', w / 2, h * .42);
    x.strokeStyle = '#b9bcc6'; x.lineWidth = 3; caja(x, w * .33, h * .60, w * .34, 30, 9); x.stroke();
    for (let i = 0; i < 3; i++) { x.fillStyle = '#ffc25e'; caja(x, w * .33 + 8 + ((k * 14 + i * 26) % (w * .34 - 36)), h * .60 + 7, 20, 16, 3); x.fill(); }
    x.textAlign = 'left'; return;
  }
  // el mismo escritorio que se abre en xp.html
  x.drawImage(T.fondo, 0, 0, w, h);
  [0, 1, 7, 2, 3].forEach((n, i) => {
    const y = h * .045 + i * h * .172, c = T.iconos.height; x.drawImage(T.iconos, n * c, 0, c, c, w * .052, y, 82, 82);
    x.fillStyle = 'rgb(255 255 255 / .92)'; x.fillRect(w * .052 + 12, y + 92, 58, 9);
  });
  const bw = w * .60, bh = h * .46, bx = w * .24, by = h * .10;
  x.fillStyle = '#1155dd'; caja(x, bx, by, bw, bh, [15, 15, 3, 3]); x.fill();
  const tb = x.createLinearGradient(0, by, 0, by + 54); tb.addColorStop(0, '#0a4fd6'); tb.addColorStop(.06, '#3f96ff'); tb.addColorStop(.22, '#0055e5'); tb.addColorStop(.86, '#0062f7'); tb.addColorStop(1, '#0040c4');
  x.fillStyle = tb; caja(x, bx, by, bw, 54, [15, 15, 0, 0]); x.fill();
  x.fillStyle = '#e25535'; caja(x, bx + bw - 47, by + 9, 37, 37, 6); x.fill(); x.strokeStyle = '#fff'; x.lineWidth = 2; x.stroke();
  x.lineWidth = 5; x.beginPath(); x.moveTo(bx + bw - 37, by + 19); x.lineTo(bx + bw - 20, by + 36); x.moveTo(bx + bw - 20, by + 19); x.lineTo(bx + bw - 37, by + 36); x.stroke();
  x.fillStyle = '#fff'; x.font = `700 28px ${RETRO}`; x.textBaseline = 'middle'; x.fillText('Pau', bx + 22, by + 29);
  x.fillStyle = '#fdfdfb'; x.fillRect(bx + 7, by + 54, bw - 14, bh - 61);
  x.fillStyle = '#0b3fb0'; x.font = `700 43px ${RETRO}`; x.textBaseline = 'alphabetic';
  parrafo(x, T.frase, bx + 36, by + 122, bw - 66, 54, 5);
  const by2 = h - 58, bg = x.createLinearGradient(0, by2, 0, h); bg.addColorStop(0, '#3168d5'); bg.addColorStop(.05, '#5aa2f5'); bg.addColorStop(.12, '#2c6be0'); bg.addColorStop(1, '#173f9e');
  x.fillStyle = bg; x.fillRect(0, by2, w, 58);
  const sb = x.createLinearGradient(0, by2, 0, h); sb.addColorStop(0, '#73cf6f'); sb.addColorStop(.2, '#3f9f3f'); sb.addColorStop(1, '#246b24'); x.fillStyle = sb; caja(x, 0, by2, 186, 58, [0, 20, 20, 0]); x.fill();
  x.fillStyle = '#fff'; x.font = `italic 700 34px ${RETRO}`; x.textBaseline = 'middle'; x.fillText(T.inicio, 40, by2 + 29);
  x.fillStyle = '#1390e8'; x.fillRect(w - 128, by2, 128, 58); x.fillStyle = '#fff';
  x.font = `400 26px ${RETRO}`; x.textAlign = 'right'; x.fillText(T.hora, w - 24, by2 + 31); x.textAlign = 'left';
  const mx = w * (.62 + .1 * Math.sin(k * .7)), my = h * (.72 + .05 * Math.cos(k * .9));
  x.fillStyle = '#fff'; x.strokeStyle = '#000'; x.lineWidth = 3; x.beginPath(); x.moveTo(mx, my); x.lineTo(mx, my + 38); x.lineTo(mx + 9, my + 29); x.lineTo(mx + 16, my + 44); x.lineTo(mx + 23, my + 41); x.lineTo(mx + 16, my + 27); x.lineTo(mx + 28, my + 27); x.closePath(); x.fill(); x.stroke();
}
// Etiqueta de la hoja que elige la IA en CVclick.
export function etiquetaIA(x, w, h, t) {
  x.fillStyle = '#0d8a6f'; x.fillRect(0, 0, w, h); x.textBaseline = 'middle'; let f = h * .47; x.font = `600 ${f}px ${SANS}`; const cabe = w * .72; f *= Math.min(1, cabe / x.measureText(t).width); x.font = `600 ${f}px ${SANS}`; const an = x.measureText(t).width, x0 = (w - an - h * .62) / 2, c = x0 + h * .22;
  const chispa = (a, b, r) => { x.beginPath(); x.moveTo(a, b - r); x.quadraticCurveTo(a, b, a + r, b); x.quadraticCurveTo(a, b, a, b + r); x.quadraticCurveTo(a, b, a - r, b); x.quadraticCurveTo(a, b, a, b - r); x.fill(); };
  x.fillStyle = '#fff'; chispa(c - h * .03, h * .53, h * .25); chispa(c + h * .17, h * .28, h * .11); x.fillText(t, x0 + h * .62, h * .53);
}
