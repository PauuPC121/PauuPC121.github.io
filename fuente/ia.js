// La red que entiende lo que se le pide a la Barcelona de la ventana. La entrena ia_entrena.py y se ejecuta aquí, en el navegador: lo que se escribe no se envía a ninguna parte.
export const TIEMPOS = { sol: 'despejado', nubes: 'nubes', cubierto: 'cubierto', lluvia: 'lluvia', tormenta: 'tormenta', niebla: 'niebla', nieve: 'nieve' };
export const CAMBIOS = ['selva', 'gaudi', 'futuro', 'globos', 'cuadro', 'bloques', 'flor', 'otono', 'arcoiris'];
const CATASTROFES = ['agua', 'arena', 'ovni']; // la red las reconoce, pero la ciudad no las hace: aquí no se destruye nada

const limpia = (s) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
function casilla(s, n) { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619) >>> 0; return ((h ^ (h >>> 15)) >>> 0) % n; }
export function trozos(s, n = 4096) { // igual que «trozos» de ia_entrena.py
  const p = limpia(s).split(' ').filter(Boolean).slice(0, 24), r = new Set();
  p.forEach((w, i) => { r.add('w' + w); if (i) r.add('p' + p[i - 1] + '_' + w); const q = '<' + w + '>'; for (const k of [3, 4, 5]) for (let j = 0; j + k <= q.length; j++) r.add(q.slice(j, j + k)); });
  return [...new Set([...r].map((x) => casilla(x, n)))];
}

export function red(buf) {
  const n = new DataView(buf).getUint32(0, true), c = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))), { sal, cas, dim, ocu, esc } = c; let o = 4 + n;
  const [E, A, a, B, b] = [cas * dim, ocu * dim, ocu, sal.length * ocu, sal.length].map((l, i) => { const v = Float32Array.from(new Int8Array(buf, o, l), (x) => x * esc[i]); o += l; return v; });
  return (frase) => { // → probabilidad de cada cosa
    const t = trozos(frase, cas), e = new Float32Array(dim), h = new Float32Array(ocu); for (const k of t) for (let i = 0; i < dim; i++) e[i] += E[k * dim + i]; for (let i = 0; i < dim; i++) e[i] *= 4 / (t.length || 1);
    for (let i = 0; i < ocu; i++) { let s = a[i]; for (let j = 0; j < dim; j++) s += A[i * dim + j] * e[j]; h[i] = Math.max(0, s); }
    const r = {}; sal.forEach((k, i) => { let s = b[i]; for (let j = 0; j < ocu; j++) s += B[i * ocu + j] * h[j]; r[k] = t.length ? 1 / (1 + Math.exp(-s)) : 0; }); return r;
  };
}

// De las probabilidades a lo que hay que hacer. «ahora» = { tiempo, cambios: { flor: 1, … } }, lo que ya está puesto.
const QUITAR = /\b(quita\w*|sin|fuera|elimina\w*|borra\w*|no (quiero|haya|hi hagi|vull|more|mas|mes)|desapare\w*|saca\w*|para de|que pare|basta|sense|treu\w*|fora|esborra\w*|prou|que pari|remove|without|delete|don t want|take away|get rid|stop|clear)\b/;
export function decide(p, ahora, frase = '') {
  const L = [...Object.keys(TIEMPOS), ...CAMBIOS].map((k) => [k, p[k]]).sort((a, b) => b[1] - a[1]), si = L.filter(([, v]) => v > .5).slice(0, 4), [duda, vale] = L[0], base = { visto: si.map(([k, v]) => ({ k, v })) };
  const otra = ['real', 'sorpresa', 'noche'].map((k) => [k, p[k]]).sort((a, b) => b[1] - a[1])[0];
  if (otra[1] > .5 && otra[1] > vale) return { ...base, tipo: otra[0], visto: [{ k: otra[0], v: otra[1] }] };
  if (!si.length && Math.max(...CATASTROFES.map((k) => p[k])) > .5) return { ...base, tipo: 'calma' };
  if (!si.length) return { ...base, tipo: 'nada', duda: vale > .2 ? duda : null };
  const t = si.filter(([k]) => TIEMPOS[k]), c = si.filter(([k]) => !TIEMPOS[k]), fuerza = p.poco > .5 ? .45 : 1, cambios = { ...ahora.cambios };
  // para quitar algo tienen que coincidir la red y la palabra
  if (p.quita > .35 && QUITAR.test(limpia(frase))) { for (const [k] of c) delete cambios[k]; return { ...base, tipo: 'quita', cambios, tiempo: t.length ? (t[0][0] === 'sol' ? 'cubierto' : 'despejado') : ahora.tiempo }; }
  if (c.length && !(p.suma > .5)) for (const k in cambios) delete cambios[k]; // algo nuevo sustituye a lo anterior; «además» y «también» lo conservan
  for (const [k] of c) cambios[k] = fuerza;
  return { ...base, tipo: 'pon', cambios, tiempo: t.length ? TIEMPOS[t[0][0]] : ahora.tiempo };
}
