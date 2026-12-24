// Las transformaciones de la Barcelona de la ventana: lo que hace la IA cuando se le pide algo.
// Trabajan sobre la distancia y la orientación reales de cada punto (capas_ia.py), así que el agua sube entre los edificios, los globos pasan por detrás
// de la Sagrada Família y los bloques se construyen donde está cada fachada. Se compila solo lo que se usa, y nada de esto se descarga hasta que se abre el panel.
import * as THREE from 'three';
import { creaObjetos } from './objetos_ia.js';

/** En el dibujo de la ciudad (las demás son objetos o pintura). El orden es el de las listas eA y eB. */
export const EN_CIUDAD = ['agua', 'selva', 'gaudi', 'nevada', 'futuro', 'bloques', 'arena', 'flor', 'otono', 'arcoiris'];
export const OBJETOS = ['futuro', 'ovni', 'globos'], EFECTOS = [...EN_CIUDAD, 'ovni', 'globos', 'cuadro'];
const { min, max, exp } = Math, tope = (v, a = 0, b = 1) => min(b, max(a, v)), muelle = (v, o, k, dt) => v + (o - v) * (1 - exp(-k * dt));
const NIVEL = { agua: [2, 67], arena: [20, 79] }; // metros sobre el mar: seco y del todo

export const relieveGLSL = (datos) => /* glsl */`
  uniform highp sampler2D tR; const float OJO_M = ${datos.ojo.toFixed(2)}, OCT = ${Math.log2(datos.lejos / datos.cerca).toFixed(5)};
  float relP(ivec2 p) { vec2 e = texelFetch(tR, clamp(p, ivec2(0), textureSize(tR, 0) - 1), 0).rg * 255.; return (e.g * 16. + e.r) / 4095.; }
  float rel(vec2 q) { return relP(ivec2(q * vec2(textureSize(tR, 0)))); }
  float metros(float l) { return l > .9995 ? 1e6 : ${datos.cerca.toFixed(1)} * exp2(l * OCT); }
  vec2 donde(vec3 P) { return coord(degrees(atan(P.x, P.y)), degrees(asin(clamp(P.z / length(P), -1., 1.)))); }
`;

const COMUN = /* glsl */`
  uniform sampler2D tF; uniform float eA[${EN_CIUDAD.length}], eB[${EN_CIUDAD.length}], frente, nivelA, nivelS, nave; uniform vec3 naveP, color;
  float relS(vec2 q) { // la distancia va en escalones: se alisa con los vecinos de la misma superficie
    vec2 g = q * vec2(textureSize(tR, 0)); ivec2 i = ivec2(g); float c = relP(i), s = 0., w = 0.; if (c > .9995) return c;
    for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { ivec2 j = i + ivec2(x, y); float l = relP(j); vec2 e = g - vec2(j) - .5; float k = step(abs(l - c), .004) * exp(-dot(e, e) * .8); s += l * k; w += k; } return s / max(w, 1e-4);
  }
  float lum3(vec3 c) { return dot(c, vec3(.2126, .7152, .0722)); }
  float az1(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  vec2 az2(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
  vec4 ru(vec3 p, float l) { return textureLod(ruido, p, l); }
  vec3 cieloEn(vec3 R) { float lo = degrees(atan(R.x, R.y)), la = clamp(degrees(asin(clamp(R.z, 0., 1.))), .3, 44.); lo = clamp(lo, -58., 38.); vec3 s = mix(limpio(lo, la), gris, tapa); if (la < 15. && lo > -46. && lo < 26.) { vec4 n = nube(lo, la); s = s * (1. - n.a) + n.rgb; } return s; }
  // la ciudad tal como la da el render, con la luz de ahora
  vec3 lucida(vec2 q, float l, float so) { return textureLod(tC, q, l).rgb * EC * amb + textureLod(tS, q, l).rgb * solC * so; }
  // lo que refleja el agua: se sigue el rayo por el relieve y, si no da en nada, el cielo
  vec3 refleja(vec3 P, vec3 R, float s, float so) {
    float st = max(1.2, s * .008); vec3 q = P;
    for (int i = 0; i < 30; i++) { q += R * st; float L = length(q); vec2 c = donde(q); if (c.y > .994) break; float z = metros(rel(c)); if (z < L && L - z < st * 1.5 + 5.) { float k = exp(-beta * z * .001); return mix(bruma(degrees(atan(q.x, q.y))), lucida(c, lod + 1., so), k); } st *= 1.19; }
    return cieloEn(R);
  }
`;

