// Intermediario de vuelos: los servicios públicos de posiciones no dejan leerlos desde otra web.
// Pide solo la zona de Barcelona, guarda la respuesta 15 s y devuelve lo justo. No usa claves ni guarda datos de nadie.
const LAT = 41.3985, LON = 2.17, MILLAS = 60, SEGUNDOS = 15;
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
      const r = await pide(f.url, { headers: { accept: 'application/json', 'user-agent': 'ventana-barcelona/1.0' }, signal: AbortSignal.timeout(6000), cf: { cacheEverything: true, cacheTtlByStatus: { '200-299': SEGUNDOS, '300-599': 0 } } });
      if (!r.ok) continue;
      const j = await r.json(), ahora = j.now > 1e12 ? j.now : j.now > 1e9 ? j.now * 1000 : Date.now(); // la hora de los datos, que pueden venir de caché
      return { fuente: f.nombre, vuelos: (j[f.lista] || j.aircraft || []).map((a) => limpia(a, ahora)).filter(Boolean) };
    } catch (e) { /* prueba la siguiente */ }
  }
  return null;
}

let memo = null; // última respuesta en esta instancia

export default {
  async fetch(req) {
    const o = req.headers.get('origin') || '', cab = { 'content-type': 'application/json; charset=utf-8', vary: 'Origin', ...(PERMITIDO.test(o) ? { 'access-control-allow-origin': o } : {}) };
    if (req.method !== 'GET') return new Response(null, { status: 405, headers: cab });
    if (!memo || Date.now() - memo.t > SEGUNDOS * 1000) {
      const d = await vuelos();
      if (d) memo = { t: Date.now(), cuerpo: JSON.stringify(d).slice(1) };
      else if (!memo || Date.now() - memo.t > 60000) return new Response('{"vuelos":[]}', { status: 502, headers: { ...cab, 'cache-control': 'no-store' } });
    }
    // t: la hora del servidor al responder; la página la usa para corregir un reloj mal puesto
    return new Response(`{"t":${Date.now()},${memo.cuerpo}`, { headers: { ...cab, 'cache-control': 'no-store' } });
  },
};
