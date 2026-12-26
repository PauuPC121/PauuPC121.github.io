// La oficina: diez paradas renderizadas en Blender, una imagen por luz, proyectadas sobre geometría ligera y mezcladas al viajar.
// Lo de fuera lo dibuja ciudad.js con el tiempo y los vuelos reales; si se sale por la ventana, la ciudad que se recorre es explora.js; las pantallas de los aparatos, pantallas.js.
// Solo se baja lo que hace falta: las luces que piden las nubes de ahora, primero la parada en la que se está y luego las siguientes.
import * as THREE from 'three';
import { creaCiudad } from './ciudad.js';
import { creaExplora, SITIOS } from './explora.js';
import * as D from './pantallas.js';
import v0 from './recursos/vekral_0.webp'; import v1 from './recursos/vekral_1.webp'; import v2 from './recursos/vekral_2.webp';
import pn1 from './recursos/pn_inicio.webp'; import pn2 from './recursos/pn_categorias.webp'; import pn3 from './recursos/pn_pregunta.webp'; import pn4 from './recursos/pn_respuesta.webp'; import pn5 from './recursos/pn_repaso.webp'; import cv from './recursos/cvclick.webp';
import wb from './recursos/webs.webp'; import cvs from './recursos/curriculums.webp'; import cve from './recursos/cv_elegido.webp';
import fraunces from './recursos/fraunces.woff2'; import rf from './recursos/retro_fondo.webp'; import ri from './recursos/retro_iconos.webp';