// una pieza por transformación. pre = funciones; sup = cambia el material de la superficie (alb, N, nuevo, espejo, emite); plano = agua o arena que se pone delante; fin = encima de todo
const PIEZA = {
  selva: { pre: /* glsl */`
    float hoja(vec3 p, float d, out float claro) { float l = log2(max(d * .00045 * 64. / 9., 1.)); vec4 a = ru(p / 61., 0.), b = ru(p / 17., max(l - .9, 0.)), c = ru(p / 5.3, l + .8); claro = c.g * .55 + b.b * .45; return a.r * .55 + b.g * .30 + c.g * .22 - .08; }`,
    sup: /* glsl */`{ float k = E(1); if (k > .002 && cie < .5) {
      vec3 p = vec3(P.xy, P.z * .42 + 7.); float cl, h = hoja(p, d, cl), piso = smoothstep(120., -10., P.z + OJO_M), sube = N.z > .5 ? .30 : .10 + .26 * piso; float cub = smoothstep(.46, .59, h + sube * k + arb * .6 - m.b * .05 + (k - 1.) * .9);
      float e = 1.6 + d * .0016, c2, hx = hoja(p + vec3(e, 0., 0.), d, c2), hy = hoja(p + vec3(0., 0., e * .42), d, c2); vec3 n = normalize(N + vec3((h - hx) * 5., -.25, (h - hy) * 6. + .35));
      vec3 v = mix(vec3(.020, .040, .010), vec3(.120, .185, .035), smoothstep(.28, .92, cl)); v = mix(v, vec3(.20, .20, .045), smoothstep(.55, .9, ru(P / 140., 0.).g) * .55); v = mix(v, vec3(.055, .11, .05), smoothstep(.5, .8, ru(P.yzx / 90., 0.).b) * .6);
      alb = mix(alb, v * (.55 + .75 * smoothstep(.15, .8, cl)), cub); N = normalize(mix(N, n, cub)); nuevo = max(nuevo, cub); mate = max(mate, cub);
    } }` },
  gaudi: { pre: /* glsl */`
    // trencadís: pedazos de cerámica con junta, cada uno un poco torcido
    vec4 pedazo(vec2 u) { vec2 i = floor(u), f = u - i; float a = 9., b = 9.; vec2 id = i; for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { vec2 g = vec2(x, y), o = az2(i + g) * .86 + .07; float e = dot(g + o - f, g + o - f); if (e < a) { b = a; a = e; id = i + g; } else b = min(b, e); } return vec4(id, sqrt(b) - sqrt(a), sqrt(a)); }
    vec3 esmalte(float t, float z) { // la paleta del Park Güell
      vec3 azul = mix(vec3(.02, .09, .36), vec3(.10, .42, .62), z), verde = mix(vec3(.03, .22, .12), vec3(.30, .50, .10), z), oro = mix(vec3(.72, .38, .03), vec3(.86, .66, .12), z), rojo = mix(vec3(.50, .05, .03), vec3(.80, .26, .06), z), blanco = mix(vec3(.72, .70, .64), vec3(.86, .85, .80), z), turq = mix(vec3(.02, .30, .34), vec3(.22, .62, .58), z);
      return t < .18 ? azul : t < .34 ? turq : t < .50 ? oro : t < .62 ? verde : t < .76 ? rojo : blanco; }
    vec3 ceramica(vec3 P, vec3 N, float d, out vec3 nn, out float junta) {
      vec2 tan2 = normalize(vec2(-N.y, N.x) + 1e-4), u = N.z > .55 ? P.xy : vec2(dot(P.xy, tan2), P.z); float e = log2(max(d * .0034, .42)), e0 = floor(e), fe = smoothstep(.55, 1., e - e0);
      vec3 c = vec3(0.); nn = vec3(0.); junta = 0.; float zona = az1(floor((P.xy + 9. * ru(vec3(P.xy / 90., .3), 0.).rg) / 31.)), onda = sin(P.z * .30 + 5. * ru(vec3(P.xy / 130., .8), 0.).r + (N.z > .55 ? length(P.xy) * .11 : 0.));
      for (int k = 0; k < 2; k++) { float w = k == 0 ? 1. - fe : fe; if (w < .01) continue; float s = exp2(e0 + float(k)); vec4 t = pedazo(u / s); float h = az1(t.xy + 3.), g = az1(t.xy + 17.), fam = zona * 5.;
        float A = fam < 1. ? .10 : fam < 2. ? .42 : fam < 3. ? .26 : fam < 4. ? .69 : .90, Bz = fam < 1. ? .90 : fam < 2. ? .69 : fam < 3. ? .56 : fam < 4. ? .42 : .26, to = h < .14 ? az1(t.xy + 29.) : h < .30 ? .90 : onda + (g - .5) * .5 > .1 ? A : Bz; vec3 q = esmalte(to, g); float j = smoothstep(.02, .12, t.z); c += w * mix(vec3(.46, .43, .38), q, j); junta += w * (1. - j); vec2 r = az2(t.xy + 41.) - .5; nn += w * (N.z > .55 ? vec3(r, 0.) : vec3(tan2 * r.x, r.y)); }
      return c; }`,
    sup: /* glsl */`{ float k = E(2); if (k > .002 && cie < .5) { vec3 nn; float j; vec3 c = ceramica(P, N, d, nn, j); float cub = k * (1. - m.b) * (1. - ag), vent = smoothstep(.025, .07, lum3(alb)); c *= mix(.22, 1., max(vent, step(.55, N.z)));
      if (arb > .3) { c = mix(alb * vec3(1.1, 1.5, .7), c * .55, .25); j = 1.; } c = mix(c, vec3(.60, .57, .50) * mix(.6, 1.2, az1(floor(P.xy * .5))), m.b * k); alb = mix(alb, c, max(cub, m.b * k * .7)); N = normalize(N + nn * .34 * cub); nuevo = max(nuevo, cub); espejo = mix(espejo, .075 * (1. - j), cub); } }` },
  nevada: { sup: /* glsl */`{ float k = E(3); if (k > .002 && cie < .5) { float l = log2(max(d * .0005 * 64. / 14., 1.)); vec4 n = ru(vec3(P.xy / 14., P.z / 9.), l); float cub = smoothstep(.42, .72, N.z * .92 + (n.g - .5) * .55 + arb * .28 + (k - 1.) * .8) * (1. - m.b * .35);
      cub = max(cub, k * .16 * smoothstep(.45, .8, n.b)); alb = mix(alb, vec3(.80, .84, .90) * (.90 + .14 * n.a), cub); nuevo = max(nuevo, cub); if (cub > .3) N = normalize(mix(N, normalize(vec3(n.g - .5, n.b - .7, 1.3)), .7 * cub)); } }` },
  futuro: { pre: /* glsl */`
    float bordeN(vec2 q, vec3 N, float l) { vec2 e = vec2(.7) / vec2(textureSize(tF, 0)); float b = 0.; for (int i = 0; i < 4; i++) { vec2 o = vec2(i == 0 ? 1. : i == 1 ? -1. : 0., i == 2 ? 1. : i == 3 ? -1. : 0.) * e; vec2 a = textureLod(tF, q + o, 0.).rg * 2. - 1.; float z = rel(q + o); b = max(b, max(length(a - N.xz), step(.006, z - l))); } return b; }`,
    sup: /* glsl */`{ float k = E(4); if (k > .002 && cie < .5 && ag < .5) {
      vec2 tan2 = normalize(vec2(-N.y, N.x) + 1e-4); float u = dot(P.xy, tan2), z = P.z + OJO_M, ed = (1. - arb) * (1. - m.b), fino = smoothstep(1500., 500., d), bl = az1(floor(P.xy / 46.)); vec3 c, em = vec3(0.), tono = bl < .55 ? vec3(.10, .75, 1.) : bl < .8 ? vec3(1., .52, .12) : vec3(.62, .35, 1.);
      if (N.z > .55) { vec2 g = P.xy / 3.1, f = abs(fract(g) - .5); float pl = smoothstep(.47, .43, max(f.x, f.y)), tipo = az1(floor(P.xy / 17.) + 4.); c = tipo < .36 ? mix(vec3(.30, .33, .36), vec3(.012, .022, .060), pl) : tipo < .66 ? mix(vec3(.05, .11, .03), vec3(.13, .22, .05), ru(P / 9., 1.).g) : vec3(.66, .69, .73); espejo = max(espejo, tipo < .36 ? .10 * pl * ed : 0.); }
      else { float piso = z / 3.5, f = fract(piso), li = smoothstep(.0, .06, f) * smoothstep(.34, .28, f), co = smoothstep(.46, .42, abs(fract(u / 2.6) - .5)); c = mix(vec3(.022, .040, .055), vec3(.70, .74, .79), clamp(li + (1. - co) * .8 * fino, 0., 1.)); espejo = max(espejo, .11 * (1. - li) * ed);
        em = tono * step(mod(floor(piso), 5. + floor(bl * 4.)), .5) * smoothstep(.40, .46, f) * smoothstep(.62, .56, f) * 1.5; }
      float bo = smoothstep(.6, 1.1, bordeN(q, N, L)) * ed * smoothstep(900., 200., d) * step(.55, az1(floor(P.xy / 46.) + 2.)); em += tono * bo * .55; em += m.b * vec3(.1, .75, 1.) * (smoothstep(.93, .99, fract(P.x * .16)) + .6 * smoothstep(.90, 1., fract((P.y - t * 30.) / 44.))) * .9;
      alb = mix(alb, c, k * ed); alb = mix(alb, vec3(.03, .035, .045), k * m.b); nuevo = max(nuevo, k * max(ed, m.b)); espejo = max(espejo, .05 * m.b * k); emite += em * k; } }` },
  flor: { sup: /* glsl */`{ float k = E(7) * smoothstep(.12, .5, arb); if (k > .002) { float l = log2(max(d * .0005 * 64. / 6., 1.)); float n = ru(P / 6., l).g, r = ru(vec3(P.xy / 75., .2), 0.).r; vec3 c = mix(vec3(.62, .17, .30), vec3(.92, .60, .70), smoothstep(.2, .8, n)); c = mix(c, vec3(.88, .82, .84), smoothstep(.55, .75, r)); alb = mix(alb, c * (.62 + .55 * n), k); mate = max(mate, k); nuevo = max(nuevo, k); } }` },
  otono: { sup: /* glsl */`{ float k = E(8) * smoothstep(.12, .5, arb); if (k > .002) { float l = log2(max(d * .0005 * 64. / 6., 1.)); float n = ru(P / 6., l).g, r = ru(vec3(P.xy / 38., .6), 0.).r; vec3 c = mix(vec3(.42, .06, .015), vec3(.72, .24, .02), smoothstep(.35, .6, r)); c = mix(c, vec3(.80, .50, .05), smoothstep(.58, .8, r)); alb = mix(alb, c * (.5 + .7 * n), k); mate = max(mate, k); nuevo = max(nuevo, k); } }` },
  agua: { pre: /* glsl */`
    vec2 olas(vec2 p, float s) { // pendiente de las olas: tres tamaños que se mueven a su aire; de lejos se alisan
      vec2 g = vec2(0.); float a = .62; for (int i = 0; i < 3; i++) { float e = i == 0 ? 74. : i == 1 ? 23. : 7.; float l = log2(max(s * .0006 * 64. / e * 2., 1.)); vec2 d = i == 0 ? vec2(.5, .86) : i == 1 ? vec2(-.7, .5) : vec2(.9, -.3); vec3 q = vec3(p / e + d * t * (.022 + .018 * float(i)), .13 + float(i) * .29 + t * .010); float h = .012; float c = ru(q, l).g; g += a * vec2(ru(q + vec3(h, 0., 0.), l).g - c, ru(q + vec3(0., h, 0.), l).g - c) / h * .030; a *= .72; }
      return g / (1. + s * .0011); }
    vec3 aguaC(vec3 D, float s, vec3 fondo, float hd, float so) {
      vec3 P = D * s; vec2 g = olas(P.xy, s) * (.8 + .12 * viento); vec3 n = normalize(vec3(-g, 1.)), R = reflect(D, n); R.z = abs(R.z) + .003; R = normalize(R); float F = .92 * (.02 + .98 * pow(1. - max(dot(-D, n), .0), 5.));
      vec3 rf = refleja(P, R, s, so) * (1. - .34 * tapa); float pr = max(hd - s, 0.); vec3 tr = exp(-pr * vec3(.34, .115, .10)), cu = vec3(.010, .052, .056) * (amb * 1.5 + solC * .55 * so * max(solD.z, .1)); vec3 c = cu * (1. - tr) + fondo * tr * vec3(.80, .94, .92); c = mix(c, rf, F);
      vec3 hh = normalize(solD - D); float nh = max(dot(n, hh), 0.); c += solC * so * (1. - tapa) * (pow(nh, 260.) * 5.5 + pow(nh, 40.) * .10);
      float hv = pr * -D.z, es = smoothstep(1.5, .0, hv + 1.6 * ru(vec3(P.xy / 7., t * .03), log2(max(s * .004, 1.))).g) * smoothstep(1600., 300., s); return mix(c, vec3(.80, .86, .88) * (amb + solC * so * .5), es * .75); }`,
    plano: /* glsl */`if (nivelA > .5) { float a = max(-lat, .372), s = min((OJO_M - nivelA) / sin(radians(a)), 42000.); if (lat < -.3 && s < d) { float kk = exp(-beta * s * .001); vec3 D2 = normalize(vec3(D.xy, -sin(radians(a)))); c = aguaC(D2, s, c0, min(d, 9e4), sombra(s * D.xy / 1000.) * sombraNave(D * s)) * kk + hz * (1. - kk); cie = 0.; ag = 1.; d = s; } }` },
  arena: { pre: /* glsl */`
    float duna(vec2 p) { float a = ru(vec3(p / 900., .21), 0.).r, b = ru(vec3(p / vec2(260., 420.), .57), 0.).r; return (a - .5) * 26. + (1. - abs(b * 2. - 1.)) * 15. - 10.; }`,
    plano: /* glsl */`if (nivelS > 21. && lat < -.2) { float s = (OJO_M - nivelS) / -D.z; for (int i = 0; i < 5; i++) s = mix(s, (OJO_M - nivelS - duna(D.xy * s)) / -D.z, .72); s = min(s, 42000.);
      if (s < d && s > 0.) { vec2 p = D.xy * s; float e = 3. + s * .004, h = duna(p), l = log2(max(s * .0006 * 64. / 5., 1.)), rz = ru(vec3(p / vec2(9., 3.2) + ru(vec3(p / 60., .4), 0.).rg * 1.4, .3), l).g; vec3 n = normalize(vec3(h - duna(p + vec2(e, 0.)), h - duna(p + vec2(0., e)), e) + vec3(0., (rz - .5) * .9 / (1. + s * .002), 0.));
        vec3 as = mix(vec3(.46, .20, .085), vec3(.62, .33, .15), rz * .6 + .4 * ru(vec3(p / 200., .9), 0.).g); float so = sombra(p / 1000.) * sombraNave(D * s), ap = smoothstep(9., 0., (d - s) * -D.z); vec3 x = as * (amb * (1. - .45 * ap) + solC * so * max(dot(n, solD), 0.) * 1.25); float kk = exp(-beta * s * .001); c = x * kk + hz * (1. - kk); cie = 0.; ag = 0.; d = s; } }`,
    sup: /* glsl */`{ float k = E(6); if (k > .002 && cie < .5) { float n = ru(P / 23., 1.).g; float cub = k * smoothstep(.35, .8, N.z + n * .35); alb = mix(alb * mix(vec3(1.), vec3(1.10, .74, .50), k), vec3(.55, .28, .12) * (.8 + .4 * n), cub * .85); nuevo = max(nuevo, cub * .8); } }`,
    fin: /* glsl */`{ float k = E(6); if (k > .002) { vec3 po = vec3(.92, .47, .20) * lum3(amb + solC * .30) * 1.15; float a = cie > .5 ? mix(.93, .60, smoothstep(0., 13., lat)) : 1. - exp(-min(d, 5e4) * .00042); vec3 g = vec3(lum3(c)); c = mix(c, mix(g * vec3(1.35, .82, .50), c * vec3(1.2, .82, .55), .5), k * .55); c = mix(c, po * (1. + .25 * ru(vec3(lon / 40. + t * .004, lat / 14., .2), 0.).r), k * a * .82); } }` },
  arcoiris: { fin: /* glsl */`{ float k = E(9); if (k > .002) { vec2 q2 = vec2((lon + 3.) * cos(radians(lat)), lat + 25.); float r = length(q2), x = (r - 33.8) / 2.1, y = (41.2 - r) / 2.9; vec3 e = vec3(0.); for (int i = 0; i < 2; i++) { float f = i == 0 ? x : y; if (f > -.2 && f < 1.2) { vec3 g = exp(-pow(abs(vec3(f) - vec3(.80, .50, .22)) / vec3(.19, .17, .16), vec3(2.))) + vec3(.34, 0., 0.) * exp(-pow(abs(f - .03) / .10, 2.)); e += g * (i == 0 ? 1. : .30); } }
      float lejos = cie > .5 ? 1. : 1. - exp(-d * .00030); c += k * e * lejos * (hz * .62 + solC * .02) * smoothstep(-3., 2.5, lat); if (r < 33.8) c += k * lejos * hz * .035; } }` },
  bloques: { pre: /* glsl */`
    const float CB = 4.; const vec3 MU = vec3(0., 0., ALTO_OJO); // lado de cada cubo, en metros
    // recorre la cuadrícula de cubos hasta dar con uno que tenga ciudad dentro
    bool cubo(vec3 D, vec2 q, float d, out vec3 cel, out vec3 nor, out float tt) {
      float an = clamp(CB * 1.1 / min(d, 4e4), .0004, .05), dm = d; vec2 e = vec2(degrees(an)) / vec2(MARCO_X, MARCO_Y); for (int i = 0; i < 8; i++) { float a = float(i) * .7854; dm = min(dm, metros(rel(q + e * vec2(cos(a), sin(a))))); }
      if (dm > 2.2e4) return false; float a = max(dm - CB * 2.2, 1.), b = max(d - CB * 2.2, 1.); vec3 sg = sign(D), iv = 1. / max(abs(D), 1e-5), o = D * a + MU, k = floor(o / CB), s = (sg * (k - o / CB + .5) + .5) * CB * iv, eje = vec3(0., 1., 0.); float t0 = a; bool dos = b < 1.9e4 && b - a > CB * 10.;
      for (int i = 0; i < 48; i++) {
        vec3 C = (k + .5) * CB - MU; float f = length(C) - metros(rel(donde(C))); if (f > -CB * .42 && f < CB * 2.1) { cel = k; nor = -eje * sg; tt = t0; return true; }
        eje = step(s, min(s.yzx, s.zxy)); eje.y *= 1. - eje.x; eje.z *= (1. - eje.x) * (1. - eje.y); t0 = a + dot(eje, s); s += eje * CB * iv; k += eje * sg;
        if (dos && (i == 20 || t0 > dm + CB * 8.)) { dos = false; if (t0 < b) { a = b; o = D * a + MU; k = floor(o / CB); s = (sg * (k - o / CB + .5) + .5) * CB * iv; t0 = a; } }
      }
      vec3 q3 = D * d + MU + D * CB * .3; cel = floor(q3 / CB); nor = vec3(0., 0., 1.); tt = d; return d < 2.2e4; }` },
};

