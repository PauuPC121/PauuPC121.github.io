// Aviones de la ventana: un reactor de pasajeros sencillo, orientado con su rumbo real, con luces de posición y estela.
// Se dibujan en su dirección exacta; solo se agrandan un poco, porque a su tamaño real serían unos pocos píxeles.
const rad = Math.PI / 180;

function modelo() { // en unidades de largo del avión; morro hacia +y, ala derecha hacia +x
  const P = [], N = [], M = [], q = (a, b, c, d, m, lisa) => { const e = [c[0] - a[0], c[1] - a[1], c[2] - a[2]], f = [d[0] - b[0], d[1] - b[1], d[2] - b[2]], n = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], l = Math.hypot(...n) || 1, u = n.map((v) => v / l); [a, b, c, a, c, d].forEach((p, i) => { P.push(...p); N.push(...(lisa ? lisa[[0, 1, 2, 0, 2, 3][i]] : u)); M.push(m); }); };
  const tubo = (per, cx, cz, m, L = 14) => { for (let i = 0; i < per.length - 1; i++) for (let k = 0; k < L; k++) { const f = (j, a) => { const [y, r, dz = 0] = per[j]; return [cx + r * Math.cos(a), y, cz + dz + r * Math.sin(a)]; }, a = k / L * 6.2832, b = (k + 1) / L * 6.2832, n = (x) => [Math.cos(x), 0, Math.sin(x)]; q(f(i, a), f(i + 1, a), f(i + 1, b), f(i, b), m, [n(a), n(a), n(b), n(b)]); } };
  tubo([[.5, .002, -.008], [.487, .020, -.005], [.46, .036, -.002], [.42, .048], [.36, .052], [-.16, .052], [-.30, .043, .008], [-.42, .024, .020], [-.5, .006, .028]], 0, 0, 0);
  const ala = (s) => { const a = [s * .04, .13, -.030], b = [s * .50, -.115, .018], c = [s * .50, -.155, .018], d = [s * .16, -.075, -.018], e = [s * .04, -.085, -.030], g = .012, su = (p, k) => [p[0], p[1], p[2] + k]; q(su(a, g), su(b, .003), su(c, .003), su(d, .006), 1); q(su(a, g), su(d, .006), su(e, .006), su(a, g), 1); q(su(a, -g), su(b, -.003), su(c, -.003), su(d, -.006), 1); q(su(a, -g), su(d, -.006), su(e, -.006), su(a, -g), 1); q(b, c, [s * .512, -.168, .075], [s * .512, -.150, .075], 2);
    const h = (x, y, z) => [s * x, y, z]; q(h(.015, -.385, .035), h(.185, -.485, .050), h(.185, -.515, .050), h(.015, -.475, .035), 1); tubo([[.075, .024], [.07, .028], [.0, .028], [-.045, .018]], s * .165, -.062, 3, 10); q(h(.162, .03, -.036), h(.162, -.06, -.036), h(.162, -.06, -.016), h(.162, .03, -.016), 1); };
  ala(1); ala(-1); q([0, -.345, .045], [0, -.465, .215], [0, -.525, .215], [0, -.480, .045], 2);
  return { P, N, M };
}