const rad = Math.PI / 180, mezcla = (a, b, t) => a + (b - a) * t, tope = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const suave = (t) => t * t * t * (t * (t * 6 - 15) + 10);
const sube = (a, b, v) => { const t = tope((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const CAPAS = ['cielo', 'sol', 'lampara', 'pantalla', 'neon'];
export const pesos = [];

const COMUN = /* glsl */`
precision highp float; precision highp sampler2D;
vec3 abre(vec3 v, float s) { return pow(v, vec3(2.2)) * s; }
`;
export const AGX = /* glsl */`
vec3 agx(vec3 c, float con, float sat) {
  const mat3 A = mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);
  const mat3 B = mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);
  vec3 x = clamp(log2(max(A * c, 1e-10)), -12.47393, 4.026069); x = (x + 12.47393) / 16.5;
  vec3 y = x * x, z = y * y;
  x = 15.5 * z * y - 40.14 * z * x + 31.96 * z - 6.868 * y * x + .4298 * y + .1191 * x - .00232;
  x = pow(max(x, 0.), vec3(con)); float g = dot(x, vec3(.2126, .7152, .0722));
  return clamp(B * (g + (x - g) * sat), 0., 1.);
}`;

export async function baja(url, opciones) {
  const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status);
  const b = await r.blob(); pesos.push([url.split('/').pop(), b.size]);
  return opciones ? createImageBitmap(b, opciones) : b;
}

/** Deshace fuente/malla_web.py: posiciones de 16 bits e índices, tal como salieron de Blender. */
export async function abreMalla(blob) {
  const b = new Uint8Array(await new Response(blob.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()), dv = new DataView(b.buffer), nv = dv.getUint32(0, true), ni = dv.getUint32(4, true), pos = new Uint16Array(nv * 3), ind = new Uint32Array(ni), des = (z) => (z & 1 ? -(z + 1) / 2 : z / 2);
  for (let k = 0; k < 3; k++) for (let i = 0, v = 0, o = 32 + k * 2 * nv; i < nv; i++) pos[i * 3 + k] = v = (v + des(b[o + i] | b[o + nv + i] << 8)) & 65535;
  for (let i = 0, v = 0, o = 32 + 6 * nv; i < ni; i++) ind[i] = v += des(b[o + i] | b[o + ni + i] << 8 | b[o + 2 * ni + i] << 16);
  return { pos, ind, lo: [0, 1, 2].map((i) => dv.getFloat32(8 + i * 4, true)), hi: [0, 1, 2].map((i) => dv.getFloat32(20 + i * 4, true)) };
}

/** carpeta: juego de imágenes de la oficina (hay tres tamaños, ver capas_oficina.py); mallaEn y ciudadEn: la geometría y lo de fuera, comunes. */
export async function creaOficina({ lienzo, carpeta = 'capas/', mallaEn = carpeta, calidad = 1, ciudadEn = carpeta + 'ciudad/', textos, desde = 0, grano = 1, directo }) {
  const hoja = async (c) => { const r = await fetch(c + 'oficina.json'); if (!r.ok) throw new Error(c + ' ' + r.status); return r.json(); };
  const datos = await hoja(carpeta);
  const R = new THREE.WebGLRenderer({ canvas: lienzo, antialias: false, powerPreference: 'high-performance', alpha: false });
  R.toneMapping = THREE.NoToneMapping; R.outputColorSpace = THREE.LinearSRGBColorSpace; R.autoClear = false;
  const aniso = Math.min(8, R.capabilities.getMaxAnisotropy()), crudo = { colorSpaceConversion: 'none', premultiplyAlpha: 'none', imageOrientation: 'flipY' };
  const tex = (im) => {
    const t = new THREE.Texture(im); t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true;
    t.userData = { ancho: im.width, alto: im.height }; t.onUpdate = () => { im.close(); t.onUpdate = null; }; return t; // ya está en la gráfica: se suelta la copia
  };
  const fra = new FontFace('Fraunces MindAI', `url(${fraunces})`); document.fonts.add(fra); fra.load().catch(() => 0); // la letra de los títulos de MindAI
  const foto = (s) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = s; }); let nImg = 0; const luego = [], tarde = (s, ya) => { const i = new Image(), va = () => { i.onload = () => { nImg++; i.alCargar?.(); }; i.src = s; }; if (ya) va(); else luego.push(va); return i; };

  const [mallaB, ciudad, ...imgs] = await Promise.all([baja(mallaEn + 'malla.gz').then(abreMalla), creaCiudad({ R, baja, carpeta: ciudadEn, calidad }), ...[v0, v1, v2, pn1, cv, rf, ri, wb, cvs, cve, pn2, pn3, pn4, pn5].map((s) => tarde(s, [v0, pn1, cv, rf, ri].includes(s)))]);
  const I = { vekral_0: imgs[0], vekral_1: imgs[1], vekral_2: imgs[2], pn_inicio: imgs[3], pn_categorias: imgs[10], pn_pregunta: imgs[11], pn_respuesta: imgs[12], pn_repaso: imgs[13], cvclick: imgs[4], webs: imgs[7] };
  const { pos, ind, lo, hi } = mallaB, geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3, true)); geo.setIndex(new THREE.BufferAttribute(ind, 1));
  const uLo = { value: new THREE.Vector3(...lo) }, uTam = { value: new THREE.Vector3(...hi.map((v, i) => v - lo[i])) };

  // ---------------------------------------------------------------- encuadres: calculados a 16:9; si la ventana es otra, recorta en vez de estirar
  const CAMPOS = ['x', 'y', 'z', 'az', 'el', 'inc', 'ld', 'cx', 'mx', 'sube', 'sx', 'sy', 'tan', 'rx'];
  function plano(c) {
    const [x0, y0, x1, y1] = c.d, tan = Math.tan(c.fov * rad / 2), inc = c.inc ?? c.el, dist = Math.max(c.h / (2 * tan * (y1 - y0)), c.w / (2 * tan * (16 / 9) * (x1 - x0))), cx = (x0 + x1) / 2;
    return { x: c.t[0], y: c.t[1], z: c.t[2], az: c.az, el: c.el, inc, ld: Math.log(dist), cx, mx: c.mx ?? cx, sube: c.sube ?? (c.mx ? .12 : 0), sx: cx - .5, sy: (y0 + y1) / 2 - .5 - Math.tan((c.el - inc) * rad) / (2 * tan), tan, rx: c.rx ?? .5 + (cx - .5) * .6 };
  }
  const ajusta = (q, p) => { q.pos.set(...p.p); q.rot.set(...p.R.flat()); q.len.set(p.tx, p.ty, p.ox, p.oy); q.blobs = {}; q.mal = 0; return q; };
  const crea = (n) => ajusta({ n, plano: datos.camaras[n] && plano(datos.camaras[n]), pos: new THREE.Vector3(), rot: new THREE.Matrix3(), len: new THREE.Vector4(), tex: {}, pide: {}, mezcla: null, dist: null, sucia: true, hecha: false, k: null, gen: 0 }, datos.paradas[n]);
  const paradas = Object.keys(datos.camaras).map(crea);
  // una vista más a mitad de cada viaje (v0 entre la primera y la segunda parada…): enseña de verdad lo que no ve ninguna de las dos
  const medias = paradas.slice(1).map((_, i) => datos.paradas['v' + i] && Object.assign(crea('v' + i), { ya: 0 })), todas = () => [...paradas, ...medias.filter(Boolean)];
  let base = datos.paradas.fondo ? crea('fondo') : paradas[0]; // vista general que rellena lo que no ve ninguna parada; en móvil va aparte, porque allí las paradas están recortadas

  // ---------------------------------------------------------------- mezcla de luces de cada parada (solo cuando cambian)
  const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  const camO = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), V3 = () => ({ value: new THREE.Vector3() }), N = () => ({ value: null });
  const pase = (frag, uniforms) => {
    const m = new THREE.Mesh(tri, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, uniforms,
      vertexShader: 'in vec3 position; out vec2 v; void main(){ v = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: COMUN + 'in vec2 v; out vec4 o;\n' + frag }));
    m.frustumCulled = false; return m;
  };
  const negro = new THREE.DataTexture(new Uint8Array(4), 1, 1); negro.needsUpdate = true;
  const K = Object.fromEntries(CAPAS.map((c) => [c, new THREE.Vector3()]));
  const NEON_EN = { otros: .1 }; // donde la lista pasa por encima, los neones bajan para que se lea
  const uM = { al: N(), dz: N(), p: V3(), r: { value: new THREE.Matrix3() }, l: { value: new THREE.Vector4() }, on: V3(), ne: { value: datos.neones.map((p) => new THREE.Vector3(...p)) } }; CAPAS.forEach((c, i) => { uM['t' + i] = N(); uM['k' + i] = V3(); });
  const mMezcla = pase(`uniform sampler2D al, ${CAPAS.map((_, i) => 't' + i).join(', ')}; uniform vec3 ${CAPAS.map((_, i) => 'k' + i).join(', ')}; 
    uniform sampler2D dz; uniform vec3 p, on, ne[3]; uniform mat3 r; uniform vec4 l;
    float neon() { // los tres neones van en una sola imagen; a cada punto le toca sobre todo la luz del que tiene más cerca, y así se encienden de uno en uno
      if (on.x == on.y && on.y == on.z) return on.x; float z = texture(dz, v).r, s = 0., t = 0.; vec3 w = p + r * vec3(((v * 2. - 1.) * l.xy + l.zw) * z, -z);
      for (int i = 0; i < 3; i++) { vec3 d = w - ne[i]; float f = dot(d, d) + .01; f = 1. / (f * f); s += f * on[i]; t += f; } return s / t;
    }
    void main(){ vec3 c = vec3(0.); ${CAPAS.map((k, i) => `c += abre(texture(t${i}, v).rgb, 1.) * k${i}${k === 'neon' ? ' * neon()' : ''};`).join(' ')} o = vec4(c, texture(al, v).r); }`, uM);
  // distancia de cada punto visto desde cada parada: dice qué quedaba tapado
  const uD = { lo: uLo, tam: uTam, p: V3(), r: { value: new THREE.Matrix3() }, l: { value: new THREE.Vector4() } }, PROY = 'uniform vec3 lo, tam; in vec3 position; ';
  const escenaP = new THREE.Scene(), mD = new THREE.Mesh(geo, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: uD,
    vertexShader: 'precision highp float;' + PROY + 'uniform vec3 p; uniform mat3 r; uniform vec4 l; out float z; void main(){ vec3 q = (lo + position * tam - p) * r; z = -q.z; gl_Position = vec4((q.xy + q.z * l.zw) / l.xy, z * 1.002 - .1002, z); }',
    fragmentShader: 'precision highp float; in float z; out vec4 o; void main(){ o = vec4(z, 0., 0., 1.); }' }));
  mD.frustumCulled = false; escenaP.add(mD);

  const hace = (c) => { const v = K[c]; return Math.max(v.x, v.y, v.z) * (datos.escala[c] || 1) > .004; }; // ¿aporta algo esta luz ahora?
  const completa = (q) => !!q.tex.alfa && CAPAS.every((c) => !hace(c) || q.tex[c]), lista = (q) => q.hecha || completa(q); // hecha: ya está mezclada, aunque haya soltado sus luces
  let vivaT = 0, kAhora = null; const viva = () => est.reloj < vivaT || est.enc < 5 || !!est.mirar || ciudad.est.tormenta > .05; // la luz cambia, o está a punto: conviene tener las luces a mano
  let enCurso = 0, turnoG = Promise.resolve(); const avisos = [], cede = () => (turnoG = turnoG.then(() => new Promise((ok) => setTimeout(ok, 16)))); // las imágenes suben a la gráfica de una en una, para no dar tirones
  function carga(q, c) {
    if (q.pide[c]) return q.pide[c]; enCurso++;
    const g = q.gen; return q.pide[c] = (async () => {
      const b = q.blobs[c] ||= await baja(`${carpeta}${q.n}_${c}.avif`), im = await createImageBitmap(b, crudo); await cede();
      if (q.gen !== g) { im.close(); return; } const t = tex(im); if (c === 'alfa') t.format = THREE.RedFormat; R.initTexture(q.tex[c] = t); q.sucia = true;
    })().catch((e) => { if (q.gen === g) delete q.pide[c]; q.mal = (q.mal || 0) + 1; console.warn(e.message); }).finally(() => { enCurso--; turno = 0; avisos.splice(0).forEach((f) => f()); });
  }
  function libera(q) { for (const c in q.tex) q.tex[c].dispose(); q.tex = {}; q.pide = {}; q.gen++; } // se queda con la mezcla: ocupa la cuarta parte
  function suelta(q) { libera(q); q.mezcla?.dispose(); q.dist?.dispose(); q.mezcla = q.dist = q.k = null; q.sucia = true; q.hecha = false; }
  /** Pide lo que falta empezando por la parada a la que se va, y suelta lo que queda lejos (la descarga se conserva comprimida). */
  function reparte(j, enUso = []) {
    const poca = !!datos.paradas.fondo, v = viva(); // el móvil guarda menos vistas a la vez: tiene menos memoria
    const viaje = enUso.length > 1 && Math.abs(enUso[0] - enUso[1]) === 1 ? Math.min(...enUso) : j, orden = [paradas[j], ...enUso.map((k) => paradas[k]), base, medias[viaje], paradas[j + 1], paradas[j - 1], medias[j], medias[j - 1], ...(poca ? [] : [paradas[j + 2], medias[j + 1]])].filter((q, i, a) => q && a.indexOf(q) === i);
    const usa = (q) => q === base || q === medias[viaje] || enUso.some((k) => q === paradas[k]);
    for (const q of orden) {
      if (q.mal > 4 || (v && !usa(q) && q !== paradas[j] && q !== paradas[j + 1])) continue; // mientras cambia la luz, solo lo que hace falta ya
      if (q.hecha && !q.sucia && !(v && usa(q))) { if (Object.keys(q.pide).length) libera(q); continue; }
      if (!v && q.sucia && !usa(q) && completa(q)) { revuelve(q); libera(q); continue; } // se deja mezclada para cuando toque
      for (const c of ['alfa', ...CAPAS]) if (!q.pide[c] && (c === 'alfa' || hace(c))) { if (enCurso >= 4) return; carga(q, c); }
    }
    const tiene = (q) => q.mezcla || Object.keys(q.pide).length;
    paradas.forEach((q, k) => { if (tiene(q) && q !== base && !enUso.includes(k) && (k < j - 1 || k > j + (poca ? 1 : 2))) suelta(q); });
    medias.forEach((q, k) => { if (q && tiene(q) && k !== viaje && (k < j - 1 || k > j + (poca ? 0 : 1))) { suelta(q); q.ya = 0; } });
  }
  /** Cambia de juego de imágenes (al girar el móvil o agrandar mucho la ventana). */
  async function otroJuego(otra) {
    const d = await hoja(otra), i = tope(Math.round(est.s), 0, paradas.length - 1); while (enCurso) await new Promise((ok) => avisos.push(ok));
    for (const q of new Set([...todas(), base])) suelta(q); carpeta = otra; datos.escala = d.escala; todas().forEach((q) => { ajusta(q, d.paradas[q.n]); q.ya = 0; });
    datos.paradas = d.paradas; base = d.paradas.fondo ? crea('fondo') : paradas[0]; await espera([i]);
  }
  const UNO = { type: THREE.HalfFloatType, format: THREE.RedFormat, /* 16 bits: es lo que admiten también los iPhone */ depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter };
  const uC = { f: N() }, mCopia = pase('uniform sampler2D f; void main(){ o = texelFetch(f, ivec2(gl_FragCoord.xy), 0); }', uC);
  function revuelve(q) { // junta las luces de una parada en una sola imagen
    const t0 = q.tex.alfa?.userData, t = Object.values(q.tex).find((x) => x.userData.ancho > (t0?.ancho || 0) - 1); if (!t) return;
    if (!q.mezcla) {
      q.mezcla = new THREE.WebGLRenderTarget(t.userData.ancho, t.userData.alto, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
      q.dist = new THREE.WebGLRenderTarget(t.userData.ancho, t.userData.alto, /* tan fino como la imagen, o las siluetas salen a dientes */ UNO);
      uD.p.value.copy(q.pos); uD.r.value.copy(q.rot); uD.l.value.copy(q.len); const z = new THREE.WebGLRenderTarget(q.dist.width, q.dist.height, { ...UNO, depthBuffer: true }); // la profundidad solo hace falta un momento: no se guarda una por vista
      R.setRenderTarget(z); R.setClearColor(0, 1); R.clear(); /* 0 = no hay nada: solo cielo */ R.render(escenaP, camO); uC.f.value = z.texture; R.setRenderTarget(q.dist); R.render(mCopia, camO); z.dispose();
    }
    uM.al.value = q.tex.alfa || negro;
    CAPAS.forEach((c, i) => { uM['t' + i].value = q.tex[c] || negro; uM['k' + i].value.copy(K[c]).multiplyScalar((datos.escala[q.n + '_' + c] || 0) * (c === 'neon' ? NEON_EN[q.n] ?? 1 : 1)); });
    uM.dz.value = q.dist.texture; uM.p.value.copy(q.pos); uM.r.value.copy(q.rot); uM.l.value.copy(q.len);
    R.setRenderTarget(q.mezcla); R.render(mMezcla, camO); q.sucia = false; q.k = kAhora; if (completa(q)) q.hecha = true; mezclado = true;
  }

  // ---------------------------------------------------------------- escena vista desde la cámara
  const u = { lo: uLo, tam: uTam, vp: { value: new THREE.Matrix4() }, ojo: V3(), paso: { value: 0 }, fu: { value: ciudad.rt.texture }, bal: { value: ciudad.est.balance }, tam2: { value: new THREE.Vector2(1, 1) }, agua: { value: 0 }, hora: { value: 0 }, desenf: { value: 0 }, junto: { value: new THREE.Vector3() }, medio: { value: 0 }, solo: { value: 0 } };
  for (const k of [0, 1, 2]) Object.assign(u, { ['m' + k]: N(), ['d' + k]: N(), ['p' + k]: V3(), ['r' + k]: { value: new THREE.Matrix3() }, ['l' + k]: { value: new THREE.Vector4() } });
  const FUERA = /* glsl */`
    uniform sampler2D fu; uniform vec2 tam2; uniform float desenf; uniform vec3 bal;
    vec3 fuera(vec2 mas) {
      vec2 q = gl_FragCoord.xy / tam2 + mas; q = 1. - abs(1. - abs(q)); vec3 c = textureLod(fu, q, 0.).rgb;
      if (desenf > .3) { for (int i = 0; i < 12; i++) { float a = float(i) * 2.399963, r = sqrt((float(i) + .7) / 12.); c += textureLod(fu, q + vec2(cos(a), sin(a)) * r * desenf / tam2, 0.).rgb; } c /= 13.; } // desenfoque de lente
      return c * bal;
    }`;
  // gotas en el cristal: cada una dobla la luz como una lente y enseña la ciudad del revés (p en metros sobre el vidrio)
  const GOTAS = /* glsl */`
    uniform float agua, hora;
    float g1(vec2 p) { p = fract(p * vec2(233.34, 851.73)); p += dot(p, p + 23.45); return fract(p.x * p.y); }
    vec4 gotas(vec2 p) {
      vec2 n = vec2(0.); float a = 0., h = 0.;
      for (int i = 0; i < 3; i++) { // gotas quietas de tres tamaños, que nacen y se secan
        float f = float(i), s = .0085 + .0065 * f; vec2 q = p / s + f * 13.7, k = floor(q), r = fract(q) - .5; float az = g1(k + f), vi = fract(az * 7.3 + hora * (.012 + .02 * az)), R = (.12 + .30 * az * az) * smoothstep(0., .12, vi) * smoothstep(1., .9, vi) * step(g1(k + 5.1), .22 + .60 * agua);
        r -= (vec2(g1(k + 1.7), g1(k + 9.2)) - .5) * .42; r.y *= .86 + .2 * r.y / .5; float d = length(r) / max(R, 1e-3); if (d < 1.) { n = r / R; a = smoothstep(1., .82, d); h = sqrt(1. - d * d); }
      }
      vec2 q = vec2(p.x / .043, p.y / .30); float k = floor(q.x), az = g1(vec2(k, 3.)), t = hora * (.050 + .07 * az) + az * 9., y = q.y + t + .10 * sin(t * 6.283 + sin(t * 12.6)); vec2 r = vec2(fract(q.x) - .5, fract(y) - .5); float id = g1(vec2(k, floor(y))); // y otras que resbalan a tirones
      r.x -= (id - .5) * .5 + .05 * sin(p.y * 46. + id * 9.); if (id < .15 + .75 * agua) { vec2 z = r * vec2(.043, .30) / (.0042 + .0016 * id); z.y *= z.y > 0. ? .72 : 1.; float d = length(z); if (d < 1.) { n = z; a = smoothstep(1., .85, d); h = sqrt(1. - d * d); } else if (r.y > 0. && r.y < .42) { float e = abs(r.x * .043) / (.0019 * (1. - r.y * 1.8)); if (e < 1.) { n = vec2(r.x * .043 / .0019, .1) * .35; a = max(a, .8 * smoothstep(1., .6, e)); h = 1.; } } }
      return vec4(n, a, h);
    }`;
  const mat = new THREE.RawShaderMaterial({
    glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: u,
    vertexShader: 'precision highp float;' + PROY + 'uniform mat4 vp; out vec3 w; void main(){ w = lo + position * tam; gl_Position = vp * vec4(w, 1.); }',
    fragmentShader: COMUN + /* glsl */`
      in vec3 w; out vec4 o;
      uniform vec3 ojo, p0, p1, p2; uniform mat3 r0, r1, r2; uniform vec4 l0, l1, l2; uniform sampler2D m0, m1, m2, d0, d1, d2; uniform float paso, medio, solo; uniform vec3 junto; // junto: lo lejos que está la cámara de donde se renderizó cada vista; medio: 1 si la tercera imagen es la de mitad de viaje, 0 si es la vista general
      ${FUERA} ${GOTAS}
      // proyecta el punto en una parada: coordenada y, en z, cuánto se ve desde allí (o un resto mínimo si es un color prestado de al lado)
      vec3 plana;
      vec3 mira(vec3 p, mat3 r, vec4 l, sampler2D d, bool vidrio, float cer) {
        vec3 q = (w - p) * r; float z = -q.z; if (z < .05) return vec3(.5, .5, 0.); vec2 v = (q.xy / z - l.zw) / l.xy * .5 + .5;
        vec2 e = 1. / vec2(textureSize(d, 0)); float s = 0., paso1 = 1. / (1152. * e.y), k = .012 + .010 * z;
        vec3 n = plana * r; float c = dot(n, q); // el plano de esta superficie: vista casi de canto, la distancia cambia mucho de un píxel al siguiente sin que nada la tape
        // prudente: junto a la silueta de algo más cercano la imagen puede traer su color, así que ahí manda la otra parada
        vec2 libre = vec2(0.); for (int i = 0; i < 10; i++) { float a = float(i) * 2.399963, q = i < 4 ? 1.2 : 2.9; vec2 g = vec2(cos(a), sin(a)); vec2 t = v + e * q * g; float zp = c / dot(n, vec3((t * 2. - 1.) * l.xy + l.zw, -1.)), h = textureLod(d, t, 0.).r, ve = h <= 0. ? 1. : /* 0 = ahí solo hay cielo, que no tapa nada */ step(clamp(zp, z - .10, z) - k, h); s += ve; libre += (ve - .5) * g; }
        vec2 b = smoothstep(vec2(0.), vec2(.012), v) * smoothstep(vec2(0.), vec2(.012), 1. - v);
        if (!vidrio && cer < .3 && s < 7.6) {
          // pegado al borde de lo que estorba: el color se toma un poco más allá, donde ya no se mezcla con él
          if (textureLod(d, v, 0.).r > z - k) return vec3(v + normalize(libre + 1e-5) * e * 4.5, 4e-5 * step(.5, b.x * b.y));
          // tapado del todo desde esa parada: se busca el punto visible más cercano que sea del mismo objeto (a la misma distancia), a los lados, que es como van la veta y el alféizar, y arriba y abajo;
          // si no asoma nada suyo, lo que haya detrás a los lados. El borde se afina para que el relleno salga liso y sin rayas
          vec2 en = e * vec2(paso1); float mejor = 1e9; vec2 res = v; float an = 0.;
          for (int i = 1; i < 24; i++) { float x = float(i) * (2. + .55 * float(i));
            for (int j = 0; j < 4; j++) { vec2 g = j == 0 ? vec2(-1., 0.) : j == 1 ? vec2(1., 0.) : j == 2 ? vec2(0., 1.) : vec2(0., -1.), t = v + g * en * x; if (abs(t.x - .5) > .5 || abs(t.y - .5) > .5) continue;
              float dz = textureLod(d, t, 0.).r - z, pena = dz > -k * .8 && dz < k * 1.6 ? x * (j < 2 ? 1. : 1.5) : j < 2 && dz > 0. ? x + 400. : 1e9;
              if (pena < mejor) { float lo = an, hi = x; for (int n = 0; n < 4; n++) { float m = (lo + hi) * .5; if (textureLod(d, v + g * en * m, 0.).r > z - k) hi = m; else lo = m; } mejor = pena; res = v + g * (en * hi + e * 4.); } }
            if (mejor < x) break; an = x; }
          if (mejor < 1e8) return vec3(res, 4e-5 * step(.5, b.x * b.y) / (1. + mejor * .01));
        }
        return vec3(v, max(smoothstep(.55, 1., s * .1), .5 * cer) * b.x * b.y); // en su sitio la imagen es exacta también en las siluetas
      }
      float dentro(vec2 v) { vec2 q = step(vec2(0.), v) * step(v, vec2(1.)); return q.x * q.y; }
      void main() {
        bool vidrio = abs(w.y - .872) < .0008; plana = cross(dFdx(w), dFdy(w)); plana /= max(length(plana), 1e-12);
        // en su sitio, la imagen es exacta. En el cristal vale también algo más lejos; en lo demás no, o las siluetas dejan un filo doble
        vec3 cer = vidrio ? 1. - smoothstep(.002, .032, junto) : 1. - smoothstep(.0004, .004, junto);
        vec3 a = mira(p0, r0, l0, d0, vidrio, cer.x), b = mira(p1, r1, l1, d1, vidrio, cer.y), c2 = vec3(.5, .5, 0.);
        // la vista general rellena lo que no ve ninguna de las dos paradas
        // con vista de mitad de viaje se pasa de la salida a ella y de ella a la llegada; las que no tocan solo rellenan lo que falte
        float ta = mix(1. - paso, max(1. - 2. * paso, .004), medio), tb = mix(paso, max(2. * paso - 1., .004), medio), tc = mix(.0025, max(1. - abs(2. * paso - 1.), .0025), medio);
        if (medio > 0. || ta * a.z + tb * b.z < .8) c2 = mira(p2, r2, l2, d2, vidrio, cer.z); // si las otras dos ya lo ven, no hace falta la tercera
        float wa = ta * (a.z + 1e-6 * dentro(a.xy)), wb = tb * (b.z + 1e-6 * dentro(b.xy)), wc = tc * c2.z + 1e-6;
        vec4 c = (texture(m0, a.xy) * wa + texture(m1, b.xy) * wb + texture(m2, c2.xy) * wc) / (wa + wb + wc);
        if (vidrio) c *= mix(1., max(max(a.z, b.z), c2.z), smoothstep(0., .02, paso * (1. - paso)));
        if (solo > .5) { o = vec4(c.rgb, c.a < .995 ? c.a : 1.); return; } // sin lo de fuera, que se pone aparte
        vec3 f = c.rgb;
        if (c.a < .995) {
          vec3 e; if (vidrio && agua > .01) { vec4 g = gotas(w.xz); e = mix(fuera(vec2(0.)), textureLod(fu, 1. - abs(1. - abs(gl_FragCoord.xy / tam2 - g.xy * vec2(.055, .10))), 0.).rgb * bal * (.62 + .5 * g.w), g.z); } else e = fuera(vec2(0.));
          f += (1. - c.a) * e;
        }
        o = vec4(f, 1.);
      }`,
  });
  const malla = new THREE.Mesh(geo, mat); malla.frustumCulled = false; const escena = new THREE.Scene(); escena.add(malla);
  const mFondo = pase(FUERA + 'void main(){ o = vec4(fuera(vec2(0.)), 1.); }', u);
  // con la cámara quieta la mesa no cambia: se guarda dibujada y en cada fotograma solo se le pone detrás la ciudad
  const guardada = new THREE.WebGLRenderTarget(8, 8, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  const mJunta = pase(FUERA + 'uniform sampler2D me; void main(){ vec4 q = texelFetch(me, ivec2(gl_FragCoord.xy), 0); o = vec4(q.a < .9999 ? q.rgb + (1. - q.a) * fuera(vec2(0.)) : q.rgb, 1.); }', { ...u, me: { value: guardada.texture } });
  const bulto = new THREE.Mesh(geo, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, colorWrite: false, uniforms: u, vertexShader: 'precision highp float;' + PROY + 'uniform mat4 vp; void main(){ gl_Position = vp * vec4(lo + position * tam, 1.); }', fragmentShader: 'precision highp float; out vec4 o; void main(){ o = vec4(0.); }' })), escenaQ = new THREE.Scene(); // solo profundidad, para las pantallas
  bulto.frustumCulled = false; bulto.renderOrder = 1; mJunta.renderOrder = 2; escenaQ.add(bulto, mJunta);
  let mezclado = false, antes = null, hechaCon = null; const igual = (a, b) => !!a && !!b && a.every((v, i) => typeof v === 'number' ? Math.abs(v - b[i]) < 1e-5 : v === b[i]);
  function mesa() {
    const s = [...u.vp.value.elements, u.paso.value, u.medio.value, ...u.junto.value.toArray(), u.m0.value, u.m1.value, u.m2.value], quieta = igual(s, antes) && !mezclado; antes = s; if (mezclado) hechaCon = null; mezclado = false;
    if (!quieta || u.agua.value > .01) { hechaCon = null; R.setRenderTarget(rt); R.clear(); R.render(mFondo, camO); R.render(escena, cam); return quieta; } // con lluvia, las gotas del cristal doblan lo de fuera
    if (!igual(s, hechaCon)) { u.solo.value = 1; R.setRenderTarget(rt); R.setClearColor(0, 0); R.clear(); R.render(escena, cam); R.setClearColor(0, 1); u.solo.value = 0; uC.f.value = rt.texture; R.setRenderTarget(guardada); R.render(mCopia, camO); hechaCon = s; }
    R.setRenderTarget(rt); R.clear(); R.render(escenaQ, camO); return true;
  }

  // ---------------------------------------------------------------- pantallas de los aparatos: se dibujan de verdad y son nítidas a cualquier distancia
  const TALLA = { movil: [640, 1386], monitor: [1600, 907], portatil: [1280, 800], tpv: [1280, 785], macbook: calidad < 1 ? [1120, 728] : [1600, 1040], movil2: [640, 1386], radar_txt: [640, 236], lector: [232, 312], crt: [1024, 782], reloj: [512, 180], radar: calidad < 1 ? [384, 384] : [512, 512], pulsera: [400, 479] };
  const RADIO = { movil: .0095, monitor: .004, portatil: .006, tpv: .004, lector: .003, crt: .02, reloj: .005, pulsera: .0088, macbook: .006, movil2: .0095, radar_txt: .003 };
  const P = {}, pant = {}, escenaA = new THREE.Scene();
  for (const [k, q] of Object.entries(datos.pantallas)) {
    const [w, h] = q.tam, tubo = k === 'crt', g = new THREE.PlaneGeometry(w, h, tubo ? 24 : 1, tubo ? 18 : 1); P[k] = new D.Pantalla(...TALLA[k], aniso);
    if (tubo) { const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i) / w * 2, y = p.getY(i) / h * 2; p.setXYZ(i, p.getX(i) * (1 - .035 * y * y), p.getY(i) * (1 - .035 * x * x), .0085 * (1 - .5 * (x * x + y * y))); } }
    const [cw, ch] = TALLA[k], ra = w / h, rc = cw / ch;
    pant[k] = { mapa: { value: P[k].t }, k: { value: 0 }, tam: { value: new THREE.Vector2(w, h) }, r: { value: k === 'radar' ? w / 2 : RADIO[k] }, vp: u.vp, m: { value: new THREE.Matrix4().set(...q.inv.flat()).invert() }, tubo: { value: tubo ? 1 : 0 }, t: u.hora, cab: { value: ra > rc ? new THREE.Vector2(1, rc / ra) : new THREE.Vector2(ra / rc, 1) } };
    const o = new THREE.Mesh(g, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: pant[k], transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -60, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
      vertexShader: 'precision highp float; uniform mat4 vp, m; in vec3 position; in vec2 uv; out vec2 v; void main(){ v = uv; gl_Position = vp * m * vec4(position + vec3(0., 0., .0005), 1.); }',
      fragmentShader: COMUN + /* glsl */`in vec2 v; out vec4 o; uniform sampler2D mapa; uniform vec2 tam, cab; uniform float k, r, tubo, t;
        void main(){
          vec2 q = abs(v - .5) * tam - tam * .5 + r, a = vec2((v.x - .5) * cab.x + .5, (.5 - v.y) * cab.y + .5); float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r, b = 1. - smoothstep(-fwidth(d), 0., d); vec3 c;
          if (tubo > .5) { c = vec3(texture(mapa, a + vec2(.0011, 0.)).r, texture(mapa, a).g, texture(mapa, a - vec2(.0011, 0.)).b); float f = fwidth(v.y) * 230.; c *= 1. - .17 * (.5 + .5 * sin(v.y * 1445.)) * smoothstep(.55, .2, f); c *= (.97 + .03 * sin(t * 90. + v.y * 7.)) * (.72 + .28 * pow(max(0., 16. * v.x * (1. - v.x) * v.y * (1. - v.y)), .32)); }
          else c = texture(mapa, a).rgb;
          o = vec4(c * k * b, 0.);
        }` })); o.frustumCulled = false; o.visible = false; pant[k].o = o; escenaA.add(o);
  }
  let tx = textos('es'), lang = 'es';
  // dónde vive cada proyecto secundario, qué enseña su pantalla y cómo se acerca la cámara: el sitio de una parada, con el aparato a la derecha de la lista
  const APARATOS = { puntual: { a: 'tpv', tono: 24 }, parkingking: { a: 'movil', tono: 212 }, extraelocal: { a: 'monitor', tono: 160 }, mindai: { a: datos.pantallas.movil2 ? 'movil2' : 'movil', tono: 292 }, prospector: { a: 'monitor', tono: 262 }, webs: { a: 'portatil', img: 'webs' }, inventario: { a: 'lector' } };
  const cual = (n) => paradas.findIndex((q) => q.n === n), D_ = datos.camaras, cerca = (n, mas) => ({ i: cual(n), plano: plano({ ...D_[n], ...mas }) });
  const CERCAS = { movil: cerca('vekral', datos.pantallas.movil2 && { t: [-1.385, -.10, .095], w: .38, h: .22 }), movil2: cerca('vekral', { t: [-1.02, -.09, .095], w: .38, h: .22 }), monitor: cerca('promptnow'), portatil: cerca('cvclick'), tpv: cerca('experiencia', { d: [.46, .08, .985, .96], mx: .74 }), lector: cerca('experiencia', { t: [1.02, -.03, .12], w: .52, h: .33, d: [.50, .08, .97, .95], mx: .735 }) };
  const est = { s: desde, ox: 0, oy: 0, enc: 0, reloj: 0, msg: {}, msgV: 0, grados: null, libre: null, p: null, foco: null, fase: null, mirar: false, mir: 0, sal: -1, vela: 0, epo: 0, epoA: false, alSalir: null, alVolver: null, crt: -1, sentido: 1, corte: false, durCrt: 1.7, fin: null, envio: -1, pas: 0, vk: 0, meseta: .22 };

  // ---------------------------------------------------------------- lo que se mueve: currículums que salen del portátil, mensaje enviado y vapor del café
  const escenaH = new THREE.Scene(), eje = (k, c, v) => v.setFromMatrixColumn(pant[k].m.value, c), centro = Object.fromEntries(Object.keys(pant).map((k) => [k, new THREE.Vector3().setFromMatrixPosition(pant[k].m.value)]));
  const papel = (im) => { const t = new THREE.Texture(im); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; if (im.complete && im.width) t.needsUpdate = true; else im.alCargar = () => { t.needsUpdate = true; }; return t; };
  // los 14 diseños de CVclick salen del portátil, la IA los lee de arriba abajo y se queda con uno (ELIGE: «Tech», de los que pasan bien los filtros automáticos)
  const ELIGE = 2, ALTO = .1485, ANCHO = .105, VERDE = 'vec3(.05, 1., .70)', luzH = { value: new THREE.Color() }, txH = papel(imgs[8]), txE = papel(imgs[9]);
  const hojas = Array.from({ length: 14 }, (_, i) => {
    const g = new THREE.PlaneGeometry(ANCHO, ALTO, 10, 1), uv = g.attributes.uv, c = i % 7, f = Math.floor(i / 7), p = g.attributes.position; g.rotateX(Math.PI / 2); g.setAttribute('en', uv.clone());
    for (let k = 0; k < uv.count; k++) { if (i !== ELIGE) uv.setXY(k, (c + uv.getX(k)) / 7, (1 - f + uv.getY(k)) / 2); const x = p.getX(k) / .0525; p.setY(k, .006 * x * x); }
    const lee = { value: 0 }, marca = { value: 0 }, apaga = { value: 0 };
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { map: { value: i === ELIGE ? txE : txH }, luz: luzH, lee, marca, apaga },
      vertexShader: 'attribute vec2 en; varying vec2 u, e; void main(){ u = uv; e = en; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      // al pasar la luz, el texto que ya se ha leído queda subrayado: dónde hay texto se sabe mirando la hoja desenfocada
      fragmentShader: `uniform sampler2D map; uniform vec3 luz; uniform float lee, marca, apaga; varying vec2 u, e;
        void main(){ vec3 c = texture2D(map, u).rgb; float y = 1. - e.y, l = lee * 1.12 - .06, on = smoothstep(0., .02, lee) * smoothstep(1., .97, lee), hay = smoothstep(.03, .13, 1. - dot(texture2D(map, u, 3.2).rgb, vec3(.3333)));
          c = mix(c, c * vec3(.42, 1., .80), hay * smoothstep(l + .01, l - .01, y) * step(.001, lee) * (1. - apaga) * (1. - .55 * marca)) * luz * (1. - .45 * apaga + .28 * marca);
          c += ${VERDE} * on * (1.5 * exp(-pow((y - l) * 85., 2.)) + .30 * step(y, l) * exp((y - l) * 11.));
          vec2 q = min(e, 1. - e) * vec2(${ANCHO}, ${ALTO}); float d = min(q.x, q.y); c = mix(c, ${VERDE} * 1.35, marca * (1. - smoothstep(.0009, .0009 + fwidth(d), d))); gl_FragColor = vec4(c, 1.); }` })), ang = (-51 + c * 17 + f * 5) * rad, ra = .56 + f * .06; m.visible = false; m.frustumCulled = false; escenaH.add(m);
    m.userData = { lee, marca, apaga, fin: new THREE.Vector3(centro.portatil.x + Math.sin(ang) * ra, centro.portatil.y - .06 + Math.cos(ang) * ra * .55, .27 + f * .175), giro: -ang * .85, vuelca: (((i * 37) % 7) - 3) * 1.1 * rad, orden: (Math.abs(c - 3) * 2 + f) / 9 }; return m;
  });
  // hilos de luz del portátil a cada hoja mientras la lee
  const TR = 24, gh = new THREE.BufferGeometry(), uH = { a: { value: centro.portatil.clone().add(new THREE.Vector3(0, -.02, .02)) }, fin: { value: hojas.map(() => new THREE.Vector3()) }, on: { value: new Float32Array(14) }, t: { value: 0 }, px: { value: .002 } };
  { const d = [], ix = []; for (let h = 0; h < 14; h++) for (let k = 0; k <= TR; k++) { const b = d.length / 3; d.push(k / TR, -1, h, k / TR, 1, h); if (k < TR) ix.push(b, b + 1, b + 2, b + 2, b + 1, b + 3); } gh.setAttribute('position', new THREE.BufferAttribute(new Float32Array(d), 3)); gh.setIndex(ix); }
  const suma = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor };
  const hilos = new THREE.Mesh(gh, new THREE.ShaderMaterial({ ...suma, side: THREE.DoubleSide, uniforms: uH,
    vertexShader: `uniform vec3 a, fin[14]; uniform float on[14], px; varying vec3 v; varying float o; void main(){ int i = int(position.z + .5); float s = position.x; vec3 f = fin[i], m = mix(a, f, .45) + vec3(0., -.10, .07), p = mix(mix(a, m, s), mix(m, f, s), s), g = mix(m - a, f - m, s);
      vec4 q = modelViewMatrix * vec4(p, 1.); vec2 n = normalize((modelViewMatrix * vec4(g, 0.)).xy + 1e-6); q.xy += vec2(-n.y, n.x) * position.y * px * -q.z * 3.5; v = vec3(s, position.y, position.z); o = on[i]; gl_Position = projectionMatrix * q; }`,
    fragmentShader: `uniform float t; varying vec3 v; varying float o; void main(){ float r = fract(v.x - t * .75 - v.z * .37), l = exp(-v.y * v.y * 7.); gl_FragColor = vec4(${VERDE} * o * l * (.10 + 1.3 * pow(r, 14.)) * smoothstep(0., .12, v.x) * smoothstep(1., .93, v.x), 0.); }` })); hilos.frustumCulled = false; hilos.visible = false; escenaH.add(hilos);
  // el resplandor y la etiqueta de la elegida
  const uG = { k: { value: 0 } }, halo = new THREE.Mesh(new THREE.PlaneGeometry(ANCHO * 2, ALTO * 1.8), new THREE.ShaderMaterial({ ...suma, uniforms: uG, vertexShader: 'varying vec2 v; void main(){ v = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform float k; varying vec2 v; void main(){ vec2 q = abs(v) - vec2(${ANCHO / 2}, ${ALTO / 2}); float d = length(max(q, 0.)), b = 1. - smoothstep(.030, .050, d); gl_FragColor = vec4(${VERDE} * k * b * (.36 * exp(-d * 110.) + .03), 0.); }` }));
  const eti = new D.Pantalla(768, 150, aniso), rotulo = new THREE.Mesh(new THREE.PlaneGeometry(ANCHO, ANCHO * 150 / 768), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { map: { value: eti.t }, k: uG.k }, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform sampler2D map; uniform float k; varying vec2 v; void main(){ vec2 p = (v - .5) * vec2(5.12, 1.), q = abs(p) - vec2(2.06, 0.); float d = length(max(q, 0.)) - .5; gl_FragColor = vec4(texture2D(map, vec2(v.x, 1. - v.y)).rgb, k * (1. - smoothstep(-fwidth(d) * 1.5, 0., d))); }` }));
  for (const o of [halo, rotulo]) { o.visible = false; o.frustumCulled = false; escenaH.add(o); } halo.renderOrder = -1; rotulo.renderOrder = 2;
  const NB = 72, bg = new THREE.BufferGeometry(), uB2 = { alto: { value: 900 } }; bg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(NB * 3), 3)); bg.setAttribute('s', new THREE.BufferAttribute(Float32Array.from({ length: NB }, (_, i) => 1 - i / NB), 1));
  const brillo = new THREE.Points(bg, new THREE.ShaderMaterial({ uniforms: uB2, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
    vertexShader: 'uniform float alto; attribute float s; varying float a; void main(){ a = s; vec4 v = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * v; gl_PointSize = clamp(alto * .03 * s * s / -v.z, 1.5, 60.); }',
    fragmentShader: 'varying float a; void main(){ float d = length(gl_PointCoord - .5); gl_FragColor = vec4(vec3(1., .86, .62) * pow(max(0., 1. - 2. * d), 2.) * a * a * 2.2, 0.); }' })); brillo.visible = false; brillo.frustumCulled = false; escenaH.add(brillo);
  const cp = centro.portatil, ruta = new THREE.CatmullRomCurve3([[cp.x, cp.y - .03, cp.z], [cp.x - .05, cp.y - .12, cp.z + .16], [cp.x - .22, .25, .50], [cp.x - .34, .87, .72], [cp.x - 1.6, 9, 2.1], [cp.x - 7, 46, 6.2]].map((a) => new THREE.Vector3(...a)));
  const uV = { t: { value: 0 }, k: { value: 0 }, d: { value: new THREE.Vector3(1, 0, 0) } }, vapor = new THREE.Mesh(new THREE.PlaneGeometry(.075, .15), new THREE.ShaderMaterial({ uniforms: uV, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
    vertexShader: 'uniform vec3 d; varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * viewMatrix * (modelMatrix * vec4(0., 0., 0., 1.) + vec4(d * position.x + vec3(0., 0., position.y), 0.)); }',
    fragmentShader: `uniform float t, k; varying vec2 v; float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f *= f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
      void main(){ vec2 u = v; u.x += (n(vec2(u.y * 3. - t * .35, 2.)) - .5) * .55 * u.y; float a = n(vec2(u.x * 5., u.y * 3. - t * .5)) * n(vec2(u.x * 9. + 4., u.y * 5. - t * .8)); a *= smoothstep(.5, .08, abs(u.x - .5)) * smoothstep(0., .12, u.y) * smoothstep(1., .25, u.y); gl_FragColor = vec4(vec3(a * .30 * k), 0.); }` }));
  vapor.position.set(.875, .150, .155); vapor.frustumCulled = false; escenaH.add(vapor);
  const qx = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2);
  const avance = (n) => est.p ? est.p[n] ?? 0 : tope((est.s - cual(n)) / .44 + .5); // cuánto se ha recorrido de una parada
  function objetos(dt, quieto) {
    const i = cual('cvclick'), d = est.s - i, sal = suave(tope(Math.abs(d) * 2.2 - .15)), p = Math.abs(d) < .62 && est.p && !est.foco ? avance('cvclick') : 0, v = new THREE.Vector3(), tr = (a, b) => suave(tope((p - a) / b)), ve = quieto ? 0 : 1;
    const ele = tr(.60, .16) * (1 - tr(.94, .06)) * (1 - sal); hilos.visible = false; const pie = W < H; // de pie (móvil) cabe menos: la elegida no se acerca tanto
    hojas.forEach((m, j) => { // salen, la IA las lee, se queda con una y las demás vuelven
      const u = m.userData, suya = j === ELIGE, fuera = tr(.05 + u.orden * .15, .17), q = fuera * (1 - (suya ? tr(.94, .06) : tr(.565 + (1 - u.orden) * .06, .13))) * (1 - sal); m.visible = q > .001; if (!m.visible) { uH.on.value[j] = 0; return; }
      u.lee.value = tope((p - .30 - u.orden * .14) / .15); u.apaga.value = suya ? 0 : tr(.56, .07); u.marca.value = suya ? ele : 0;
      m.position.lerpVectors(cp, u.fin, q); m.position.z += Math.sin(q * Math.PI) * .06 + ve * .004 * Math.sin(est.reloj * .9 + j * 1.7); m.position.y -= Math.sin(q * Math.PI) * .10;
      m.rotation.set(.06 - (1 - q) * .3, u.vuelca * q, u.giro * q + Math.sin(q * Math.PI) * 1.2 * (j % 2 ? 1 : -1)); m.scale.setScalar(.22 + .78 * q);
      if (suya && ele > 0) { m.position.lerp(v.set(cp.x + (pie ? -.012 : .02), cp.y - .20, (pie ? .44 : .50) + ve * .004 * Math.sin(est.reloj * .9)), ele); m.rotation.set(m.rotation.x * (1 - ele) - .03 * ele, m.rotation.y * (1 - ele), m.rotation.z * (1 - ele) + ele * .02); m.scale.setScalar(mezcla(m.scale.x, pie ? 1.45 : 2.15, ele)); }
      const l = u.lee.value, on = l > 0 && l < 1 ? Math.min(1, l * 8, (1 - l) * 8) * q : 0; uH.on.value[j] = on; if (on) { hilos.visible = true; uH.fin.value[j].copy(m.position).add(v.set(0, .004, (.5 - l * 1.12 + .06) * ALTO * m.scale.x)); }
    });
    halo.visible = rotulo.visible = ele > .01; uG.k.value = ele; uH.t.value = est.reloj % 1000; uH.px.value = 2 * Math.tan(cam.fov * rad / 2) / rt.height * Math.max(1, rt.height / 1080);
    if (ele > .01) { const m = hojas[ELIGE]; eti.pinta('ia|' + lang, (x, w, h) => D.etiquetaIA(x, w, h, tx.ia)); for (const [o, y, z] of [[halo, .010, 0], [rotulo, -.006, -ALTO * .5 - .016]]) { o.quaternion.copy(m.quaternion).multiply(qx); o.scale.copy(m.scale); o.position.set(0, y, z).multiplyScalar(m.scale.x).applyQuaternion(m.quaternion).add(m.position); } }
    if (est.envio >= 0) { est.envio += dt / 2.6; brillo.visible = est.envio < 1.25; const a = bg.attributes.position, e = Math.min(1, est.envio); for (let j = 0; j < NB; j++) { ruta.getPoint(tope(e * e * (3 - 2 * e) + Math.max(0, est.envio - 1) - j * .0031), v); a.setXYZ(j, v.x, v.y, v.z); } a.needsUpdate = true; if (est.envio > 1.3) est.envio = -1; }
    uV.t.value = est.reloj % 3000; vapor.visible = !quieto; uV.d.value.setFromMatrixColumn(cam.matrixWorld, 0); uB2.alto.value = rt.height;
  }

  // ---------------------------------------------------------------- qué enseña cada pantalla
  const HORA = '13:05', cada = {}, alMinuto = (k, fn) => { const m = Math.floor(Date.now() / 6e4), q = cada[k]; return q && q[0] === m ? q[1] : (cada[k] = [m, fn()])[1]; }, aqui = () => alMinuto('h', () => new Date().toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit', hour12: false })); // en la escena siempre es mediodía; el PC antiguo da la hora de quien mira
  // cada pantalla luce donde es la protagonista; en las demás paradas queda en reposo, más apagada, para no competir con el texto
  const LUCE = { movil: ['vekral'], monitor: ['promptnow'], portatil: ['cvclick', 'contacto'], tpv: ['experiencia'], lector: ['experiencia'], crt: ['pie'], reloj: ['cvclick', 'contacto', 'intro'], radar: ['cvclick'], pulsera: ['vekral'], macbook: ['vekral'], movil2: ['vekral'], radar_txt: ['cvclick'] }, ANCHAS = ['intro', 'lanes', 'otros'];
  const ENCIENDE = { lampara: .5, reloj: .9, radar: 1.2, radar_txt: 1.2, pulsera: 2.1, macbook: 1.7, movil2: 2, monitor: 1.5, movil: 1.8, portatil: 2.3, tpv: 2.6, lector: 2.7, crt: 3 }, ya = (k) => suave(tope((est.enc - ENCIENDE[k]) / (k === 'crt' ? .9 : .4)));
  const niv = {}, modo = {}, cambia = {};
  let nuevas = 0; const pon = (k, clave, fn) => { if (!P[k]) return; if (!P[k].clave) { if (nuevas >= 1) return; nuevas++; pant[k].o.visible = true; } const m = clave.split('|')[0]; if (modo[k] !== undefined && modo[k] !== m) cambia[k] = 0; modo[k] = m; P[k].pinta(clave + '|' + lang + '|' + nImg, fn); };
  // el segundo móvil, cuando mide menos de 90 píxeles y no se puede leer, se redibuja 2 veces por segundo y no a cada fotograma
  const calma = (k, T) => { const n = datos.pantallas[k].tam[0] / centro[k].distanceTo(cam.position) / rad * u.ppg, h = n < 90 ? 2 : 0; return h ? Math.floor(T * h) / h : T; };
  function pantallas(dt, quieto) {
    nuevas = 0; const f = est.foco && APARATOS[est.foco], fa = f && f.a;
    for (const k in pant) {
      let v = 0; if (fa) v = k === fa ? 1 : 0; else paradas.forEach((q, j) => { if (LUCE[k].includes(q.n) || ANCHAS.includes(q.n)) v = Math.max(v, suave(tope(1 - Math.abs(est.s - j) * 1.6))); });
      const ent = k === 'crt' && est.crt >= 0 ? suave(tope(est.crt)) : 0; if (ent) v = 1; // al meterse en el PC antiguo, su pantalla acaba tan viva como la versión XP que viene detrás
      const ob = mezcla(fa ? .22 : .14, 1, v); niv[k] = est.vk && dt ? mezcla(niv[k] ?? ob, ob, 1 - Math.exp(-5 * dt)) : ob; cambia[k] = est.vk && dt ? mezcla(cambia[k] ?? 1, 1, 1 - Math.exp(-7 * dt)) : 1;
      pant[k].k.value = mezcla(brilloP, 1.9, ent) * niv[k] * ya(k) * (.25 + .75 * cambia[k]) * (k === 'reloj' ? 1.3 : k === 'crt' ? 1.1 : k === 'radar' ? 1.5 : k === 'radar_txt' ? 1.35 : 1);
    }
    const h = HORA, T = est.reloj, dos = quieto || Math.floor(T) % 2 === 0, id = paradas[tope(Math.round(est.s), 0, paradas.length - 1)].n;
    const rot = (k, n) => { const q = tx.proyecto(n); pon(k, `rotulo-${n}`, (x, w, a) => { D.rotulo(x, w, a, { titulo: q.title, linea: q.line, tono: APARATOS[n].tono }); if (k.startsWith('movil')) D.barraMovil(x, w, a, h, '#fff'); }); };
    const av = quieto ? .1 : avance('vekral');
    if (fa === 'movil') rot('movil', est.foco); else { const p = av * 3.2 - .35, j = tope(Math.floor(p), 0, 2), q = j >= 2 ? 2 : j + suave(tope((p - j - .72) / .28)); pon('movil', `vekral|${q.toFixed(3)}`, (x, w, a) => D.movil(x, w, a, I, q, h)); }
    { const q = quieto ? 1 : tope((av - .08) / .62); pon('macbook', `entrenador|${q.toFixed(3)}`, (x, w, a) => D.entrenador(x, w, a, q)); } // lo que marca el cliente en el móvil le llega al entrenador
    { const a = quieto ? { hoja: 1, dias: 24 } : D.pasoMind(niv.movil2 > .3 ? calma('movil2', T) : 0); pon('movil2', `mindai|${Object.values(a)}|${fra.status === 'loaded'}`, (x, w, h2) => D.mindai(x, w, h2, lang, a, h)); }
    if (fa === 'monitor') rot('monitor', est.foco); else { const q = quieto ? .97 : tope((avance('promptnow') - .06) / .86); pon('monitor', `promptnow|${q.toFixed(3)}`, (x, w, a) => D.monitor(x, w, a, I, q)); }
    if (fa === 'portatil') pon('portatil', f.img, (x, w, a) => D.portatil(x, w, a, I[f.img])); else if (id === 'contacto') pon('portatil', `correo|${est.msgV}|${dos}`, (x, w, a) => D.correo(x, w, a, est.msg, tx.correo, dos)); else pon('portatil', 'cvclick', (x, w, a) => D.portatil(x, w, a, I.cvclick));
    if (fa === 'tpv') rot('tpv', est.foco); else { const q = quieto ? 1 : tope(avance('experiencia') * 1.5); pon('tpv', `tpv|${q.toFixed(2)}`, (x, w, a) => D.tpv(x, w, a, tx.tpv, q)); }
    { const on = fa === 'lector', q = on && !quieto ? .5 + .5 * Math.sin(T * 3) : .5; pon('lector', `lector|${q.toFixed(2)}|${on}`, (x, w, a) => D.lector(x, w, a, q, on)); }
    { const p = quieto ? 1 : tope((avance('vekral') - .40) / .10), q = suave(p), seg = quieto ? 40 : Math.floor(T) % 60, dia = alMinuto('d' + lang, () => new Intl.DateTimeFormat(lang, { weekday: 'short', day: 'numeric', timeZone: 'Europe/Madrid' }).format(new Date()).replace(/[.,]/g, ''));
      pon('pulsera', `p|${q.toFixed(3)}|${q < 1 ? seg : ''}`, (x, w, a) => D.pulsera(x, w, a, { hora: h, dia, seg, q, T: tx.pulsera })); }
    { const vivo = !quieto && niv.radar > .2, giro = quieto ? null : Math.round(T * (vivo ? 15 : 1)) / (vivo ? 15 : 1) * 80 % 360; // solo se redibuja seguido cuando se ve
      const cielo = () => [...ciudad.aviones.values()].filter((v) => !v.fuera && v.p).map((v) => ({ az: v.lon + 122, km: v.dist / 1000, rumbo: v.dato.rumbo || 0, nombre: v.dato.vuelo, dato: v.dato })).sort((A, B) => A.km - B.km);
      pon('radar', `v|${giro == null ? Math.floor(T / 15) : giro.toFixed(1)}|${dos}|${ciudad.aviones.size}`, (x, w, a) => D.radar(x, w, a, { giro, rumbo: 122, sin: est.hayVuelos ? '' : tx.radar.sin, vivo: tx.radar.vivo, dos, aviones: cielo() }));
      const n = Math.floor(T / 6); pon('radar_txt', `f|${n}|${ciudad.aviones.size}`, (x, w, a) => { const L = est.hayVuelos ? cielo().filter((v) => v.nombre && v.km < 60).slice(0, 5) : [], v = L.length ? L[quieto ? 0 : n % L.length] : null; D.radarFicha(x, w, a, v && tx.radar.ficha(v.dato, v.km), tx.radar); }); }
    { const gr = est.grados != null ? est.grados + '°' : null; pon('reloj', `r|${gr}`, (x, w, a) => D.reloj(x, w, a, gr)); }
    { const fase = est.enc > 0 && est.enc < 4.6 && !quieto ? 'arranque' : 'mesa', k = Math.round((!quieto && (id === 'pie' || est.crt >= 0 || fase === 'arranque') ? T : 0) * 12) / 12, hv = aqui(); pon('crt', `${fase}|${k.toFixed(2)}|${hv}`, (x, w, a) => D.crt(x, w, a, { ...tx.crt, hora: hv, fondo: imgs[5], iconos: imgs[6] }, fase, k)); }
  }

  // ---------------------------------------------------------------- revelado final
  const rt = new THREE.WebGLRenderTarget(8, 8, { type: THREE.HalfFloatType, samples: 4 });
  const br = [0, 1, 2, 3].map(() => new THREE.WebGLRenderTarget(8, 8, { type: THREE.HalfFloatType, depthBuffer: false }));
  const uB = { f: N(), e: { value: new THREE.Vector2() }, k: { value: 0 } };
  const mBaja = pase('uniform sampler2D f; uniform vec2 e; uniform float k; void main(){ vec3 c = min(texture(f, v).rgb, k) * .25; for (int i = 0; i < 4; i++) { float a = float(i) * 1.5708 + .785; c += min(texture(f, v + vec2(cos(a), sin(a)) * e * 1.6).rgb, k) * .125; c += min(texture(f, v + vec2(cos(a + .785), sin(a + .785)) * e * 3.).rgb, k) * .0625; } o = vec4(c, 1.); }', uB);
  const uX = { f: { value: rt.texture }, b0: { value: br[0].texture }, b1: { value: br[1].texture }, b2: { value: br[2].texture }, b3: { value: br[3].texture }, halo: { value: .1 }, sep: { value: 0 }, t: { value: 0 }, grano: { value: grano } };
  const mFin = pase(AGX + /* glsl */`uniform sampler2D f, b0, b1, b2, b3; uniform float halo, t, grano, sep;
    float az(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
    void main(){ vec3 c = texture(f, v).rgb; vec3 g = texture(b0, v).rgb * .22 + texture(b1, v).rgb * .26 + texture(b2, v).rgb * .28 + texture(b3, v).rgb * .24;
      c = mix(c, g, halo); vec2 q = (v - .5) * vec2(1., .8); c *= 1. - .55 * dot(q, q);
      if (sep > 0.) c = mix(c, dot(c, vec3(.2126, .7152, .0722)) * vec3(1.12, .97, .74), sep);
      vec3 x = agx(c, 1.16, 1.18); float l = dot(x, vec3(.3, .6, .1)), n = az(gl_FragCoord.xy + 5.588 * mod(t, 64.)) - .5;
      o = vec4(x + n * grano * mix(.020, .008, l), 1.); }`, uX);

  // ---------------------------------------------------------------- cámara
  const cam = new THREE.PerspectiveCamera(28, 1, .05, 60), v3 = new THREE.Vector3(), v4 = new THREE.Vector3(); cam.up.set(0, 0, 1);
  let W = 0, H = 0, esc = 1, anchoL = 0, altoL = 0, medida = ''; const TOPE = 5.2e6; /* las imágenes de la oficina tienen 4,9 millones de píxeles: dibujar más no enseña más */
  function mide() {
    const c = lienzo.parentElement.getBoundingClientRect(); let dpr = Math.min(devicePixelRatio || 1, 2); W = Math.max(2, Math.round(c.width)) || innerWidth; H = Math.max(2, Math.round(c.height)) || innerHeight; if (lienzo.parentElement === document.body) { W = innerWidth; H = innerHeight; }
    dpr = Math.min(dpr, Math.sqrt(TOPE / (W * H))) * esc; const m = [W, H, dpr, !!ext].join(); if (m === medida) return; medida = m; // en el teléfono, plegar la barra avisa de un cambio de tamaño que aquí no lo es: volver a medir borraría el lienzo
    const suaves = W * H * dpr * dpr > 4.2e6 ? 2 : 4; if (rt.samples !== suaves) { rt.dispose(); rt.samples = suaves; } // con píxeles tan pequeños bastan dos muestras por borde
    R.setPixelRatio(dpr); R.setSize(W, H, false); const a = W / H; anchoL = a > 16 / 9 ? W : H * 16 / 9; altoL = anchoL * 9 / 16; // lienzo 16:9 que cubre la ventana
    const w = Math.round(W * dpr), h = Math.round(H * dpr); rt.setSize(w, h); guardada.setSize(w, h); hechaCon = null; br.forEach((b, i) => b.setSize(Math.max(4, Math.round(w / 4 / 2.4 ** i)), Math.max(4, Math.round(h / 4 / 2.4 ** i))));
    const ppg = Math.max(w, h * 16 / 9) / (2 * Math.tan(14 * rad) * 16 / 9) * rad; u.tam2.value.set(w, h); u.ppg = ppg; ciudad.mide(w, h, ppg, suaves); if (ext) ext.mide(W, H, w, h); encaja();
  }
  const junta = (A, B, k) => { const o = {}; for (const c of CAMPOS) o[c] = mezcla(A[c], B[c], k); return o; };
  function zambullida() { // de frente a la pantalla del PC antiguo hasta que la llena toda
    const n = eje('crt', 2, new THREE.Vector3()).normalize(), c = centro.crt, [sw, sh] = datos.pantallas.crt.tam, tan = Math.tan(14 * rad), az = Math.atan2(n.x, -n.y) / rad, el = Math.asin(n.z) / rad;
    return { x: c.x, y: c.y, z: c.z, az, el, inc: el, ld: Math.log(Math.min(sh / (2 * tan * H / altoL), sw / (2 * tan * 16 / 9 * W / anchoL)) * .90), cx: .5, mx: .5, sube: 0, sx: 0, sy: 0, tan, rx: .5 };
  }
  // ---- de pie: cada aparato se centra en el hueco que deja el texto (lo mide la página: est.hueco[parada] = [arriba, abajo] en px)
  const sonda = new THREE.PerspectiveCamera(28, 16 / 9, .05, 60); sonda.up.set(0, 0, 1);
  function caja(c, k) { // lo que ocupa una pantalla en el encuadre 16:9, de 0 a 1
    const az = c.az * rad, el = c.el * rad, inc = c.inc * rad, ra = Math.exp(c.ld), [w, h] = datos.pantallas[k].tam; let x0 = 9, x1 = -9, y0 = 9, y1 = -9;
    sonda.position.set(c.x + ra * Math.sin(az) * Math.cos(el), c.y - ra * Math.cos(az) * Math.cos(el), c.z + ra * Math.sin(el));
    sonda.lookAt(v3.set(-Math.sin(az) * Math.cos(inc), Math.cos(az) * Math.cos(inc), -Math.sin(inc)).add(sonda.position)); sonda.fov = 2 * Math.atan(c.tan) / rad; sonda.updateProjectionMatrix(); sonda.updateMatrixWorld();
    for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { v3.set(a * w / 2, b * h / 2, 0).applyMatrix4(pant[k].m.value).project(sonda); const x = (v3.x + 1) / 2 + c.sx, y = (1 - v3.y) / 2 + c.sy; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    return { x0, x1, y0, y1 };
  }
  const CUERPO = { movil: [.03, .14], movil2: [.03, .14], macbook: [.05, .12], monitor: [.06, .30], portatil: [.50, .30], tpv: [.06, .30], lector: [.35, .6], crt: [.2, .32] }, PROTA = { vekral: 'movil', promptnow: 'monitor', cvclick: 'portatil', experiencia: 'tpv', pie: 'crt' };
  const deFabrica = [...paradas.map((q) => q.plano), ...Object.values(CERCAS).map((q) => q.plano)].map((c) => [c, { ...c }]); let alza = 0;
  function alto(c, k, [a, b]) { const m = caja(c, k), h = m.y1 - m.y0, y0 = m.y0 - h * CUERPO[k][0], y1 = m.y1 + h * CUERPO[k][1], g = (b - a) / H; return tope(y1 - y0 > g ? y0 - a / H : (y0 + y1) / 2 - (a + b) / 2 / H, 0, .42); }
  function encaja() {
    for (const [c, f] of deFabrica) Object.assign(c, f); alza = 0; if (W >= H || !est.hueco) return;
    for (const n in PROTA) if (est.hueco[n]) paradas[cual(n)].plano.sube = alto(paradas[cual(n)].plano, PROTA[n], est.hueco[n]);
    if (est.hueco.vekral) alza = alto(paradas[cual('vekral')].plano, 'macbook', est.hueco.vekral) - paradas[cual('vekral')].plano.sube;
    const g0 = est.hueco.otros, T = [...(g0 ? Object.keys(CERCAS).map((k) => [CERCAS[k].plano, k, g0]) : []), ...(est.hueco.pie ? [[paradas[cual('pie')].plano, 'crt', est.hueco.pie]] : [])]; for (const [c, k, g] of T) { let m = caja(c, k); const f = tope(Math.max((m.x1 - m.x0) * anchoL / (W * .84), (m.y1 - m.y0) * (1 + CUERPO[k][0] + CUERPO[k][1]) * H / (g[1] - g[0])), .8, 2); c.ld += Math.log(f); m = caja(c, k); c.mx = (m.x0 + m.x1) / 2; c.sube = alto(c, k, g); }
  }
  let act = null, pes = null; // encuadre y peso de cada parada en este momento
  // ---------------------------------------------------------------- salir por la ventana: la cámara se pega al cristal, se cambia a la ciudad que se recorre y al volver se hace al revés
  let ext = null, pidiendo = null; const uVela = { f: { value: ciudad.rt.texture }, a: { value: 0 } }, mVela = pase('uniform sampler2D f; uniform float a; void main(){ o = vec4(texture(f, v).rgb, a); }', uVela); mVela.material.transparent = true;
  function cristal() { const tan = Math.tan(14 * rad); return { x: .30, y: .80, z: .95, az: 0, el: 1.5, inc: 1.5, ld: Math.log(.03), cx: .5, mx: .5, sube: 0, sx: 0, sy: W < H ? 0 : -.08 * (altoL - H) / altoL, tan, rx: .5 }; }
  // mirador: junto a la ventana pero dentro de la oficina, para ver bien cómo cambia la ciudad
  function mirador() { const pie = W < H; return { x: .30, y: .87, z: .98, az: pie ? 3.5 : 9.5, el: pie ? 7 : 2.6, inc: pie ? 7 : 2.6, ld: Math.log(pie ? 1.0 : 1.06), cx: .5, mx: .5, sube: 0, sx: 0, sy: 0, tan: Math.tan((pie ? 24 : 16) * rad), rx: .5, ...est.prueba }; }
  function trae(avisa, ligera = calidad < 1) { return pidiendo ||= creaExplora({ R, baja, carpeta: mallaEn + 'explora/', ciudad, movil: ligera, avisa }).then(async (e) => { e.mide(W, H, rt.width, rt.height); await e.lista(); return (ext = e); }).catch((e) => { pidiendo = null; throw e; }); }
  // el pasado se ve también desde la oficina: la ciudad en 3D, con la cámara de la ventana, ocupa el sitio de la imagen de fuera
  const viejo = (y) => { const k = tope((1990 - y) / 80); return .86 * k * k * (3 - 2 * k); }, uEp = { f: { value: rt.texture }, a: { value: 0 }, sep: { value: 0 } }, mEp = pase('uniform sampler2D f; uniform float a, sep; void main(){ vec3 c = texture(f, v).rgb; o = vec4(mix(c, dot(c, vec3(.2126, .7152, .0722)) * vec3(1.12, .97, .74), sep), a); }', uEp); mEp.material.transparent = true;
  function epoca(dt, quieto) {
    if (est.epoA && ext && ext.viaje.va == null && ext.viaje.t > .72) est.epoA = false; // a la vuelta, la imagen de hoy entra cuando la ciudad ya casi lo es
    est.epo = tope(est.epo + (est.epoA && ext ? dt / .9 : -dt / 1.2) * (quieto ? 100 : 1)); if (!est.epo) return;
    ext.est.calma = quieto; ext.pinta(rt, dt, est.reloj, cam); uEp.a.value = est.epo * est.epo * (3 - 2 * est.epo); uEp.sep.value = viejo(ext.epoca); R.setRenderTarget(ciudad.rt); R.render(mEp, camO);
  }
  const cuenta = (fn) => { const g = est[fn]; est[fn] = null; if (g) g(); };
  function fuera(dt, quieto) { // un fotograma estando fuera
    ciudad.paso(dt, est.reloj, quieto); ext.est.calma = quieto; ext.pinta(rt, dt, est.reloj);
    if (est.fase === 'funde') { est.vela = Math.min(1, est.vela + (quieto ? 1 : dt / .45)); camara(cristal()); ciudad.pinta(cam); if (est.epoA) { est.epo = 1; epoca(0, quieto); } if (est.vela >= 1) { est.fase = 'entra'; est.sal = 1; ciudad.est.fuera = false; act = null; } } else est.vela = Math.max(0, est.vela - (quieto ? 1 : dt / .8));
    if (est.vela > 0) { uVela.a.value = est.vela * est.vela * (3 - 2 * est.vela); R.setRenderTarget(rt); R.render(mVela, camO); }
  }
  function objetivo(dt) {
    const N1 = paradas.length - 1, s = tope(est.s, 0, N1), i = Math.min(N1 - 1, Math.floor(s)), fr = s - i, k = suave(tope((fr - est.meseta) / (1 - 2 * est.meseta))), w = paradas.map((_, j) => (j === i ? 1 - k : j === i + 1 ? k : 0));
    let o = junta(paradas[i].plano, paradas[i + 1].plano, k), vk = est.vk, meta = fr > .5 ? i + 1 : i; const F = est.foco && CERCAS[APARATOS[est.foco]?.a];
    if (F) { o = { ...F.plano }; w.fill(0); w[F.i] = 1; meta = F.i; vk = est.vk && 3.2; est.vuelve = 1; } else if (est.p) { if (W < H && est.hueco) o.sube *= 1 - 2.8 * k * (1 - k); /* a mitad de viaje baja la vista: debajo de la mesa no hay detalle */ const pn = cual('promptnow'); if (W < H && est.hueco && w[pn] > 0) { const q = sube(.35, .6, est.p.promptnow ?? 0) * w[pn], z = CERCAS.monitor.plano; for (const c of CAMPOS) o[c] = mezcla(o[c], z[c], q); } o.az += ((est.p[paradas[meta].n] ?? .5) - .5) * 2.2; if (est.vuelve > 0) { est.vuelve -= dt; vk = est.vk && 3.2; } }
    if (est.mirar || est.mir > 0) { est.mir = tope(est.mir + (est.mirar ? dt / 1.7 : -dt / 1.5) * (vk ? 1 : 100)); const q = suave(est.mir), z = mirador(); for (const c of CAMPOS) o[c] = mezcla(o[c], z[c], q); w.forEach((v, j) => { w[j] = mezcla(v, j === 0 ? 1 : 0, sube(.05, .6, q)); }); vk = est.vk && 9; }
    if (est.enc < 4.5 && est.vk) o.ld -= .06 * (1 - suave(tope(est.enc / 4.5)));
    if (est.crt >= 0) { est.crt = Math.max(0, est.crt + est.sentido * dt / est.durCrt); if (est.corte) { act = null; est.corte = false; } const q = suave(tope(est.crt)), z = zambullida(); for (const c of CAMPOS) o[c] = mezcla(o[c], z[c], c === 'ld' ? q : suave(tope(q * 1.25))); vk = est.vk && 14; meta = N1; const g1 = sube(.05, .55, q); w.forEach((v, j) => { w[j] = mezcla(v, j === N1 ? 1 : 0, g1); }); /* de cerca, el PC antiguo lo pone su propia parada, que lo tiene grande */ if ((est.sentido > 0 ? est.crt >= 1.08 : est.sentido < 0 && !est.crt) && est.fin) { const g = est.fin; est.fin = null; if (est.sentido < 0) est.crt = -1; g(); } }
    if (est.sal >= 0) {
      est.sal = tope(est.sal + (est.fase === 'sale' ? dt / 1.9 : -dt / 1.7) * (vk ? 1 : 100)); const q = suave(est.sal), z = cristal(); for (const c of CAMPOS) o[c] = mezcla(o[c], z[c], q); vk = est.vk && 16; w.forEach((v, j) => { w[j] = mezcla(v, j === 0 ? 1 : 0, sube(.1, .5, q)); }); est.ox *= 1 - q; est.oy *= 1 - q;
      if (est.fase === 'sale' && est.sal >= 1 && (!act || Math.abs(act.y - z.y) < .012)) { est.fase = 'fuera'; est.vela = 1; ciudad.est.fuera = true; ext.est.fovV = 2 * Math.atan(z.tan * H / altoL) / rad; ext.est.p = ext.ventana(); ext.est.m = null; cuenta('alSalir'); } else if (est.fase === 'entra' && !est.sal) { est.fase = null; est.sal = -1; cuenta('alVolver'); }
    }
    if (!act || !vk) { act = o; pes = w; } else { const q = 1 - Math.exp(-vk * dt); for (const c of CAMPOS) act[c] = mezcla(act[c], o[c], q); pes = pes.map((v, j) => { const n = mezcla(v, w[j], q); return n < .0005 ? 0 : n; }); }
    const orden = pes.map((v, j) => j).sort((a, b) => pes[b] - pes[a]), a = orden[0], b = pes[orden[1]] > .001 ? orden[1] : a < N1 ? a + 1 : a - 1;
    return { a, b, k: pes[b] / (pes[a] + pes[b]), meta };
  }
  let lado = 0, sobe = 0;
  function paseo(dt, quieto) { // en un móvil de pie no caben los aparatos de Vekral: la cámara va del teléfono del cliente al MacBook del entrenador y vuelve, sin salirse de la franja que hay dibujada
    const p = est.foco && CERCAS[APARATOS[est.foco]?.a] ? 0 : pes[cual('vekral')], t = est.pas % 13; est.pas = p > .6 && !quieto ? est.pas + dt : p < .05 ? 0 : est.pas;
    const v = suave(tope((t - 3.2) / 2)) - suave(tope((t - 10.8) / 2)); lado = W < H ? p * Math.max(0, D_.vekral.franja / 2 - .004 - W / (2 * anchoL)) * (2 * v - 1) : 0; sobe = p * v * alza;
  }
  function camara(m) {
    const gx = 1.2 - suave(est.mir) * (W < H ? 12.2 : 7.2), /* junto al cristal, mover el ratón es girar la cabeza */ gy = .7 + suave(est.mir) * 1.5, az = (m.az + est.ox * gx) * rad, el = (m.el + est.oy * gy) * rad, inc = (m.inc + est.oy * gy) * rad, ra = Math.exp(m.ld);
    cam.position.set(m.x + ra * Math.sin(az) * Math.cos(el), m.y - ra * Math.cos(az) * Math.cos(el), m.z + ra * Math.sin(el));
    cam.lookAt(v3.set(-Math.sin(az) * Math.cos(inc), Math.cos(az) * Math.cos(inc), -Math.sin(inc)).add(cam.position));
    cam.fov = 2 * Math.atan(m.tan) / rad; cam.aspect = 16 / 9; const a = W / H, w = anchoL, h = altoL; // (setViewOffset actualiza la proyección)
    // en vertical se centra el aparato (mx) y se sube la imagen: el texto va debajo
    const x = a < 1 ? tope((m.mx + lado) * w - W / 2, 0, w - W) : (w - W) * m.rx, y = a < 1 ? (m.sube + sobe) * H : (h - H) * .42;
    cam.setViewOffset(w, h, x - m.sx * w, y - m.sy * h, W, H);
    if (est.libre) { const [lo, la, fo] = est.libre; cam.clearViewOffset(); cam.fov = fo; cam.aspect = a; cam.position.set(0, 0, 1); cam.lookAt(v3.set(Math.sin(lo * rad) * Math.cos(la * rad), Math.cos(lo * rad) * Math.cos(la * rad), 1 + Math.sin(la * rad))); cam.updateProjectionMatrix(); } // solo para revisar el cielo
    cam.updateMatrixWorld(); u.vp.value.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); u.ojo.value.copy(cam.position);
  }
  const enPantalla = (p) => { v4.copy(p).project(cam); return { x: (v4.x + 1) / 2 * W, y: (1 - v4.y) / 2 * H, detras: v4.z > 1 }; };
  /** Qué aparato hay bajo un punto de la ventana: se mira si cae dentro de su pantalla. */
  function aparatoEn(x, y) {
    let r = null, dm = 1e9; for (const k in datos.pantallas) { if (k === 'reloj' || k.startsWith('radar')) continue; const [w, h] = datos.pantallas[k].tam, q = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => enPantalla(v3.set(a * w / 2, b * h / 2, 0).applyMatrix4(pant[k].m.value))), g = q.map((p, i) => { const n = q[(i + 1) % 4]; return Math.sign((n.x - p.x) * (y - p.y) - (n.y - p.y) * (x - p.x)); }); if (q.some((p) => p.detras) || !(g.every((v) => v >= 0) || g.every((v) => v <= 0))) continue; const d = centro[k].distanceTo(cam.position); if (d < dm) { dm = d; r = k === 'pulsera' ? 'movil' : k; } }
    if (!r) uM.ne.value.forEach((n, i) => { const a = enPantalla(v3.copy(n).add({ x: -.25, y: 0, z: .23 })), b = enPantalla(v3.copy(n).add({ x: .25, y: 0, z: -.23 })); if (!a.detras && x > a.x && x < b.x && y > a.y && y < b.y) r = 'neon' + i; });
    return r;
  }
  // bultos que pueden tapar un avión: MacBook, servidor, monitor, TPV, impresora, PC antiguo, torre y planta (x0, y0, z0, x1, y1, z1)
  const BULTOS = [[-1.37, .02, 0, -1.05, .33, .22], [-.86, -.07, 0, -.54, .28, .45], [-.55, .10, .11, .04, .20, .48], [1.15, .05, .06, 1.52, .20, .34], [1.85, -.16, 0, 2.27, .25, .42], [2.32, -.2, 0, 2.54, .28, .47], [-2.2, .5, 0, -1.75, .75, .50]];
  const seVe = (lon, lat) => !(lat < 1 || (Math.abs(lon + 9.3) < 3.8 && lat < 5.7 - 1.05 * Math.abs(lon + 9.3))) && porElCristal([Math.sin(lon * rad) * Math.cos(lat * rad), Math.cos(lon * rad) * Math.cos(lat * rad), Math.sin(lat * rad)]); // un avión no puede estar tapado por la Sagrada Família
  /** ¿Hay ventana bajo este punto de la pantalla? */
  function ventanaEn(x, y) { v3.set(x / W * 2 - 1, 1 - y / H * 2, .5).unproject(cam).sub(cam.position).normalize(); return v3.y > .05 && porElCristal(v3.toArray()); }
  function porElCristal(d) { // el rayo tiene que salir por un cristal, sin topar con lo de la mesa
    const o = cam.position.toArray(), t = (.872 - o[1]) / d[1], x = o[0] + d[0] * t, z = o[2] + d[2] * t, hoja = ((x + 2.30) % 1.04 + 1.04) % 1.04;
    if (x < -2.26 || x > 2.86 || hoja < .05 || hoja > .99 || z < .02 || z > 1.70) return false;
    return !BULTOS.some((b) => { let t0 = 0, t1 = 1e9; for (let i = 0; i < 3; i++) { const a = (b[i] - o[i]) / d[i], c = (b[i + 3] - o[i]) / d[i]; t0 = Math.max(t0, Math.min(a, c)); t1 = Math.min(t1, Math.max(a, c)); } return t0 < t1; });
  }
  function avionesALaVista() { const L = []; for (const [id, a] of ciudad.aviones) if (a.op > .4 && a.lat < 24) { const c = Math.cos(a.lat * rad); L.push({ id, tapado: !seVe(a.lon, a.lat), dato: a.dato, dist: a.dist, alt: a.alt, lon: a.lon, lat: a.lat, ...enPantalla(v3.set(Math.sin(a.lon * rad) * c, Math.cos(a.lon * rad) * c, Math.sin(a.lat * rad)).multiplyScalar(50).add(cam.position)) }); } return L; }

  const BRILLO = 1.33, BLANCO = [1.04, .99, .96]; // un mediodía despejado
  let brilloP = 1;
  function luz() {
    // la habitación recibe la luz que entra de verdad: color y fuerza salen de la ciudad de ahora mismo
    const X = ciudad.est, f = tope(X.brillo / BRILLO, 0, 1.25), rx = X.rayo * .5;
    K.cielo.set(X.exterior.r / BLANCO[0], X.exterior.g / BLANCO[1], X.exterior.b / BLANCO[2]).multiplyScalar(1.75 * f).add(v3.set(.8, .9, 1.1).multiplyScalar(rx));
    K.sol.setScalar(1.25 * (1 - tope(X.nublado * 1.15)) * (1 - X.niebla) * f); // el sol que entra por la ventana, si no hay nubes
    const lampara = tope(1 - f * 1.5), parpa = est.enc > .5 && est.enc < .95 && est.vk && Math.sin(est.enc * 61) < -.2 ? .15 : 1; // la lámpara parpadea al encenderse
    K.lampara.setScalar(2.3 * sube(.12, .9, lampara) * ya('lampara') * parpa); K.pantalla.setScalar(mezcla(.55, .72, lampara) * suave(tope((est.enc - 1.1) / 2)));
    K.neon.setScalar(mezcla(1.25, 1.05, lampara)); uM.on.value.set(...[3.0, 3.5, 4.0].map((t0, i) => { const t = est.enc - t0; return t <= 0 ? 0 : t > .6 || !est.vk ? 1 : Math.sin(t * 47 + i * 2) * Math.sin(t * 21 + i) > -.12 ? .92 : .07; })); // primero CVclick; cada uno titubea al prender
    brilloP = mezcla(1.5, .62, lampara); luzH.value.set(0xffffff).multiplyScalar(.30 + .52 * tope(f)); uV.k.value = .35 + .5 * f;
    uX.halo.value = .045 + .10 * X.niebla; 
    kAhora = [...CAPAS.flatMap((c) => K[c].toArray()), ...uM.on.value.toArray()]; let cambia = false; // solo se vuelve a mezclar lo que de verdad ha cambiado de luz
    for (const q of new Set([...todas(), base])) if (!q.hecha || !q.k.every((v, i) => Math.abs(v - kAhora[i]) < .004)) { q.sucia = true; cambia ||= q.hecha; } if (cambia) vivaT = est.reloj + 2.5;
  }
  let ultima = '', turno = 0;
  /** Dibuja un fotograma. quieto = sin movimiento (reduced-motion). */
  function pinta(dt, quieto) {
    est.reloj += dt; if (est.fase === 'fuera' || est.fase === 'funde') { uX.t.value += 1; uX.halo.value = .05 + .10 * ciudad.est.niebla; fuera(dt, quieto); uX.sep.value = est.fase === 'fuera' ? viejo(ext.epoca) : 0; const s = Object.values(ext.est.p); est.mueve = !igual(s, antes) || est.fase !== 'fuera' || est.vela > 0 || ext.viajando || ciudad.est.cambia; antes = s; hechaCon = null; return revela(); } uX.sep.value = 0;
    u.hora.value = quieto ? 3 : est.reloj % 3000; ciudad.paso(dt, est.reloj, quieto); u.agua.value = ciudad.est.lluvia;
    const X = ciudad.est, firma = [X.brillo, X.exterior.r, X.exterior.b, X.rayo, X.niebla, X.nublado, Math.min(est.enc, 5)].map((v) => v.toFixed(3)).join(); if (firma !== ultima) { luz(); ultima = firma; } // solo se vuelve a mezclar si la luz ha cambiado
    const { a, b, k, meta } = objetivo(dt), A = paradas[a], B = paradas[b];
    if (!(turno++ % 6)) reparte(meta, [a, b]);
    const M = Math.abs(a - b) === 1 && !est.foco && !est.mir && est.crt < 0 && est.sal < 0 && medias[Math.min(a, b)]; for (const q of [A, B, base, M]) if (q && q.sucia && (q.hecha ? completa(q) : q.tex.alfa)) revuelve(q);
    const la = A.mezcla && lista(A), lb = B.mezcla && lista(B), pone = (z, q) => { u['m' + z].value = q.mezcla?.texture || negro; u['d' + z].value = q.dist?.texture || negro; u['p' + z].value.copy(q.pos); u['r' + z].value.copy(q.rot); u['l' + z].value.copy(q.len); };
    pone(0, la ? A : base); pone(1, lb ? B : la ? A : base); const lm = M && la && lb && M.mezcla && lista(M); pone(2, lm && k > .002 ? M : base); if (M) M.ya = lm ? Math.min(1, quieto || !est.vk ? 1 : M.ya + dt * 3) : 0;
    { const r = lm ? M.ya * sube(.002, .04, k) : 0; u.medio.value = r * r * (3 - 2 * r); } // parada o casi, lo que falte lo sigue poniendo la vista general
    const resto = .03 * Math.min(1, Math.hypot(est.ox, est.oy) * 2 + (est.p ? .6 : 0)); u.paso.value = !la && lb ? 1 : mezcla(resto, 1 - resto, k); paseo(dt, quieto); camara(act); // si la cámara se aparta un poco asoman trozos que esta parada no veía: los pone la otra
    { const d = Math.exp(act.ld), c = (p) => p.distanceTo(cam.position) / d; u.junto.value.set(c(u.p0.value), c(u.p1.value), lm && k > .002 ? c(u.p2.value) : 1); }
    u.desenf.value = tope(.030 * Math.sqrt(2 / Math.exp(act.ld)), .012, .06) * u.ppg; uX.t.value += 1; uX.grano.value = mezcla(uX.grano.value, grano * (est.mueve ? 1 : .7), 1 - Math.exp(-dt * 4)); /* a menos fotogramas el grano se nota más */ pantallas(dt, quieto); objetos(dt, quieto); ciudad.pinta(cam); if (est.epoA || est.epo > 0) epoca(dt, quieto);
    const quieta = mesa(); R.render(escenaA, cam); R.render(escenaH, cam); est.mueve = !quieta || est.enc < 5 || ciudad.est.cambia || est.envio >= 0 || est.crt >= 0 || est.sal >= 0 || (est.epo > 0 && est.epo < 1) || !!(est.epoA && ext && ext.viajando);
    revela();
  }
  function revela() {
    let f = rt; for (let j = 0; j < 4; j++) { uB.f.value = f.texture; uB.e.value.set(1.4 / f.width, 1.4 / f.height); uB.k.value = j ? 1e4 : 6; R.setRenderTarget(br[j]); R.render(mBaja, camO); f = br[j]; }
    R.setRenderTarget(null); R.render(mFin, camO);
  }
  let muerta = false; addEventListener('resize', () => { if (!muerta) mide(); }); mide();
  const compila = [...ciudad.compila(), ...[escena, escenaA, escenaH, escenaQ].map((e) => R.compileAsync(e, cam)), ...[escenaP, mMezcla, mCopia, mFondo, mBaja, mFin].map((e) => R.compileAsync(e, camO))]; // los sombreadores se preparan a la vez que se bajan las imágenes, sin parar la página
  { const d = directo && directo(); if (d && d.tiempo) ciudad.tiempo(d.tiempo); } // si ya se sabe qué tiempo hace, el primer cielo sale bien
  ciudad.luz0(); est.enc = 9; luz(); est.enc = 0; const primera = Promise.resolve().then(() => espera([tope(Math.round(desde), 0, paradas.length - 1)])); // las imágenes se piden ya, mientras se preparan los sombreadores y las nubes
  await compila[0]; await ciudad.lista(); await primera; await Promise.all(compila); // no se enseña nada hasta tener el cielo de ahora y la parada en la que se empieza
  est.enc = 9; ciudad.paso(0, 0, true); luz(); est.enc = 0;
  async function espera(qs) { for (let n = 0; n < 400 && !qs.every((j) => lista(paradas[j])); n++) { reparte(qs[0]); if (enCurso) await new Promise((ok) => avisos.push(ok)); else break; } }
  await espera([tope(Math.round(desde), 0, paradas.length - 1)]);
  return { traeLuego() { luego.splice(0).forEach((f) => f()); }, muere() { muerta = true; }, R, est, pinta, mide, paradas, ciudad, malla, K, espera, lista, reparte, otroJuego, aparatoEn, ventanaEn, avionesALaVista, trae, encaja, SITIOS, get ext() { return ext; }, APARATOS, get enCurso() { return enCurso; }, idioma(l) { lang = l; tx = textos(l); }, get escala() { return esc; }, set escala(v) { esc = v; mide(); }, get tam() { return [rt.width, rt.height]; } };
}
