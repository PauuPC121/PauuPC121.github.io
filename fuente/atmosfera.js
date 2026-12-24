// Física del cielo de Barcelona, sin dibujar nada: de qué color son el cielo, el sol y la bruma con el sol donde está en DIA.
// Dispersión de Rayleigh, aerosoles y ozono, con rebotes múltiples (método de Hillaire, 2020). Distancias en km; la luz del sol fuera de la atmósfera vale 1.
export const AQUI = [41.40686, 2.16406], RUMBO = 122, OJO = .1315; // el mirador: la ventana mira al mar, y el ojo está a 131 m sobre el mar
export const DIA = { az: 190, el: 26 }; // siempre es mediodía de invierno. Ciudad y oficina están renderizadas con este sol: si se cambia, hay que repetir sus capas de sol
const rad = Math.PI / 180, RG = 6371, RT = 6451, HR = 8, HM = 1.2, { sin, cos, exp, sqrt, max, min, PI } = Math;
const bR = [5.802e-3, 13.558e-3, 33.1e-3], bO = [.650e-3, 1.881e-3, .085e-3], bMs = .055, bMa = .007, SOL = [1, .965, .93];
const mezcla = (a, b, t) => a + (b - a) * t;

/** Vector hacia un punto del cielo en ejes de la ventana: x = derecha, y = hacia fuera, z = arriba. */
export function hacia(az, el) { const a = (az - RUMBO) * rad, e = el * rad; return [sin(a) * cos(e), cos(a) * cos(e), sin(e)]; }

/* ---------- cuánta luz atraviesa el aire desde una altura en una dirección */
const NH = 24, NU = 64, T = new Float32Array(NH * NU * 3), alt = (i) => 80 * (i / (NH - 1)) ** 2, muH = (h) => -sqrt(max(0, 1 - (RG / (RG + h)) ** 2));
const ext = (h, o) => { const r = exp(-h / HR), m = exp(-h / HM) * (bMs + bMa), z = max(0, 1 - Math.abs(h - 25) / 15); for (let c = 0; c < 3; c++) o[c] = bR[c] * r + m + bO[c] * z; };
{ const e = [0, 0, 0];
  for (let i = 0; i < NH; i++) for (let j = 0; j < NU; j++) {
    const h = alt(i), r = RG + h, m0 = muH(h), mu = m0 + (1 - m0) * (j / (NU - 1)) ** 2, L = -r * mu + sqrt(max(0, r * r * (mu * mu - 1) + RT * RT)), n = 40, s = [0, 0, 0]; let a = 0;
    for (let k = 1; k <= n; k++) { const b = L * (k / n) ** 2, t = (a + b) / 2; ext(max(0, sqrt(r * r + t * t + 2 * r * mu * t) - RG), e); for (let c = 0; c < 3; c++) s[c] += e[c] * (b - a); a = b; }
    for (let c = 0; c < 3; c++) T[(i * NU + j) * 3 + c] = exp(-s[c]);
  } }
function paso(h, mu, o) { // transmitancia hacia el sol; se apaga poco a poco al esconderse tras el horizonte
  const m0 = muH(h), x = (mu - m0) / (1 - m0), f = min(1, max(0, (mu - m0) / .009 + .5)); if (f <= 0) { o[0] = o[1] = o[2] = 0; return; }
  const u = sqrt(max(0, x)) * (NU - 1), v = min(1, sqrt(h / 80)) * (NH - 1), i = min(NH - 2, v | 0), j = min(NU - 2, u | 0), a = v - i, b = u - j, p = (i * NU + j) * 3, q = p + NU * 3;
  for (let c = 0; c < 3; c++) o[c] = f * mezcla(mezcla(T[p + c], T[p + 3 + c], b), mezcla(T[q + c], T[q + 3 + c], b), a);
}
export function luzSol(el, h = OJO) { const o = [0, 0, 0]; paso(h, sin(el * rad), o); return o.map((v, c) => v * SOL[c]); }