const cuerpo = (que, datos) => {
  const hay = (k) => que.includes(k), [L0, L1, B0, B1] = datos.marco, pz = que.map((k) => PIEZA[k]), sups = ['nevada', 'gaudi', 'futuro', 'arena', 'selva', 'flor', 'otono'].filter(hay).map((k) => PIEZA[k].sup || '').join('\n');
  return `const vec3 EC = vec3(${datos.escala.cielo.toFixed(4)});\n#define E(i) mix(eA[i], eB[i], on)\n` + relieveGLSL(datos) + COMUN + /* glsl */`
    float sombraNave(vec3 P) { if (nave < .01) return 1.; vec3 q = P + solD * ((naveP.z - P.z) / solD.z); return 1. - nave * .80 * (1. - tapa) * smoothstep(1.06, .92, length(q.xy - naveP.xy) / 640.); }
  ` + pz.map((p) => p.pre || '').join('\n').replace('MARCO_X', (L1 - L0).toFixed(1)).replace('MARCO_Y', (B1 - B0).toFixed(1)).replace('ALTO_OJO', datos.ojo.toFixed(2)) + /* glsl */`
    void main() {
      vec4 r = inv * vec4(v * 2. - 1., 1., 1.); vec3 D = normalize(r.xyz / r.w); float lon = degrees(atan(D.x, D.y)), lat = degrees(asin(D.z)); vec2 q = coord(lon, lat);
      float L = lat > ${(B1 - .05).toFixed(2)} ? 1. : relS(q), lo = lod, d = metros(L);
      // la onda con la que la IA rehace la ciudad: sale de la ventana y llega al horizonte
      float Lf = (L > .9995 ? 1. + max(lat, 0.) * .022 : L) - (ru(vec3(lon * .13, lat * .13, .5), 0.).r - .5) * .03, cerca = frente - Lf, on = smoothstep(.0, .012, cerca);
      vec3 N = vec3(0., -1., 0.); float arb = 0., cubos = 0.; vec3 cara = vec3(1.);
      ${hay('bloques') ? /* glsl */`if (E(5) > .5) { vec3 cel, nb; float tt; if (lat < ${(B1 - .3).toFixed(1)} && cubo(D, q, d, cel, nb, tt)) {
          vec3 C = (cel + .5) * CB - MU, h = (D * tt + MU) / CB; cubos = 1.; vec2 f = abs(nb.x) > .5 ? h.yz : abs(nb.y) > .5 ? h.xz : h.xy; f = fract(f); float px = CB / (tt * ${(Math.PI / 180 * (L1 - L0)).toFixed(4)} / float(textureSize(tC, 0).x)); lo = clamp(log2(px) - 1.3, lod, 5.);
          float gr = az1(floor(f * 8.) + cel.xy * 3.1 + cel.z * 7.7 + nb.xy * 5.), de = smoothstep(26., 60., px); vec2 bo = min(f, 1. - f); cara = vec3(nb.z > .5 ? 1.16 : abs(nb.x) > .5 ? 1.02 : .82) * mix(1., .74 + .50 * gr, de * .85 + .15) * mix(1., mix(.62, 1., smoothstep(.0, .07, min(bo.x, bo.y))), smoothstep(5., 26., px));
          q = donde(C); d = tt; L = log2(tt / ${datos.cerca.toFixed(1)}) / OCT; } else { vec2 g = vec2(1.25), z = floor(vec2(lon, lat) / g) * g + g * .5; if (lat > 0.) { lon = z.x; lat = max(z.y, .3); } } }` : ''}
      vec3 m = textureLod(tM, q, cubos > .5 ? min(lo, 2.) : lod).rgb; float cie = cubos > .5 ? 0. : lat > ${(B1 - .05).toFixed(2)} ? 1. : clamp((m.r - .02) / .96, 0., 1.), ag = min(clamp((m.g - .02) / .96, 0., 1.), 1. - cie); if (cie < .5 && L > .9995) d = lejania(q, lod);
      vec3 c = vec3(0.), hz = bruma(lon), P = D * min(d, 6e4);
      if (cie < 1.) {
        vec4 f = textureLod(tF, q, 0.); N = vec3(f.r * 2. - 1., 0., f.g * 2. - 1.); N.y = -sqrt(max(0., 1. - dot(N.xz, N.xz))); N = normalize(N); arb = f.b;
        vec3 al = textureLod(tC, q, lo).rgb * EC, sl = textureLod(tS, q, lo).rgb; float so = sombra(P.xy / 1000.) * sombraNave(P), ao = clamp(lum3(al) / .20, .30, 1.), vis = clamp(lum3(sl) / max(lum3(al) * max(dot(N, solD), .10), 1e-3) * .95, 0., 1.); if (arb > .3) { ao = clamp(lum3(al) / .07, .35, 1.); vis = clamp(lum3(sl) / max(lum3(al) * .45, 1e-3), 0., 1.); }
        vec3 alb = al, emite = vec3(0.); float nuevo = 0., espejo = 0., mate = 0.;
        ${sups}
        { vec3 r2 = clamp(alb / max(al, 1e-3), 0., 6.); float cs = max(dot(N, solD), 0.); cs = mix(cs, .5 * cs + .22, mate); al = mix(al * mix(r2, vec3(1.), nuevo), alb * ao, nuevo); sl = mix(sl * r2, alb * vis * cs, nuevo); } // material nuevo, con la luz y las sombras del render
        c = (al * amb + sl * solC * so) * cara; c *= mix(1., .74, mojado); c += vec3(.8, .87, 1.) * al * rayoK * .22;
        if (m.b > .01 && mojado > 0.) c += m.b * mojado * .10 * mix(limpio(lon, 20.), gris, tapa);
        if (espejo > .002) { vec3 R = reflect(D, N); R.z = abs(R.z) + .02; R = normalize(R); float fr = espejo + (1. - espejo) * pow(1. - max(dot(-D, N), 0.), 5.) * min(espejo * 9., 1.); c = mix(c, cieloEn(R) * mix(.45, 1., ao), clamp(fr, 0., .85)); c += solC * so * vis * pow(max(dot(R, solD), 0.), 90.) * 50. * espejo; }
        c += emite * lum3(amb + solC * .2);
        vec3 c0 = c; float k = exp(-beta * d * .001); c = c * k + hz * (1. - k) * (1. - cie - ag);
        if (ag > 0.) { float a = max(-lat, .372), s = min(OJO_M / sin(radians(a)), 42000.), kk = exp(-beta * s * .001); c += ag * (mar(lon, lat, s) * kk + hz * (1. - kk)) * cara; }
        ${hay('agua') ? PIEZA.agua.plano : ''}
        ${hay('arena') ? PIEZA.arena.plano : ''}
      }
      if (cie > 0.) c += cie * boveda(lon, lat);
      ${pz.map((p) => p.fin || '').join('\n')}
      // el borde de la onda: una retícula sobre lo que está rehaciendo
      if (frente < 1.7) { float b = exp(-abs(cerca) * 90.), tr = smoothstep(-.10, 0., cerca) * smoothstep(.13, .0, cerca); if (tr > .01) { float ra = 0.; if (L < .9995) { float es = exp2(floor(log2(max(d * .012, 1.)))); vec3 g = abs(fract(P / es) - .5) * 2., li = smoothstep(vec3(.97 - d * .0038 / es), vec3(1.), g) * step(abs(N), vec3(.8)); ra = max(li.x, max(li.y, li.z)); } c += color * lum3(amb + solC * .25) * (b * 1.7 + ra * tr * 1.1 + tr * .10); } }
      if (copoC.a > .01) { copo = copoC.rgb; copoSol = 0.; } c = cae(c, lon, lat, hz, max(nieve, copoC.a));
      o = vec4(max(c * X, 0.), 1.);
    }`;
};

