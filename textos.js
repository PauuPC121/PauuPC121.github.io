/* Textos y datos del portafolio. Los usan todas las páginas (index.html, el diseño interactivo; estatica.html, el estático; texto.html, el archivo de texto; y xp.html, lo que guarda el ordenador antiguo):
   se edita aquí una sola vez, siempre en los tres idiomas (es, ca, en). */
window.PF = (function () {
  var CONFIG = {
    formspree: "maejegbg",
    linkedin: "",
    cvUrl: "",
    goatcounter: "pauupc121",
    vuelos: "https://vuelos.promptnow.app",   // intermediario de vuelos (fuente/vuelos); vacío = sin vuelos
    sala: "wss://vuelos.promptnow.app/sala/",   // une la web con el móvil que escanea el QR (mismo servicio); vacío = sin QR
    web: "https://pau-portafolio.pages.dev/"   // a dónde lleva el QR cuando la web se ve en local
  };

  /* Los destacados van primero; el orden es el de navegación de la ficha. */
  var PROJECTS = {
    vekral: {
      featured: true, isCase: true, year: "2026", live: "https://vekral.app/", cta: "https://vekral.app/pedir-acceso", liveKind: "landing",
      tags: ["Next.js 16", "Supabase", "PWA", "RGPD"],
      es: {
        title: "Vekral", status: "En producción", category: "SaaS para entrenadores personales",
        line: "El entrenador escribe la rutina y la dieta en el ordenador; su cliente las sigue en el móvil, serie a serie, incluso sin cobertura.",
        problem: "Muchos entrenadores personales llevan a sus clientes entre Excel, PDF y mensajes, con los datos de salud sin proteger.",
        built: [
          "Landing y app (PWA) en Next.js 16 con Supabase: cada entrenador solo ve a sus clientes gracias a RLS, con tests de aislamiento en pgTAP.",
          "Registro de series en vivo y sin conexión, con esfuerzo percibido (RPE), aviso de récord y nota para el entrenador.",
          "Dietas con varias opciones por comida y sus macros, periodización semana a semana y PDF imprimible.",
          "Llamadas que el cliente reserva por su cuenta, dentro del cupo mensual de su plan.",
          "Fotos sin EXIF, consentimiento aplicado en la base de datos y exportación o borrado de datos según el RGPD."
        ],
        result: "Publicada en vekral.app con acceso por invitación. Antes se llamaba CoachOS."
      },
      ca: {
        title: "Vekral", status: "En producció", category: "SaaS per a entrenadors personals",
        line: "L'entrenador escriu la rutina i la dieta a l'ordinador; el seu client les segueix al mòbil, sèrie a sèrie, fins i tot sense cobertura.",
        problem: "Molts entrenadors personals porten els clients entre Excel, PDF i missatges, amb les dades de salut sense protegir.",
        built: [
          "Landing i app (PWA) en Next.js 16 amb Supabase: cada entrenador només veu els seus clients gràcies a RLS, amb tests d'aïllament en pgTAP.",
          "Registre de sèries en viu i sense connexió, amb esforç percebut (RPE), avís de rècord i nota per a l'entrenador.",
          "Dietes amb diverses opcions per àpat i els seus macros, periodització setmana a setmana i PDF imprimible.",
          "Trucades que el client reserva pel seu compte, dins el límit mensual del seu pla.",
          "Fotos sense EXIF, consentiment aplicat a la base de dades i exportació o esborrament de dades segons el RGPD."
        ],
        result: "Publicada a vekral.app amb accés per invitació. Abans es deia CoachOS."
      },
      en: {
        title: "Vekral", status: "Live", category: "SaaS for personal trainers",
        line: "The trainer writes the workout and meal plan on a computer; the client follows them on their phone, set by set, even offline.",
        problem: "Many personal trainers manage their clients across Excel, PDFs and chat messages, with health data left unprotected.",
        built: [
          "Landing page and app (PWA) in Next.js 16 with Supabase: each trainer only sees their own clients thanks to RLS, with isolation tests in pgTAP.",
          "Live, offline-ready set logging with perceived effort (RPE), personal-record alerts and a note for the trainer.",
          "Meal plans with several options per meal and their macros, week-by-week periodisation and a printable PDF.",
          "Calls that clients book themselves, within their plan's monthly quota.",
          "Photos stripped of EXIF, consent enforced in the database, and GDPR export or deletion."
        ],
        result: "Live at vekral.app with invite-only access. It used to be called CoachOS."
      }
    },
    promptnow: {
      featured: true, isCase: true, year: "2026", live: "https://promptnow.app/",
      tags: ["Next.js 16", "Firebase", "MCP", "next-intl"],
      es: {
        title: "PromptNow", status: "En producción", category: "Prompts a medida para IA",
        line: "Respondes unas preguntas y te llevas un prompt hecho para ChatGPT, Claude o Gemini. 246 prompts, 6 idiomas y servidor MCP público.",
        problem: "Para que la IA te prepare un buen menú, un viaje o un vídeo hay que darle los detalles justos, y casi nadie acierta a la primera.",
        built: [
          "246 prompts en 13 categorías, 99 de ellos para vídeo con IA. Cada uno tiene su formulario validado y su generador.",
          "Prompts por temporada: la portada cambia sola con Navidad, San Valentín o la vuelta al cole.",
          "Servidor MCP público con tres herramientas, para que Claude o ChatGPT busquen y preparen el prompt en la conversación.",
          "Next.js 16 en Firebase, con inicio de sesión con Google, límites de uso y seis idiomas."
        ],
        result: "En producción y gratis en promptnow.app. Con el mismo flujo se han publicado 34 reels."
      },
      ca: {
        title: "PromptNow", status: "En producció", category: "Prompts a mida per a IA",
        line: "Respons unes preguntes i t'endús un prompt fet per a ChatGPT, Claude o Gemini. 246 prompts, 6 idiomes i servidor MCP públic.",
        problem: "Perquè la IA et prepari un bon menú, un viatge o un vídeo cal donar-li els detalls justos, i gairebé ningú no l'encerta a la primera.",
        built: [
          "246 prompts en 13 categories, 99 dels quals per a vídeo amb IA. Cadascun té el seu formulari validat i el seu generador.",
          "Prompts per temporada: la portada canvia sola amb Nadal, Sant Valentí o la tornada a l'escola.",
          "Servidor MCP públic amb tres eines, perquè Claude o ChatGPT busquin i preparin el prompt dins la conversa.",
          "Next.js 16 a Firebase, amb inici de sessió de Google, límits d'ús i sis idiomes."
        ],
        result: "En producció i gratuïta a promptnow.app. Amb el mateix flux s'han publicat 34 reels."
      },
      en: {
        title: "PromptNow", status: "Live", category: "Tailored AI prompts",
        line: "Answer a few questions and leave with a finished prompt for ChatGPT, Claude or Gemini. 246 prompts, 6 languages and a public MCP server.",
        problem: "To get a good meal plan, trip or video out of AI you have to give it the right details, and hardly anyone manages that first time.",
        built: [
          "246 prompts across 13 categories, 99 of them for AI video. Each has its own validated form and generator.",
          "Seasonal prompts: the home page changes by itself for Christmas, Valentine's Day or back to school.",
          "A public MCP server with three tools, so Claude or ChatGPT can find and prepare the prompt inside the chat.",
          "Next.js 16 on Firebase, with Google sign-in, usage limits and six languages."
        ],
        result: "Live and free at promptnow.app. 34 reels have been published with the same workflow."
      }
    },
    cvclick: {
      featured: true, isCase: true, year: "2026", live: "https://cvclick.app/",
      tags: ["Next.js", "Cloudflare", "PDF", "DOCX", "ATS"],
      es: {
        title: "CVclick", status: "En producción", category: "Creador de currículums",
        line: "Haz tu CV gratis y descárgalo en PDF o Word, sin pagar al final. 14 diseños y 22 idiomas.",
        problem: "Muchos creadores de CV «gratis» cobran justo al descargar el PDF, y bastantes diseños no los leen bien los filtros ATS de las empresas.",
        built: [
          "Vista previa en tiempo real y cambio de diseño en un clic sin reescribir nada.",
          "PDF con texto seleccionable real y Word editable; 10 de los 14 diseños son legibles por ATS.",
          "Comprobador ATS, comparador del CV con una oferta y CV en código QR, sin registro.",
          "API y servidor MCP para que un asistente de IA prepare el borrador y tú lo termines en la web.",
          "Privacidad: se borran los metadatos GPS de las fotos y el enlace público solo existe si lo activas."
        ],
        result: "En producción en cvclick.app: gratis y sin tarjeta. En pruebas, la adaptación del CV a una oferta con IA, con un verificador que bloquea cualquier dato que no esté en el original."
      },
      ca: {
        title: "CVclick", status: "En producció", category: "Creador de currículums",
        line: "Fes el teu CV gratis i descarrega'l en PDF o Word, sense pagar al final. 14 dissenys i 22 idiomes.",
        problem: "Molts creadors de CV «gratuïts» cobren just en descarregar el PDF, i bastants dissenys no els llegeixen bé els filtres ATS de les empreses.",
        built: [
          "Previsualització en temps real i canvi de disseny en un clic sense reescriure res.",
          "PDF amb text seleccionable real i Word editable; 10 dels 14 dissenys són llegibles per ATS.",
          "Comprovador ATS, comparador del CV amb una oferta i CV en codi QR, sense registre.",
          "API i servidor MCP perquè un assistent d'IA prepari l'esborrany i tu l'acabis al web.",
          "Privacitat: s'esborren les metadades GPS de les fotos i l'enllaç públic només existeix si l'actives."
        ],
        result: "En producció a cvclick.app: gratuït i sense targeta. En proves, l'adaptació del CV a una oferta amb IA, amb un verificador que bloqueja qualsevol dada que no sigui a l'original."
      },
      en: {
        title: "CVclick", status: "Live", category: "CV builder",
        line: "Make your CV for free and download it as PDF or Word, with no charge at the end. 14 designs, 22 languages.",
        problem: "Many \"free\" CV builders charge you right at the PDF download, and plenty of designs can't be read properly by companies' ATS filters.",
        built: [
          "Live preview and one-click design switching without rewriting anything.",
          "PDF with real selectable text and editable Word; 10 of the 14 designs are ATS-readable.",
          "ATS checker, CV-to-job-ad comparison and a QR-code CV, no sign-up needed.",
          "API and MCP server, so an AI assistant can prepare the draft and you finish it on the site.",
          "Privacy: GPS metadata is stripped from photos and the public link only exists if you turn it on."
        ],
        result: "Live at cvclick.app: free, no card required. In testing: tailoring your CV to a job ad with AI, with a verifier that blocks any data that isn't in the original."
      }
    },
    puntual: {
      year: "2026", tags: ["Fastify", "Next.js", "PostgreSQL"],
      es: { title: "Puntual", status: "En desarrollo", category: "Reservas para restaurantes",
        line: "Reservas online y panel de sala en tiempo real para restaurantes, con lista de espera y avisos.",
        highlights: ["Web de reservas para el cliente y panel de sala en tiempo real para el equipo.", "Motor de disponibilidad propio, sin dependencias.", "Avisos por email y push, solicitudes de grupos y roles del equipo."] },
      ca: { title: "Puntual", status: "En desenvolupament", category: "Reserves per a restaurants",
        line: "Reserves en línia i panell de sala en temps real per a restaurants, amb llista d'espera i avisos.",
        highlights: ["Web de reserves per al client i panell de sala en temps real per a l'equip.", "Motor de disponibilitat propi, sense dependències.", "Avisos per email i push, sol·licituds de grups i rols de l'equip."] },
      en: { title: "Puntual", status: "In development", category: "Restaurant bookings",
        line: "Online bookings and a live floor view for restaurants, with a waiting list and alerts.",
        highlights: ["Booking site for guests and a real-time floor panel for the team.", "In-house availability engine with no dependencies.", "Email and push alerts, group requests and team roles."] }
    },
    parkingking: {
      year: "2026", tags: ["Expo", "Next.js", "PostGIS", "Stripe Connect"],
      es: { title: "ParkingKing", status: "En desarrollo", category: "Alquiler de parking entre particulares",
        line: "Plazas de parking entre particulares: buscas en el mapa, hablas por chat y pagas en la app. Empieza por Barcelona.",
        highlights: ["La dirección exacta no se enseña hasta que hay una reserva aceptada.", "App móvil con Expo y web con Next.js, con tipos y validaciones compartidos.", "Pagos con Stripe Connect y búsqueda por radio con PostGIS."] },
      ca: { title: "ParkingKing", status: "En desenvolupament", category: "Lloguer de pàrquing entre particulars",
        line: "Places de pàrquing entre particulars: busques al mapa, parles per xat i pagues a l'app. Comença per Barcelona.",
        highlights: ["L'adreça exacta no s'ensenya fins que hi ha una reserva acceptada.", "App mòbil amb Expo i web amb Next.js, amb tipus i validacions compartits.", "Pagaments amb Stripe Connect i cerca per radi amb PostGIS."] },
      en: { title: "ParkingKing", status: "In development", category: "Peer-to-peer parking rental",
        line: "Rent a parking space straight from its owner: search the map, chat and pay in the app. Starting in Barcelona.",
        highlights: ["The exact address stays hidden until a booking is accepted.", "Mobile app in Expo and website in Next.js, with shared types and validation.", "Stripe Connect payments and radius search with PostGIS."] }
    },
    extraelocal: {
      year: "2026", tags: ["Python", "OCR", "Ollama"],
      es: { title: "ExtraeLocal", status: "IA local", category: "IA local para oficinas",
        line: "Convierte facturas y albaranes en datos estructurados (JSON) sin que el documento salga del ordenador.",
        highlights: ["OCR local (Tesseract o PaddleOCR) y modelo local opcional (Ollama o Qwen2.5-VL).", "Cruza importes, NIF, IBAN y fechas; si algo no cuadra, pide revisión humana.", "Sin telemetría ni llamadas a servicios externos."] },
      ca: { title: "ExtraeLocal", status: "IA local", category: "IA local per a oficines",
        line: "Converteix factures i albarans en dades estructurades (JSON) sense que el document surti de l'ordinador.",
        highlights: ["OCR local (Tesseract o PaddleOCR) i model local opcional (Ollama o Qwen2.5-VL).", "Creua imports, NIF, IBAN i dates; si alguna cosa no quadra, demana revisió humana.", "Sense telemetria ni crides a serveis externs."] },
      en: { title: "ExtraeLocal", status: "Local AI", category: "Local AI for offices",
        line: "Turns invoices and delivery notes into structured data (JSON) without the document ever leaving the computer.",
        highlights: ["Local OCR (Tesseract or PaddleOCR) and an optional local model (Ollama or Qwen2.5-VL).", "Cross-checks totals, tax IDs, IBAN and dates; anything that doesn't add up goes to human review.", "No telemetry and no calls to external services."] }
    },
    mindai: {
      year: "2026", tags: ["SwiftUI", "Kotlin", "SQLCipher"],
      es: { title: "MindAI", status: "En desarrollo", category: "App nativa para iOS y Android",
        line: "Diario emocional cifrado: lo que escribes no sale del móvil. Sin cuentas, sin nube y sin rastreo.",
        highlights: ["Dos apps nativas con el mismo diseño: SwiftUI en iOS y Kotlin con Compose en Android.", "Base de datos y fotos cifradas; en iOS, bloqueo con Face ID, Touch ID o código.", "Calendario de emociones, búsqueda y líneas de apoyo a un toque desde cualquier pantalla."] },
      ca: { title: "MindAI", status: "En desenvolupament", category: "App nativa per a iOS i Android",
        line: "Diari emocional xifrat: el que escrius no surt del mòbil. Sense comptes, sense núvol i sense rastreig.",
        highlights: ["Dues apps natives amb el mateix disseny: SwiftUI a iOS i Kotlin amb Compose a Android.", "Base de dades i fotos xifrades; a iOS, bloqueig amb Face ID, Touch ID o codi.", "Calendari d'emocions, cerca i línies de suport a un toc des de qualsevol pantalla."] },
      en: { title: "MindAI", status: "In development", category: "Native app for iOS and Android",
        line: "Encrypted mood journal: what you write never leaves your phone. No accounts, no cloud, no tracking.",
        highlights: ["Two native apps sharing one design: SwiftUI on iOS and Kotlin with Compose on Android.", "Encrypted database and photos; on iOS, locked with Face ID, Touch ID or a passcode.", "Emotion calendar, search and helplines one tap away from any screen."] }
    },
    prospector: {
      year: "2026", tags: ["FastAPI", "n8n", "PostgreSQL"],
      es: { title: "Prospector B2B", status: "Servidor propio", category: "IA para ventas B2B",
        line: "Encuentra empresas en fuentes públicas y prepara propuestas con evidencias, siempre con revisión humana.",
        highlights: ["Solo fuentes públicas permitidas (OpenStreetMap, SearXNG local).", "Puntúa cada empresa solo con evidencias y no envía nada por su cuenta.", "Control del gasto en Claude con caché de prompts y Batch API."] },
      ca: { title: "Prospector B2B", status: "Servidor propi", category: "IA per a vendes B2B",
        line: "Troba empreses en fonts públiques i prepara propostes amb evidències, sempre amb revisió humana.",
        highlights: ["Només fonts públiques permeses (OpenStreetMap, SearXNG local).", "Puntua cada empresa només amb evidències i no envia res pel seu compte.", "Control de la despesa en Claude amb memòria cau de prompts i Batch API."] },
      en: { title: "Prospector B2B", status: "Self-hosted", category: "AI for B2B sales",
        line: "Finds companies in public sources and drafts evidence-backed proposals, always with human review.",
        highlights: ["Only permitted public sources (OpenStreetMap, local SearXNG).", "Scores each company only on evidence, and never sends anything on its own.", "Claude spend control with prompt caching and the Batch API."] }
    },
    webs: {
      year: "2026", tags: ["Next.js", "HTML", "CSS", "Vercel"],
      es: { title: "Webs para negocios locales", status: "Webs", category: "Webs en Barcelona",
        line: "Webs para negocios de la zona: FastWash Maresme y TapiClean, más una demo para el restaurante Ca l'Andreu.",
        highlights: ["FastWash Maresme: landing con un vídeo de portada que avanza con el scroll.", "TapiClean: Next.js estático, formulario y textos legales según la LSSI-CE y el RGPD.", "Ca l'Andreu: maqueta de demostración con carta, menú del día, galería y reservas."] },
      ca: { title: "Webs per a negocis locals", status: "Webs", category: "Webs a Barcelona",
        line: "Webs per a negocis de la zona: FastWash Maresme i TapiClean, més una demo per al restaurant Ca l'Andreu.",
        highlights: ["FastWash Maresme: landing amb un vídeo de portada que avança amb el desplaçament.", "TapiClean: Next.js estàtic, formulari i textos legals segons la LSSI-CE i el RGPD.", "Ca l'Andreu: maqueta de demostració amb carta, menú del dia, galeria i reserves."] },
      en: { title: "Websites for local businesses", status: "Websites", category: "Websites in Barcelona",
        line: "Sites for local businesses: FastWash Maresme and TapiClean, plus a demo for Ca l'Andreu restaurant.",
        highlights: ["FastWash Maresme: landing page with a hero video that plays as you scroll.", "TapiClean: static Next.js, contact form and legal pages per Spanish LSSI-CE and GDPR.", "Ca l'Andreu: demo build with menu, daily set menu, gallery and bookings."] }
    },
    inventario: {
      year: { es: "Empresa anterior", ca: "Empresa anterior", en: "Previous job" }, internal: true, tags: ["Flutter"],
      es: { title: "App de inventario", status: "Experiencia", category: "Empresa anterior",
        line: "App de gestión de inventario que desarrollé en la empresa en la que trabajaba.", highlights: [] },
      ca: { title: "App d'inventari", status: "Experiència", category: "Empresa anterior",
        line: "App de gestió d'inventari que vaig desenvolupar a l'empresa on treballava.", highlights: [] },
      en: { title: "Inventory app", status: "Experience", category: "Previous job",
        line: "Inventory management app I built at the company I used to work for.", highlights: [] }
    }
  };

  var STACK = ["TypeScript", "Next.js", "React", "Supabase", "PostgreSQL", "Python", "Claude API", "Cloudflare", "Firebase", "Expo", "Flutter", "Playwright"];

  var STR = {
    es: {
      "meta.title": "Pau, desarrollador full-stack en Barcelona", "meta.desc": "Desarrollador full-stack en Barcelona. Hago SaaS con Next.js, Supabase e IA, de la idea a producción: Vekral, PromptNow y CVclick.",
      "vp.title": "¿Cómo quieres verlo?", "vp.text": "Es el mismo portafolio con tres diseños. Puedes cambiar cuando quieras.", "vp.inter": "Diseño interactivo", "vp.inter.d": "Mi escritorio en 3D ante Barcelona, con el tiempo que hace ahora", "vp.static": "Diseño estático", "vp.static.d": "Una sola página, sin 3D y más ligera", "vp.txt": "Archivo de texto", "vp.txt.d": "Solo los enlaces a mis proyectos", "txt.file": "proyectos.txt", "txt.others": "Otros proyectos, sin enlace público", "txt.more": "El mismo portafolio, con más detalle", "foot.txt": "Ver como archivo de texto", "vp.remember": "Recordar mi elección",
      "nav.products": "Productos", "nav.exp": "Experiencia", "nav.projects": "Proyectos", "nav.about": "Sobre mí", "nav.contact": "Contacto", "nav.menu": "Menú", "nav.map": "Secciones", "ui.lang": "Idioma", "ui.fx": "3D", "ui.skip": "Saltar al contenido",
      "intro.title": "Hago productos de software enteros y los pongo en producción.", "intro.avail": "Disponible para un puesto o un encargo",
      "intro.lead": "Soy Pau, desarrollador full-stack en Barcelona. Tengo tres productos propios publicados y tres años de experiencia haciendo software para tiendas.",
      "intro.cta1": "Probar mis productos", "intro.cta2": "Ver mi experiencia",
      "price.vekral": "Por invitación", "price.promptnow": "Gratis", "price.cvclick": "0 €, sin tarjeta",
      "cta.vekral": "Pedir acceso", "cta.promptnow": "Probar gratis", "cta.cvclick": "Crear mi CV gratis", "card.landing": "Ver la web", "card.case": "Cómo está hecho", "card.open": "Abrir",
      "lane.label": "¿Qué buscas?",
      "lane.job.t": "¿Buscas a alguien para tu equipo?", "lane.job.d": "Tres años en Comerzzia: app de inventario en Flutter, TPV en Angular y backend Java.",
      "lane.work.t": "¿Necesitas una web o una app?", "lane.work.d": "A medida y de principio a fin. Cuéntame qué necesitas y lo hablamos.",
      "lane.more.t": "¿Quieres ver más?", "lane.more.d": "Más proyectos: IA local, apps móviles y webs para negocios.",
      "sec.featured": "Productos en producción", "sec.others": "Otros proyectos", "sec.about": "Sobre mí", "sec.contact": "Hablemos",
      "others.hint": "Pasa por encima y mira el escritorio: cada proyecto enciende el aparato en el que vive.",
      "exp.title": "Experiencia", "exp.role": "Software Developer", "exp.company": "Comerzzia Nextt, Barcelona", "exp.dates": "sep. 2023 – nov. 2026", "exp.note": "Empecé en prácticas (sep. 2023 – feb. 2024) con la app de inventario como proyecto final del DAM.",
      "exp.b1": "App móvil de inventario en Flutter (Android), hecha desde cero para empresas clientes: escaneo de códigos de barras y QR, sincronización sin conexión e integración con la API REST interna.",
      "exp.b2": "TPV web en Angular/TypeScript en un equipo de 3 personas: sincronización sin conexión, catálogo y reglas de descuento, tickets y anulaciones, cierres de caja, formas de pago, encuestas y envíos de email programados.",
      "exp.b4": "Lógica de negocio e integraciones REST en Java/Grails, consultas SQL/MySQL y migraciones con Liquibase, con tests unitarios y de integración. También resolví incidencias de producción hablando directamente con los clientes.",
      "exp.stack": "Flutter · Dart · Angular · TypeScript · Nx · Java · Grails · MySQL · Liquibase · Jenkins · GitLab CI",
      "watch.t": "Descanso terminado", "watch.b": "A por la siguiente serie.", "radar.off": "Sin señal", "radar.live": "En directo", "cv.pick": "Elegido por la IA",
      "exp.t1": "App de inventario", "exp.t2": "TPV web", "exp.t4": "Backend e integraciones", "exp.total": "Total", "exp.years": "3 años", "exp.thanks": "Gracias por su visita",
      "about.p1": "Soy Pau, desarrollador full-stack en Barcelona. Me gusta llevar un producto entero: diseño, código, base de datos, pagos, despliegue y textos legales.",
      "about.p2": "Uso la IA donde aporta algo que se puede comprobar, y cuido dos cosas por encima del resto: no inventar información y proteger los datos personales.",
      "qr.t": "Contrólala con el móvil", "qr.s": "Escanea el código y cambia desde ahí el tiempo o la época, o pídele algo a la IA.", "qr.on": "Móvil conectado", "qr.ons": "Lo que toques en él cambia esta ciudad.", "ep.era": "Época", "ep.now": "Hoy", "ep.go": "Viajando a {y}…", "ep.past": "Barcelona en {y}. De cada 100 edificios de hoy, {p} ya estaban en pie.", "ep.fut": "Barcelona en {y}, imaginada.", "ep.note": "El año de cada edificio sale del Catastro, donde muchos antiguos constan como de 1900. Faltan los que se derribaron. Los campos, las calles y las obras de la Sagrada Família son aproximados.", "ma.title": "Mando de Barcelona", "ma.wait": "Conectando…", "ma.on": "Conectado a tu pantalla", "ma.off": "La pantalla no responde", "ma.offs": "Abre la web en el ordenador y escanea otra vez el código. También puedes cambiar la ciudad aquí mismo.", "ma.here": "Verla en este móvil", "ma.drag": "Desliza los años", "ma.send": "Pedir", "ma.priv": "Lo que escribes llega solo a la pantalla que has escaneado y no se guarda.",
      "ia.go": "Transforma Barcelona con IA", "ia.ask": "Pídele algo a la IA", "ia.ph": "Cerezos en flor", "ia.do": "Transformar", "ia.any": "Sorpréndeme", "ia.reset": "Volver a la real", "ia.sky": "Tiempo", "ia.ideas": "Ideas", "ia.w": "En directo|Sol|Nubes|Lluvia|Tormenta|Niebla|Nieve", "ia.s": "Barcelona hace un siglo|Barcelona en el año 2150|Que la reconstruya Gaudí|Cerezos en flor|Llénala de jardines|Píntala como un cuadro|Llena el cielo de globos|Que salga el arcoíris|Hazla de bloques|Que nieve mucho", "ia.names": "selva:vegetación|gaudi:Gaudí|futuro:futuro|globos:globos|cuadro:pintura|bloques:bloques|flor:primavera|otono:otoño|arcoiris:arcoíris|sol:sol|nubes:nubes|cubierto:cielo cubierto|lluvia:lluvia|tormenta:tormenta|niebla:niebla|nieve:nieve", "ia.start": "Escribe lo que quieras ver por la ventana.", "ia.think": "Pensando…", "ia.got": "La IA ha entendido {x}.", "ia.gone": "La IA ha quitado {x}.", "ia.none": "Eso no lo sé hacer. Prueba con una de estas ideas.", "ia.calm": "Aquí no hay catástrofes. Prueba con una de estas ideas.", "ia.maybe": "No lo tengo claro. Me suena a {x}: dímelo de otra forma.", "ia.night": "Aquí siempre es de día. Cambia el tiempo o la ciudad.", "ia.real": "Es la Barcelona de verdad, con el tiempo que hace ahora.", "ia.err": "No se ha podido cargar. Prueba otra vez.", "ia.priv": "La IA es una red neuronal pequeña, hecha para esta página. Funciona en tu navegador y lo que escribes no se envía.",
      "out.go": "Recórrela en 3D", "out.load": "Preparando la ciudad, {n} %", "out.err": "No se ha podido cargar la ciudad. Prueba otra vez.", "out.label": "Barcelona en 3D", "out.back": "Volver al escritorio", "out.win": "Volver a la ventana", "out.places": "Ir a un sitio", "out.keys": "Vista de la ciudad. Con las flechas izquierda y derecha giras, con arriba y abajo avanzas, con más y menos te acercas y con Escape vuelves.", "out.hint": "Arrastra para girar y usa la rueda para acercarte. Pulsa un edificio para saber de qué año es.", "out.hint2": "Arrastra para girar y pellizca para acercarte. Toca un edificio para saber de qué año es.", "out.year": "Edificio de {a}", "out.noyear": "Edificio sin año en el Catastro", "out.floor": "{n} planta", "out.floors": "{n} plantas", "out.high": "{n} m de alto", "out.dist": "a {d} de la ventana", "out.data": "Edificios del {k}. Relieve y foto aérea del {i} ({l}). Los barrios más lejanos son aproximados.", "out.sagrada": "Sagrada Família", "out.santpau": "Recinte de Sant Pau", "out.glories": "Torre Glòries", "out.arc": "Arc de Triomf", "out.ciutadella": "Parc de la Ciutadella", "out.barceloneta": "La Barceloneta", "out.port": "Port Olímpic", "out.forum": "Fòrum", "out.arts": "Hotel Arts", "out.mapfre": "Torre Mapfre",
      "live.title": "Barcelona, en directo", "live.sim": "Barcelona, simulación", "live.data": "Datos de {x}", "live.and": "y", "sky.clear": "Despejado", "sky.mostly": "Casi despejado", "sky.partly": "Nubes y claros", "sky.overcast": "Cubierto", "sky.fog": "Niebla", "sky.drizzle": "Llovizna", "sky.rain1": "Lluvia débil", "sky.rain": "Lluvia", "sky.rain2": "Lluvia fuerte", "sky.snow": "Nieve", "sky.shower": "Chubascos", "sky.storm": "Tormenta", "sky.calm": "sin viento", "sky.wind": "viento {d} a {n} km/h", "sky.dirs": "del norte|del noreste|del este|del sureste|del sur|del suroeste|del oeste|del noroeste", "fly.route": "De {a} a {b}", "fly.between": "Entre {a} y {b}", "fly.pos": "a {alt} m de altura y {vel} km/h, a {d} km de aquí", "fly.none": "Ahora no pasa ningún avión por delante", "fly.near": "El más cercano, {v}, está a {d} km {dir}", "fly.dirs": "al norte|al noreste|al este|al sureste|al sur|al suroeste|al oeste|al noroeste", "fly.empty": "Ningún avión en 110 km a la redonda",
      "about.f1.k": "Ubicación", "about.f1.v": "Barcelona (UTC+1)", "about.f2.k": "Especialidad", "about.f2.v": "SaaS con Next.js, Supabase e IA", "about.f3.k": "En producción", "about.f3.v": "Vekral, PromptNow y CVclick", "about.f4.k": "Antes", "about.f4.v": "Software para tiendas en Comerzzia Nextt",
      "about.stack": "Con qué trabajo", "about.cv": "Descargar CV",
      "contact.lead": "¿Tienes un proyecto o un puesto en mente? Escríbeme y lo hablamos.", "contact.loc": "Barcelona, en remoto o presencial", "contact.linkedin": "LinkedIn", "contact.screen": "Mensaje nuevo", "contact.to": "Para", "contact.from": "De",
      "form.reason": "Motivo", "reason.proyecto": "Un proyecto o encargo", "reason.puesto": "Un puesto de trabajo", "reason.producto": "Uno de tus productos", "reason.otro": "Otra cosa",
      "form.name": "Nombre", "form.email": "Tu email", "form.message": "Mensaje", "form.send": "Enviar mensaje", "form.sending": "Enviando…",
      "form.ok": "¡Gracias! Mensaje enviado, te respondo pronto.", "form.error": "No se ha podido enviar. Inténtalo de nuevo en un momento.",
      "form.invalid": "Revisa los campos: nombre, un email válido y el mensaje.", "form.notready": "El formulario aún no está activo.",
      "foot.role": "Desarrollador full-stack en Barcelona", "foot.privacy": "Analítica anónima, sin cookies", "foot.xp": "Encender el PC antiguo", "foot.xp.d": "La misma web, como en 2001", "foot.static": "Ver el diseño estático", "foot.top": "Volver arriba", "foot.data": "Tiempo: {t}. Vuelos: {v}. Barcelona modelada con datos del {i} ({l}) y del {k}.", "foot.cad": "Catastro",
      "modal.problem": "El problema", "modal.built": "Qué hice", "modal.result": "Resultado", "modal.keys": "Lo más destacado",
      "modal.open": "Abrir la app", "modal.landing": "Ver la web", "modal.demo": "Abrir la demo", "modal.private": "Código privado. Pídeme una demo.",
      "modal.internal": "Proyecto de la empresa: el código y los datos no se pueden mostrar.", "modal.close": "Cerrar", "modal.prev": "Anterior", "modal.next": "Siguiente",
      "toast.fx.on": "3D en marcha", "toast.fx.off": "3D en pausa",
      "xp.modern": "Diseño interactivo", "xp.start": "inicio", "xp.boot": "Iniciando"
    },
    ca: {
      "meta.title": "Pau, desenvolupador full-stack a Barcelona", "meta.desc": "Desenvolupador full-stack a Barcelona. Faig SaaS amb Next.js, Supabase i IA, de la idea a producció: Vekral, PromptNow i CVclick.",
      "vp.title": "Com ho vols veure?", "vp.text": "És el mateix portafolis amb tres dissenys. Pots canviar de disseny quan vulguis.", "vp.inter": "Disseny interactiu", "vp.inter.d": "El meu escriptori en 3D davant de Barcelona, amb el temps que fa ara", "vp.static": "Disseny estàtic", "vp.static.d": "Una sola pàgina, sense 3D i més lleugera", "vp.txt": "Fitxer de text", "vp.txt.d": "Només els enllaços als meus projectes", "txt.file": "projectes.txt", "txt.others": "Altres projectes, sense enllaç públic", "txt.more": "El mateix portafolis, amb més detall", "foot.txt": "Mira-ho com a fitxer de text", "vp.remember": "Recorda la meva elecció",
      "nav.products": "Productes", "nav.exp": "Experiència", "nav.projects": "Projectes", "nav.about": "Sobre mi", "nav.contact": "Contacte", "nav.menu": "Menú", "nav.map": "Seccions", "ui.lang": "Idioma", "ui.fx": "3D", "ui.skip": "Salta al contingut",
      "intro.title": "Faig productes de programari sencers i els poso en producció.", "intro.avail": "Disponible per a una feina o un encàrrec",
      "intro.lead": "Soc en Pau, desenvolupador full-stack a Barcelona. Tinc tres productes propis publicats i tres anys d'experiència fent programari per a botigues.",
      "intro.cta1": "Prova els meus productes", "intro.cta2": "Mira la meva experiència",
      "price.vekral": "Per invitació", "price.promptnow": "Gratuït", "price.cvclick": "0 €, sense targeta",
      "cta.vekral": "Demana accés", "cta.promptnow": "Prova-ho gratis", "cta.cvclick": "Crea el meu CV gratis", "card.landing": "Visita el web", "card.case": "Com està fet", "card.open": "Obre",
      "lane.label": "Què busques?",
      "lane.job.t": "Busques algú per al teu equip?", "lane.job.d": "Tres anys a Comerzzia: app d'inventari en Flutter, TPV en Angular i backend Java.",
      "lane.work.t": "Necessites un web o una app?", "lane.work.d": "A mida i de principi a fi. Explica'm què necessites i en parlem.",
      "lane.more.t": "En vols veure més?", "lane.more.d": "Més projectes: IA local, apps mòbils i webs per a negocis.",
      "sec.featured": "Productes en producció", "sec.others": "Altres projectes", "sec.about": "Sobre mi", "sec.contact": "Parlem",
      "others.hint": "Passa-hi per sobre i mira l'escriptori: cada projecte encén l'aparell on viu.",
      "exp.title": "Experiència", "exp.role": "Software Developer", "exp.company": "Comerzzia Nextt, Barcelona", "exp.dates": "set. 2023 – nov. 2026", "exp.note": "Vaig començar en pràctiques (set. 2023 – febr. 2024) amb l'app d'inventari com a projecte final del DAM.",
      "exp.b1": "App mòbil d'inventari en Flutter (Android), feta des de zero per a empreses clientes: escaneig de codis de barres i QR, sincronització sense connexió i integració amb l'API REST interna.",
      "exp.b2": "TPV web en Angular/TypeScript en un equip de 3 persones: sincronització sense connexió, catàleg i regles de descompte, tiquets i anul·lacions, tancaments de caixa, formes de pagament, enquestes i enviaments d'email programats.",
      "exp.b4": "Lògica de negoci i integracions REST en Java/Grails, consultes SQL/MySQL i migracions amb Liquibase, amb tests unitaris i d'integració. També vaig resoldre incidències de producció parlant directament amb els clients.",
      "exp.stack": "Flutter · Dart · Angular · TypeScript · Nx · Java · Grails · MySQL · Liquibase · Jenkins · GitLab CI",
      "watch.t": "Descans acabat", "watch.b": "Ara, la sèrie següent.", "radar.off": "Sense senyal", "radar.live": "En directe", "cv.pick": "Triat per la IA",
      "exp.t1": "App d'inventari", "exp.t2": "TPV web", "exp.t4": "Backend i integracions", "exp.total": "Total", "exp.years": "3 anys", "exp.thanks": "Gràcies per la visita",
      "about.p1": "Soc en Pau, desenvolupador full-stack a Barcelona. M'agrada portar un producte sencer: disseny, codi, base de dades, pagaments, desplegament i textos legals.",
      "about.p2": "Faig servir la IA on aporta alguna cosa que es pot comprovar, i cuido dues coses per sobre de la resta: no inventar informació i protegir les dades personals.",
      "qr.t": "Controla-la amb el mòbil", "qr.s": "Escaneja el codi i canvia des d'allà el temps o l'època, o demana alguna cosa a la IA.", "qr.on": "Mòbil connectat", "qr.ons": "El que hi toquis canvia aquesta ciutat.", "ep.era": "Època", "ep.now": "Avui", "ep.go": "Viatjant a {y}…", "ep.past": "Barcelona el {y}. De cada 100 edificis d'avui, {p} ja estaven en peu.", "ep.fut": "Barcelona l'any {y}, imaginada.", "ep.note": "L'any de cada edifici surt del Cadastre, on molts d'antics consten com de 1900. Hi falten els que es van enderrocar. Els camps, els carrers i les obres de la Sagrada Família són aproximats.", "ma.title": "Comandament de Barcelona", "ma.wait": "Connectant…", "ma.on": "Connectat a la teva pantalla", "ma.off": "La pantalla no respon", "ma.offs": "Obre el web a l'ordinador i torna a escanejar el codi. També pots canviar la ciutat aquí mateix.", "ma.here": "Veure-la en aquest mòbil", "ma.drag": "Llisca els anys", "ma.send": "Demana", "ma.priv": "El que escrius arriba només a la pantalla que has escanejat i no es desa.",
      "ia.go": "Transforma Barcelona amb IA", "ia.ask": "Demana alguna cosa a la IA", "ia.ph": "Cirerers en flor", "ia.do": "Transforma", "ia.any": "Sorprèn-me", "ia.reset": "Torna a la real", "ia.sky": "Temps", "ia.ideas": "Idees", "ia.w": "En directe|Sol|Núvols|Pluja|Tempesta|Boira|Neu", "ia.s": "Barcelona fa un segle|Barcelona l'any 2150|Que la reconstrueixi Gaudí|Cirerers en flor|Omple-la de jardins|Pinta-la com un quadre|Omple el cel de globus|Que surti l'arc de Sant Martí|Fes-la de blocs|Que nevi molt", "ia.names": "selva:vegetació|gaudi:Gaudí|futuro:futur|globos:globus|cuadro:pintura|bloques:blocs|flor:primavera|otono:tardor|arcoiris:arc de Sant Martí|sol:sol|nubes:núvols|cubierto:cel cobert|lluvia:pluja|tormenta:tempesta|niebla:boira|nieve:neu", "ia.start": "Escriu què vols veure per la finestra.", "ia.think": "Pensant…", "ia.got": "La IA ha entès {x}.", "ia.gone": "La IA ha tret {x}.", "ia.none": "Això no ho sé fer. Prova amb una d'aquestes idees.", "ia.calm": "Aquí no hi ha catàstrofes. Prova amb una d'aquestes idees.", "ia.maybe": "No ho tinc clar. Em sona a {x}: digues-m'ho d'una altra manera.", "ia.night": "Aquí sempre és de dia. Canvia el temps o la ciutat.", "ia.real": "És la Barcelona de veritat, amb el temps que fa ara.", "ia.err": "No s'ha pogut carregar. Torna-ho a provar.", "ia.priv": "La IA és una xarxa neuronal petita, feta per a aquesta pàgina. Funciona al teu navegador i el que escrius no s'envia.",
      "out.go": "Recorre-la en 3D", "out.load": "Preparant la ciutat, {n} %", "out.err": "No s'ha pogut carregar la ciutat. Torna-ho a provar.", "out.label": "Barcelona en 3D", "out.back": "Torna a l'escriptori", "out.win": "Torna a la finestra", "out.places": "Ves a un lloc", "out.keys": "Vista de la ciutat. Amb les fletxes esquerra i dreta gires, amb amunt i avall avances, amb més i menys t'acostes i amb Escape tornes.", "out.hint": "Arrossega per girar i fes servir la roda per acostar-te. Prem un edifici per saber de quin any és.", "out.hint2": "Arrossega per girar i pessiga per acostar-te. Toca un edifici per saber de quin any és.", "out.year": "Edifici de {a}", "out.noyear": "Edifici sense any al Cadastre", "out.floor": "{n} planta", "out.floors": "{n} plantes", "out.high": "{n} m d'alt", "out.dist": "a {d} de la finestra", "out.data": "Edificis del {k}. Relleu i foto aèria de l'{i} ({l}). Els barris més llunyans són aproximats.", "out.sagrada": "Sagrada Família", "out.santpau": "Recinte de Sant Pau", "out.glories": "Torre Glòries", "out.arc": "Arc de Triomf", "out.ciutadella": "Parc de la Ciutadella", "out.barceloneta": "La Barceloneta", "out.port": "Port Olímpic", "out.forum": "Fòrum", "out.arts": "Hotel Arts", "out.mapfre": "Torre Mapfre",
      "live.title": "Barcelona, en directe", "live.sim": "Barcelona, simulació", "live.data": "Dades de {x}", "live.and": "i", "sky.clear": "Serè", "sky.mostly": "Gairebé serè", "sky.partly": "Núvols i clarianes", "sky.overcast": "Ennuvolat", "sky.fog": "Boira", "sky.drizzle": "Plugim", "sky.rain1": "Pluja feble", "sky.rain": "Pluja", "sky.rain2": "Pluja forta", "sky.snow": "Neu", "sky.shower": "Ruixats", "sky.storm": "Tempesta", "sky.calm": "sense vent", "sky.wind": "vent {d} a {n} km/h", "sky.dirs": "del nord|del nord-est|de l'est|del sud-est|del sud|del sud-oest|de l'oest|del nord-oest", "fly.route": "De {a} a {b}", "fly.between": "Entre {a} i {b}", "fly.pos": "a {alt} m d'altura i {vel} km/h, a {d} km d'aquí", "fly.none": "Ara no passa cap avió per davant", "fly.near": "El més proper, {v}, és a {d} km {dir}", "fly.dirs": "al nord|al nord-est|a l'est|al sud-est|al sud|al sud-oest|a l'oest|al nord-oest", "fly.empty": "Cap avió en 110 km a la rodona",
      "about.f1.k": "Ubicació", "about.f1.v": "Barcelona (UTC+1)", "about.f2.k": "Especialitat", "about.f2.v": "SaaS amb Next.js, Supabase i IA", "about.f3.k": "En producció", "about.f3.v": "Vekral, PromptNow i CVclick", "about.f4.k": "Abans", "about.f4.v": "Programari per a botigues a Comerzzia Nextt",
      "about.stack": "Amb què treballo", "about.cv": "Descarrega el CV",
      "contact.lead": "Tens un projecte o una feina al cap? Escriu-me i en parlem.", "contact.loc": "Barcelona, en remot o presencial", "contact.linkedin": "LinkedIn", "contact.screen": "Missatge nou", "contact.to": "Per a", "contact.from": "De",
      "form.reason": "Motiu", "reason.proyecto": "Un projecte o encàrrec", "reason.puesto": "Una feina", "reason.producto": "Un dels teus productes", "reason.otro": "Una altra cosa",
      "form.name": "Nom", "form.email": "El teu email", "form.message": "Missatge", "form.send": "Envia el missatge", "form.sending": "Enviant…",
      "form.ok": "Gràcies! Missatge enviat, et respondré aviat.", "form.error": "No s'ha pogut enviar. Torna-ho a provar d'aquí a una estona.",
      "form.invalid": "Revisa els camps: nom, un email vàlid i el missatge.", "form.notready": "El formulari encara no està actiu.",
      "foot.role": "Desenvolupador full-stack a Barcelona", "foot.privacy": "Analítica anònima, sense galetes", "foot.xp": "Engega el PC antic", "foot.xp.d": "El mateix web, com el 2001", "foot.static": "Mira el disseny estàtic", "foot.top": "Torna a dalt", "foot.data": "Temps: {t}. Vols: {v}. Barcelona modelada amb dades de l'{i} ({l}) i del {k}.", "foot.cad": "Cadastre",
      "modal.problem": "El problema", "modal.built": "Què vaig fer", "modal.result": "Resultat", "modal.keys": "El més destacat",
      "modal.open": "Obre l'app", "modal.landing": "Visita el web", "modal.demo": "Obre la demo", "modal.private": "Codi privat. Demana'm una demo.",
      "modal.internal": "Projecte de l'empresa: el codi i les dades no es poden mostrar.", "modal.close": "Tanca", "modal.prev": "Anterior", "modal.next": "Següent",
      "toast.fx.on": "3D en marxa", "toast.fx.off": "3D en pausa",
      "xp.modern": "Disseny interactiu", "xp.start": "inici", "xp.boot": "Iniciant"
    },
    en: {
      "meta.title": "Pau, full-stack developer in Barcelona", "meta.desc": "Full-stack developer in Barcelona. I build SaaS with Next.js, Supabase and AI, from idea to production: Vekral, PromptNow and CVclick.",
      "vp.title": "How would you like to see it?", "vp.text": "Same portfolio, three designs. You can switch any time.", "vp.inter": "Interactive design", "vp.inter.d": "My 3D desk overlooking Barcelona, with the weather right now", "vp.static": "Static design", "vp.static.d": "A single page, lighter and without 3D", "vp.txt": "Text file", "vp.txt.d": "Just the links to my projects", "txt.file": "projects.txt", "txt.others": "Other projects, no public link yet", "txt.more": "The same portfolio, in more detail", "foot.txt": "See it as a text file", "vp.remember": "Remember my choice",
      "nav.products": "Products", "nav.exp": "Experience", "nav.projects": "Projects", "nav.about": "About", "nav.contact": "Contact", "nav.menu": "Menu", "nav.map": "Sections", "ui.lang": "Language", "ui.fx": "3D", "ui.skip": "Skip to content",
      "intro.title": "I build whole software products and ship them to production.", "intro.avail": "Available for a role or a freelance job",
      "intro.lead": "I'm Pau, a full-stack developer in Barcelona. I have three products of my own live and three years' experience building retail software.",
      "intro.cta1": "Try my products", "intro.cta2": "See my experience",
      "price.vekral": "Invite only", "price.promptnow": "Free", "price.cvclick": "€0, no card",
      "cta.vekral": "Request access", "cta.promptnow": "Try it free", "cta.cvclick": "Create my CV free", "card.landing": "Visit the site", "card.case": "How it's built", "card.open": "Open",
      "lane.label": "What are you looking for?",
      "lane.job.t": "Hiring for your team?", "lane.job.d": "Three years at Comerzzia: Flutter inventory app, Angular POS and Java backend.",
      "lane.work.t": "Need a website or an app?", "lane.work.d": "Custom-built, from start to finish. Tell me what you need and let's talk.",
      "lane.more.t": "Want to see more?", "lane.more.d": "More projects: local AI, mobile apps and websites for local businesses.",
      "sec.featured": "Live products", "sec.others": "Other projects", "sec.about": "About me", "sec.contact": "Let's talk",
      "others.hint": "Hover over one and watch the desk: each project wakes up the device it lives on.",
      "exp.title": "Experience", "exp.role": "Software Developer", "exp.company": "Comerzzia Nextt, Barcelona", "exp.dates": "Sep 2023 – Nov 2026", "exp.note": "Started as an intern (Sep 2023 – Feb 2024), building the inventory app as the final project of my vocational degree in app development (DAM).",
      "exp.b1": "Flutter (Android) inventory app built from scratch for enterprise clients: barcode/QR scanning, offline sync and internal REST API integration.",
      "exp.b2": "Angular/TypeScript web POS in a 3-developer team: offline sync, product catalogue and discount rules, receipts and voids, cash-register closings, payment methods, surveys and scheduled email jobs.",
      "exp.b4": "Business logic and REST integrations in Java/Grails, SQL/MySQL queries and Liquibase migrations, with unit and integration tests. I also worked directly with clients to fix production issues.",
      "exp.stack": "Flutter · Dart · Angular · TypeScript · Nx · Java · Grails · MySQL · Liquibase · Jenkins · GitLab CI",
      "watch.t": "Rest is over", "watch.b": "On to your next set.", "radar.off": "No signal", "radar.live": "Live", "cv.pick": "Picked by the AI",
      "exp.t1": "Inventory app", "exp.t2": "Web POS", "exp.t4": "Backend and integrations", "exp.total": "Total", "exp.years": "3 years", "exp.thanks": "Thank you for your visit",
      "about.p1": "I'm Pau, a full-stack developer in Barcelona. I like owning a whole product: design, code, database, payments, deployment and the legal pages.",
      "about.p2": "I use AI where it adds something you can check, and I care about two things above everything else: never making things up and protecting personal data.",
      "qr.t": "Control it from your phone", "qr.s": "Scan the code to change the weather or the year from there, or to ask the AI for something.", "qr.on": "Phone connected", "qr.ons": "Whatever you tap on it changes this city.", "ep.era": "Year", "ep.now": "Today", "ep.go": "Travelling to {y}…", "ep.past": "Barcelona in {y}. Out of every 100 of today's buildings, {p} were already standing.", "ep.fut": "Barcelona in {y}, imagined.", "ep.note": "Each building's year comes from the Spanish Cadastre, where many old ones are listed as 1900. Demolished ones are missing. Fields, streets and the works on the Sagrada Família are approximate.", "ma.title": "Barcelona remote", "ma.wait": "Connecting…", "ma.on": "Connected to your screen", "ma.off": "The screen is not responding", "ma.offs": "Open the website on your computer and scan the code again. You can also change the city right here.", "ma.here": "See it on this phone", "ma.drag": "Slide through the years", "ma.send": "Ask", "ma.priv": "What you type only reaches the screen you scanned, and it is not stored.",
      "ia.go": "Transform Barcelona with AI", "ia.ask": "Ask the AI for something", "ia.ph": "Cherry blossom", "ia.do": "Transform", "ia.any": "Surprise me", "ia.reset": "Back to the real city", "ia.sky": "Weather", "ia.ideas": "Ideas", "ia.w": "Live|Sun|Clouds|Rain|Storm|Fog|Snow", "ia.s": "Barcelona a century ago|Barcelona in the year 2150|Let Gaudí rebuild it|Cherry blossom|Cover it with plants|Make it a painting|Fill the sky with balloons|Bring out a rainbow|Build it out of blocks|Make it snow a lot", "ia.names": "selva:greenery|gaudi:Gaudí|futuro:future|globos:balloons|cuadro:painting|bloques:blocks|flor:spring|otono:autumn|arcoiris:rainbow|sol:sun|nubes:clouds|cubierto:overcast sky|lluvia:rain|tormenta:storm|niebla:fog|nieve:snow", "ia.start": "Type what you want to see out of the window.", "ia.think": "Thinking…", "ia.got": "The AI understood {x}.", "ia.gone": "The AI removed {x}.", "ia.none": "I can't do that one. Try one of these ideas.", "ia.calm": "No disasters here. Try one of these ideas.", "ia.maybe": "I'm not sure. It sounds like {x}: try saying it another way.", "ia.night": "It is always daytime here. Change the weather or the city.", "ia.real": "This is the real Barcelona, with the weather it has right now.", "ia.err": "It could not be loaded. Try again.", "ia.priv": "The AI is a small neural network made for this page. It runs in your browser, and what you type is not sent anywhere.",
      "out.go": "Explore it in 3D", "out.load": "Getting the city ready, {n}%", "out.err": "The city could not be loaded. Try again.", "out.label": "Barcelona in 3D", "out.back": "Back to the desk", "out.win": "Back to the window", "out.places": "Go to a place", "out.keys": "City view. Left and right arrows turn, up and down move, plus and minus zoom, and Escape takes you back.", "out.hint": "Drag to turn and scroll to get closer. Click a building to see what year it is from.", "out.hint2": "Drag to turn and pinch to get closer. Tap a building to see what year it is from.", "out.year": "Building from {a}", "out.noyear": "Building with no year on record", "out.floor": "{n} floor", "out.floors": "{n} floors", "out.high": "{n} m tall", "out.dist": "{d} from the window", "out.data": "Buildings from the {k}. Terrain and aerial photo from the {i} ({l}). The furthest districts are approximate.", "out.sagrada": "Sagrada Família", "out.santpau": "Sant Pau Hospital", "out.glories": "Torre Glòries", "out.arc": "Arc de Triomf", "out.ciutadella": "Ciutadella Park", "out.barceloneta": "La Barceloneta", "out.port": "Port Olímpic", "out.forum": "Fòrum", "out.arts": "Hotel Arts", "out.mapfre": "Torre Mapfre",
      "live.title": "Barcelona, live", "live.sim": "Barcelona, simulated", "live.data": "Data from {x}", "live.and": "and", "sky.clear": "Clear", "sky.mostly": "Mostly clear", "sky.partly": "Partly cloudy", "sky.overcast": "Overcast", "sky.fog": "Fog", "sky.drizzle": "Drizzle", "sky.rain1": "Light rain", "sky.rain": "Rain", "sky.rain2": "Heavy rain", "sky.snow": "Snow", "sky.shower": "Showers", "sky.storm": "Thunderstorm", "sky.calm": "no wind", "sky.wind": "{n} km/h wind {d}", "sky.dirs": "from the north|from the north-east|from the east|from the south-east|from the south|from the south-west|from the west|from the north-west", "fly.route": "{a} to {b}", "fly.between": "Between {a} and {b}", "fly.pos": "at {alt} m and {vel} km/h, {d} km from here", "fly.none": "No planes passing in front right now", "fly.near": "The nearest, {v}, is {d} km {dir}", "fly.dirs": "to the north|to the north-east|to the east|to the south-east|to the south|to the south-west|to the west|to the north-west", "fly.empty": "No planes within 110 km",
      "about.f1.k": "Location", "about.f1.v": "Barcelona, Spain (UTC+1)", "about.f2.k": "Focus", "about.f2.v": "SaaS with Next.js, Supabase and AI", "about.f3.k": "In production", "about.f3.v": "Vekral, PromptNow and CVclick", "about.f4.k": "Before", "about.f4.v": "Retail software at Comerzzia Nextt",
      "about.stack": "What I work with", "about.cv": "Download CV",
      "contact.lead": "Got a project or a role in mind? Drop me a line and let's talk.", "contact.loc": "Barcelona, remote or on-site", "contact.linkedin": "LinkedIn", "contact.screen": "New message", "contact.to": "To", "contact.from": "From",
      "form.reason": "Reason", "reason.proyecto": "A project or freelance job", "reason.puesto": "A job opening", "reason.producto": "One of your products", "reason.otro": "Something else",
      "form.name": "Name", "form.email": "Your email", "form.message": "Message", "form.send": "Send message", "form.sending": "Sending…",
      "form.ok": "Thanks! Message sent, I'll get back to you soon.", "form.error": "Couldn't send it. Please try again in a moment.",
      "form.invalid": "Check the fields: name, a valid email and your message.", "form.notready": "The form isn't active yet.",
      "foot.role": "Full-stack developer in Barcelona", "foot.privacy": "Anonymous, cookie-free analytics", "foot.xp": "Turn on the old PC", "foot.xp.d": "The same site, as if it were 2001", "foot.static": "See the static design", "foot.top": "Back to top", "foot.data": "Weather: {t}. Flights: {v}. Barcelona modelled with data from the {i} ({l}) and the {k}.", "foot.cad": "Spanish Cadastre",
      "modal.problem": "The problem", "modal.built": "What I did", "modal.result": "Outcome", "modal.keys": "Highlights",
      "modal.open": "Open the app", "modal.landing": "Visit the site", "modal.demo": "Open the demo", "modal.private": "Private code. Ask me for a demo.",
      "modal.internal": "This project belongs to the company: the code and data can't be shown.", "modal.close": "Close", "modal.prev": "Previous", "modal.next": "Next",
      "toast.fx.on": "3D running", "toast.fx.off": "3D paused",
      "xp.modern": "Interactive design", "xp.start": "start", "xp.boot": "Starting"
    }
  };

  var LANGS = ["es", "ca", "en"];
  function detectLang() {
    try { var q = new URLSearchParams(location.search).get("lang"); if (q && LANGS.indexOf(q) > -1) return q; } catch (e) {}
    try { var saved = localStorage.getItem("lang"); if (saved && LANGS.indexOf(saved) > -1) return saved; } catch (e) {}
    var prefs = (navigator.languages && navigator.languages.length) ? navigator.languages : [navigator.language || "es"];
    for (var i = 0; i < prefs.length; i++) {
      var code = String(prefs[i] || "").toLowerCase().split("-")[0];
      if (LANGS.indexOf(code) > -1) return code;
      if (code === "gl" || code === "eu" || code === "ast" || code === "an") return "es";
      if (code === "oc") return "ca";
    }
    return "en";
  }

  return { CONFIG: CONFIG, PROJECTS: PROJECTS, STACK: STACK, STR: STR, LANGS: LANGS, detectLang: detectLang };
})();
