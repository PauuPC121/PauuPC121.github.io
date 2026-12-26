/* Barcelona en directo: el tiempo que hace (Open-Meteo) y los aviones que pasan (ADS-B). Lo usan el diseño interactivo y la versión XP.
   Para ver otros cielos: index.html?tiempo=lluvia  (despejado, nubes, cubierto, lluvia, tormenta, niebla, nieve). */
window.Directo = (function () {
  'use strict';
  // desde dónde se mira: la misma ventana y el mismo rumbo que fuente/lidar.py y fuente/barcelona.py
  var AQUI = [41.40686, 2.16406], RUMBO = 122, R = Math.PI / 180, oye = [], q = new URLSearchParams(location.search), local = /^(localhost|127\.0\.0\.1|)$/.test(location.hostname);
  var D = { tiempo: null, vuelos: [], fuente: '', simulado: false }, visible = true, tv = 0, tm = 0;
  function avisa(que) { oye.forEach(function (f) { try { f(que, D); } catch (e) { console.error(e); } }); }
  function guarda(k, v) { try { sessionStorage.setItem(k, JSON.stringify({ t: Date.now(), v: v })); } catch (e) {} }
  function lee(k, max) { try { var x = JSON.parse(sessionStorage.getItem(k)); return x && Date.now() - x.t < max ? x.v : null; } catch (e) { return null; } }
  function pide(u, ms) { var c = new AbortController(), t = setTimeout(function () { c.abort(); }, ms || 8000); return fetch(u, { signal: c.signal, credentials: 'omit', referrerPolicy: 'no-referrer' }).then(function (r) { clearTimeout(t); if (!r.ok) throw new Error('http ' + r.status); return r.json(); }); }

  /* ---------- tiempo */
  var LLUVIA = { 51: .2, 53: .3, 55: .4, 56: .3, 57: .4, 61: .4, 63: .65, 65: .95, 66: .45, 67: .7, 80: .45, 81: .7, 82: 1, 95: .75, 96: .9, 99: 1 }, NIEVE = { 71: .35, 73: .65, 75: 1, 77: .3, 85: .5, 86: 1 };
  function normaliza(c) {
    var vis = c.visibility || 30000, w = c.weather_code, capas = Math.max(c.cloud_cover_low || 0, (c.cloud_cover_mid || 0) * .85, (c.cloud_cover_high || 0) * .5);
    if (c.cloud_cover_low == null) capas = c.cloud_cover || 0; if (w >= 51) capas = Math.max(capas, 80);
    if (w <= 3) w = capas < 6 ? 0 : capas < 25 ? 1 : capas < 80 ? 2 : 3; // el texto dice lo que se ve: un velo de nubes altas no es «cubierto»
    return { codigo: w, grados: c.temperature_2m, nubes: capas, lluvia: LLUVIA[w] || 0, nieve: NIEVE[w] || 0, tormenta: w >= 95, niebla: w === 45 || w === 48 ? 9 : Math.min(6, Math.max(0, 16000 / vis - 1) * .8), viento: c.wind_speed_10m || 0, rumbo: c.wind_direction_10m == null ? 300 : c.wind_direction_10m, visibilidad: vis, capas: [c.cloud_cover_low == null ? capas : c.cloud_cover_low, c.cloud_cover_mid || 0, c.cloud_cover_high || 0] };
  }
  var SIM = { despejado: [0, 0], nubes: [2, 48], cubierto: [3, 100], lluvia: [63, 90], tormenta: [95, 100], niebla: [45, 70], nieve: [73, 95] };
  function simula(k) { var s = SIM[k]; return s ? normaliza({ weather_code: s[0], cloud_cover: s[1], temperature_2m: s[0] === 73 ? 0 : 14, wind_speed_10m: s[0] === 95 ? 34 : 14, wind_direction_10m: 240, visibility: 30000 }) : null; }
  function pideTiempo() {
    var s = SIM[q.get('tiempo')]; clearTimeout(tm);
    if (s) { D.simulado = true; D.tiempo = simula(q.get('tiempo')); return avisa('tiempo'); }
    tm = setTimeout(pideTiempo, 6e5); if (puesto) return; var g = lee('bcn-tiempo', 6e5); if (g) { D.tiempo = g; return avisa('tiempo'); }
    pide('https://api.open-meteo.com/v1/forecast?latitude=' + AQUI[0] + '&longitude=' + AQUI[1] + '&current=temperature_2m,weather_code,cloud_cover,cloud_cover_low,cloud_cover_mid,cloud_cover_high,visibility,precipitation,wind_speed_10m,wind_direction_10m&timezone=Europe%2FMadrid')
      .then(function (j) { var w = normaliza(j.current); guarda('bcn-tiempo', w); real = w; if (!puesto) { D.tiempo = w; avisa('tiempo'); } }).catch(function () { avisa('sin-tiempo'); });
  }

  // el visitante puede poner otro tiempo (se rotula como simulación); con null vuelve el que hace de verdad
  var puesto = null, real = null;
  function cambia(k) {
    k = SIM[k] ? k : null; if (k === puesto) return; if (!puesto) real = D.tiempo; puesto = k; D.simulado = !!k || !!SIM[q.get('tiempo')];
    if (k) D.tiempo = simula(k); else { D.tiempo = real; pideTiempo(); } if (D.tiempo) avisa('tiempo');
  }

  /* ---------- vuelos */
  var URLV = (window.PF && window.PF.CONFIG.vuelos) || (local ? 'http://127.0.0.1:8787/' : ''), fallos = 0;
  function pideVuelos() {
    clearTimeout(tv); if (!URLV || document.hidden || visible === null) return; tv = setTimeout(pideVuelos, fallos > 2 ? 9e4 : visible ? 15e3 : 4e4);
    pide(URLV, 7000).then(function (j) { fallos = 0; var des = Date.now() - j.t; if (Math.abs(des) < 4000) des = 0; D.fuente = j.fuente; D.vuelos = (j.vuelos || []).map(function (a) { a.t += des; return a; }); avisa('vuelos'); }).catch(function () { fallos++; if (fallos === 3 || (fallos === 1 && !D.fuente)) { D.vuelos = []; avisa('vuelos'); } });
  }
  function lejos(a, b) { var p = Math.sin((b[0] - a[0]) * R / 2), l = Math.sin((b[1] - a[1]) * R / 2); return 12742 * Math.asin(Math.sqrt(p * p + Math.cos(a[0] * R) * Math.cos(b[0] * R) * l * l)); }
  // Desde la ventana: rumbo, distancia (km), altura sobre el horizonte y grados a la derecha del eje de la ventana
  function mira(a) { var s = Math.min(180, (Date.now() - a.t) / 1000), g = a.rumbo * R, la = a.lat + a.vel * s * Math.cos(g) / 111320, lo = a.lon + a.vel * s * Math.sin(g) / (111320 * Math.cos(a.lat * R)); var e = (lo - AQUI[1]) * Math.cos(AQUI[0] * R), n = la - AQUI[0], az = (Math.atan2(e, n) / R + 360) % 360, km = lejos(AQUI, [la, lo]); return { az: az, km: km, alto: Math.atan2(a.alt / 1000, km) / R, lon: ((az - RUMBO) % 360 + 540) % 360 - 180 }; }

  // Compañías que suelen pasar por aquí, por las tres letras del indicativo
  var LINEA = { VLG: 'Vueling', RYR: 'Ryanair', MAY: 'Ryanair', IBE: 'Iberia', IBS: 'Iberia Express', ANE: 'Air Nostrum', AEA: 'Air Europa', VOE: 'Volotea', EZY: 'easyJet', EJU: 'easyJet', EZS: 'easyJet', BAW: 'British Airways', AFR: 'Air France', KLM: 'KLM', DLH: 'Lufthansa', SWR: 'Swiss', AUA: 'Austrian Airlines', BEL: 'Brussels Airlines', EWG: 'Eurowings', TAP: 'TAP Air Portugal', ITY: 'ITA Airways', THY: 'Turkish Airlines', PGT: 'Pegasus', DAH: 'Air Algérie', RAM: 'Royal Air Maroc', MAC: 'Air Arabia Maroc', TAR: 'Tunisair', MSR: 'EgyptAir', UAE: 'Emirates', QTR: 'Qatar Airways', ETD: 'Etihad', SVA: 'Saudia', RJA: 'Royal Jordanian', ELY: 'El Al', SIA: 'Singapore Airlines', CPA: 'Cathay Pacific', KAL: 'Korean Air', CCA: 'Air China', ETH: 'Ethiopian Airlines', DAL: 'Delta', AAL: 'American Airlines', UAL: 'United', ACA: 'Air Canada', AVA: 'Avianca', ARG: 'Aerolíneas Argentinas', NOZ: 'Norwegian', NSZ: 'Norwegian', SAS: 'SAS', FIN: 'Finnair', WZZ: 'Wizz Air', WMT: 'Wizz Air', TRA: 'Transavia', TVF: 'Transavia', EIN: 'Aer Lingus', LOT: 'LOT', AEE: 'Aegean', BTI: 'airBaltic', LGL: 'Luxair', ICE: 'Icelandair', EXS: 'Jet2', FDX: 'FedEx', UPS: 'UPS', BCS: 'DHL' };
  function linea(k) { return /^[A-Z]{3}\d/.test(k || '') ? LINEA[k.slice(0, 3)] : ''; }
  function igual(a, b) { return !b || (a || '').toLowerCase().split(' ')[0] === b.toLowerCase().split(' ')[0]; }

  /* ---------- ruta: se descarta si no cuadra con la posición real */
  var rutas = {};
  function cuadra(f, a) {
    var o = [f.origin.latitude, f.origin.longitude], d = [f.destination.latitude, f.destination.longitude], p = [a.lat, a.lon], dir = lejos(o, d), rodeo = lejos(o, p) + lejos(p, d) - dir; if (rodeo > Math.max(90, dir * .10)) return null;
    var x = { de: f.origin.municipality, a: f.destination.municipality, seguro: true };
    if (a.alt < 5000 && Math.abs(a.sube) > 2) { if (f.origin.icao_code === 'LEBL' && a.sube < 0) x.seguro = false; if (f.destination.icao_code === 'LEBL' && a.sube > 0) x.seguro = false; }
    return x;
  }
  function ruta(a, listo) {
    var k = a.vuelo; if (!k) return listo(null); if (k in rutas) return rutas[k] === 0 ? null : listo(rutas[k]); rutas[k] = 0;
    var g = lee('ruta2-' + k, 36e5); if (g) { rutas[k] = g; return listo(g); }
    pide('https://api.adsbdb.com/v0/callsign/' + encodeURIComponent(k)).then(function (j) { var f = j.response && j.response.flightroute, r = {}; if (f) { r.linea = linea(k) || (f.airline && f.airline.name); r.numero = igual(f.airline && f.airline.name, linea(k)) && /^[A-Z0-9]{2}\d{1,4}$/.test(f.callsign_iata || '') && /^[A-Z]{3}\d{1,4}$/.test(k) ? f.callsign_iata : ''; r.ruta = cuadra(f, a); } return r; }, function () { return {}; })
      .then(function (r) { rutas[k] = r; guarda('ruta2-' + k, r); listo(r); });
  }

  /* ---------- palabras */
  var CIUDAD = { 'London': ['Londres', 'Londres'], 'Paris': ['París', 'París'], 'Rome': ['Roma', 'Roma'], 'Milan': ['Milán', 'Milà'], 'Geneva': ['Ginebra', 'Ginebra'], 'Zurich': ['Zúrich', 'Zuric'], 'Brussels': ['Bruselas', 'Brussel·les'], 'Frankfurt am Main': ['Fráncfort', 'Frankfurt', 'Frankfurt'], 'Munich': ['Múnich', 'Munic'], 'Lisbon': ['Lisboa', 'Lisboa'], 'Porto': ['Oporto', 'Porto'], 'Seville': ['Sevilla', 'Sevilla'], 'Vienna': ['Viena', 'Viena'], 'Copenhagen': ['Copenhague', 'Copenhaguen'], 'Stockholm': ['Estocolmo', 'Estocolm'], 'Berlin': ['Berlín', 'Berlín'], 'Hamburg': ['Hamburgo', 'Hamburg'], 'Cologne': ['Colonia', 'Colònia'], 'Naples': ['Nápoles', 'Nàpols'], 'Venice': ['Venecia', 'Venècia'], 'Florence': ['Florencia', 'Florència'], 'Turin': ['Turín', 'Torí'], 'Bologna': ['Bolonia', 'Bolonya'], 'Athens': ['Atenas', 'Atenes'], 'Istanbul': ['Estambul', 'Istanbul'], 'Warsaw': ['Varsovia', 'Varsòvia'], 'Prague': ['Praga', 'Praga'], 'Dublin': ['Dublín', 'Dublín'], 'Edinburgh': ['Edimburgo', 'Edimburg'], 'Marseille': ['Marsella', 'Marsella'], 'Nice': ['Niza', 'Niça'], 'Bordeaux': ['Burdeos', 'Bordeus'], 'Lyon': ['Lyon', 'Lió'], 'Toulouse': ['Toulouse', 'Tolosa'], 'Nantes': ['Nantes', 'Nantes'], 'Luxembourg': ['Luxemburgo', 'Luxemburg'], 'Algiers': ['Argel', 'Alger'], 'Tunis': ['Túnez', 'Tunis'], 'Marrakech': ['Marrakech', 'Marràqueix'], 'Marrakesh': ['Marrakech', 'Marràqueix'], 'Tangier': ['Tánger', 'Tànger'], 'Cairo': ['El Cairo', 'El Caire'], 'Dubai': ['Dubái', 'Dubai'], 'New York': ['Nueva York', 'Nova York'], 'Cape Town': ['Ciudad del Cabo', 'Ciutat del Cap'], 'Palma De Mallorca': ['Palma', 'Palma', 'Palma'], 'Palma de Mallorca': ['Palma', 'Palma', 'Palma'], 'Ibiza': ['Ibiza', 'Eivissa'], 'Mahón': ['Mahón', 'Maó', 'Menorca'], 'Alicante': ['Alicante', 'Alacant'], 'Bucharest': ['Bucarest', 'Bucarest'], 'Budapest': ['Budapest', 'Budapest'], 'Moscow': ['Moscú', 'Moscou'], 'Sofia': ['Sofía', 'Sofia'], 'Basel': ['Basilea', 'Basilea'], 'Gothenburg': ['Gotemburgo', 'Göteborg'], 'Krakow': ['Cracovia', 'Cracòvia'], 'Santiago de Compostela': ['Santiago', 'Santiago', 'Santiago de Compostela'], 'Malaga': ['Málaga', 'Màlaga'], 'Málaga': ['Málaga', 'Màlaga'], 'Liège': ['Lieja', 'Lieja'], 'Antwerp': ['Amberes', 'Anvers'], 'Rotterdam': ['Róterdam', 'Rotterdam'], 'Amsterdam': ['Ámsterdam', 'Amsterdam'] };
  function ciudad(n, l) { n = n.replace(/ Island$/, ''); var c = CIUDAD[n]; return !c ? n : l === 'es' ? c[0] : l === 'ca' ? c[1] : c[2] || n; }
  var TIPO = { A319: 'Airbus A319', A320: 'Airbus A320', A20N: 'Airbus A320neo', A321: 'Airbus A321', A21N: 'Airbus A321neo', A332: 'Airbus A330', A333: 'Airbus A330', A339: 'Airbus A330neo', A359: 'Airbus A350', A35K: 'Airbus A350', A388: 'Airbus A380', BCS1: 'Airbus A220', BCS3: 'Airbus A220', B737: 'Boeing 737', B738: 'Boeing 737-800', B739: 'Boeing 737-900', B38M: 'Boeing 737 MAX', B734: 'Boeing 737', B752: 'Boeing 757', B763: 'Boeing 767', B772: 'Boeing 777', B77W: 'Boeing 777', B788: 'Boeing 787', B789: 'Boeing 787', B78X: 'Boeing 787', B744: 'Boeing 747', B748: 'Boeing 747', E190: 'Embraer 190', E195: 'Embraer 195', E290: 'Embraer 190', E295: 'Embraer 195', AT72: 'ATR 72', AT76: 'ATR 72', CRJX: 'Bombardier CRJ' };
  function T(l, k, o) { var s = window.PF.STR[l][k] || window.PF.STR.es[k] || ''; return o ? s.replace(/\{(\w+)\}/g, function (m, x) { return o[x] == null ? '' : o[x]; }) : s; }
  function n(x, l) { return new Intl.NumberFormat(l === 'en' ? 'en-GB' : l, { maximumFractionDigits: 0, useGrouping: 'always' }).format(x); }
  function oct(g) { return Math.round(((g % 360) + 360) % 360 / 45) % 8; }
  var CIELO = [[0, 'clear'], [1, 'mostly'], [2, 'partly'], [3, 'overcast'], [48, 'fog'], [57, 'drizzle'], [61, 'rain1'], [63, 'rain'], [67, 'rain2'], [77, 'snow'], [82, 'shower'], [86, 'snow'], [99, 'storm']];
  function fraseCielo(l) { var t = D.tiempo; if (!t) return ''; var k = CIELO.filter(function (c) { return t.codigo <= c[0]; })[0][1]; return T(l, 'sky.' + k) + ', ' + (t.viento < 4 ? T(l, 'sky.calm') : T(l, 'sky.wind', { d: T(l, 'sky.dirs').split('|')[oct(t.rumbo)], n: n(t.viento, l) })); }
  function nombre(a, r) { if ((!r || !r.linea) && linea(a.vuelo)) return linea(a.vuelo); return r && r.linea ? r.linea + (r.numero ? ' ' + r.numero : '') : a.vuelo || TIPO[a.tipo] || a.id.toUpperCase(); }
  function fraseRuta(l, r) { var x = r && r.ruta; if (!x || x.de === x.a) return ''; return T(l, x.seguro ? 'fly.route' : 'fly.between', { a: ciudad(x.de, l), b: ciudad(x.a, l) }); }
  function frasePos(l, a, m) { return T(l, 'fly.pos', { alt: n(Math.round(a.alt / 50) * 50, l), vel: n(a.vel * 3.6, l), d: n(Math.max(1, m.km), l) }); }

  function inicia(sinVuelos) { // sinVuelos: no los pide hasta que alguien los mira (atento)
    if (sinVuelos) visible = null;
    pideTiempo(); pideVuelos(); document.addEventListener('visibilitychange', function () { if (!document.hidden) { pideVuelos(); if (!lee('bcn-tiempo', 6e5)) pideTiempo(); } });
  }
  /* ---------- de dónde sale todo: se cita en las dos */
  var FUENTE = { 'Open-Meteo': 'https://open-meteo.com/', 'adsb.lol': 'https://www.adsb.lol/', 'adsb.fi': 'https://adsb.fi/', adsbdb: 'https://www.adsbdb.com/', 'Institut Cartogràfic i Geològic de Catalunya': 'https://www.icgc.cat/', 'CC BY 4.0': 'https://creativecommons.org/licenses/by/4.0/deed.es' };
  function enlace(n, u) { return '<a href="' + (u || FUENTE[n]) + '" target="_blank" rel="noopener">' + n + '</a>'; }
  function creditos(l) { return T(l, 'foot.data', { t: enlace('Open-Meteo'), v: enlace('adsb.lol') + ', ' + enlace('adsb.fi') + ' ' + T(l, 'live.and') + ' ' + enlace('adsbdb'), i: enlace('Institut Cartogràfic i Geològic de Catalunya'), l: enlace('CC BY 4.0'), k: enlace(T(l, 'foot.cad'), 'https://www.catastro.hacienda.gob.es/') }); }

  return { datos: D, enlace: enlace, creditos: creditos, inicia: inicia, alCambiar: function (f) { oye.push(f); }, simula: simula, cambia: cambia, get puesto() { return puesto; }, atento: function (v) { if (v && !visible) { visible = v; pideVuelos(); } visible = v; }, hayVuelos: !!URLV, mira: mira, ruta: ruta, fraseCielo: fraseCielo, fraseRuta: fraseRuta, frasePos: frasePos, nombre: nombre, linea: linea, tipo: function (a) { return TIPO[a.tipo] || a.tipo; }, texto: T, hacia: function (l, az) { return T(l, 'fly.dirs').split('|')[oct(az)]; }, num: n };
})();
