// Intermediario de vuelos: los servicios públicos de posiciones no dejan leerlos desde otra web.
// También une la web con el móvil que ha escaneado su QR (clase Sala, más abajo).
// Pide solo la zona de Barcelona, guarda la respuesta entre 20 s y 3 min (según el cupo que quede) y devuelve lo justo. No usa claves ni guarda datos de nadie.
const LAT = 41.3985, LON = 2.17, MILLAS = 60;
const CACHE = 45, MIN = 20, MAX = 180; // segundos. adsb.lol deja 500 consultas al día por dirección: con cupo de sobra se pregunta a menudo y, cuando baja de 300, se reparte lo que queda
const FUENTES = [
  { nombre: 'adsb.lol', url: `https://api.adsb.lol/v2/point/${LAT}/${LON}/${MILLAS}`, lista: 'ac' },
  { nombre: 'adsb.fi', url: `https://opendata.adsb.fi/api/v3/lat/${LAT}/lon/${LON}/dist/${MILLAS}`, lista: 'ac' },
];
const PERMITIDO = /^(https:\/\/pauupc121\.github\.io|https:\/\/([a-z0-9-]+\.)?pau-portafolio\.pages\.dev|http:\/\/(localhost|127\.0\.0\.1)(:\d+)?|null)$/;

function limpia(a, ahora) {
  if (typeof a.lat !== 'number' || typeof a.lon !== 'number' || a.alt_baro === 'ground' || !(a.gs > 40)) return null;
  const pies = a.alt_geom ?? a.alt_baro; if (typeof pies !== 'number' || (a.seen_pos ?? 0) > 45) return null;
  return {
    id: a.hex, vuelo: (a.flight || '').trim(), tipo: a.t || '', lat: a.lat, lon: a.lon, alt: Math.round(pies * .3048), vel: +(a.gs * .514444).toFixed(1),
    rumbo: a.track ?? a.true_heading ?? 0, sube: +(((a.baro_rate ?? a.geom_rate ?? 0) * .3048) / 60).toFixed(1), t: Math.round(ahora - (a.seen_pos ?? 0) * 1000),
  };
}

export async function vuelos(pide = fetch) {
  for (const f of FUENTES) {
    try {
      const r = await pide(f.url, { headers: { accept: 'application/json', 'user-agent': 'ventana-barcelona/1.0' }, signal: AbortSignal.timeout(6000), cf: { cacheEverything: true, cacheTtlByStatus: { '200-299': CACHE, '300-599': 0 } } });
      if (!r.ok) continue;
      const quedan = Number(r.headers.get('x-ratelimit-remaining') ?? NaN), faltan = Number(r.headers.get('x-ratelimit-reset') ?? NaN), justo = faltan / Math.max(1, quedan); // cada cuánto se puede preguntar hasta que renueven el cupo
      const espera = Number.isFinite(justo) ? Math.min(MAX, Math.max(MIN, quedan > 300 ? justo / 4 : justo)) : CACHE;
      const j = await r.json(), ahora = j.now > 1e12 ? j.now : j.now > 1e9 ? j.now * 1000 : Date.now(); // la hora de los datos, que pueden venir de caché
      return { espera, fuente: f.nombre, vuelos: (j[f.lista] || j.aircraft || []).map((a) => limpia(a, ahora)).filter(Boolean) };
    } catch (e) { /* prueba la siguiente */ }
  }
  return null;
}

const deja = (o, env) => PERMITIDO.test(o) || !!(env && env.OTRAS) && env.OTRAS.split(' ').includes(o); // OTRAS: más webs, separadas por espacios; se pone en Cloudflare, no aquí
let memo = null; // última respuesta en esta instancia