export function creaRevolucion({ R, u, pase, trae, baja, carpeta, datos, camO, calidad, NUBES_GLSL, CIELO_GLSL, LUZ_GLSL, FUERA_GLSL, CABEZA }) {
  const n = EN_CIUDAD.length, uI = { ...u, tR: { value: null }, tF: { value: null }, eA: { value: new Array(n).fill(0) }, eB: { value: new Array(n).fill(0) }, frente: { value: 9 }, nivelA: { value: 0 }, nivelS: { value: 0 }, nave: { value: 0 }, naveP: { value: new THREE.Vector3() }, color: { value: new THREE.Vector3(1, .72, .34) }, copoC: { value: new THREE.Vector4() } };
  const est = { quiere: {}, activo: false, onda: false, matiz: [1, 1, 1], coches: 1, cantidad: Object.fromEntries(EFECTOS.map((k) => [k, 0])), pintado: 0 };
  let lista = null, obj = null, puesto = null, siguiente = null, T = 0; const hechos = new Map(), am = est.cantidad;

  /** Trae el relieve y los objetos. Se llama al abrir el panel. */
  function prepara() {
    return lista ||= Promise.all([
      baja(carpeta + 'relieve.webp', { colorSpaceConversion: 'none', premultiplyAlpha: 'none', imageOrientation: 'flipY' }).then((im) => { const t = new THREE.Texture(im); t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; R.initTexture(t); im.close(); uI.tR.value = t; }),
      trae('forma', false).then((t) => { uI.tF.value = t; }),
    ]).then(() => { obj = creaObjetos({ uI, datos, calidad, CABEZA, CIELO_GLSL, NUBES_GLSL, LUZ_GLSL }); }).catch((e) => { lista = null; throw e; });
  }
  async function material(ks) { // compila en segundo plano la combinación que haga falta
    ks = EN_CIUDAD.filter((k) => ks.includes(k)); const c = ks.join('+') || 'nada'; let m = hechos.get(c); if (m) return m;
    m = pase(CIELO_GLSL + NUBES_GLSL + LUZ_GLSL + FUERA_GLSL + 'uniform vec4 copoC;\n' + cuerpo(ks, datos), uI); const e = new THREE.Scene(); e.add(m); await R.compileAsync(e, camO); hechos.set(c, m); return m;
  }
  /** Lleva la ciudad a un estado: { agua: .8, globos: 1 }. Vacío = la Barcelona real. La promesa se cumple cuando la onda sale de la ventana. */
  async function transforma(quiere, quieto) {
    quiere = Object.fromEntries(Object.entries(quiere).filter(([k, v]) => EFECTOS.includes(k) && v > .01)); siguiente = quiere; await prepara();
    const antes = EN_CIUDAD.filter((k, i) => max(uI.eB.value[i], am[k]) > .004), m = await material([...antes, ...Object.keys(quiere)]);
    if (OBJETOS.some((k) => quiere[k])) await obj.compila(R); if (quiere.cuadro) await cuadro.prepara(); if (siguiente !== quiere) return false; // entretanto se ha pedido otra cosa
    uI.eA.value = [...uI.eB.value]; uI.eB.value = EN_CIUDAD.map((k) => quiere[k] || 0); uI.frente.value = quieto ? 9 : .06; est.onda = !quieto; est.quiere = quiere; est.activo = true; puesto = m; T = 0; if (quieto) paso(99, 0, true); return true;
  }
  const rampa = (a, b, v) => { const q = tope((v - a) / (b - a)); return q * q * (3 - 2 * q); }, MATIZ = { selva: [.94, 1.05, .88], arena: [1.16, .92, .68], ovni: [.80, .86, .95], nevada: [1.02, 1.06, 1.12], agua: [.95, 1.02, 1.04], futuro: [.97, 1.02, 1.06] };
  function paso(dt, tt, quieto) {
    if (!est.activo) { est.cambia = false; return; } const Q = est.quiere; T += dt;
    if (est.onda) { uI.frente.value += dt * (.30 + .16 * uI.frente.value); if (uI.frente.value > 1.75) { est.onda = false; uI.frente.value = 9; } }
    for (const k of EFECTOS) { const v = Q[k] || 0, k1 = quieto ? 99 : k === 'agua' || k === 'arena' ? (v > am[k] ? .46 : 1.1) : k === 'cuadro' ? 1.5 : v > am[k] ? (T > .5 ? .75 : 0) : 1.6; am[k] = muelle(am[k], v, k1, dt); if (!v && am[k] < .004) am[k] = 0; }
    est.cambia = est.onda || EFECTOS.some((k) => Math.abs((Q[k] || 0) - am[k]) > .02);
    const niv = (k) => { const [a, b] = NIVEL[k], f = am[k]; return f ? a + (b - a) * f ** .55 : 0; }; uI.nivelA.value = niv('agua'); uI.nivelS.value = niv('arena');
    const M = [1, 1, 1]; for (const k in MATIZ) for (let i = 0; i < 3; i++) M[i] *= 1 + (MATIZ[k][i] - 1) * am[k]; est.matiz = M; est.coches = 1 - rampa(.05, .3, max(am.agua, am.arena, am.selva, am.bloques, am.futuro));
    const p = am.flor, h = am.otono; uI.copoC.value.set(...(p >= h ? [1.25, .72, .86] : [1.05, .42, .10]), max(p, h) * .22); if (obj) obj.paso(dt, tt, am, quieto); est.pintado = am.cuadro;
    if (!est.onda && !Object.keys(Q).length && EFECTOS.every((k) => !am[k])) { est.activo = false; uI.eA.value.fill(0); uI.eB.value.fill(0); }
  }

  /* ---------------------------------------------------------------- pintura: pinceladas que siguen las formas y los remolinos del cielo */
  const cuadro = (() => {
    const N = () => ({ value: null }), V = () => ({ value: new THREE.Vector2() }), G = { f: N(), e: V(), inv: u.inv, t: u.t, k: { value: 0 }, ten: N(), tam: u.tam }, GS = { f: N(), e: V() }, rtT = [0, 1].map(() => new THREE.WebGLRenderTarget(8, 8, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter })); let mT = null, mS = null, mP = null, rtF = null;
    return {
      async prepara() {
        if (mP) return;
        mT = pase(/* glsl */`uniform sampler2D f; uniform vec2 e; float L(vec2 p) { return log2(dot(texture(f, p).rgb, vec3(.3, .5, .2)) + .03); }
          void main() { float d = .5 * (L(v + e) - L(v - e)); vec2 g = vec2(L(v + e * vec2(1., 0.)) - L(v - e * vec2(1., 0.)) + d, L(v + e * vec2(0., 1.)) - L(v - e * vec2(0., 1.)) + d); o = vec4(g.x * g.x, g.y * g.y, g.x * g.y, 1.); }`, G);
        mS = pase(/* glsl */`uniform sampler2D f; uniform vec2 e; void main() { vec4 s = vec4(0.); float w = 0.; for (int y = -3; y < 4; y++) for (int x = -3; x < 4; x++) { float k = exp(-float(x * x + y * y) * .14); s += texture(f, v + e * vec2(x, y)) * k; w += k; } o = s / w; }`, GS);
        const p = pase(/* glsl */`uniform sampler2D f, ten; uniform vec2 tam; uniform float k, t; uniform mat4 inv;
          vec2 lonlat(vec2 v) { vec4 r = inv * vec4(v * 2. - 1., 1., 1.); vec3 D = normalize(r.xyz / r.w); return vec2(degrees(atan(D.x, D.y)), degrees(asin(D.z))); }
          float h(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); } float n2(vec2 p) { vec2 i = floor(p), g = p - i; g *= g * (3. - 2. * g); return mix(mix(h(i), h(i + vec2(1, 0)), g.x), mix(h(i + vec2(0, 1)), h(i + 1.), g.x), g.y); }
          vec2 remolino(vec2 p) { vec2 d = vec2(1., .18 * sin(p.x * .16 + t * .05)); vec3 C[5] = vec3[5](vec3(-25., 9.5, 5.), vec3(-1., 6.8, -4.2), vec3(9., 10.6, 4.6), vec3(20., 6.0, -3.8), vec3(-14., 12.4, -3.0)); for (int i = 0; i < 5; i++) { vec2 q = p - C[i].xy; d += C[i].z * vec2(-q.y, q.x) * exp(-dot(q, q) / 26.) * .55; } return normalize(d); }
          vec2 corre(vec2 u2, vec2 ll) { vec3 s = texture(ten, u2).rgb; float a = .5 * atan(2. * s.b, s.r - s.g + 1e-6) + 1.5708, fu = smoothstep(.0002, .008, s.r + s.g); vec2 g = vec2(cos(a), sin(a)), c = remolino(ll); if (ll.y < 0.) { float b = n2(ll * .9) * 2.2 - .4; c = vec2(cos(b), sin(b)); } if (dot(g, c) < 0.) g = -g; return normalize(mix(c, g, ll.y > 1. ? fu * .8 : fu) + 1e-5); }
          void main() {
            vec2 px = 1. / tam; float es = tam.y / 1000.; vec3 base = texture(f, v).rgb; vec2 l0 = lonlat(v); float gpp = abs(lonlat(v + vec2(px.x, 0.)).x - l0.x); vec3 s = vec3(0.); float w = 0., hz = 0.;
            for (int lado = -1; lado < 2; lado += 2) { vec2 p = v, l = l0, d0 = corre(v, l0) * float(lado); for (int i = 0; i < 11; i++) { float g = 1. - float(i) / 11.; if (i > 0 || lado > 0) { vec2 cel = floor(l * 6.) + .5; float a = n2(l * 13.); vec2 ji = (vec2(h(cel), h(cel + 7.)) - .5) * 9. * es * px; s += texture(f, p + ji).rgb * g; hz += a * g; w += g; } vec2 d1 = corre(p, l); if (dot(d1, d0) < 0.) d1 = -d1; d0 = d1; p += d1 * px * 2.7 * es; l += d1 * gpp * 2.7 * es; } }
            s /= w; hz /= w; float lu = dot(s, vec3(.2126, .7152, .0722)); vec3 c = max(vec3(lu) + (s - lu) * 1.9, 0.); float x = clamp(log2(lu + .02) * .22 + .75, 0., 1.); vec3 tinta = mix(vec3(.10, .22, .72), vec3(1.25, .98, .42), smoothstep(.25, .9, x)); float br = smoothstep(.34, .66, hz); if (l0.y > 0.) tinta = mix(tinta, mix(vec3(.06, .16, .62), vec3(1.0, 1.05, .78), br), .6); c = mix(c, lu * tinta * 1.25, l0.y > 0. ? .42 : .28); c *= .68 + .64 * br; vec3 te = texture(ten, v).rgb; c = mix(c, c * vec3(.20, .24, .42), smoothstep(.10, .9, te.r + te.g) * .55 * step(l0.y, 9.));
            c += c * clamp((dFdx(hz) - dFdy(hz)) * 9. / es, -.4, .6); o = vec4(mix(base, c, k), 1.);
          }`, G);
        const e = new THREE.Scene(); e.add(mT, mS, p); await R.compileAsync(e, camO); mP = p;
      },
      pinta(origen, destino) {
        const w = Math.ceil(origen.width / 4), h = Math.ceil(origen.height / 4); if (rtT[0].width !== w || rtT[0].height !== h) rtT.forEach((q) => q.setSize(w, h)); G.k.value = tope(est.pintado * 1.05);
        G.f.value = origen.texture; G.e.value.set(1 / w, 1 / h); R.setRenderTarget(rtT[0]); R.render(mT, camO); GS.f.value = rtT[0].texture; GS.e.value.set(1 / w, 1 / h); R.setRenderTarget(rtT[1]); R.render(mS, camO); G.ten.value = rtT[1].texture; R.setRenderTarget(destino); R.render(mP, camO);
      },
      lienzo(w, h) { if (!rtF) rtF = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 4 }); if (rtF.width !== w || rtF.height !== h) rtF.setSize(w, h); return rtF; },
    };
  })();

  return { est, uI, prepara, transforma, paso, cuadro, get obj() { return obj; }, get malla() { return est.activo ? puesto : null; }, get compilados() { return [...hechos.keys()]; } };
}
