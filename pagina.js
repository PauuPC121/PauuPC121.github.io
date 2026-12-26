/* Comportamiento del diseño interactivo: idiomas, scroll, ficha de proyectos, contacto y conexión con la escena 3D. */
(function () {
  'use strict';
  var PF = window.PF, CONFIG = PF.CONFIG, PROJECTS = PF.PROJECTS, STR = PF.STR;
  var $ = function (s) { return document.querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var reducido = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var lang = PF.detectLang(), E = null, elegido = false, raiz = document.documentElement;

  function t(k) { return STR[lang][k] != null ? STR[lang][k] : (STR.es[k] != null ? STR.es[k] : k); }
  function P(k) { return PROJECTS[k][lang] || PROJECTS[k].es; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  /* ---------- analítica (GoatCounter, anónima y sin cookies) */
  function track(n) { try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: n, title: n, event: true }); } catch (e) {} }
  if (CONFIG.goatcounter && /^http/.test(location.protocol) && !/^(localhost|127\.)/.test(location.hostname)) {
    var gc = document.createElement('script'); gc.async = true; gc.src = 'https://gc.zgo.at/count.js';
    gc.setAttribute('data-goatcounter', 'https://' + CONFIG.goatcounter + '.goatcounter.com/count'); document.head.appendChild(gc);
  }
  document.addEventListener('click', function (e) { var el = e.target.closest('[data-track]'); if (el) track(el.getAttribute('data-track')); });

  /* ---------- textos */
  var OTROS = Object.keys(PROJECTS).filter(function (k) { return !PROJECTS[k].featured; }), TODOS = Object.keys(PROJECTS), activo = null;
  var canEl = $('link[rel="canonical"]'), canBase = canEl ? canEl.href.split('?')[0] : '';
  function aplicaIdioma() {
    raiz.lang = lang; document.title = t('meta.title');
    ['meta[property="og:title"]', 'meta[name="twitter:title"]'].forEach(function (s) { var m = $(s); if (m) m.content = t('meta.title'); });
    ['meta[name="description"]', 'meta[property="og:description"]', 'meta[name="twitter:description"]'].forEach(function (s) { var m = $(s); if (m) m.content = t('meta.desc'); });
    var ol = $('meta[property="og:locale"]'); if (ol) ol.content = { es: 'es_ES', ca: 'ca_ES', en: 'en_GB' }[lang] || 'es_ES';
    if (canBase) {
      var ql = new URLSearchParams(location.search).get('lang'), cu = canBase + (PF.LANGS.indexOf(ql) > -1 ? '?lang=' + ql : '');
      canEl.href = cu; var ou = $('meta[property="og:url"]'); if (ou) ou.content = cu;
    }
    $$('[data-i18n]').forEach(function (el) { el.textContent = t(el.getAttribute('data-i18n')); });
    if (cab && cab.classList.contains('abierta')) bm.textContent = t('modal.close');
    $$('[data-i18n-attr]').forEach(function (el) { el.getAttribute('data-i18n-attr').split(';').forEach(function (p) { var kv = p.split(':'); el.setAttribute(kv[0], t(kv[1])); }); });
    $$('[data-pline]').forEach(function (el) { el.textContent = P(el.getAttribute('data-pline')).line; });
    $$('[data-pcat]').forEach(function (el) { el.textContent = P(el.getAttribute('data-pcat')).category; });
    $$('[data-ptags]').forEach(function (el) { el.textContent = lista(PROJECTS[el.getAttribute('data-ptags')].tags); });
    $('[data-stack]').textContent = lista(PF.STACK);
    $('[data-stack-exp]').textContent = lista(t('exp.stack').split(' · '));
    $$('[data-lang]').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-lang') === lang ? 'true' : 'false'); });
    $$('.cfg-linkedin').forEach(function (a) { a.hidden = !CONFIG.linkedin; if (CONFIG.linkedin) a.href = CONFIG.linkedin; });
    $$('.cfg-cv').forEach(function (a) { a.hidden = !CONFIG.cvUrl; if (CONFIG.cvUrl) a.href = CONFIG.cvUrl; });
    $('#plist').innerHTML = OTROS.map(function (k) {
      var d = P(k); return '<li><button type="button" class="fila" data-ficha="' + k + '"><b>' + esc(d.title) + '</b><small>' + esc(d.status) + '</small><span><i>' + esc(d.line) + '</i></span></button></li>';
    }).join('');
    ataLista(); if (E) { E.idioma(lang); escribe(); }
    if (ficha.open) llenaFicha(abierta);
    pintaVivo(); pintaFuera(); pintaMirador(); pintaQR(); raiz.classList.remove('traduce');
    requestAnimationFrame(medir);
  }
  $$('[data-lang]').forEach(function (b) {
    b.addEventListener('click', function () { lang = b.getAttribute('data-lang'); try { localStorage.setItem('lang', lang); if (new URLSearchParams(location.search).has('lang')) { var u = new URL(location.href); u.searchParams.set('lang', lang); history.replaceState(history.state, '', u.pathname + u.search + u.hash); } } catch (e) {} track('lang-' + lang + '-manual'); aplicaIdioma(); });
  });

  /* ---------- otros proyectos: cada fila enciende su aparato */
  var ioLista = null, APILADA = '(max-width:639px),(max-width:820px) and (max-aspect-ratio:1/1)'; // la misma condición que en el CSS: de pie, texto debajo y proyectos en carrusel
  function enciende(k) {
    activo = k; $$('#plist .fila').forEach(function (f) { f.classList.toggle('on', f.getAttribute('data-ficha') === k); });
    $$('#puntos i').forEach(function (d, i) { d.classList.toggle('on', $$('#plist .fila')[i].getAttribute('data-ficha') === k); });
    aplicaFoco();
  }
  // el aparato solo cambia mientras se ve la lista (o hay una ficha abierta); en el resto del recorrido manda el scroll
  var donde = 'intro', foco = null;
  function aplicaFoco() { var f = activo && (donde === 'otros' || ficha.open) ? activo : null; if (E && f !== foco) { foco = f; E.enfocar(f); } }
  function ataLista() {
    var ul = $('#plist'), estrecha = matchMedia(APILADA).matches; if (ioLista) ioLista.disconnect();
    var pt = $('#puntos'); if (!pt) { pt = document.createElement('div'); pt.id = 'puntos'; pt.setAttribute('aria-hidden', 'true'); ul.after(pt); } pt.innerHTML = $$('.fila', ul).map(function () { return '<i></i>'; }).join('');
    $$('.fila', ul).forEach(function (f) {
      var k = f.getAttribute('data-ficha');
      f.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') enciende(k); });
      f.addEventListener('focus', function () { enciende(k); });
    });
    if (estrecha && 'IntersectionObserver' in window) {
      ioLista = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) enciende(e.target.getAttribute('data-ficha')); }); }, { root: ul, threshold: .7 });
      $$('.fila', ul).forEach(function (f) { ioLista.observe(f); });
    } else if (activo) enciende(activo);
  }
  $('#plist').addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse' && !ficha.open) enciende(null); });

  /* ---------- el botón Atrás cierra lo que haya abierto (ficha, menú, ventana, ciudad) en vez de salir de la web */
  function apunta(que) { var o = {}; o[que] = 1; try { history.pushState(o, ''); } catch (e) {} }
  function en(que) { return !!(history.state && history.state[que]); }
  function salta(que, a) { if (en(que)) history.replaceState(null, '', a); } // un enlace desde lo que está abierto ocupa su sitio en el historial
  addEventListener('popstate', function () { if (ficha.open) ficha.close(); else if (cab.classList.contains('abierta')) menu(false); else entra(); });

  /* ---------- ficha de proyecto */
  var ficha = $('#ficha'), abierta = '';
  function puntos(tit, xs) { return xs && xs.length ? '<h3>' + esc(tit) + '</h3><ul>' + xs.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : ''; }
  function llenaFicha(k) {
    var p = PROJECTS[k], d = P(k), h = ''; abierta = k;
    $('#f-tit').textContent = d.title; $('#f-sub').textContent = d.category + ', ' + d.status.charAt(0).toLowerCase() + d.status.slice(1); $('#f-linea').textContent = d.line;
    if (d.category.toLowerCase().indexOf(d.status.toLowerCase()) > -1) $('#f-sub').textContent = d.category;
    if (p.isCase) h = '<h3>' + esc(t('modal.problem')) + '</h3><p>' + esc(d.problem) + '</p>' + puntos(t('modal.built'), d.built) + '<h3>' + esc(t('modal.result')) + '</h3><p>' + esc(d.result) + '</p>';
    else h = puntos(t('modal.keys'), d.highlights);
    $('#f-cuerpo').innerHTML = h; $('#f-con').textContent = lista(p.tags);
    var a = $('#f-abrir'); a.hidden = !p.live;
    if (p.live) { a.href = p.live; a.textContent = p.liveKind === 'landing' ? t('modal.landing') : t('modal.open'); a.setAttribute('data-track', 'live-' + k); }
    $('#f-nota').textContent = p.internal ? t('modal.internal') : ''; $('#f-pedir').hidden = !!(p.live || p.internal);
    ficha.querySelector('.rollo').scrollTop = 0;
  }
  function abreFicha(k) { llenaFicha(k); track('project-' + k); if (OTROS.indexOf(k) > -1) enciende(k); if (!ficha.open) { ficha.showModal(); apunta('ficha'); } aplicaFoco(); }
  function pasa(d) { abreFicha(TODOS[(TODOS.indexOf(abierta) + d + TODOS.length) % TODOS.length]); }
  document.addEventListener('click', function (e) { var b = e.target.closest('[data-ficha]'); if (b) abreFicha(b.getAttribute('data-ficha')); });
  $('#f-ant').addEventListener('click', function () { pasa(-1); }); $('#f-sig').addEventListener('click', function () { pasa(1); });
  $('#f-cerrar').addEventListener('click', function () { ficha.close(); });
  ficha.addEventListener('click', function (e) { if (e.target === ficha) ficha.close(); });
  ficha.addEventListener('close', function () { if (en('ficha')) history.back(); var l = $('#plist'); if (activo && !l.matches(':hover') && !l.querySelector(':focus-visible') && !matchMedia(APILADA).matches) enciende(null); aplicaFoco(); }); // al cerrar con el ratón fuera de la lista, la cámara vuelve
  ficha.addEventListener('keydown', function (e) { if (e.key === 'ArrowRight') pasa(1); else if (e.key === 'ArrowLeft') pasa(-1); });
  $('#f-pedir').addEventListener('click', function () { $('#cf-reason').value = 'producto'; escribe(); salta('ficha', '#contacto'); ficha.close(); });

  /* ---------- menú en pantallas pequeñas */
  var cab = $('#cab'), bm = $('#menu-toggle');
  function menu(v) { cab.classList.toggle('abierta', v); bm.setAttribute('aria-expanded', v ? 'true' : 'false'); bm.textContent = v ? t('modal.close') : t('nav.menu'); document.body.style.overflow = v ? 'hidden' : ''; }
  function cierraMenu() { menu(false); if (en('menu')) history.back(); }
  bm.addEventListener('click', function () { if (cab.classList.contains('abierta')) return cierraMenu(); menu(true); apunta('menu'); });
  $$('#menu a, .marca').forEach(function (a) { a.addEventListener('click', function () { salta('menu', a.getAttribute('href')); menu(false); }); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && cab.classList.contains('abierta')) { cierraMenu(); bm.focus(); } });

  /* ---------- contacto: lo que se escribe aparece en el portátil */
  var form = $('#contact-form'), estado = $('#cf-status'), enviar = $('#cf-submit'), motivo = $('#cf-reason');
  function escribe() { if (E) E.mensaje({ name: $('#cf-name').value, email: $('#cf-email').value, message: $('#cf-message').value, reason: motivo.options[motivo.selectedIndex].text }); }
  form.addEventListener('input', escribe); form.addEventListener('change', escribe);
  $$('[data-reason]').forEach(function (a) { a.addEventListener('click', function () { motivo.value = a.getAttribute('data-reason'); escribe(); }); });
  function di(k, ok) { estado.textContent = t(k); estado.className = ok ? 'ok' : 'err'; }
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    if (!form.checkValidity()) { di('form.invalid', false); form.reportValidity(); return; }
    if (!CONFIG.formspree) { di('form.notready', false); return; }
    enviar.disabled = true; di('form.sending', true);
    var fd = new FormData(form); fd.append('_language', lang);
    fetch('https://formspree.io/f/' + encodeURIComponent(CONFIG.formspree), { method: 'POST', body: fd, headers: { Accept: 'application/json' } })
      .then(function (r) { if (!r.ok) throw new Error('http ' + r.status); form.reset(); escribe(); if (E) E.enviado(); di('form.ok', true); track('contact-form-sent'); })
      .catch(function () { di('form.error', false); })
      .then(function () { enviar.disabled = false; });
  });

  /* ---------- scroll: en qué parada está el visitante */
  var paradas = $$('[data-parada]').map(function (el) { return { id: el.getAttribute('data-parada'), el: el, caja: el.classList.contains('velo') ? el : el.querySelector('.fija') }; });
  var enlaces = $$('#menu a').map(function (a) { return { a: a, el: $(a.getAttribute('href')) }; }), mapa = $$('#mapa a'), vh = innerHeight, tactil = matchMedia('(pointer:coarse)');
  function medir() { ancho = innerWidth;
    vh = tactil.matches ? $('#escena').offsetHeight || innerHeight : innerHeight; var max = raiz.scrollHeight - vh;
    paradas.forEach(function (p, i) {
      var r = p.el.getBoundingClientRect(); p.ini = i ? r.top + scrollY - vh * .10 : 0; p.fin = i === paradas.length - 1 ? max : Math.max(p.ini, r.bottom + scrollY - vh * .90);
      if (i === paradas.length - 1) p.ini = Math.min(p.ini, max - 1);
    });
    enlaces.forEach(function (x) { x.y = x.el.getBoundingClientRect().top + scrollY; });
    if (E && E.hueco) { var h = {}, a = Math.min(cab.offsetHeight, 74) + 6, T = { vekral: '.nombre', promptnow: '.nombre', cvclick: '.nombre', otros: 'h2', experiencia: 'h2', pie: '.retro' };
      paradas.forEach(function (p) { if (!T[p.id]) return; var y = p.el.querySelector(T[p.id]).offsetTop; if (p.id === 'pie') y -= Math.max(0, p.el.offsetHeight - vh); h[p.id] = [a, y - 8]; }); E.hueco(matchMedia(APILADA).matches ? h : null); }
    situa();
  }
  function s01(x) { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); }
  var pendiente = false;
  function situa() { guarda();
    pendiente = false; var y = scrollY, a = paradas[0], b = a, k = 0, pr = {}, i;
    for (i = 0; i < paradas.length; i++) {
      var p = paradas[i];
      if (y <= p.fin || i === paradas.length - 1) {
        if (y >= p.ini) { a = b = p; pr[p.id] = p.fin > p.ini ? Math.min(1, (y - p.ini) / (p.fin - p.ini)) : .5; }
        else { a = paradas[i - 1]; b = p; k = (y - a.fin) / Math.max(1, p.ini - a.fin); pr[a.id] = 1; pr[b.id] = 0; }
        break;
      }
    }
    paradas.forEach(function (p) { if (p.caja) { var v = p === a && p === b ? 1 : p === a ? 1 - s01(k * 2.1) : p === b ? s01((k - .5) * 2.1) : 0; if (p.v !== v) { p.v = v; p.caja.style.setProperty('--v', v.toFixed(3)); } } });
    var aqui = k < .5 ? a.id : b.id;
    if (E) E.situa(a.id, b.id, k, pr);
    if (aqui !== donde) { donde = aqui; if (donde !== 'otros' && activo && !ficha.open && !matchMedia(APILADA).matches) enciende(null); aplicaFoco(); }
    mapa.forEach(function (m) { m.getAttribute('data-ir') === aqui ? m.setAttribute('aria-current', 'true') : m.removeAttribute('aria-current'); });
    var act = null; enlaces.forEach(function (x) { if (x.y - y < vh * .5) act = x.a; });
    enlaces.forEach(function (x) { x.a === act ? x.a.setAttribute('aria-current', 'true') : x.a.removeAttribute('aria-current'); });
  }
  addEventListener('scroll', function () { if (!pendiente) { pendiente = true; requestAnimationFrame(situa); } }, { passive: true });
  var ancla = null, ancho; /* lo pone medir(): al arrancar, el navegador del teléfono aún no sabe su ancho */ // al girar el teléfono todo cambia de alto: se apunta qué se estaba leyendo para volver ahí
  function guarda() {
    if (innerWidth !== ancho || X || M) return; var c = innerHeight / 2;
    paradas.some(function (p) { var r = p.el.getBoundingClientRect(); if (r.top > c || r.bottom <= c) return false; ancla = { el: p.el, k: (c - r.top) / r.height }; return true; });
  }
  addEventListener('resize', function () {
    if (innerWidth !== ancho) { ancho = innerWidth; raiz.classList.add('gira'); setTimeout(function () { raiz.classList.remove('gira'); }, 80); if (ancla) { var r = ancla.el.getBoundingClientRect(); scrollTo({ top: scrollY + r.top + ancla.k * r.height - innerHeight / 2, behavior: 'instant' }); } }
    medir();
  });
  addEventListener('load', medir);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(medir);

  /* ---------- ratón sobre el escritorio: paralaje y aparatos que se pueden pulsar */
  var DESTINO = { movil: 'vekral', monitor: 'promptnow', portatil: 'cvclick', tpv: 'experiencia', lector: 'experiencia', macbook: 'vekral', movil2: 'otros', crt: 'pie', neon0: 'cvclick', neon1: 'promptnow', neon2: 'vekral' };
  var VISTAS = { intro: 1, 'sobre-mi': 1 }; // desde estas paradas, pulsar la ventana acerca a ella
  function libre(e) { return !e.target.closest('.fuera,a,button,input,select,textarea,label,.ticket,dialog,h1,h2,h3,p,dl,li,.vivo') && !document.querySelector('dialog[open]'); }
  addEventListener('pointermove', function (e) {
    if (!E || e.pointerType !== 'mouse') return; E.raton(e.clientX / innerWidth * 2 - 1, e.clientY / innerHeight * 2 - 1);
    if (X || M || saliendo) return; var ap = libre(e) ? E.aparatoEn(e.clientX, e.clientY) : null; document.body.classList.toggle('apunta', !!DESTINO[ap] || (!ap && libre(e) && porVentana(e)));
  }, { passive: true });
  function porVentana(e) { return VISTAS[donde] && E.ventanaEn && E.ventanaEn(e.clientX, e.clientY); }
  document.addEventListener('click', function (e) {
    if (!E || X || M || saliendo || !libre(e)) return; var ap = E.aparatoEn(e.clientX, e.clientY); if (!ap && porVentana(e)) return mira(); if (!DESTINO[ap]) return;
    if (ap === 'crt' && scrollY > paradas[paradas.length - 1].ini - vh * .3) return aXP();
    document.getElementById(DESTINO[ap]).scrollIntoView();
  });

  /* ---------- interruptor 3D y avisos */
  var fx = $('#fx-toggle'), aviso = $('#toast'), tAviso = 0;
  function avisa(m) { aviso.textContent = m; aviso.classList.add('show'); clearTimeout(tAviso); tAviso = setTimeout(function () { aviso.classList.remove('show'); }, 2200); }
  fx.addEventListener('click', function () { var v = fx.getAttribute('aria-checked') !== 'true'; fx.setAttribute('aria-checked', v ? 'true' : 'false'); if (E) E.pausa(!v); avisa(t(v ? 'toast.fx.on' : 'toast.fx.off')); });

  /* ---------- las otras dos páginas: la versión XP está dentro del ordenador antiguo, y la cámara entra en él; al diseño estático se va directo */
  function aXP() {
    var ido = false, ve = function () { if (!ido) { ido = true; location.href = 'xp.html'; } }, entra = E && !reducido && fx.getAttribute('aria-checked') === 'true';
    try { sessionStorage.setItem('pv-chosen', '1'); if (entra) sessionStorage.setItem('xp-boot', '1'); } catch (e) {} // si se ha visto encendido en la mesa, no arranca otra vez
    track('switch-xp'); if (!entra) return ve();
    raiz.classList.add('viaje'); document.body.style.overflow = 'hidden'; E.encender(true); E.entrarCRT(ve, scrollY > vh ? 1.6 : 2.5); setTimeout(ve, 6000);
  }
  var OTRAS = { estatico: 'estatica.html', texto: 'texto.html' };
  function aOtra(v) {
    try { if (localStorage.getItem('pv')) localStorage.setItem('pv', v); sessionStorage.setItem('pv-chosen', '1'); } catch (e) {}
    track('switch-' + v); location.href = OTRAS[v] + location.search;
  }
  $$('a.xp-link').forEach(function (a) { a.addEventListener('click', function (e) { e.preventDefault(); aXP(); }); });
  Object.keys(OTRAS).forEach(function (v) { $$('a.a-' + v).forEach(function (a) { a.addEventListener('click', function (e) { e.preventDefault(); aOtra(v); }); }); });
  // si se vuelve con el botón «atrás», la página se restaura limpia
  addEventListener('pageshow', function (e) { if (e.persisted) location.reload(); });

  /* ---------- Barcelona en directo: el tiempo entra en la escena y se nombra el avión que pasa por delante */
  var V = window.Directo, vivoC = $('#vivo'), avi = $('#avion'), prota = null, desde = 0, rutaP = null, fotog = 0, CON_CIELO = { intro: 1, lanes: 1, otros: 1, 'sobre-mi': 1 };
  function pintaVivo() {
    if (!V) return; $('#creditos').innerHTML = V.creditos(lang); var D = V.datos, w = D.tiempo; vivoC.hidden = !w && !D.vuelos.length; if (vivoC.hidden) return;
    $('#v-tit').textContent = t(D.simulado ? 'live.sim' : 'live.title'); $('#v-grados').textContent = w ? Math.round(w.grados) + '°' : ''; $('#v-cielo').textContent = V.fraseCielo(lang);
    var caja = $('#v-vuelo'), nom = '', r = ''; caja.hidden = !D.fuente;
    if (prota) { var m = V.mira(prota), q = V.fraseRuta(lang, rutaP), pos = V.frasePos(lang, prota, m); nom = V.nombre(prota, rutaP); r = q ? q + ', ' + pos : V.tipo(prota) ? V.tipo(prota) + ' ' + pos : pos.charAt(0).toUpperCase() + pos.slice(1); }
    else { nom = t('fly.none'); var c = D.vuelos.map(function (a) { return { a: a, m: V.mira(a) }; }).sort(function (x, y) { return x.m.km - y.m.km; })[0]; r = c ? V.texto(lang, 'fly.near', { v: V.nombre(c.a, null), d: V.num(c.m.km, lang), dir: V.hacia(lang, c.m.az) }) : t('fly.empty'); }
    $('#v-nombre').textContent = nom; $('#v-ruta').textContent = r;
    var f = ['Open-Meteo'].concat(D.fuente ? [D.fuente, 'adsbdb'] : []); $('#v-fuentes').innerHTML = V.texto(lang, 'live.data', { x: f.length > 1 ? f.slice(0, -1).map(function (n) { return V.enlace(n); }).join(', ') + ' ' + t('live.and') + ' ' + V.enlace(f[f.length - 1]) : V.enlace(f[0]) });
  }
  // de los que se ven por la ventana, el más cercano; se mantiene un rato para que no baile
  function eligeAvion() {
    var W = innerWidth, H = innerHeight, l = E && E.avionesALaVista ? E.avionesALaVista().filter(function (a) { return !a.detras && !a.tapado && a.x > 10 && a.x < W - 10 && a.y > 64 && a.y < H * .72; }) : V.datos.vuelos.map(function (a) { var m = V.mira(a); return { dato: a, id: a.id, dist: m.km * 1000, lon: m.lon, alto: m.alto }; }).filter(function (a) { return Math.abs(a.lon) < 24 && a.alto > .4 && a.alto < 13; });
    l.sort(function (a, b) { return a.dist - b.dist; }); var act = prota && l.filter(function (a) { return a.id === prota.id; })[0], nuevo = act && (Date.now() - desde < 15e3 || l[0] === act) ? act : l[0];
    if ((nuevo && nuevo.id) !== (prota && prota.id)) { desde = Date.now(); rutaP = null; if (nuevo) V.ruta(nuevo.dato, function (r) { if (prota && prota.id === nuevo.id) { rutaP = r; pintaVivo(); rotulo(); } }); }
    prota = nuevo ? nuevo.dato : null; pintaVivo(); rotulo();
  }
  function rotulo() { if (!prota) return; var q = V.fraseRuta(lang, rutaP); avi.firstElementChild.innerHTML = esc(V.nombre(prota, rutaP)) + (q ? '<small>' + esc(q) + '</small>' : ''); }
  var visto = -1, vistoF = -1;
  function sigueAvion() {
    fotog = requestAnimationFrame(sigueAvion); if (E && E.cuadros === visto) return; visto = E ? E.cuadros : -1; var ok = false; // solo cuando la escena se ha vuelto a dibujar
    if (E && prota && CON_CIELO[donde] && elegido && !document.querySelector('dialog[open]')) {
      var a = E.avionesALaVista().filter(function (x) { return x.id === prota.id; })[0];
      if (a && !a.detras && !a.tapado && a.x > 0 && a.x < innerWidth && a.y > 104 && a.y < innerHeight * .75) {
        var izq = a.x > innerWidth - 230, s = avi.firstElementChild, w = s.offsetWidth, x0 = izq ? a.x - w + 14 : a.x - 14, y1 = a.y - 38, y0 = y1 - s.offsetHeight; ok = true;
        $$('.velo > .flota, .fija > *:not(.vivo)').some(function (el) { var r = el.getBoundingClientRect(); if (r.width && r.bottom > y0 - 6 && r.top < a.y && r.right > x0 - 8 && r.left < x0 + w + 8 && +getComputedStyle(el.parentElement).opacity > .05) { ok = false; return true; } });
        avi.classList.toggle('izq', izq); avi.style.transform = 'translate(' + a.x.toFixed(1) + 'px,' + a.y.toFixed(1) + 'px)';
      }
    }
    avi.classList.toggle('on', ok);
  }
  function daDatos() { if (!E || !V || !E.tiempo) return; if (V.datos.tiempo) E.tiempo(V.datos.tiempo); if (V.datos.vuelos.length) E.vuelos(V.datos.vuelos); }
  if (V) {
    V.alCambiar(function (que) { if (E && que === 'tiempo') E.tiempo(V.datos.tiempo, V.puesto || M); if (E && que === 'vuelos') E.vuelos(V.datos.vuelos); que === 'vuelos' ? eligeAvion() : pintaVivo(); });
    V.inicia(); setInterval(function () { V.atento(!!CON_CIELO[donde]); if (V.datos.fuente) eligeAvion(); }, 2500);
  }

  /* ---------- salir por la ventana: la Barcelona que se recorre (fuente/explora.js) */
  var fu = $('#fuera'), mano = $('#fu-mano'), bSalir = $('#salir'), fFicha = $('#fu-ficha'), fAv = $('#fu-aviones'), pista = $('#fu-pista'), X = null, M = false, mi = $('#mirador'), saliendo = false, elegidoS = null, marca = null, cuadroF = 0;
  var SITIOS = ['sagrada', 'santpau', 'glories', 'arc', 'ciutadella', 'barceloneta', 'port', 'forum'], ALTOS = { arc: 30, sagrada: 172, glories: 144, arts: 154, mapfre: 154 };
  function dista(x, y) { var o = X.D.ojo, d = Math.hypot(x - o[0], y - o[1]); return d < 1000 ? Math.round(d / 10) * 10 + ' m' : (d / 1000).toLocaleString(lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + ' km'; }
  function pintaFuera() {
    if (!X) return; var s = E.sitios, w = V.datos.tiempo;
    $('#fu-sitios').innerHTML = SITIOS.map(function (k) { return '<button type="button" data-sitio="' + k + '" aria-pressed="' + (k === elegidoS) + '">' + esc(t('out.' + k)) + '<small>' + esc(dista(s[k][0], s[k][1])) + '</small></button>'; }).join('');
    $('#fu-datos').innerHTML = V.texto(lang, 'out.data', { k: V.enlace(t('foot.cad'), 'https://www.catastro.hacienda.gob.es/'), i: V.enlace('Institut Cartogràfic i Geològic de Catalunya'), l: V.enlace('CC BY 4.0') });
    $('#fu-ahora').innerHTML = w ? '<b>' + Math.round(w.grados) + '°</b>' + esc(V.fraseCielo(lang).split(innerWidth < 720 ? ', ' : '|')[0]) : ''; pista.textContent = t(matchMedia('(pointer:coarse)').matches ? 'out.hint2' : 'out.hint'); if (marca) llenaMarca();
  }
  function marcaSitio(k) { elegidoS = k; $$('#fu-sitios button').forEach(function (b) { var si = b.getAttribute('data-sitio') === k; b.setAttribute('aria-pressed', si ? 'true' : 'false'); if (si) b.scrollIntoView({ inline: 'center', block: 'nearest', behavior: reducido ? 'auto' : 'smooth' }); }); }
  function tocado() { pista.classList.add('ya'); }
  function llenaMarca() {
    var f = marca.f, tit, l = []; if (marca.sitio) { tit = t('out.' + marca.sitio); if (ALTOS[marca.sitio]) l.push(V.texto(lang, 'out.high', { n: ALTOS[marca.sitio] })); }
    else { tit = f.anio ? V.texto(lang, 'out.year', { a: f.anio }) : t('out.noyear'); if (f.plantas) l.push(V.texto(lang, f.plantas === 1 ? 'out.floor' : 'out.floors', { n: f.plantas })); if (marca.medido) l.push(V.texto(lang, 'out.high', { n: Math.round(f.z - f.base) })); }
    l.push(V.texto(lang, 'out.dist', { d: dista(marca.x, marca.y) })); fFicha.innerHTML = '<strong>' + esc(tit) + '</strong>' + esc(l.join(', '));
  }
  function desmarca() { marca = null; if (X) X.est.sel = -1; fFicha.classList.remove('on'); }
  function pulsa(px, py) {
    tocado(); var q = X.quien(px, py); if (!q) return desmarca();
    if (q.id >= 0 && X.fichas[q.id] && pasada() && X.fichas[q.id].anio > puestoP.epoca) return desmarca(); // entonces aún no estaba
    if (q.id >= 0 && X.fichas[q.id]) { var f = X.fichas[q.id]; marca = { f: f, x: f.x, y: f.y, z: f.z, medido: q.id < X.medidos }; X.est.sel = q.id; }
    else { var s = X.D.sitios, k = Object.keys(s).filter(function (k) { return q.z > s[k][2] + 6 && Math.hypot(q.x - s[k][0], q.y - s[k][1]) < 75; })[0]; if (!k) return desmarca(); X.est.sel = -1; marca = { sitio: k, x: s[k][0], y: s[k][1], z: s[k][2] + s[k][3] }; }
    llenaMarca(); fFicha.classList.add('on'); track('city-building');
  }
  function acercaA(px, py) { var q = X.quien(px, py); if (!q) return; tocado(); marcaSitio(null); var p = X.est.p; X.vuela(X.limita({ x: q.x, y: q.y, z: q.z, d: Math.max(190, p.d * .5), az: p.az, el: Math.max(p.el, 14) }), 1.6); }
  function rotulosFuera() {
    cuadroF = requestAnimationFrame(rotulosFuera); if (!X || E.cuadros === vistoF) return; vistoF = E.cuadros; var W = innerWidth, H = innerHeight;
    if (marca) { var a = X.enPantalla(marca.x, marca.y, marca.z), w = fFicha.offsetWidth, h = fFicha.offsetHeight, ve = !a.detras && a.x > -40 && a.x < W + 40 && a.y > 20 && a.y < H + 60; fFicha.style.visibility = ve ? '' : 'hidden'; fFicha.style.transform = 'translate(' + Math.min(W - w - 10, Math.max(10, a.x - w / 2)).toFixed(1) + 'px,' + Math.max(74, a.y - h - 28).toFixed(1) + 'px)'; }
    var l = X.aviones.filter(function (v) { return v.dato && v.d < 45000 && v.p[2] > v.d * .012; }).map(function (v) { return { v: v, s: X.avionEnPantalla(v.p) }; }).filter(function (q) { return !q.s.detras && q.s.x > 8 && q.s.x < W - 130 && q.s.y > 76 && q.s.y < H - 190; }).slice(0, 4);
    while (fAv.children.length < l.length) fAv.appendChild(document.createElement('span')); while (fAv.children.length > l.length) fAv.lastChild.remove();
    l.forEach(function (q, i) { var c = fAv.children[i], x = esc(V.nombre(q.v.dato, null)) + '<small>' + esc(V.num(Math.round(q.v.d / 1000), lang) + ' km, ' + V.num(Math.round(q.v.alt / 50) * 50, lang) + ' m') + '</small>'; if (c._x !== x) c.innerHTML = c._x = x; c.style.transform = 'translate(' + (q.s.x + 14).toFixed(1) + 'px,' + (q.s.y - 40).toFixed(1) + 'px)'; });
  }
  function dentro(v) { [$('#cab'), $('#mapa'), $('#top'), $('footer')].forEach(function (e) { if (e) e.inert = !v; }); raiz.classList.toggle('vacia', !v); }
  var volviendo = false;
  function sal() {
    if (!E || !E.salir || saliendo || volviendo || X) return; saliendo = true; track('city-open'); var tx = $('#salir-t'), n = -1; bSalir.setAttribute('aria-busy', 'true'); if (fx.getAttribute('aria-checked') !== 'true') fx.click();
    var pon = function (k) { var m = Math.round(k * 100); if (m !== n) { n = m; tx.textContent = V.texto(lang, 'out.load', { n: m }); if (m >= 100) mi.classList.remove('on'); } }; pon(0);
    E.salir(pon).then(function (x) {
      X = x; mi.hidden = true; pintaFuera(); marcaSitio('sagrada'); fu.hidden = false; pista.classList.remove('ya'); requestAnimationFrame(function () { fu.classList.add('on'); }); mano.focus({ preventScroll: true }); rotulosFuera(); try { history.pushState({ fuera: 1 }, ''); } catch (e) {}
    }).catch(function (e) { console.error(e); mi.classList.add('on'); avisa(t('out.err')); }).then(function () { saliendo = false; bSalir.removeAttribute('aria-busy'); tx.textContent = t('out.go'); });
  }
  function entra() {
    if (!X) return M && cierra(); cancelAnimationFrame(cuadroF); desmarca(); X.mandos.suelta(); X = null; fu.classList.remove('on'); setTimeout(function () { fu.hidden = true; }, 600);
    volviendo = true; E.volver(function () { if (!M) return; mi.hidden = false; requestAnimationFrame(function () { mi.classList.add('on'); }); bSalir.focus({ preventScroll: true }); }).then(function () { volviendo = false; if (!M) dentro(true); });
  }
  function vuelve() { if (history.state && history.state.fuera) history.back(); else entra(); }
  bSalir.addEventListener('click', sal); $('#fu-volver').addEventListener('click', vuelve);
  $('#fu-sitios').addEventListener('click', function (e) { var b = e.target.closest('[data-sitio]'); if (!b || !X) return; var k = b.getAttribute('data-sitio'), s = E.sitios[k]; tocado(); desmarca(); marcaSitio(k); track('city-' + k); X.est.girando = false; X.vuela({ x: s[0], y: s[1], z: s[2], d: s[3] * (innerWidth < innerHeight ? 1.35 : 1), az: s[4], el: s[5] }, 3.6, function () { if (X) X.est.girando = !reducido; }); });
  (function () { // un dedo o el ratón giran; dos dedos, o el botón derecho, desplazan; rueda y pellizco acercan
    var P = {}, n = 0, mov = 0, t0 = 0, ult = 0, sep = 0, cx = 0, cy = 0;
    function dos() { var k = Object.keys(P), a = P[k[0]], b = P[k[1]]; return { s: Math.hypot(a.x - b.x, a.y - b.y), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; }
    mano.addEventListener('contextmenu', function (e) { e.preventDefault(); });
    mano.addEventListener('pointerdown', function (e) { if (!X) return; try { mano.setPointerCapture(e.pointerId); } catch (x) {} P[e.pointerId] = { x: e.clientX, y: e.clientY }; n = Object.keys(P).length; if (n === 1) { mov = 0; t0 = e.timeStamp; } else { mov = 99; var d = dos(); sep = d.s; cx = d.x; cy = d.y; } mano.classList.add('coge'); });
    mano.addEventListener('pointermove', function (e) {
      if (!X) return; var p = P[e.pointerId]; if (!p) return; var dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY; mov += Math.abs(dx) + Math.abs(dy);
      if (n >= 2) { var d = dos(); if (sep > 0) X.mandos.acerca(Math.min(1.25, Math.max(.8, sep / Math.max(20, d.s))), d.x, d.y); X.mandos.corre(d.x - cx, d.y - cy); sep = d.s; cx = d.x; cy = d.y; marcaSitio(null); tocado(); }
      else if (mov > 5) { if (e.buttons & 6 || e.shiftKey) { X.mandos.corre(dx, dy); marcaSitio(null); } else X.mandos.gira(dx, dy); if (mov > 40) tocado(); }
    });
    function fin(e) { if (!P[e.pointerId]) return; delete P[e.pointerId]; var era = n; n = Object.keys(P).length; if (n) { sep = 0; return; } mano.classList.remove('coge'); if (X && era === 1 && e.type === 'pointerup' && mov < 7 && e.timeStamp - t0 < 450 && !e.button) { if (e.timeStamp - ult < 340) { ult = 0; acercaA(e.clientX, e.clientY); } else { ult = e.timeStamp; X.est.girando = false; pulsa(e.clientX, e.clientY); } } }
    mano.addEventListener('pointerup', fin); mano.addEventListener('pointercancel', fin);
    fu.addEventListener('wheel', function (e) { if (!X || e.target.closest('.fu-sitios')) return; e.preventDefault(); tocado(); X.mandos.acerca(Math.exp(Math.max(-60, Math.min(60, e.deltaY * (e.deltaMode ? 24 : 1))) * .0028), e.clientX, e.clientY); }, { passive: false });
    addEventListener('keydown', function (e) { if (!X) return; if (e.key === 'Escape') { e.preventDefault(); return vuelve(); } if (e.target.closest && e.target.closest('button') && !/^(Arrow|[+-])/.test(e.key)) return; if (!e.ctrlKey && !e.metaKey && !e.altKey && X.mandos.tecla(e.key, true)) { e.preventDefault(); tocado(); if (!/^Arrow(L|R)/.test(e.key)) marcaSitio(null); } });
    addEventListener('keyup', function (e) { if (X) X.mandos.tecla(e.key, false); }); addEventListener('blur', function () { if (X) X.mandos.suelta(); });
  })();

  /* ---------- junto a la ventana: cambiar el tiempo y pedirle a la IA que transforme la ciudad (fuente/ia.js entiende la frase y fuente/revolucion.js cambia la ciudad) */
  var bMira = $('#mirar'), pideA = $('#mi-frase'), dice = $('#mi-dice'), hazlo = $('#mi-hazlo'), ideas = $('#mi-ideas'), puestoP = { tiempo: null, cambios: {}, epoca: null }, respuesta = null, turnoP = 0, ultimaS = -1;
  var CIELOS = [null, 'despejado', 'nubes', 'lluvia', 'tormenta', 'niebla', 'nieve'];
  var EPOCAS = [1900, 1930, 1960, 1992, null, 2060, 2150, 3000], CIELO_IA = ['sol', 'nubes', 'cubierto', 'lluvia', 'tormenta', 'niebla', 'nieve'], cargaE = 1, Q = window.Mando;
  var SORPRESAS = [[1900, 'nubes'], [1930, 'niebla'], [1960, 'despejado'], [3000, 'nubes'], ['futuro', 'globos', 'despejado'], ['futuro', 'nubes'], ['gaudi', 'arcoiris', 'nubes'], ['flor', 'globos', 'despejado'], ['selva', 'arcoiris', 'nubes'], ['cuadro', 'nubes'], ['bloques', 'nubes'], ['otono', 'globos', 'nubes'], ['futuro', 'flor', 'nubes']];
  function nombreDe(k) { var m = ('|' + t('ia.names')).match(new RegExp('\\|' + k + ':([^|]+)')); return m ? m[1] : k; }
  function lista(l) { return l.length < 2 ? l.join('') : l.slice(0, -1).join(', ') + ' ' + (lang === 'es' && /^(<b>)?h?i(?!e)/i.test(l[l.length - 1]) ? 'e' : t('live.and')) + ' ' + l[l.length - 1]; }
  function pasada() { return !!puestoP.epoca && puestoP.epoca < Q.HOY; }
  function diceEpoca(y) { if (y > Q.HOY) return V.texto(lang, 'ep.fut', { y: y }); var p = cargaE < 1 ? null : E.enPie(y); return p == null ? V.texto(lang, 'ep.go', { y: y }) + (cargaE > 0 && cargaE < 1 ? ' ' + Math.round(cargaE * 100) + ' %' : '') : V.texto(lang, 'ep.past', { y: y, p: p }); }
  function pintaDice() {
    var r = respuesta, x = r && r.visto ? lista(r.visto.map(function (v) { return '<b>' + esc(nombreDe(v.k)) + '</b><i>' + Math.min(99, Math.round(v.v * 100)) + '&nbsp;%</i>'; })) : '';
    dice.innerHTML = !r ? esc(t('ia.start')) : r.tipo === 'epoca' ? esc(diceEpoca(r.y)) : r.tipo === 'pon' ? V.texto(lang, 'ia.got', { x: x }) : r.tipo === 'quita' ? V.texto(lang, 'ia.gone', { x: x }) : r.tipo === 'nada' && r.duda ? V.texto(lang, 'ia.maybe', { x: '<b>' + esc(nombreDe(r.duda)) + '</b>' }) : esc(t({ piensa: 'ia.think', nada: 'ia.none', calma: 'ia.calm', noche: 'ia.night', real: 'ia.real', error: 'ia.err' }[r.tipo] || 'ia.start'));
    $('#mi-real').hidden = !puestoP.tiempo && !puestoP.epoca && !Object.keys(puestoP.cambios).length; $('.mi-nota').textContent = t(pasada() ? 'ep.note' : 'ia.priv');
    $$('#mi-epoca button').forEach(function (b, i) { b.setAttribute('aria-pressed', EPOCAS[i] === puestoP.epoca ? 'true' : 'false'); }); cuenta();
    $$('#mi-cielo button').forEach(function (b, i) { b.setAttribute('aria-pressed', (CIELOS[i] || null) === puestoP.tiempo ? 'true' : 'false'); });
  }
  function pintaMirador() {
    var l = t('ia.s').split('|'); ideas.innerHTML = '<button type="button" class="azar">' + esc(t('ia.any')) + '</button>' + l.map(function (x) { return '<button type="button">' + esc(x) + '</button>'; }).join('');
    $('#mi-epoca').innerHTML = EPOCAS.map(function (y) { return '<button type="button">' + (y || esc(t('ep.now'))) + '</button>'; }).join('');
    $('#mi-cielo').innerHTML = t('ia.w').split('|').map(function (x) { return '<button type="button">' + esc(x) + '</button>'; }).join(''); pintaDice();
  }
  function aplicaP() { // pone en la escena lo que hay en puestoP
    V.cambia(puestoP.tiempo); var c = Object.assign({}, puestoP.cambios); if (puestoP.tiempo === 'nieve') c.nevada = 1; // si se pide que nieve, también cuaja
    var y = pasada() ? puestoP.epoca : null; raiz.classList.toggle('otra-epoca', !!puestoP.epoca); cargaE = y ? 0 : 1;
    return Promise.all([E.transforma(y ? {} : c), E.epoca(y, function (k) { if (y === puestoP.epoca) { cargaE = k; pintaDice(); } })]).catch(function (e) { console.error(e); respuesta = { tipo: 'error' }; pintaDice(); });
  }
  function ponEpoca(y, tiempo, mas) { // un año; null = hoy
    y = y == null ? null : Q.ajusta(y); if (y === Q.HOY) y = null; turnoP++; hazlo.removeAttribute('aria-busy'); puestoP = { tiempo: tiempo === undefined ? puestoP.tiempo : tiempo, epoca: y, cambios: y > Q.HOY ? Object.assign(Q.futuro(y), mas) : {} };
    respuesta = y ? { tipo: 'epoca', y: y } : puestoP.tiempo ? null : { tipo: 'real' }; track('year-' + (y || 'now')); var a = aplicaP(); pintaDice(); return a;
  }
  function pidePor(frase) {
    frase = frase.trim(); if (!frase || !E) return; var n = ++turnoP; respuesta = { tipo: 'piensa' }; pintaDice(); hazlo.setAttribute('aria-busy', 'true');
    E.piensa(frase, puestoP).then(function (r) {
      if (n !== turnoP) return; if (r.tipo === 'sorpresa') return sorprende(); var y = Q.anio(frase), ve = (r.visto || []).map(function (v) { return v.k; }), mas = {};
      if (y) { var seguro = r.tipo === 'pon' ? r.visto.filter(function (v) { return v.v > .8; }).map(function (v) { return v.k; }) : []; seguro.forEach(function (k) { if (r.cambios[k] && k !== 'futuro') mas[k] = r.cambios[k]; }); return ponEpoca(y, seguro.some(function (k) { return CIELO_IA.indexOf(k) >= 0; }) ? r.tiempo : undefined, mas); } // el año manda; de lo demás solo se suma lo que ha entendido con seguridad
      respuesta = r; track('ai-' + (r.tipo === 'pon' ? r.visto.map(function (v) { return v.k; }).join('-') : r.tipo));
      if (r.tipo === 'pon' || r.tipo === 'quita') puestoP = { tiempo: r.tiempo, cambios: r.cambios, epoca: ve.every(function (k) { return CIELO_IA.indexOf(k) >= 0; }) ? puestoP.epoca : null }; else if (r.tipo === 'real') puestoP = { tiempo: null, cambios: {}, epoca: null }; else return pintaDice();
      pintaDice(); return aplicaP();
    }).catch(function (e) { console.error(e); if (n === turnoP) { respuesta = { tipo: 'error' }; pintaDice(); } }).then(function () { if (n === turnoP) hazlo.removeAttribute('aria-busy'); });
  }
  function sorprende() {
    var i; do i = Math.floor(Math.random() * SORPRESAS.length); while (i === ultimaS); ultimaS = i; turnoP++; hazlo.removeAttribute('aria-busy'); track('ai-surprise');
    var c = {}, w = null; if (SORPRESAS[i][0] > 0) { pideA.value = ''; return ponEpoca(SORPRESAS[i][0], SORPRESAS[i][1]); } SORPRESAS[i].forEach(function (k) { if (CIELOS.indexOf(k) > 0) w = k; else c[k] = 1; }); puestoP = { tiempo: w, cambios: c, epoca: null }; pideA.value = '';
    var NOM = { despejado: 'sol' }, l = Object.keys(c).concat(w).map(function (k) { return '<b>' + esc(nombreDe(NOM[k] || k)) + '</b>'; }); respuesta = null; pintaDice(); dice.innerHTML = lista(l).replace(/^<b>(.)/, function (m, x) { return '<b>' + x.toUpperCase(); }) + '.'; cuenta(); aplicaP();
  }
  function teclado() { var v = window.visualViewport, k = v && M && v.scale < 1.05 ? innerHeight - v.height - v.offsetTop : 0; mi.classList.toggle('escribe', k > 80); mi.style.setProperty('--teclado', (k > 80 ? k : 0).toFixed(0) + 'px'); } // menos de 80 px no es un teclado: es un resto que Safari deja al cerrarlo
  function mira() {
    if (!E || !E.mirar || M || X || saliendo) return; M = true; track('window-open'); if (fx.getAttribute('aria-checked') !== 'true') fx.click();
    E.mirar(true); dentro(false); raiz.classList.add('mira'); pintaDice(); mi.hidden = false; requestAnimationFrame(function () { mi.classList.add('on'); });
    if (matchMedia('(pointer:fine)').matches) pideA.focus({ preventScroll: true }); else $('#mi-volver').focus({ preventScroll: true }); try { history.pushState({ mira: 1 }, ''); } catch (e) {}
  }
  function cierra() { if (!M) return; M = false; if (pasada() && matchMedia('(pointer:coarse)').matches) ponEpoca(null); /* en un móvil, el pasado solo mientras se mira */ if (E) { E.mirar(false); E.raton(0, 0); } raiz.classList.remove('mira'); mi.classList.remove('on'); setTimeout(function () { if (!M) mi.hidden = true; }, 600); dentro(true); bMira.focus({ preventScroll: true }); }
  function dejaDeMirar() { if (history.state && history.state.mira) history.back(); else cierra(); }
  bMira.addEventListener('click', mira); $('#mi-volver').addEventListener('click', dejaDeMirar);
  $('#mi-panel').addEventListener('submit', function (e) { e.preventDefault(); if (matchMedia('(pointer:coarse)').matches) pideA.blur(); pidePor(pideA.value); });
  ideas.addEventListener('click', function (e) { var b = e.target.closest('button'); if (!b) return; if (b.classList.contains('azar')) return sorprende(); pideA.value = b.textContent; pidePor(b.textContent); setTimeout(function () { ideas.appendChild(b); ideas.scrollLeft = 0; }, 260); }); // la que se usa pasa al final y asoman otras
  mi.addEventListener('wheel', function (e) { var f = e.target.closest('.mi-fila'); if (f && !e.shiftKey && Math.abs(e.deltaY) > Math.abs(e.deltaX)) { e.preventDefault(); f.scrollLeft += e.deltaY; } }, { passive: false });
  $('#mi-epoca').addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) { pideA.value = ''; ponEpoca(EPOCAS[$$('#mi-epoca button').indexOf(b)]); } });
  $('#mi-cielo').addEventListener('click', function (e) { var b = e.target.closest('button'); if (!b) return; var i = $$('#mi-cielo button').indexOf(b); puestoP.tiempo = CIELOS[i]; if (!respuesta || !(respuesta.visto || respuesta.y)) respuesta = null; track('weather-' + (CIELOS[i] || 'live')); pintaDice(); aplicaP(); });
  $('#mi-real').addEventListener('click', function () { turnoP++; puestoP = { tiempo: null, cambios: {}, epoca: null }; respuesta = { tipo: 'real' }; pideA.value = ''; pintaDice(); aplicaP(); pideA.focus({ preventScroll: true }); });
  addEventListener('keydown', function (e) { if (M && !X && !saliendo && e.key === 'Escape') { e.preventDefault(); dejaDeMirar(); } });
  (function () { // con el dedo se arrastra para mirar a los lados; con el ratón basta con moverlo
    var rx = 0, ry = 0, p = null; mi.addEventListener('pointerdown', function (e) { if (e.pointerType !== 'mouse' && !e.target.closest('button,.mi-panel')) p = e; });
    mi.addEventListener('pointermove', function (e) { if (!p || e.pointerId !== p.pointerId || !E) return; rx = Math.max(-1, Math.min(1, rx - (e.clientX - p.clientX) / innerWidth * 1.6)); ry = Math.max(-1, Math.min(1, ry - (e.clientY - p.clientY) / innerHeight * 1.6)); p = e; E.raton(rx, ry); });
    ['pointerup', 'pointercancel'].forEach(function (k) { mi.addEventListener(k, function () { p = null; }); });
    if (window.visualViewport) ['resize', 'scroll'].forEach(function (k) { visualViewport.addEventListener(k, teclado); });
  })();

  /* ---------- el QR: un móvil hace de mando (mando.html). Todo lo que llega de él pasa por las mismas funciones que los botones de aquí */
  var enlace = null, mandos = 0, citaC = 0, sitioQR = matchMedia('(min-width:1081px) and (min-height:620px) and (pointer:fine)');
  function cuenta() { if (!enlace || !mandos || citaC) return; citaC = setTimeout(function () { citaC = 0; enlace.manda({ k: 'estado', l: lang, tiempo: puestoP.tiempo, epoca: puestoP.epoca, cambios: Object.keys(puestoP.cambios).length, dice: respuesta || puestoP.tiempo ? dice.textContent.replace(/(\D)(\d+\s%)/g, '$1 $2').replace(/  +/g, ' ').slice(0, 200) : '' }); }, 120); }
  function pintaQR() { $$('[data-qr]').forEach(function (q) { q.classList.toggle('con', mandos > 0); q.querySelector('b').textContent = t(mandos ? 'qr.on' : 'qr.t'); q.querySelector('span').textContent = t(mandos ? 'qr.ons' : 'qr.s'); }); }
  function llega(m) {
    if (m.k === 'mandos') { var n = m.n | 0; if (n > mandos && !M && !X && E) mira(); mandos = n; pintaQR(); return cuenta(); }
    if (!E || !E.epoca) return; if (m.k === 'hola') return cuenta(); if (!M && !X) mira();
    if (m.k === 'epoca') { pideA.value = ''; ponEpoca(m.v > 0 ? +m.v : null); }
    else if (m.k === 'tiempo') { var i = CIELOS.indexOf(m.v || null); if (i >= 0) $$('#mi-cielo button')[i].click(); }
    else if (m.k === 'frase') { pideA.value = String(m.v || '').slice(0, 140); pidePor(pideA.value); }
    else if (m.k === 'azar') sorprende(); else if (m.k === 'real') $('#mi-real').click();
  }
  function abreSala() {
    var local = /^(localhost|127\.|\[::1\])/.test(location.hostname), url = (local && new URLSearchParams(location.search).get('sala')) || CONFIG.sala, sec = null; if (!url || enlace || !Q || !sitioQR.matches || !window.isSecureContext) return;
    try { sec = sessionStorage.getItem('sala'); } catch (e) {} if (!/^[\w-]{24}$/.test(sec || '')) { sec = Q.secreto(); try { sessionStorage.setItem('sala', sec); } catch (e) {} } enlace = { manda: function () {} };
    Q.clave(sec).then(function (id) {
      var a = (local ? CONFIG.web + 'mando' : new URL('mando', location.href).href.split(/[?#]/)[0]) + '#' + id, svg = Q.dibuja(a); $$('.qr-c').forEach(function (e) { e.innerHTML = svg; e.dataset.va = a; }); // sin «.html»: cuanto más corta, menos denso el código
      enlace = Q.sala(url, id, 'pantalla', llega, function (v) { if (!v) mandos = 0; $$('[data-qr]').forEach(function (q) { q.hidden = !v; }); pintaQR(); medir(); }, sec);
    });
  }
  sitioQR.addEventListener('change', function () { if (E) abreSala(); });

  /* ---------- elección inicial */
  var vp = $('#vpick');
  var encendida = raiz.classList.contains('encendida'); try { sessionStorage.removeItem('desde-xp'); } catch (e) {}
  function empieza() { elegido = true; if (E) E.encender(encendida || scrollY > vh * .6); }
  $$('.vp-opt').forEach(function (b) {
    b.addEventListener('click', function () {
      var c = b.getAttribute('data-choose');
      try { sessionStorage.setItem('pv-chosen', '1'); if ($('#vp-remember').checked) localStorage.setItem('pv', c); } catch (e) {}
      track('choose-' + c); if (OTRAS[c]) return aOtra(c); vp.close();
    });
  });
  vp.addEventListener('close', function () { try { sessionStorage.setItem('pv-chosen', '1'); } catch (e) {} empieza(); });
  var pv = null, ya = null; try { pv = localStorage.getItem('pv') === 'interactivo'; ya = sessionStorage.getItem('pv-chosen'); } catch (e) {}
  if (!pv && !ya && !location.hash) vp.showModal(); else elegido = true;

  aplicaIdioma(); medir(); setTimeout(function () { track('lang-' + lang); }, 1500);

  /* ---------- la escena se carga después de pintar la página */
  function textosEscena(l) {
    var s = STR[l];
    return {
      proyecto: function (k) { return PROJECTS[k][l] || PROJECTS[k].es; },
      correo: { asunto: s['contact.screen'], para: s['contact.to'], de: s['contact.from'], motivo: s['form.reason'] },
      tpv: { titulo: 'Comerzzia Nextt', fechas: s['exp.dates'], stack: s['exp.stack'].split(' · '), lineas: [s['exp.t1'], s['exp.t2'], s['exp.t4']], total: s['exp.total'], anios: s['exp.years'] },
      pulsera: { titulo: s['watch.t'], texto: s['watch.b'] }, ia: s['cv.pick'],
      crt: { frase: s['intro.title'], inicio: s['xp.start'] },
      radar: { sin: s['radar.off'], vivo: s['radar.live'], ficha: function (a, km) { return { vuelo: a.vuelo, linea: V.linea(a.vuelo) || V.tipo(a) || '', alto: V.num(Math.round(a.alt / 50) * 50, l) + ' m', vel: V.num(a.vel * 3.6, l) + ' km/h', dist: V.num(Math.max(1, km), l) + ' km' }; } }
    };
  }
  var caja3d = $('#escena');
  function destapa() { raiz.classList.remove('sale', 'viaje'); }
  function sin3d() { bMira.hidden = true; caja3d.classList.add('sin3d'); fx.hidden = true; destapa(); }
  if (raiz.classList.contains('sale')) setTimeout(function () { if (!E) destapa(); }, 7000); // si la escena tarda, se entra como siempre
  // si el sistema le quita la gráfica a la página (pasa en teléfonos al volver de otra aplicación), se monta otra vez con un lienzo nuevo cuando se vuelva a ver
  var caidas = 0;
  function otraVez() {
    var va = function () { if (document.hidden) return; document.removeEventListener('visibilitychange', va); setTimeout(function () { var c = caja3d.querySelector('canvas'), n = c.cloneNode(false); n.removeAttribute('style'); c.replaceWith(n); fx.hidden = false; caja3d.classList.remove('sin3d'); raiz.classList.add('encendida'); encendida = true; monta(); }, 1200); };
    document.addEventListener('visibilitychange', va); va();
  }
  function carga() {
    adelanta(); var s = document.createElement('script'); s.src = 'escena.js'; s.onerror = sin3d; s.onload = monta; document.body.appendChild(s);
  }
  function adelanta() { // lo que la escena va a pedir seguro, a la vez que su código
    if (!(innerWidth / innerHeight < .6)) return; var L = ['malla.gz', 'oficina-m/oficina.json', 'ciudad-m/ciudad.json', 'ciudad-m/cielo.avif', 'ciudad-m/sol.avif', 'ciudad-m/mascaras.avif', 'ciudad-m/dist.avif', 'ciudad-m/coches.bin']; if (donde === 'intro') L = L.concat(['oficina-m/intro_alfa.avif', 'oficina-m/intro_cielo.avif', 'oficina-m/intro_sol.avif', 'oficina-m/intro_pantalla.avif', 'oficina-m/intro_neon.avif']);
    L.forEach(function (f) { var l = document.createElement('link'); l.rel = 'preload'; l.as = 'fetch'; l.crossOrigin = 'anonymous'; l.href = 'capas/' + f; document.head.appendChild(l); });
  }
  function monta() {
    window.Escena.crear({ lienzo: caja3d.querySelector('canvas'), reducido: reducido, textos: textosEscena, directo: function () { return V && V.datos; }, desde: donde || 'intro', alFallar: function (porque) { E = null; if (porque === 'perdido' && caidas++ < 2) otraVez(); bMira.hidden = true; if (M) cierra(); if (X) { X = null; cancelAnimationFrame(cuadroF); fu.hidden = true; fu.classList.remove('on'); } dentro(true); cancelAnimationFrame(fotog); avi.classList.remove('on'); caja3d.classList.remove('viva'); sin3d(); } }).then(function (api) {
      if (!api) return sin3d();
      E = api; window.__escena = api; bMira.hidden = !api.mirar; E.idioma(lang); daDatos(); if (V && V.hayVuelos && !reducido) sigueAvion(); escribe(); caja3d.classList.add('viva'); medir(); aplicaFoco(); if (elegido) empieza(); abreSala(); if (location.hash === '#ventana') { history.replaceState(null, '', location.pathname + location.search); mira(); }
      if (caidas && (puestoP.tiempo || puestoP.epoca || Object.keys(puestoP.cambios).length)) aplicaP(); // se había caído: vuelve con el tiempo y la época que tenía
      if (raiz.classList.contains('sale')) E.salirCRT(function () { raiz.classList.remove('viaje'); }, 2.4).then(function () { raiz.classList.remove('sale'); });
    }).catch(function (e) { console.error(e); sin3d(); });
  }
  if (navigator.connection && navigator.connection.saveData) sin3d();   // ahorro de datos: se queda la imagen fija
  else if (document.readyState === 'complete') setTimeout(carga, 60); else addEventListener('load', function () { setTimeout(carga, 60); });
})();
