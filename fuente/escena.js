// La escena que ve la web: une la oficina (oficina.js) con la página (pagina.js). La página dice en qué sección está el visitante;
// aquí se lleva la cámara a esa parada, se encienden los aparatos y se reparten los datos en directo.
// Se compila a ../escena.js con «node fuente/construir.mjs». Las imágenes están en ../capas (ver capas_oficina.py y capas_ciudad.py).
import { creaOficina, pesos, baja } from './oficina.js';
import { red, decide } from './ia.js';

const LUGAR = { 'sobre-mi': 'sobre' }, tope = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));

/** ¿Hay una gráfica capaz? Sin ella se queda la imagen fija, que es mejor que ir a tirones. */
function puede() {
  if (location.protocol === 'file:' || typeof DecompressionStream === 'undefined') return false; // con doble clic el navegador no deja leer las imágenes
  const gl = document.createElement('canvas').getContext('webgl2'); if (!gl) return false;
  const info = gl.getExtension('WEBGL_debug_renderer_info'), flojo = info && /swiftshader|llvmpipe|software|basic render/i.test(gl.getParameter(info.UNMASKED_RENDERER_WEBGL));
  const flotante = gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'); gl.getExtension('WEBGL_lose_context')?.loseContext();
  return !flojo && !!flotante;
}
/** Qué juego de imágenes conviene: la franja del móvil, el mediano o el grande. */
function juego() {
  const W = innerWidth, H = innerHeight, chico = Math.min(screen.width, screen.height) < 620;
  if (W / H < .6) return 'oficina-m';
  return chico || Math.max(W, H * 16 / 9) * Math.min(devicePixelRatio || 1, 2) < 1700 || (navigator.deviceMemory || 8) < 4 ? 'oficina-s' : 'oficina';
}