/* ---------- rebotes múltiples */
const HS = [0, .6, 2, 5, 12, 30], NS = 26, MS = new Float32Array(HS.length * NS * 3), angS = (j) => 109 * j / (NS - 1);
{ const e = [0, 0, 0], t = [0, 0, 0];
  HS.forEach((h, i) => { for (let j = 0; j < NS; j++) {
    const s = [sin(angS(j) * rad), 0, cos(angS(j) * rad)], L2 = [0, 0, 0], F = [0, 0, 0], ND = 5, NA = 6;
    for (let a = 0; a < ND; a++) for (let b = 0; b < NA; b++) {
      const z = 1 - 2 * (a + .5) / ND, q = sqrt(1 - z * z), f = (b + .5) / NA * 2 * PI, d = [q * cos(f), q * sin(f), z], r = RG + h, suelo = z < muH(h), D = r * r * (z * z - 1), L = suelo ? -r * z - sqrt(max(0, D + RG * RG)) : -r * z + sqrt(max(0, D + RT * RT)), tr = [1, 1, 1], n = 12; let x = 0;
      for (let k = 1; k <= n; k++) {
        const y = L * (k / n) ** 2, m = (x + y) / 2, P = [m * d[0], m * d[1], r + m * z], R = Math.hypot(...P), g = max(0, R - RG); ext(g, e); paso(g, (P[0] * s[0] + P[2] * s[2]) / R, t);
        for (let c = 0; c < 3; c++) { const sc = bR[c] * exp(-g / HR) + bMs * exp(-g / HM), w = tr[c] * (1 - exp(-e[c] * (y - x))) / e[c]; L2[c] += w * sc * t[c] / (4 * PI); F[c] += w * sc; tr[c] *= exp(-e[c] * (y - x)); } x = y;
      }
      if (suelo) { const P = [L * d[0], L * d[1], r + L * z], mu = (P[0] * s[0] + P[2] * s[2]) / RG; paso(0, mu, t); for (let c = 0; c < 3; c++) L2[c] += tr[c] * t[c] * max(0, mu) * .15 / PI; }
    }
    for (let c = 0; c < 3; c++) MS[(i * NS + j) * 3 + c] = L2[c] / 30 / (1 - F[c] / 30);
  } });
}
function rebote(h, mu, o) {
  const u = min(NS - 1.001, Math.acos(max(-1, min(1, mu))) / rad / 109 * (NS - 1)), j = u | 0, b = u - j; let i = 0; while (i < HS.length - 2 && h > HS[i + 1]) i++; const a = min(1, max(0, (h - HS[i]) / (HS[i + 1] - HS[i]))), p = (i * NS + j) * 3, q = p + NS * 3;
  for (let c = 0; c < 3; c++) o[c] = mezcla(mezcla(MS[p + c], MS[p + 3 + c], b), mezcla(MS[q + c], MS[q + 3 + c], b), a);
}

/* ---------- color del cielo en una dirección: A = aire (ya con su fase), B = aerosoles sin fase, para que el resplandor del sol salga nítido */
const e_ = [0, 0, 0], t_ = [0, 0, 0], m_ = [0, 0, 0];
function rayo(d, s, A, B, n = 22) {
  const r = RG + OJO, z = max(0, d[2]), L = -r * z + sqrt(r * r * (z * z - 1) + RT * RT), mu = d[0] * s[0] + d[1] * s[1] + d[2] * s[2], fr = 3 / (16 * PI) * (1 + mu * mu); let x = 0, a0 = 1, a1 = 1, a2 = 1; const tr = [a0, a1, a2];
  A[0] = A[1] = A[2] = B[0] = B[1] = B[2] = 0;
  for (let k = 1; k <= n; k++) {
    const y = L * (k / n) ** 2.6, m = (x + y) / 2, P0 = m * d[0], P1 = m * d[1], P2 = r + m * z, R = sqrt(P0 * P0 + P1 * P1 + P2 * P2), h = max(0, R - RG), ms = (P0 * s[0] + P1 * s[1] + P2 * s[2]) / R, dR = exp(-h / HR), dM = bMs * exp(-h / HM); ext(h, e_); paso(h, ms, t_); rebote(h, ms, m_);
    for (let c = 0; c < 3; c++) { const q = exp(-e_[c] * (y - x)), w = tr[c] * (1 - q) / e_[c] * SOL[c], sr = bR[c] * dR; A[c] += w * (sr * fr * t_[c] + (sr + dM) * m_[c]); B[c] += w * dM * t_[c]; tr[c] *= q; } x = y;
  }
}
// con solo tres colores el horizonte tira a morado
const verde = (v, i = 0) => { v[i + 1] = max(v[i + 1], .94 * sqrt(v[i] * v[i + 2])); return v; };
const hg = (mu, g) => (1 - g * g) / (4 * PI * (1 + g * g - 2 * g * mu) ** 1.5);
export const CIELO = { ancho: 36, alto: 28, lon: [-60, 40], lat: 45 }; // la altura va con la raíz: más detalle junto al horizonte
/** Rellena las dos tablas del cielo que se ven desde la ventana y devuelve la luz que da toda la bóveda. */
export function cielo(azSol, elSol, tA, tB, tabla = CIELO) {
  const s = hacia(azSol, elSol), A = [0, 0, 0], B = [0, 0, 0], { ancho: w, alto: h, lon, lat } = tabla;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const f = mezcla(lon[0], lon[1], i / (w - 1)) * rad, l = lat * (j / (h - 1)) ** 2 * rad; rayo([sin(f) * cos(l), cos(f) * cos(l), sin(l)], s, A, B); const p = (j * w + i) * 4; for (let c = 0; c < 3; c++) { tA[p + c] = A[c]; tB[p + c] = B[c]; } tA[p + 3] = tB[p + 3] = 1; verde(tA, p); verde(tB, p); }
  const am = [0, 0, 0]; let q = 0;
  for (let j = 0; j < 5; j++) for (let i = 0; i < 10; i++) { const z = sqrt((j + .5) / 5), f = (i + .5) / 10 * 2 * PI, k = sqrt(1 - z * z), d = [k * cos(f), k * sin(f), z]; rayo(d, s, A, B, 12); const g = min(1.2, hg(d[0] * s[0] + d[1] * s[1] + d[2] * s[2], .76)); for (let c = 0; c < 3; c++) am[c] += A[c] + B[c] * g; q++; }
  return verde(am.map((v) => v / q)); // media con peso del coseno: lo que recibe una superficie blanca horizontal
}
