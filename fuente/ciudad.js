// Barcelona tras la ventana, siempre de día y con el tiempo de ahora mismo. Se suman las capas renderizadas (cielo y sol) según las nubes que haya,
// y encima van la bruma según la distancia, las nubes en volumen, el mar, el tráfico, los aviones y la lluvia.
// Ejes de la ventana: x = derecha, y = hacia fuera (rumbo RUMBO), z = arriba. Distancias de la atmósfera en km; de la calle en metros.
import * as THREE from 'three';
import { AQUI, RUMBO, OJO, CIELO, DIA, cielo, luzSol, hacia } from './atmosfera.js';
import { creaAvion } from './avion.js';
import { creaRevolucion } from './revolucion.js';

const rad = Math.PI / 180, { min, max, abs, exp, sin, cos, sqrt, floor, hypot, atan2 } = Math;
const tope = (v, a = 0, b = 1) => min(b, max(a, v)), mix = (a, b, t) => a + (b - a) * t, paso = (v, a, b) => { const t = tope((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const muelle = (v, o, k, dt) => v + (o - v) * (1 - exp(-k * dt)), lum = (c) => .2126 * c[0] + .7152 * c[1] + .0722 * c[2];
const AVIONES = 6, CAJA_NUBES = [-46, 26, -.6, 15.4];

export const CABEZA = 'precision highp float; precision highp sampler2D; precision highp sampler3D;\n';
export const cieloGLSL = (C) => /* glsl */`
  uniform sampler2D aireA, aireB; uniform vec3 solD, gris; uniform float tapa;
  float hg(float m, float g) { return (1. - g * g) / (12.566 * pow(max(1. + g * g - 2. * g * m, 1e-4), 1.5)); }
  vec3 haciaD(float lon, float lat) { lon = radians(lon); lat = radians(lat); return vec3(sin(lon) * cos(lat), cos(lon) * cos(lat), sin(lat)); }
  vec3 limpio(float lon, float lat) {
    vec2 q = vec2((lon - ${C.lon[0].toFixed(1)}) / ${(C.lon[1] - C.lon[0]).toFixed(1)}, sqrt(clamp(lat / ${C.lat.toFixed(1)}, 0., 1.)));
    q = q * vec2(${C.ancho - 1}., ${C.alto - 1}.) / vec2(${C.ancho}., ${C.alto}.) + .5 / vec2(${C.ancho}., ${C.alto}.);
    float m = dot(haciaD(lon, max(lat, 0.)), solD);
    return textureLod(aireA, q, 0.).rgb + textureLod(aireB, q, 0.).rgb * (hg(m, .72) * .82 + hg(m, .93) * .18);
  }
  vec3 bruma(float lon) { return mix(limpio(lon, .7), gris, tapa); }
`;
const CIELO_GLSL = cieloGLSL(CIELO);
export const NUBES_GLSL = /* glsl */`
  uniform sampler3D ruido; uniform vec4 nub; uniform vec2 despl; // nub: cobertura, base, techo, densidad
  // cada nube es una columna con la base plana y la copa en cúpula: cuanto más fuerte es el ruido en planta, más sube
  float forma(vec3 p, float h, float lod) {
    vec2 q = p.xy + despl;
    float g = textureLod(ruido, vec3(q / 31., .37), 0.).r, c = clamp(nub.x + (g - .55) * 1.3 * (1. - abs(2. * nub.x - 1.)), 0., 1.);
    if (c < .02) return 0.;
    float llena = smoothstep(.70, .97, nub.x); vec4 a = textureLod(ruido, vec3(q / mix(7.5, 13., llena), .71), lod);
    float b = clamp(a.r * .72 + a.g * .34 - .02, 0., 1.), t = 1. - c * mix(.86, 1.22, llena), e = clamp((b - t * mix(1., .8, llena)) / max(1. - t, .12), 0., 1.); if (e <= 0.) return 0.;
    vec4 n = textureLod(ruido, vec3(q, p.z * 1.15) / 3.1, lod); float f = n.g * .65 + n.b * .35, copa = mix(.10 + .62 * e, .60 + .45 * e, llena) + (f - .5) * mix(.95 * (.25 + e), .45, llena);
    float base = mix(.0, .16, llena) * (a.b + a.g - .8);
    return smoothstep(0., mix(.46, .34, llena), copa - h) * smoothstep(base, base + mix(.05, .16, llena), h) * mix(smoothstep(0., .40, e), 1., llena);
  }
  float espesor(vec3 p, float lod) { // con los bordes roídos por el ruido fino
    float h = (p.z - nub.y) / (nub.z - nub.y); if (h < 0. || h > 1.) return 0.;
    vec4 w = textureLod(ruido, (p + vec3(despl, 0.)) / 1.9, lod); p.xy += (w.gb - .5) * .30 * h; // jirones
    float d = forma(p, h, lod); if (d <= 0.) return 0.;
    vec4 n = textureLod(ruido, (p + vec3(despl * 1.08, 0.)) / .83, lod); float f = n.g * .45 + n.b * .33 + n.a * .22;
    f = mix(1. - f, f, clamp(h * 5., 0., 1.)); vec4 n2 = textureLod(ruido, (p + vec3(despl * 1.12, 0.)) / .29, lod + .5); f = f * .62 + (n2.g * .6 + n2.b * .4) * .38; return smoothstep(0., .42, d - f * 1.02);
  }
`;

/** Pase que dibuja las nubes en una panorámica. caja = [lon0, lon1, lat0, lat1] en grados desde la ventana. */
export const fragNubes = (caja, cieloG) => cieloG + NUBES_GLSL + /* glsl */`
    uniform vec3 solN, ambN, sueloN; uniform float cirro, betaN, semilla, Xn;
    const float R0 = 6371.;
    float corta(float s, float h) { return -R0 * s + sqrt(R0 * R0 * s * s + 2. * R0 * h); }
    float aire(float s, float sl) { return sl > .002 ? 1.1 / sl * (1. - exp(-s * sl / 1.1)) : s; } // la bruma se queda abajo
    void main() {
      float lon = mix(${caja[0].toFixed(1)}, ${caja[1].toFixed(1)}, v.x), lat = mix(${caja[2].toFixed(1)}, ${caja[3].toFixed(1)}, v.y); vec3 d = haciaD(lon, max(lat, .03)); float mu = dot(d, solD), sl = d.z;
      vec3 fondo = mix(limpio(lon, lat), gris, tapa); vec3 c = vec3(0.); float Tr = 1.;
      if (nub.x > .015) {
        float s0 = corta(sl, nub.y - ${OJO}), s1 = min(corta(sl, nub.z - ${OJO}), s0 + 34.), dg = (s1 - s0) / 56., df = dg * .28;
        float j = fract(sin(dot(gl_FragCoord.xy + semilla * 7.3, vec2(12.9898, 78.233))) * 43758.5453), s = s0 + dg * j, lod = clamp(log2(df * 6. + s0 * .022), 0., 3.); int dentro = 0;
        float f0 = hg(mu, .78) * .62 + hg(mu, -.22) * .38, f1 = hg(mu, .40), f2 = hg(mu, .12);
        for (int i = 0; i < 190 && Tr > .012 && s < s1; i++) {
          vec3 p = d * s; p.z += ${OJO} + dot(p.xy, p.xy) / (2. * R0); float h = clamp((p.z - nub.y) / (nub.z - nub.y), 0., 1.);
          if (dentro == 0) { if (forma(p, h, lod) > 0.) { s = max(s0, s - dg) + df * j; dentro = 6; } else s += dg; continue; }
          s += df; float e = espesor(p, lod); if (e < .002) { dentro--; continue; } dentro = 6;
          float x = 0., pl = .05; vec3 q = p;
          for (int k = 0; k < 5; k++) { q += solD * pl; float hh = (q.z - nub.y) / (nub.z - nub.y); if (hh > 0. && hh < 1.) x += forma(q, hh, lod + 1.) * pl; pl *= 1.75; }
          float t = x * nub.w * .72, sig = e * nub.w, pol = 1. - .72 * exp(-(sig * .10 + x * 3.));
          vec3 L = solN * (exp(-t) * f0 * pol * 1.9 + exp(-t * .30) * f1 * .95 + exp(-t * .09) * f2 * .42) * 7.6;
          L += mix(sueloN, ambN, .18 + .82 * smoothstep(0., .9, h)) * mix(.62, 1., h);
          float A = exp(-sig * df), H = exp(-betaN * aire(s, sl)); c += Tr * (1. - A) * mix(fondo, L, H); Tr *= A;
        }
      }
      if (cirro > .01 && lat > .2) { // velos altos, a 9 km: hilos estirados por el viento
        float s = corta(sl, 9.); vec2 p = d.xy * s + despl * 1.6; vec2 q = vec2(dot(p, vec2(.86, .5)), dot(p, vec2(-.5, .86)));
        float a = textureLod(ruido, vec3(q / vec2(70., 24.), .11), 0.).r, b = textureLod(ruido, vec3(q / vec2(22., 5.), .63), 0.).g, k = textureLod(ruido, vec3(q / vec2(7., 1.3), .29), 0.).b;
        float e = smoothstep(.62 - cirro * .34, 1.05 - cirro * .2, a * .62 + b * .30 + k * .22) * .62 * exp(-betaN * aire(s, sl) * .55); c += Tr * e * mix(fondo, solN * (hg(mu, .75) * 2.4 + .12) + ambN * .9, .85); Tr *= 1. - e;
      }
      o = vec4(c * Xn, 1. - Tr); // se guardan ya expuestas: si la luz cambia deprisa no se quedan atrás
    }`;

/** baja(url, opciones) descarga; carpeta = dónde están las capas. */
export async function creaCiudad({ R, baja, carpeta, calidad = 1 }) {
  const datos = JSON.parse(await (await baja(carpeta + 'ciudad.json')).text()), [L0, L1, B0, B1] = datos.marco, E = datos.escala;
  const V3 = (a = 0, b = 0, c = 0) => ({ value: new THREE.Vector3(a, b, c) }), F = (v = 0) => ({ value: v }), T = () => ({ value: null });
  const crudo = { colorSpaceConversion: 'none', premultiplyAlpha: 'none', imageOrientation: 'flipY' }, cache = {};
  function trae(n, color = true) {
    return cache[n] ||= baja(carpeta + n + '.avif', crudo).then((im) => {
      const t = new THREE.Texture(im); t.flipY = false; t.colorSpace = color ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (n === 'dist') t.format = THREE.RedFormat; /* solo lleva un dato: ocupa la cuarta parte */ t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 2;
      t.userData = { ancho: im.width }; t.onUpdate = () => { im.close(); t.onUpdate = null; }; t.needsUpdate = true; R.initTexture(t); return t;
    }).catch((e) => { delete cache[n]; throw e; });
  }
  const [tC, tS, tM, tD] = await Promise.all([trae('cielo'), trae('sol'), trae('mascaras', false), trae('dist', false)]);

  /* ---------------------------------------------------------------- pases a pantalla completa */
  const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  const camO = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const pase = (frag, uniforms, mas = {}) => { const m = new THREE.Mesh(tri, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, uniforms, ...mas,
    vertexShader: 'in vec3 position; out vec2 v; void main(){ v = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: CABEZA + 'in vec2 v; out vec4 o;\n' + frag })); m.frustumCulled = false; return m; };

  /* ---------------------------------------------------------------- ruido en volumen para las nubes: se fabrica una vez en la gráfica */
  const NR = 64, ruido = new THREE.WebGL3DRenderTarget(NR, NR, NR, { depthBuffer: false, format: THREE.RGBAFormat, type: THREE.UnsignedByteType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
  ruido.texture.wrapS = ruido.texture.wrapT = ruido.texture.wrapR = THREE.RepeatWrapping;
  { const uz = { z: F() }, m = pase(/* glsl */`uniform float z;
      vec3 az(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
      float celdas(vec3 p, float f) { p *= f; vec3 i = floor(p), r = p - i; float d = 9.; for (int a = -1; a < 2; a++) for (int b = -1; b < 2; b++) for (int c = -1; c < 2; c++) { vec3 q = vec3(a, b, c), s = q + az(mod(i + q, f) + f * 7.) - r; d = min(d, dot(s, s)); } return 1. - clamp(sqrt(d), 0., 1.); }
      float valor(vec3 p, float f) { p *= f; vec3 i = floor(p), r = p - i; vec3 w = r * r * r * (r * (r * 6. - 15.) + 10.); float s = 0.; for (int k = 0; k < 8; k++) { vec3 c = vec3(k & 1, (k >> 1) & 1, k >> 2), g = az(mod(i + c, f) + f * 3.) * 2. - 1., q = mix(1. - w, w, c); s += q.x * q.y * q.z * dot(g, r - c); } return s; }
      void main() { vec3 p = vec3(v, z); float g = 0., a = 1., f = 4.; for (int i = 0; i < 4; i++) { g += a * valor(p, f); a *= .5; f *= 2.; } g = clamp(g * .85 + .5, 0., 1.);
        float w1 = celdas(p, 4.), w2 = celdas(p, 8.), w3 = celdas(p, 16.), w = w1 * .625 + w2 * .25 + w3 * .125; o = vec4(clamp((g - (1. - w) * .55) / (1. - (1. - w) * .55) * 1.25, 0., 1.), w1 * .6 + w2 * .4, w2 * .6 + w3 * .4, w3); }`, uz);
    ruido.texture.generateMipmaps = false; for (let i = 0; i < NR; i++) { uz.z.value = (i + .5) / NR; if (i === NR - 1) ruido.texture.generateMipmaps = true; R.setRenderTarget(ruido, i); R.render(m, camO); } R.setRenderTarget(null); m.material.dispose(); }

  /* ---------------------------------------------------------------- estado de la luz */
  const nCielo = CIELO.ancho * CIELO.alto * 4, fA = new Float32Array(nCielo), fB = new Float32Array(nCielo), hA = new Uint16Array(nCielo), hB = new Uint16Array(nCielo);
  const tabla = (d) => { const t = new THREE.DataTexture(d, CIELO.ancho, CIELO.alto, THREE.RGBAFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; return t; }, tA = tabla(hA), tB = tabla(hB);
  const u = {
    aireA: { value: tA }, aireB: { value: tB }, solD: V3(...hacia(DIA.az, DIA.el)), gris: V3(), tapa: F(), solC: V3(), amb: V3(),
    ruido: { value: ruido.texture }, nub: { value: new THREE.Vector4(0, 1, 2, 1) }, despl: { value: new THREE.Vector2() }, solN: V3(), ambN: V3(), sueloN: V3(), cirro: F(), betaN: F(.06),
    tC: { value: tC }, tM: { value: tM }, tD: { value: tD }, tS: { value: tS }, beta: F(.08), X: F(1), t: F(), viento: F(3), mojado: F(),
    n0: T(), n1: T(), mN: F(1), rayoK: F(), rayoX: F(), rayoS: F(), lluvia: F(), nieve: F(), caida: F(), lod: F(), tam: { value: new THREE.Vector2(1, 1) }, inv: { value: new THREE.Matrix4() }, vr: { value: new THREE.Matrix4() },
  };

  /* ---------------------------------------------------------------- nubes: una panorámica que se calcula a trozos, sin prisa, y se funde con la anterior */
  const NW = Math.round(2560 * calidad / 8) * 8, NHh = Math.round(NW * (CAJA_NUBES[3] - CAJA_NUBES[2]) / (CAJA_NUBES[1] - CAJA_NUBES[0]) / 8) * 8, TX = 8, TY = 5, trozos = TX * TY;
  const rn = [0, 1, 2].map(() => new THREE.WebGLRenderTarget(NW, NHh, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }));
  const uN = { ...u, solD: V3(), nub: { value: new THREE.Vector4() }, despl: { value: new THREE.Vector2() }, solN: V3(), ambN: V3(), sueloN: V3(), gris: V3(), semilla: F(), Xn: F(1) };
  const mNubes = pase(fragNubes(CAJA_NUBES, CIELO_GLSL), uN);
  let ciclo = 0, vuelta = 0, fundido = 1, primera = true;
  function copiaNubes() { for (const k of ['solD', 'nub', 'despl', 'solN', 'ambN', 'sueloN', 'gris']) uN[k].value.copy(u[k].value); uN.semilla.value = est.nubesYa ? 0 : vuelta % 64; uN.Xn.value = u.X.value; luzN = brillaN(); }
  let luzN = 0; const brillaN = () => Math.log((lum(u.solN.value.toArray()) + lum(u.ambN.value.toArray()) * 3 + 1e-7) * u.X.value) + 2 * u.solD.value.z + 2 * u.solD.value.x;
  function trozo() { const t = rn[2], i = ciclo % TX, j = floor(ciclo / TX), w = NW / TX, h = NHh / TY; t.scissorTest = true; t.scissor.set(i * w, floor(j * h), w, Math.ceil(h)); t.viewport.set(0, 0, NW, NHh); R.setRenderTarget(t); R.render(mNubes, camO); }
  function nubes(dt, n) { // n trozos por fotograma; más si la luz ha cambiado mucho desde la última vuelta
    const prisa = vuelta ? min(1, abs(brillaN() - luzN) * 5) : 0; if (n === 1) n = 1 + Math.round(prisa * 7); fundido = min(1, fundido + dt / mix(1.1, .16, prisa)); u.mN.value = fundido;
    if (ciclo >= trozos && fundido >= 1) { rn.unshift(rn.pop()); u.n1.value = rn[0].texture; u.n0.value = rn[1].texture; fundido = primera ? 1 : 0; u.mN.value = fundido; primera = false; ciclo = 0; vuelta++; copiaNubes(); }
    for (let i = 0; i < n && ciclo < trozos; i++, ciclo++) trozo();
  }

  /* ---------------------------------------------------------------- lo que se ve fuera */
  const LUZ_GLSL = /* glsl */`
    uniform sampler2D tC, tM, tD, tS, n0, n1; uniform vec3 amb, solC; uniform float mN, beta, X, t, viento, mojado, lod, rayoK;
    vec2 coord(float lon, float lat) { return clamp(vec2((lon - ${L0}.) / ${L1 - L0}., (lat - ${B0}.) / ${B1 - B0}.), .0005, .9995); }
    float lejania(vec2 q, float l) { return ${datos.cerca.toFixed(1)} * exp2(textureLod(tD, q, l).r * ${Math.log2(datos.lejos / datos.cerca).toFixed(5)}); }
    vec4 nube(float lon, float lat) { vec2 q = vec2((lon - ${CAJA_NUBES[0].toFixed(1)}) / ${(CAJA_NUBES[1] - CAJA_NUBES[0]).toFixed(1)}, (lat - ${CAJA_NUBES[2].toFixed(1)}) / ${(CAJA_NUBES[3] - CAJA_NUBES[2]).toFixed(1)}); vec4 r = mix(textureLod(n0, q, 0.), textureLod(n1, q, 0.), mN); r *= smoothstep(15.4, 14.6, lat); return vec4(r.rgb / X, r.a); } // por encima no hay nubes calculadas
    float sombra(vec2 p) { // sombra de las nubes sobre la ciudad (p en km)
      if (nub.x < .02) return 1.; float s = 0.; for (int i = 0; i < 3; i++) { float h = .12 + .22 * float(i), z = mix(nub.y, nub.z, h); s += forma(vec3(p + solD.xy / solD.z * z, z), h, 1.); } return mix(exp(-s * 5.), 1., .06); }
  `;
  const uF = u;
  const FUERA_GLSL = /* glsl */`
    uniform mat4 inv; uniform float lluvia, nieve, caida, rayoX, rayoS;
    float h1(float n) { return fract(sin(n * 127.1) * 43758.5453); } float h2(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
    float r2(vec2 p) { vec2 i = floor(p), f = p - i; f *= f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + 1.), f.x), f.y); }
    vec3 mar(float lon, float lat, float d) {
      float a = max(-lat, .37) * .0174533, som = sombra(d * vec2(sin(radians(lon)), cos(radians(lon))) / 1000.);
      vec2 p = d * vec2(sin(radians(lon)), cos(radians(lon))); float on = mix(r2(p * vec2(.016, .0050) + t * vec2(.05, .16)) * .6 + r2(p * vec2(.05, .013) - t * vec2(.09, .25)) * .4, .5, smoothstep(3000., 13000., d) * .75), cal = r2(p * vec2(.0011, .00042) + 9.);
      float sl = .11 + .010 * viento, Fr = .02 + .98 * pow(1. - clamp(sin(a) + sl * (.75 + .5 * on), 0., 1.), 5.);
      vec3 ref = mix(limpio(lon, 9. + 9. * on), gris, tapa); vec4 nb = vec4(0.); for (int i = 0; i < 6; i++) nb += nube(lon + (float(i) - 2.5) * 3.1 + 2.4 * (on - .5), 3.5 + 1.9 * float((i * 5) % 6) + 3. * on) / 6.; // las olas emborronan las nubes ref = ref * (1. - nb.a) + nb.rgb;
      vec3 c = mix(vec3(.010, .034, .046) * (amb + solC * max(solD.z, 0.) * som * .5), ref, Fr * (.80 + .3 * cal));
      // brillo del sol sobre las olas (pendientes de Cox y Munk)
      { vec3 vv = -haciaD(lon, lat), hh = normalize(vv + solD); vec2 z = hh.xy / hh.z; float s2 = .003 + .00512 * viento, P = exp(-dot(z, z) / s2) / (3.1416 * s2), g = P / (4. * max(sin(a), .02) * pow(hh.z, 4.)) * (.02 + .98 * pow(1. - max(dot(hh, vv), 0.), 5.));
        c += solC * 3.1416 * min(g, 6.) * som * mix(.45, 1.7, smoothstep(.45, .8, on)) * (1. - tapa); }
      return c;
    }
    vec3 boveda(float lon, float lat) {
        vec3 s = mix(limpio(lon, lat), gris, tapa); float k = exp(-beta * 1.1 / max(sin(radians(max(lat, .1))), .01) * .5), nb = 0.; vec4 n = nube(lon, clamp(lat, ${CAJA_NUBES[2].toFixed(1)}, ${CAJA_NUBES[3].toFixed(1)}));
        s = s * (1. - n.a) + n.rgb;
        // relámpago: ilumina la nube y a veces deja ver la descarga
        if (rayoK > .001) { float dx = lon - rayoX; s += vec3(.62, .72, 1.) * rayoK * (n.a * exp(-dx * dx / 160.) * .5); float y = lat * 1.9, zz = (r2(vec2(y * 1.1, rayoS)) - .5) * 3.4 + (r2(vec2(y * 4.3, rayoS + 7.)) - .5) * .9 + (r2(vec2(y * 15., rayoS + 3.)) - .5) * .22, w = abs(dx - zz); if (lat < 9.) s += vec3(.75, .82, 1.) * rayoK * rayoK * (smoothstep(.055, .01, w) * 9. + exp(-w * 5.) * .35); }
        s = mix(gris, s, mix(1., k, smoothstep(.12, 1.2, beta))); // con niebla tampoco se ve el cielo
        return s;
    }
    vec3 copo = vec3(1.12); float copoSol = .05; // color de lo que cae cuando nieva (la IA lo cambia por pétalos u hojas)
    vec3 cae(vec3 c, float lon, float lat, vec3 hz, float nieve) {
      if (lluvia > .01) { float s = 0.; for (int i = 0; i < 4; i++) { float f = float(i), e = 8. + 7. * f; vec2 p = vec2(lon + lat * caida, lat) * e; p.x += h1(f) * 50.; float co = floor(p.x * 3.), y = p.y * .11 + t * (3.6 - f * .25) + h1(co + f * 31.) * 40., k = floor(y), x = fract(p.x * 3.) - .2 - .6 * h1(co + k * 7.1); s += smoothstep(.10, .0, abs(x)) * smoothstep(.0, .3, fract(y)) * smoothstep(1., .7, fract(y)) * step(h1(co * 1.7 + k * 3.3 + f), .10 + .42 * lluvia) * (.5 - .08 * f); } c = mix(c, hz * 1.25, clamp(s * .30 * (.5 + .5 * lluvia), 0., .4)); }
      if (nieve > .01) { float s = 0.; for (int i = 0; i < 9; i++) { float f = float(i), e = .75 * pow(1.36, f), a = .6 * sin(f * 2.4); vec2 p = mat2(cos(a * .15), sin(a * .15), -sin(a * .15), cos(a * .15)) * vec2(lon + lat * caida * .8, lat) * e; p.y += t * (1.5 + .5 * sin(f * 1.7) + .12 * f); p.x += sin(p.y * .37 + f * 2.) * .7 + f * 17.3; vec2 k = floor(p), g = fract(p); float z = h2(k + f * 5.3), R = .05 + .11 * z; vec2 w = mix(vec2(R), vec2(1. - R), vec2(h2(k + f * 9.1), h2(k + 40.7 + f))); s += smoothstep(R, R * .35, length(g - w)) * step(fract(z * 7.7), .22 + .60 * nieve) * (.9 - .05 * f); } c = mix(c, hz * copo + solC * copoSol, clamp(s, 0., .9)); }
      return c;
    }
  `;
  const mFuera = pase(CIELO_GLSL + NUBES_GLSL + LUZ_GLSL + FUERA_GLSL + /* glsl */`
    void main() {
      vec4 r = inv * vec4(v * 2. - 1., 1., 1.); vec3 D = normalize(r.xyz / r.w); float lon = degrees(atan(D.x, D.y)), lat = degrees(asin(D.z)); vec2 q = coord(lon, lat);
      vec3 m = textureLod(tM, q, lod).rgb; float cie = lat > ${B1 - .05} ? 1. : clamp((m.r - .02) / .96, 0., 1.), ag = min(clamp((m.g - .02) / .96, 0., 1.), 1. - cie), d = lejania(q, lod); vec3 c = vec3(0.), hz = bruma(lon);
      if (cie < 1.) {
        vec3 al = textureLod(tC, q, lod).rgb * ${E.cielo.toFixed(4)}; float so = sombra(d * D.xy / 1000.);
        c = al * amb + textureLod(tS, q, lod).rgb * solC * so;
        c *= mix(1., .74, mojado); c += vec3(.8, .87, 1.) * al * rayoK * .22;
        if (m.b > .01 && mojado > 0.) c += m.b * mojado * .10 * mix(limpio(lon, 20.), gris, tapa); // asfalto mojado
        float k = exp(-beta * d * .001);
        c = c * k + hz * (1. - k) * (1. - cie - ag);
        if (ag > 0.) { float a = max(-lat, .372), s = min(${(OJO * 1000).toFixed(1)} / sin(radians(a)), 42000.), kk = exp(-beta * s * .001); c += ag * (mar(lon, lat, s) * kk + hz * (1. - kk)); }
      }
      if (cie > 0.) {
        c += cie * boveda(lon, lat);
      }
      c = cae(c, lon, lat, hz, nieve);
      o = vec4(max(c * X, 0.), 1.);
    }`, uF);

  /* ---------------------------------------------------------------- tráfico del carrer de Nàpols: oleadas de semáforo en verde hacia el mar */
  const OBJ_V = 'uniform mat4 vr; in vec3 position, normal; in float mat; out vec3 w, n; flat out float mt; out float dist;', esc = new THREE.Scene(), camN = new THREE.Camera(), TIPOS = 14;
  const bin = await (await baja(carpeta + 'coches.bin')).arrayBuffer(), pq = new Int16Array(bin, 0, datos.caras * 12), mq = new Uint8Array(bin, datos.caras * 24);
  const vias = datos.vias.map((p) => { const s = [0]; for (let i = 1; i < p.length; i++) s.push(s[i - 1] + hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); return { p, s, l: s.at(-1) }; });
  const uCo = { ...u, luces: F(), hay: F(1) };
  const matCoche = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: uCo, transparent: true, premultipliedAlpha: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, depthTest: true, depthWrite: true, side: THREE.DoubleSide,
    vertexShader: 'precision highp float;' + OBJ_V + 'in vec4 sitio; in vec3 pinta; out vec3 col; out vec2 lo; void main(){ float c = cos(sitio.w), s = sin(sitio.w); vec3 p = vec3(position.x * c - position.y * s, position.x * s + position.y * c, position.z) + sitio.xyz; w = p; n = vec3(normal.x * c - normal.y * s, normal.x * s + normal.y * c, normal.z); mt = mat; col = pinta; lo = position.xy; dist = length(p); gl_Position = vr * vec4(p, 1.); }',
    fragmentShader: CABEZA + CIELO_GLSL + NUBES_GLSL + LUZ_GLSL + /* glsl */`in vec3 w, n, col; in vec2 lo; flat in float mt; in float dist; uniform float luces, hay; out vec4 o;
      void main() {
        vec3 D = normalize(w), N = normalize(n); if (dot(N, D) > 0.) N = -N; float lon = degrees(atan(D.x, D.y)), lat = degrees(asin(D.z)); vec2 q = coord(lon, lat);
        float ve = smoothstep(.12, .55, textureLod(tM, q, lod).b) * hay; if (ve < .02) discard; // solo donde se ve la calzada
        float k = exp(-beta * dist * .001); vec3 hz = bruma(lon);
        if (mt > 4.5) { if (luces < .01) discard; vec2 p = lo - vec2(2.2, 0.); float a = exp(-p.x * .20) * smoothstep(0., .8, p.x) * exp(-pow(p.y / (.7 + p.x * .11), 2.)); o = vec4(vec3(1., .90, .74) * a * luces * .16 * ve * k * X, 0.); return; }
        vec3 ca = textureLod(tC, q, lod + 1.).rgb, cs = textureLod(tS, q, lod + 1.).rgb; float alS = clamp(dot(cs, vec3(1.)) / max(dot(ca, vec3(1.)) * max(solD.z, .1) * 1.4, .01), 0., 1.) * sombra(dist * D.xy / 1000.), ao = clamp(dot(ca, vec3(1.)) / .20, .25, 1.);
        vec3 al = mt < .5 ? col : mt < 1.5 ? vec3(.018) : mt < 2.5 ? vec3(.02) : mt < 3.5 ? vec3(.55) : vec3(.26, .012, .010);
        vec3 c = al * (amb * ao * (.55 + .45 * N.z) + solC * alS * max(dot(N, solD), 0.)); vec3 R = reflect(D, N); float fr = (mt < 1.5 ? .04 + .96 * pow(1. - max(dot(-D, N), 0.), 5.) : 0.) * mix(.15, 1., smoothstep(.25, .8, R.z)); // los reflejos bajos dan en árboles y fachadas
        c += fr * ao * mix(limpio(lon, clamp(degrees(asin(clamp(R.z, 0., 1.))), 0., 44.)), gris, tapa); if (mt < 1.5) c += solC * alS * pow(max(dot(R, solD), 0.), 220.) * 7.;
        if (mt > 3.5) c += vec3(1., .035, .018) * luces * 1.5; else if (mt > 2.5) c += vec3(1., .93, .80) * luces * 2.4;
        o = vec4((c * k + hz * (1. - k)) * X * ve, ve);
      }` });
  const grupos = datos.coches.map(([ini, nq, taxi]) => {
    const g = new THREE.InstancedBufferGeometry(), nv = (nq + 1) * 4, P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), M = new Float32Array(nv), I = [];
    for (let i = 0; i < nq; i++) { const b = (ini + i) * 12, a = [0, 1, 2, 3].map((k) => [pq[b + k * 3] / 1000, pq[b + k * 3 + 1] / 1000, pq[b + k * 3 + 2] / 1000]), e = [0, 1, 2].map((c) => a[2][c] - a[0][c]), f = [0, 1, 2].map((c) => a[3][c] - a[1][c]), n = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], l = hypot(...n) || 1; for (let k = 0; k < 4; k++) { P.set(a[k], (i * 4 + k) * 3); N.set(n.map((x) => x / l), (i * 4 + k) * 3); M[i * 4 + k] = mq[ini + i]; } I.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3); }
    [[1, -3], [17, -3], [17, 3], [1, 3]].forEach(([x, y], k) => { P.set([x, y, .04], (nq * 4 + k) * 3); N.set([0, 0, 1], (nq * 4 + k) * 3); M[nq * 4 + k] = 5; }); I.push(nq * 4, nq * 4 + 1, nq * 4 + 2, nq * 4, nq * 4 + 2, nq * 4 + 3);
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('mat', new THREE.BufferAttribute(M, 1)); g.setIndex(I);
    const s = new THREE.InstancedBufferAttribute(new Float32Array(TIPOS * 4), 4), c = new THREE.InstancedBufferAttribute(new Float32Array(TIPOS * 3), 3); s.usage = c.usage = THREE.DynamicDrawUsage; g.setAttribute('sitio', s); g.setAttribute('pinta', c); g.instanceCount = 0;
    const m = new THREE.Mesh(g, matCoche); m.frustumCulled = false; m.renderOrder = 1; esc.add(m); return { g, s, c, taxi };
  });
  const azar = (n) => { const x = sin(n * 127.1 + 11.7) * 43758.5453; return x - floor(x); };
  function trafico(ms) { // coches por oleada, los de un mediodía cualquiera
    const V = 11.2, CIC = 88, seg = ms / 1000, cu = grupos.map(() => 0);
    vias.forEach((v, iv) => { const w1 = floor(seg / CIC); for (let w = w1; w > w1 - 4; w--) for (let i = 0; i < 13; i++) {
      const id = w * 41 + i * 7 + iv * 1009, r = azar(id % 99991); if (r > .69) continue; let s = V * (seg - w * CIC) - i * (15 + 0) - 9 * azar(id % 7919 + .5) - iv * 6 + 2.5 * sin(seg * .21 + id); if (s < 0 || s > v.l - 1) continue;
      const k = min(v.p.length - 2, floor(s / v.l * (v.p.length - 1))); let j = k; while (j > 0 && v.s[j] > s) j--; while (j < v.p.length - 2 && v.s[j + 1] < s) j++; const f = (s - v.s[j]) / (v.s[j + 1] - v.s[j]), a = v.p[j], b = v.p[j + 1];
      const x = azar(id % 6101 + 3), taxi = azar(id % 5003 + 9) < .13, t = taxi ? 4 : x < .34 ? 0 : x < .62 ? 1 : x < .86 ? 2 : 3, g = grupos[t], n = cu[t]; if (n >= TIPOS) continue; cu[t]++;
      g.s.setXYZW(n, mix(a[0], b[0], f), mix(a[1], b[1], f), mix(a[2], b[2], f), atan2(b[1] - a[1], b[0] - a[0])); const co = taxi ? [.03, .03, .03] : datos.pinturas[floor(azar(id % 4001 + 5) * datos.pinturas.length)]; g.c.setXYZ(n, ...co);
    } });
    grupos.forEach((g, i) => { g.g.instanceCount = cu[i]; g.s.needsUpdate = g.c.needsUpdate = true; });
  }

  /* ---------------------------------------------------------------- aviones, estelas y luces de posición */
  const aviones = new Map(), avion = creaAvion({ THREE, u, CABEZA, CIELO_GLSL, NUBES_GLSL, LUZ_GLSL, n: AVIONES }); esc.add(avion.malla, avion.luces, avion.estelas);
  /** De la posición real a grados en la ventana; s = segundos desde el dato. */
  function mira(a, s) {
    const g = (a.rumbo || 0) * rad, m = a.vel * s, la = a.lat + m * cos(g) / 111320, lo = a.lon + m * sin(g) / (111320 * cos(a.lat * rad)), alt = max(0, a.alt + a.sube * min(s, 40));
    const e = (lo - AQUI[1]) * 111320 * cos(AQUI[0] * rad), n = (la - AQUI[0]) * 111320, r = RUMBO * rad, x = e * cos(r) - n * sin(r), y = e * sin(r) + n * cos(r), d = hypot(x, y), z = alt - OJO * 1000 - d * d / 14870000;
    return { x, y, z, lon: atan2(x, y) / rad, lat: atan2(z, d) / rad, dist: d, alt };
  }
  function vuelos(lista) {
    const vistos = new Set(), ya = Date.now();
    for (const a of lista) { vistos.add(a.id); const v = aviones.get(a.id) || { op: 0, fase: Math.random(), e: [0, 0, 0] }; if (v.dato) { const p = mira(v.dato, (ya - v.dato.t) / 1000), n = mira(a, (ya - a.t) / 1000); v.e = [v.e[0] + p.x - n.x, v.e[1] + p.y - n.y, v.e[2] + p.z - n.z]; if (hypot(...v.e) > 4000) v.e = [0, 0, 0]; } v.dato = a; v.fuera = false; aviones.set(a.id, v); }
    for (const [k, v] of aviones) if (!vistos.has(k)) v.fuera = true;
  }
  function vuela(dt, T, quieto) {
    const ya = quieto ? floor(Date.now() / 15e3) * 15e3 : Date.now(), lista = []; // sin movimiento: cambian de sitio cada 15 s, no se deslizan
    for (const [id, v] of aviones) {
      const p = mira(v.dato, (ya - v.dato.t) / 1000), k = quieto ? 0 : exp(-dt * .35); v.e = v.e.map((x) => x * k); v.p = [p.x + v.e[0], p.y + v.e[1], p.z + v.e[2]]; const d = hypot(v.p[0], v.p[1]); v.lon = atan2(v.p[0], v.p[1]) / rad; v.lat = atan2(v.p[2], d) / rad; v.dist = d; v.alt = p.alt;
      const vale = !v.fuera && ya - v.dato.t < 75e3 && v.lon > L0 && v.lon < L1 && v.lat > .1 && v.lat < 24 && d < 75000; v.op = muelle(v.op, vale ? 1 : 0, 1.6, dt); if (v.fuera && v.op < .01) { aviones.delete(id); continue; } if (v.op > .01) lista.push(v);
    }
    lista.sort((a, b) => a.dist - b.dist); avion.pon(lista.slice(0, AVIONES), quieto ? 0 : T);
  }

  /* ---------------------------------------------------------------- luz y tiempo */
  const rev = creaRevolucion({ R, u, pase, trae, baja, carpeta, datos, camO, calidad, NUBES_GLSL, CIELO_GLSL, LUZ_GLSL, FUERA_GLSL, CABEZA }); // lo que la IA cambia (no descarga ni compila nada hasta que se usa)
  const est = { exterior: new THREE.Color(1, 1, 1), balance: new THREE.Color(1, 1, 1), brillo: 1, nublado: 0, niebla: 0, lluvia: 0, rayo: 0 };
  let meta = { bajas: 0, medias: 0, altas: 0, /* sin datos aún, cielo limpio: las nubes de verdad aparecen fundiéndose */ vis: 30, lluvia: 0, nieve: 0, tormenta: 0, viento: 8, rumbo: 240 }, q = { ...meta }, listo = false, golpe = 0, prox = 4, X = null;
  let prisa = 0;
  function tiempo(m, ya) { // m: datos normalizados de directo.js; ya = lo acaba de pedir el visitante, así que el cambio va más deprisa
    if (ya) prisa = 7;
    const c = m.capas || [m.nubes, 0, 0]; meta = { bajas: m.lluvia || m.nieve ? 1 : tope(max(c[0], (c[1] || 0) * .85) / 100) /* las altas no cuentan: son velos */, medias: tope(c[1] / 100), altas: tope(c[2] / 100), vis: m.niebla > 6 ? 1.15 : m.nieve ? mix(13, 3.4, m.nieve) : m.lluvia ? mix(20, 6.5, m.lluvia) : min(45, max(1, (m.visibilidad || 40000) / 1000)), lluvia: tope(m.lluvia || 0), nieve: tope(m.nieve || 0), tormenta: m.tormenta ? 1 : 0, viento: m.viento || 0, rumbo: m.rumbo ?? 240 };
    if (!listo) { q = { ...meta }; listo = true; }
  }
  // la luz del cielo despejado con el sol en DIA no cambia: se calcula una vez
  const amb0 = cielo(DIA.az, DIA.el, fA, fB); { const hf = THREE.DataUtils.toHalfFloat; for (let i = 0; i < nCielo; i++) { hA[i] = hf(fA[i]); hB[i] = hf(fB[i]); } tA.needsUpdate = tB.needsUpdate = true; }
  const sEl = sin(DIA.el * rad), templa = (c) => { const m = lum(c); return c.map((v) => mix(v, m, .20)); }, dir = templa(luzSol(DIA.el)), dirN = templa(luzSol(DIA.el, 1.4));
  function luz(dt) {
    const nu = q.bajas, vis = q.vis, tapa = max(paso(nu, .62, .97), 1 - paso(vis, 1, 5)), oscura = 1 - .45 * q.lluvia - .22 * q.tormenta;
    est.nublado = tapa; est.lluvia = q.lluvia; est.niebla = 1 - paso(vis, .8, 6);
    // luz directa y de la bóveda; con el cielo cubierto llega una cuarta parte, gris y sin dirección
    const global = [0, 1, 2].map((c) => amb0[c] + dir[c] * sEl / Math.PI * (1 - .35 * nu)), gl = lum(global), g3 = [.94, 1, 1.09].map((c, i) => mix(gl * c, global[i], .25) * .20 * oscura);
    u.solC.value.set(...dir).multiplyScalar(1 / Math.PI * (1 - tapa)); u.amb.value.set(...amb0.map((c, i) => mix(c * (1 + nu * .25), g3[i], tapa)));
    u.gris.value.set(...g3.map((c) => c * (1.04 + .5 * est.niebla))); u.tapa.value = max(tapa, 1 - paso(vis, 2, 9)); u.beta.value = 3.0 / vis; u.betaN.value = max(.055, min(.5, 1.4 / vis));
    // nubes
    const cum = 1 - tapa; u.nub.value.set(nu < .04 ? 0 : tope(nu * .92 + .06), mix(.72, 1.15, cum) - .22 * q.lluvia, mix(2.0, 2.15 + nu * 1.1, cum) + 1.6 * q.tormenta, mix(17, 19, cum) * (1 + .5 * q.lluvia)); u.cirro.value = tope(max(meta.altas, meta.medias * .5) * (1 - tapa));
    u.solN.value.set(...dirN).multiplyScalar(1 / Math.PI * oscura); u.ambN.value.set(...amb0.map((c, i) => mix(c * 1.5, global[i] * .62, tapa) * oscura)); u.sueloN.value.set(...global.map((c) => c * mix(.34, .30, tapa) * oscura));
    // exposición: el ojo se acostumbra a la luz que hay
    const Ld = lum(u.amb.value.toArray()) + lum(u.solC.value.toArray()) * mix(.35, .8, sEl), meta_ = 1.62 * (1 + .50 * (1 - .8 * tapa)) * (1 - .12 * tapa) * (1 - .20 * q.lluvia - .12 * q.tormenta) / (Ld + 6e-6) ** .865; X = X === null || !dt ? meta_ : X * (meta_ / X) ** (1 - exp(-dt * (1.4 + 9 * min(1, abs(Math.log(meta_ / X)))))); /* más deprisa si el cambio es grande */ u.X.value = X;
    uCo.luces.value = max(q.lluvia, est.niebla) * 5.5e-5 + (q.lluvia > .2 || est.niebla > .5 ? .010 * Ld : 0); // con mal tiempo los coches encienden las luces
    // para la oficina: cuánta luz entra y de qué color, comparada con un mediodía despejado
    const mz = rev.est.matiz, en = [0, 1, 2].map((c) => mz[c] * (u.amb.value.getComponent(c) + u.solC.value.getComponent(c) * (.25 + .5 * max(0, u.solD.value.y))) * X), le = lum(en), w = en.map((v) => (v / le) ** -.28), m = lum(w);
    est.balance.setRGB(w[0] / m, w[1] / m, w[2] / m); est.exterior.setRGB(en[0] / le, en[1] / le, en[2] / le).multiply(est.balance); est.brillo = le; // la vista se acostumbra en parte al color de la luz
  }
  function relampago(dt, quieto) {
    prox -= dt; if (q.tormenta > .4 && prox < 0 && !quieto) { golpe = 1; prox = 3.5 + Math.random() * 8; u.rayoX.value = mix(-26, 20, Math.random()); u.rayoS.value = Math.random() * 90; }
    golpe = max(0, golpe - dt * 2.1); est.rayo = golpe > 0 ? golpe * golpe * (.45 + .55 * sin(golpe * 34)) : 0; u.rayoK.value = est.rayo * 1.1 / X;
  }

  const rt = new THREE.WebGLRenderTarget(8, 8, { type: THREE.HalfFloatType, samples: 4 }), vr = new THREE.Matrix4(), rot = new THREE.Matrix4(), pr = new THREE.Matrix4(), tam = new THREE.Vector2();
  esc.matrixAutoUpdate = false; let puesto = null, bordes = 4; // la vista va en la misma escena que coches y aviones: una sola pasada
  return {
    est, u, rt, rev, aviones, tiempo, vuelos, mira, luz0: () => luz(0), compila: () => [mNubes, mFuera, esc].map((m) => R.compileAsync(m, m === esc ? camN : camO)), get aire() { return u; },
    async lista() { // espera a tener la primera vuelta de nubes
      luz(0); await new Promise((r) => setTimeout(r)); copiaNubes(); u.n0.value = u.n1.value = rn[1].texture; ciclo = 0; while (ciclo < trozos) { nubes(0, 10); await new Promise((r) => setTimeout(r)); } nubes(0, 0);
    },
    /** Avanza el tiempo. quieto = sin movimiento (reduced-motion). */
    paso(dt, T, quieto) {
      const k = quieto ? 9 : prisa > 0 ? 1.15 : .55; prisa = max(0, prisa - dt); rev.paso(dt, T, quieto); uCo.hay.value = rev.est.coches; if (rev.obj && !rev.obj.grupo.parent) esc.add(rev.obj.grupo); for (const n in q) q[n] = n === 'rumbo' ? meta[n] : muelle(q[n], meta[n], k, dt);
      u.t.value = quieto ? 0 : T % 3600; u.viento.value = 1.5 + q.viento / 3.6; u.lluvia.value = q.lluvia; u.nieve.value = q.nieve; u.mojado.value = muelle(u.mojado.value, q.lluvia > .02 ? 1 : 0, .3, dt);
      const g = (q.rumbo + 180 - RUMBO) * rad, vx = sin(g), vy = cos(g), v = quieto ? 0 : dt * (1.5 + q.viento / 3.6) * 1.4 / 1000; u.despl.value.x -= vx * v; u.despl.value.y -= vy * v; u.caida.value = tope(vx * q.viento / 50, -.8, .8);
      est.tormenta = q.tormenta; est.cambia = prisa > 0 || rev.est.cambia || ['bajas', 'lluvia', 'nieve', 'tormenta'].some((n) => abs(q[n] - meta[n]) > .02); // ¿está cambiando algo a la vista?
      luz(dt); relampago(dt, quieto); if (est.nubesYa) primera = true; if (est.fuera) { vuela(dt, T, quieto); return; } /* fuera = se está explorando la ciudad: la ventana no se dibuja */ nubes(dt, primera ? trozos : prisa > 0 ? 3 : 1); if (!quieto || !est.traf) { trafico(quieto ? 5e4 : Date.now()); est.traf = true; } vuela(dt, T, quieto);
    },
    mide(w, h, ppg, suaves) { bordes = suaves; rt.setSize(w, h); tam.set(w, h); u.tam.value.copy(tam); u.lod.value = max(0, Math.log2(tC.userData.ancho / (L1 - L0) / ppg)); },
    /** Dibuja lo de fuera tal como lo ve esta cámara (solo cuenta hacia dónde mira), de 2 m a 10 km. */
    pinta(cam) { rot.extractRotation(cam.matrixWorld).invert(); pr.copy(cam.projectionMatrix); pr.elements[10] = -1.0004; pr.elements[14] = -4.0008; vr.multiplyMatrices(pr, rot); u.vr.value.copy(vr); avion.lejos(vr); u.inv.value.copy(vr).invert(); const lz = rev.est.pintado > .004 ? rev.cuadro.lienzo(rt.width, rt.height) : rt; const n = rev.est.activo ? bordes : 2; if (rt.samples !== n) { rt.dispose(); rt.samples = n; } /* a coches y aviones les bastan dos muestras; a los rascacielos y globos, no */ const f = rev.malla || mFuera; if (f !== puesto) { if (puesto) esc.remove(puesto); esc.add(puesto = f); } R.setRenderTarget(lz); R.clear(); R.render(esc, camN); if (lz !== rt) rev.cuadro.pinta(lz, rt); },
  };
}