/** textos(idioma) da los textos de las pantallas; alFallar se llama si el equipo no puede con la escena. Devuelve null si no se puede ni empezar. */
export async function crear({ lienzo, reducido = false, textos, alFallar, desde = 'intro', capas = 'capas/', directo }) {
  if (!puede()) return null;
  const Q = new URLSearchParams(location.search), ORDEN = ['intro', 'vekral', 'promptnow', 'cvclick', 'lanes', 'experiencia', 'otros', 'sobre-mi', 'contacto', 'pie'], n = (id) => Math.max(0, ORDEN.indexOf(id));
  if (document.fonts) await Promise.race([Promise.all(['600 60px "Cormorant Garamond"', '400 30px "Instrument Sans"', '600 30px "Instrument Sans"'].map((f) => document.fonts.load(f))), new Promise((r) => setTimeout(r, 1800))]).catch(() => 0);
  let puesto = juego(); const chico = puesto === 'oficina-m' || Math.min(screen.width, screen.height) < 620;
  const O = await creaOficina({ lienzo, textos, carpeta: `${capas}${puesto}/`, mallaEn: capas, ciudadEn: capas + (chico ? 'ciudad-m/' : 'ciudad/'), calidad: chico ? .6 : 1, desde: n(desde), grano: Q.get('grano') === '0' ? 0 : 1, directo });
  const { est, ciudad } = O; est.p = {}; est.meseta = 0; est.msg = { name: '', email: '', reason: '', message: '' };
  let on = false, activo = true, vivo = true, mx = 0, my = 0, ant = 0, cuadros = 0, seg = 0, lento = 0, bien = 0, espera = 8, subio = -1e9, rendido = 0;
  const m = (v, o, k, dt) => (Math.abs(o - v) < 2e-4 ? o : v + (o - v) * (1 - Math.exp(-k * dt)));

  function cuadro(dt) {
    if (on) est.enc += dt * (reducido ? 20 : 1); est.vk = reducido && est.crt < 0 ? 0 : 6.5;
    const libre = reducido || est.crt >= 0 || est.sal >= 0; est.ox = m(est.ox, libre ? 0 : mx, 2.6, dt); est.oy = m(est.oy, libre ? 0 : my, 2.6, dt); O.pinta(dt, reducido);
  }
  function para(porque) { vivo = false; O.muere(); lienzo.style.opacity = 0; if (alFallar) alFallar(porque); }
  let mente = null; const prepara = () => { ciudad.rev.prepara().catch(() => 0); return mente ||= baja(capas + 'ia.bin').then(async (r) => red(await r.arrayBuffer())).catch((e) => { mente = null; throw e; }); };
  let ritmo = 0; const dts = [];
  function mideRitmo(ahora, dt) { // si el equipo no llega baja la resolución antes que ir a tirones, y la recupera cuando va sobrado
    cuadros++; seg += dt; dts.push(dt); if (seg < .5) return; const fps = 1 / dts.sort((a, b) => a - b)[dts.length >> 1]; cuadros = seg = 0; dts.length = 0; if (est.enc < 5) return; if (est.fase !== 'fuera') ritmo = ritmo ? ritmo * .7 + fps * .3 : fps;
    if (fps < 42 && O.escala > .55) { bien = 0; if (++lento > 3) { O.escala *= .85; lento = 0; if (ahora - subio < 15e3) espera = Math.min(240, espera * 3); } }
    else if (fps < 9 && O.escala <= .55) { if (++rendido > 10) para(); }
    else { rendido = 0; if (fps >= 42) lento = 0; if (O.escala < 1 && fps > 54) { lento = 0; if (++bien > espera) { O.escala = Math.min(1, O.escala / .85); bien = 0; subio = ahora; } } }
  }
  // Cuántos fotogramas se dibujan: al moverse, entre 58 y 115 por segundo aunque el monitor vaya a más; quieta, unos 30, que para nubes, coches y aviones basta; con otra ventana delante, unos 15.
  let hz = 60, antR = 0, pintados = 0, despierto = 0; const pasos = [], despierta = () => { despierto = performance.now() + 500; };
  for (const e of ['pointerdown', 'pointermove', 'wheel', 'keydown', 'touchmove', 'scroll', 'resize', 'focus']) addEventListener(e, despierta, { passive: true, capture: true });
  function cada(ahora) { // uno de cada cuántos refrescos del monitor se dibuja
    const d = ahora - antR; antR = ahora; if (d > 1 && d < 100 && pasos.push(d) >= 40) { hz = tope(1000 / pasos.sort((a, b) => a - b)[20], 30, 480); pasos.length = 0; }
    const n = Math.max(1, Math.floor(hz / 58)); return est.mueve !== false || ahora < despierto ? n : Math.max(n, Math.round(hz / (reducido ? 2 : document.hasFocus() ? 30 : 15)));
  }
  function bucle(ahora) {
    if (!vivo) return; requestAnimationFrame(bucle); const n = cada(ahora); if (!activo || document.hidden) { ant = ahora; return; } if (ahora - ant < (n - .5) * 1000 / hz) return; // por tiempo y no por cuenta: un fotograma lento no retrasa al siguiente
    const dt = Math.min(.1, (ahora - ant) / 1000), deprisa = n <= Math.max(1, Math.floor(hz / 58)); ant = ahora; pintados++; cuadro(Math.min(dt, .07)); if (deprisa) mideRitmo(ahora, dt); else cuadros = seg = dts.length = 0; // en reposo no se juzga al equipo: va despacio a propósito
  }
  // al girar el móvil o agrandar la ventana puede hacer falta otro juego de imágenes
  let cita = 0, cambiando = false;
  addEventListener('resize', () => { clearTimeout(cita); cita = setTimeout(async () => {
    const q = juego(); if (!vivo || cambiando || q === puesto || (puesto === 'oficina' && q === 'oficina-s')) return; cambiando = true; const v = lienzo.style.opacity; lienzo.style.opacity = 0; activo = false;
    try { await O.otroJuego(`${capas}${q}/`); puesto = q; } catch (e) { console.warn(e.message); } activo = true; cambiando = false; lienzo.style.opacity = v;
  }, 450); });
  lienzo.addEventListener('webglcontextlost', (e) => { e.preventDefault(); if (vivo) para('perdido'); });

  cuadro(.016); setTimeout(() => O.traeLuego(), 1200); requestAnimationFrame((t) => { ant = t; bucle(t); });
  return {
    /** a → b: tramo entre dos secciones; k: avance del tramo; p: avance dentro de cada sección */
    situa(a, b, k, p) { const i = n(a), j = n(b); est.s = reducido ? (k < .5 ? i : j) : i + (j - i) * k; for (const q in p) est.p[LUGAR[q] || q] = p[q]; },
    encender(ya) { on = true; if (ya || reducido) est.enc = Math.max(est.enc, 9); },
    raton(x, y) { mx = tope(x, -1); my = tope(y, -1); },
    enfocar(k) { est.foco = O.APARATOS[k] ? k : null; },
    idioma(l) { O.idioma(l); },
    mensaje(q) { Object.assign(est.msg, q); est.msgV++; },
    enviado() { est.envio = 0; },
    /** Hueco libre de cada parada, en px desde arriba: { vekral: [70, 390] }. De pie, la cámara centra ahí el aparato. */
    hueco(h) { est.hueco = h; O.encaja(); },
    pausa(v) { activo = !v; },
    // datos en directo (directo.js): tiempo que hace y vuelos
    tiempo(q, ya) { ciudad.tiempo(q, ya); est.grados = q.grados != null ? Math.round(q.grados) : null; },
    vuelos(l) { est.hayVuelos = true; ciudad.vuelos(l); },
    avionesALaVista: O.avionesALaVista, aparatoEn: O.aparatoEn,
    /** La cámara se mete en la pantalla del PC antiguo y al llegar llama a fn. */
    entrarCRT(fn, dur) { est.crt = 0; est.sentido = 1; est.durCrt = dur; est.fin = fn; },
    /** Al revés: empieza dentro de esa pantalla y se aleja hasta la vista general. La promesa se cumple cuando arranca; fn, al llegar. */
    async salirCRT(fn, dur) { Object.assign(est, { crt: 1, sentido: 0, corte: true, durCrt: dur, fin: fn }); await O.espera([n('pie')]); await new Promise((ok) => setTimeout(ok, 120)); est.sentido = -1; },
    /** Sale por la ventana a recorrer Barcelona. avisa(0..1) = lo que lleva cargado. La promesa se cumple al cruzar el cristal. */
    async salir(avisa) {
      const x = await O.trae(avisa, chico || O.escala < 1 || (ritmo && ritmo < 50)); /* si la mesa ya va justa, fuera se usa la versión ligera */ avisa(1); if (est.fase) return x; est.foco = null; est.fase = 'sale'; est.sal = 0; await new Promise((ok) => { est.alSalir = ok; });
      const s = O.SITIOS.sagrada; x.vuela({ x: s[0], y: s[1], z: 78, d: innerWidth < innerHeight ? 760 : 540, az: 101, el: 15 }, 6.5, () => { x.est.girando = !reducido; }); return x;
    },
    /** Vuelve a la mesa por el mismo cristal. alLlegar = ya está en el cristal (la promesa se cumple al acabar de entrar). */
    volver(alLlegar) { const x = O.ext; if (!x || est.fase !== 'fuera') return Promise.resolve(); x.est.sel = -1; return new Promise((ok) => { est.alVolver = ok; x.vuela(x.ventana(), 1.9, () => { est.fase = 'funde'; if (alLlegar) alLlegar(); }, false); }); },
    /** La cámara se acerca a la ventana sin salir de la oficina, y se va trayendo lo que hará falta para cambiar la ciudad. */
    mirar(v) { est.mirar = v; if (v) { est.foco = null; prepara().catch(() => 0); } },
    /** Lo que entiende la red de una frase (ia.js). ahora = { tiempo, cambios }. */
    async piensa(frase, ahora) { const r = await prepara(); return decide(r(frase), ahora, frase); },
    /** Cambia la ciudad de la ventana: { flor: 1, globos: .5 }; {} la deja como es. La promesa se cumple cuando empieza a cambiar. */
    transforma: (cambios) => ciudad.rev.transforma(cambios, reducido),
    /** Lleva la ciudad a otro año del pasado (null = hoy). Usa la ciudad en 3D, que se baja la primera vez: avisa(0..1) = lo que lleva. */
    async epoca(y, avisa = () => 0) {
      est.pideE = y; if (y == null) { if (O.ext) O.ext.aEpoca(null, reducido); return true; }
      const x = await O.trae(avisa, chico || O.escala < 1 || (ritmo && ritmo < 50)); avisa(1); if (est.pideE !== y) return false; if (!est.epoA) x.aEpoca(null, true); est.epoA = true; x.aEpoca(y, reducido); return true;
    },
    /** De cada 100 edificios de hoy, cuántos estaban en pie ese año. */
    enPie(y) { const x = O.ext; if (!x) return null; let n = 0, m = 0; for (let i = 0; i < x.medidos; i++) { const f = x.fichas[i]; if (f && f.anio) { m++; if (f.anio <= y) n++; } } return Math.round(100 * n / m); },
    ventanaEn: O.ventanaEn, sitios: O.SITIOS,
    // para grabar vídeos y miniaturas fotograma a fotograma
    manual() { vivo = false; }, paso(dt) { cuadro(dt); }, estado: est, malla: O.malla, cielo: { est: ciudad.est }, lista: (...ids) => O.espera(ids.map(n)),
    get cuadros() { return pintados; }, info: () => ({ hz: Math.round(hz), mueve: est.mueve, juego: puesto, escala: O.escala, tam: O.tam, enCurso: O.enCurso, bytes: pesos.reduce((a, b) => a + b[1], 0) }), _: O,
  };
}