/** Una sala une una pantalla con los móviles que han escaneado su QR. Pasa mensajes cortos de un lado a otro y no guarda ni registra nada. */
const LARGO = 600, MANDOS = 6, RITMO = 40; // letras por mensaje, móviles por sala y mensajes cada 5 s de cada uno
export class Sala {
  constructor(ctx) { this.ctx = ctx; ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('ping', 'pong')); }
  fetch(req) {
    const papel = new URL(req.url).searchParams.get('p') === 'pantalla' ? 'pantalla' : 'mando', ya = this.ctx.getWebSockets(papel);
    if (papel === 'pantalla') ya.forEach((w) => w.close(4000, 'otra pantalla')); else if (ya.length >= MANDOS) return new Response(null, { status: 429 });
    const [suyo, mio] = Object.values(new WebSocketPair()); this.ctx.acceptWebSocket(mio, [papel]); mio.serializeAttachment({ papel, n: 0, t: 0 }); this.avisa(null); return new Response(null, { status: 101, webSocket: suyo });
  }
  avisa(menos) { // cada lado sabe si el otro está
    const de = (p) => this.ctx.getWebSockets(p).filter((w) => w !== menos && w.readyState === 1), P = de('pantalla'), M = de('mando'), dice = (l, m) => l.forEach((w) => { try { w.send(JSON.stringify(m)); } catch (e) { /* se está cerrando */ } }); dice(P, { k: 'mandos', n: M.length }); dice(M, { k: 'pantalla', v: P.length > 0 });
  }
  webSocketMessage(ws, m) {
    if (typeof m !== 'string' || m.length > LARGO || m[0] !== '{') return; const a = ws.deserializeAttachment(), t = Date.now(); if (t - a.t > 5000) { a.t = t; a.n = 0; } if (++a.n > RITMO) return; ws.serializeAttachment(a);
    for (const w of this.ctx.getWebSockets(a.papel === 'mando' ? 'pantalla' : 'mando')) try { w.send(m); } catch (e) { /* se está cerrando */ }
  }
  webSocketClose(ws) { this.avisa(ws); }
  webSocketError(ws) { this.avisa(ws); }
}

/** La clave de la sala, que va en el QR, es la huella de un secreto que solo tiene la pantalla: quien escanea puede mandar, pero no hacerse pasar por ella. */
async function esPantalla(url, id) {
  const s = url.searchParams.get('s') || ''; if (!/^[\w-]{16,64}$/.test(s)) return false; const h = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)));
  return btoa(String.fromCharCode(...h.slice(0, 12))).replace(/\+/g, '-').replace(/\//g, '_') === id;
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url), sala = url.pathname.match(/^\/sala\/([\w-]{16})$/);
    if (sala) {
      if (req.headers.get('upgrade') !== 'websocket' || !deja(req.headers.get('origin') || '', env) || (url.searchParams.get('p') === 'pantalla' && !await esPantalla(url, sala[1]))) return new Response(null, { status: 403 });
      return env.SALA.get(env.SALA.idFromName(sala[1])).fetch(req);
    }
    const o = req.headers.get('origin') || '', cab = { 'content-type': 'application/json; charset=utf-8', vary: 'Origin', ...(deja(o, env) ? { 'access-control-allow-origin': o } : {}) };
    if (req.method !== 'GET') return new Response(null, { status: 405, headers: cab });
    if (!memo || Date.now() > memo.toca) {
      const d = await vuelos();
      if (d) { const { espera, ...resto } = d; memo = { t: Date.now(), toca: Date.now() + espera * 1000, cuerpo: JSON.stringify(resto).slice(1) }; }
      else if (!memo || Date.now() - memo.t > 180000) return new Response('{"vuelos":[]}', { status: 502, headers: { ...cab, 'cache-control': 'no-store' } });
      else memo.toca = Date.now() + 30000; // si fallan todas, no se insiste a cada visita
    }
    // t: la hora del servidor al responder; la página la usa para corregir un reloj mal puesto
    return new Response(`{"t":${Date.now()},${memo.cuerpo}`, { headers: { ...cab, 'cache-control': 'no-store' } });
  },
};