export function creaAvion({ THREE, u, CABEZA, CIELO_GLSL, NUBES_GLSL, LUZ_GLSL, n }) {
  const { P, N, M } = modelo(), at = (a, k, v = false) => { const x = new THREE.InstancedBufferAttribute(new Float32Array(a * k), k); x.usage = THREE.DynamicDrawUsage; return x; };
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('mat', new THREE.Float32BufferAttribute(M, 1));
  const ax = at(n, 3), ay = at(n, 3), az = at(n, 3), pos = at(n, 4), dat = at(n, 3); g.setAttribute('ax', ax); g.setAttribute('ay', ay); g.setAttribute('az', az); g.setAttribute('pos', pos); g.setAttribute('dat', dat); g.instanceCount = 0;
  // lo que tapa a un avión: edificios y, si va por encima, las nubes
  const TAPA = 'float libre(vec3 D, float alt) { float lon = degrees(atan(D.x, D.y)), lat = degrees(asin(D.z)); float a = lat > 13.9 ? 1. : smoothstep(.35, .75, textureLod(tM, coord(lon, lat), lod).r); if (lat < 15.4 && alt > nub.y) a *= 1. - nube(lon, lat).a; return a; } float claro(float alt, float km) { float s = max(alt, .05) / max(km, .1); return exp(-min(beta, .5) * min(km, 1.1 / s * (1. - exp(-km * s / 1.1)))); }';
  const mezcla = { transparent: true, premultipliedAlpha: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor };
  const mat = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: u, ...mezcla, side: THREE.DoubleSide, depthTest: true, depthWrite: true,
    vertexShader: 'precision highp float; uniform mat4 vr; in vec3 position, normal, ax, ay, az, dat; in vec4 pos; in float mat; out vec3 w, nn, da; flat out float mt; void main(){ vec3 q = position * pos.w; w = pos.xyz + ax * q.x + ay * q.y + az * q.z; nn = ax * normal.x + ay * normal.y + az * normal.z; mt = mat; da = dat; gl_Position = vr * vec4(w, 1.); }',
    fragmentShader: CABEZA + CIELO_GLSL + NUBES_GLSL + LUZ_GLSL + TAPA + /* glsl */`uniform vec3 solN, ambN, sueloN; in vec3 w, nn, da; flat in float mt; out vec4 o;
      void main() { vec3 D = normalize(w), N = normalize(nn); if (dot(N, D) > 0.) N = -N; float a = da.x * libre(D, da.y) * claro(da.y, da.z); if (a < .003) discard;
        vec3 al = mt < .5 ? vec3(.80) : mt < 1.5 ? vec3(.62, .63, .64) : mt < 2.5 ? vec3(.62, .30, .16) : vec3(.55); vec3 c = al * (mix(sueloN, ambN, N.z * .5 + .5) * .95 + solN * max(dot(N, solD), 0.) * (da.y < nub.y ? 1. - tapa : 1.));
        vec3 R = reflect(D, N); c += solN * pow(max(dot(R, solD), 0.), 60.) * 1.4 * (1. - tapa); o = vec4(c * X * a, a); }` });
  const malla = new THREE.Mesh(g, mat); malla.frustumCulled = false; malla.renderOrder = 4;

  // luces: puntos que siempre miran a la cámara
  const NL = n * 5, gl = new THREE.InstancedBufferGeometry(); gl.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); const lp = at(NL, 4), lc = at(NL, 4); gl.setAttribute('lp', lp); gl.setAttribute('lc', lc); gl.instanceCount = 0;
  const luces = new THREE.Mesh(gl, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: u, transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
    vertexShader: 'precision highp float; uniform mat4 vr; uniform vec2 tam; in vec3 position; in vec4 lp, lc; out vec2 v; out vec4 c; out vec3 w; void main(){ v = position.xy; c = lc; w = lp.xyz; vec4 p = vr * vec4(lp.xyz, 1.); p.xy += position.xy * lp.w * p.w / tam * tam.y / 900.; gl_Position = p; }',
    fragmentShader: CABEZA + CIELO_GLSL + NUBES_GLSL + LUZ_GLSL + TAPA + 'in vec2 v; in vec4 c; in vec3 w; out vec4 o; void main(){ float r = length(v); if (r > 1.) discard; float f = exp(-r * r * 9.) + .06 * (1. - r); o = vec4(c.rgb * f * libre(normalize(w), c.a), 0.); }' })); luces.frustumCulled = false; luces.renderOrder = 5;

  // estelas: cinta por donde acaba de pasar, solo a gran altura
  const TR = 14, ge = new THREE.BufferGeometry(), ep = new THREE.BufferAttribute(new Float32Array(n * TR * 6 * 3), 3), ea = new THREE.BufferAttribute(new Float32Array(n * TR * 6 * 3), 3); ep.usage = ea.usage = THREE.DynamicDrawUsage; ge.setAttribute('position', ep); ge.setAttribute('da', ea);
  const estelas = new THREE.Mesh(ge, new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: u, ...mezcla, side: THREE.DoubleSide, depthTest: false, depthWrite: false,
    vertexShader: 'precision highp float; uniform mat4 vr; in vec3 position, da; out vec3 w, d; void main(){ w = position; d = da; gl_Position = vr * vec4(position, 1.); }',
    fragmentShader: CABEZA + CIELO_GLSL + NUBES_GLSL + LUZ_GLSL + TAPA + 'uniform vec3 solN, ambN; in vec3 w, d; out vec4 o; void main(){ vec3 D = normalize(w); float a = d.x * smoothstep(0., .02, d.y) * pow(max(0., 1. - d.y), 1.4) * (1. - smoothstep(.25, 1., abs(d.z))) * libre(D, 10.) * claro(10., length(w) * .5) * .75; o = vec4((solN * (hg(dot(D, solD), .6) * 2.2 + .16) + ambN) * X * a, a); }' })); estelas.frustumCulled = false; estelas.renderOrder = 3;

  const v = (x, y, z) => new THREE.Vector3(x, y, z), a = v(), b = v(), c = v(), p = v(), t = v();
  return {
    malla, luces, estelas, lejos() {},
    pon(lista, T) {
      let nl = 0, ne = 0; const RUMBO = 122, K = 100; ep.array.fill(0); ea.array.fill(0);
      lista.forEach((k, i) => {
        const d = k.dato, D = Math.hypot(...k.p), rb = (d.rumbo - RUMBO) * rad, sb = Math.atan2(d.sube, Math.max(d.vel, 40)); b.set(Math.sin(rb) * Math.cos(sb), Math.cos(rb) * Math.cos(sb), Math.sin(sb) + .035).normalize(); a.crossVectors(b, t.set(0, 0, 1)).normalize(); c.crossVectors(a, b);
        const real = 38 / D, ve = Math.max(real * 1.35, .0062 + 24 / D); p.set(...k.p).multiplyScalar(K / D); const esc = ve * K; // tamaño aparente mínimo: un tercio de grado
        ax.setXYZ(i, a.x, a.y, a.z); ay.setXYZ(i, b.x, b.y, b.z); az.setXYZ(i, c.x, c.y, c.z); pos.setXYZW(i, p.x, p.y, p.z, esc); dat.setXYZ(i, k.op, k.alt / 1000, D / 1000);
        const L = (x, y, z, r, col, f) => { if (f <= .001) return; t.copy(p).addScaledVector(a, x * esc).addScaledVector(b, y * esc).addScaledVector(c, z * esc); lp.setXYZW(nl, t.x, t.y, t.z, r); lc.setXYZW(nl, col[0] * f * k.op, col[1] * f * k.op, col[2] * f * k.op, k.alt / 1000); nl++; };
        const fz = (T * .95 + k.fase) % 1, des = (fz < .045 ? 1 : 0) + (fz > .12 && fz < .155 ? .8 : 0), hacia = Math.max(0, -(b.x * p.x + b.y * p.y + b.z * p.z) / K);
        L(0, -.5, .03, 18, [.9, .95, 1], des * .35); if (k.alt < 3600) L(0, .3, -.05, (10 + 22 * hacia ** 6) * Math.min(1.3, Math.max(.4, 7000 / D)), [1, .96, .88], hacia ** 3 * .9);
        if (k.alt > 8200) { const vx = Math.sin(rb) * d.vel, vy = Math.cos(rb) * d.vel; let q0 = null; for (let j = 0; j <= TR; j++) { const s = j / TR * 95, w = (24 + s * 5.5), P0 = [k.p[0] - vx * (s + .12), k.p[1] - vy * (s + .12), k.p[2]], dd = Math.hypot(...P0), up = w / 2, q = [P0.map((x, m) => (x + (m === 2 ? up : 0)) * K / dd), P0.map((x, m) => (x - (m === 2 ? up : 0)) * K / dd), j / TR]; if (q0) for (const [r, y, z] of [[q0[0], q0[2], 1], [q0[1], q0[2], -1], [q[1], q[2], -1], [q0[0], q0[2], 1], [q[1], q[2], -1], [q[0], q[2], 1]]) { ep.setXYZ(ne, ...r); ea.setXYZ(ne, k.op * Math.min(1, (k.alt - 8200) / 1500), y, z); ne++; } q0 = q; } }
      });
      g.instanceCount = lista.length; gl.instanceCount = nl; ge.setDrawRange(0, ne); for (const x of [ax, ay, az, pos, dat, lp, lc, ep, ea]) x.needsUpdate = true;
    },
  };
}
