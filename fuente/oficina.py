# Oficina: construye el escritorio y la habitación y saca una imagen por parada y por luz, que la web mezcla según el tiempo que hace.
# blender -b --factory-startup -P fuente/oficina.py -- <datos> <carpeta de salida> <paradas|todas> <capas|todas> [ancho] [muestras] [margen]
# Capas: cielo, sol (mediodía), lampara, pantalla, neon. Con «malla» saca la geometría ligera para la web.
# Ejes: x derecha, y hacia la ventana, z arriba; el tablero está en z = 0. La ventana mira al rumbo 122°.
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
A = sys.argv[sys.argv.index("--") + 1:]
D, SALIDA, CUALES, CAPAS = A[:4]
ANCHO = int(A[4]) if len(A) > 4 else 1600
SPP = int(A[5]) if len(A) > 5 else 128
MARGEN = float(A[6]) if len(A) > 6 else 1.0
RAZON = 16 / 9
T0 = time.time()

from nodos import Mat, camara_web, encuadre, grafica
Mat.datos, Mat.carpeta = D, os.path.join(D, "materiales")
from taller import *
materiales_foto()
textura("roble", "smoked_walnut_veneer", .8, (.20, .13, .08), .8, .1, .5, .2)
import aparatos
import sala

PARADAS = json.load(open(os.environ.get("PARADAS") or os.path.join(AQUI, "paradas.json"), encoding="utf8"))
# Vistas intermedias: a mitad de cada viaje de la web, v0 entre la primera y la segunda parada, etc. Sin ellas la web tendría que inventarse lo que no ve ninguna de las dos
_P = [encuadre(p, RAZON) for p in PARADAS.values()]
MEDIAS = {"v%d" % i: {k: (a[k] + b[k]) / 2 for k in a} for i, (a, b) in enumerate(zip(_P, _P[1:]))}
CUALES = list(PARADAS) + list(MEDIAS) if CUALES == "todas" else list(MEDIAS) if CUALES == "medias" else [c for c in CUALES.split(",") if c]
TODAS = ["cielo", "sol", "lampara", "pantalla", "neon"]
CAPAS = TODAS if CAPAS == "todas" else CAPAS.split(",")
aparatos.monta()
sala.monta(aparatos)
scene.collection.children.link(FIN)
bpy.context.view_layer.update()
enciende, TAM = sala.luces()
bpy.context.view_layer.update()
print("OFICINA montada en %.0f s, %d objetos" % (time.time() - T0, len(bpy.data.objects)))
os.makedirs(SALIDA, exist_ok=True)


def marco(p, margen):
    cam, r = camara_web(scene, p, RAZON, margen)
    bpy.context.view_layer.update()
    tx = math.tan(cam.data.angle / 2)
    return dict(p=list(cam.location), R=[list(f) for f in cam.matrix_world.to_3x3()], tx=tx, ty=tx / RAZON, ox=cam.data.shift_x * 2 * tx, oy=cam.data.shift_y * 2 * tx)


def malla():
    """Geometría ligera para proyectar las imágenes: solo posiciones, sin adornos ni lo que queda detrás de la cámara."""
    fuera = ("neon_", "radar_marca", "radar_raya", "radar_mando", "radar_ranura", "radar_placa", "pegatina", "antena", "pulsera_corona", "pulsera_boton", "sala_fondo", "sala_balda", "sala_libro", "sala_butaca", "sala_pie", "sala_pantalla", "letra", "techo", "tornillo", "estria", "tn_rueda", "nota_", "disquete_raya", "caja_flecha", "caja_cinta", "imp_led", "pant_led", "tec_led", "gpu_araña", "ventana_goma", "lamp_ranura", "caja_cristal", "cristal",
             "tn_tecla", "tecla", "tec_led", "gpu_aletas", "gpu_tubo", "gpu_aro", "gpu_luz", "gpu_ara", "pala", "cubo_vent", "mazo", "conector", "peine", "vrm", "memoria", "rejilla", "pomo", "boton", "puerto", "led", "pc_led", "pc_rueda", "pc_clavija", "pc_junta", "pc_ranura", "pc_boton",
             "crt_mando", "crt_rejilla", "crt_boton", "lec_tecla", "lec_estria", "aur_malla", "movil_banda", "movil_boton", "movil_auricular", "usb_cuello", "estor_cadena", "bisagra_v", "barra_punta", "port_puerto", "port_pie", "port_altavoz", "imp_boton", "imp_ranura", "imp_cuchilla", "caja_archivo_placa", "libro_filete", "boli_clip", "mesa_regleta", "mesa_bandeja", "gpu_dorsal")
    cuenta = {}
    dg = bpy.context.evaluated_depsgraph_get()
    V, T, n0 = [], [], 0
    for o in list(bpy.data.objects):
        if o.type not in ("MESH", "CURVE") or nombre(o) == "tec" or o.name.startswith(fuera) or o.name.startswith("luz_"):
            continue
        e = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(e)
        tope = 6000 if nombre(o) == "nogal" else 900 if max(o.dimensions) > .25 else 420 if max(o.dimensions) > .07 else 160
        if max(o.dimensions) < .006:
            continue
        o2 = bpy.data.objects.new("t", me)
        o2.matrix_world = o.matrix_world
        if len(me.polygons) > tope:
            col.objects.link(o2)
            d = o2.modifiers.new("d", "DECIMATE")
            d.ratio = tope / len(me.polygons)
            me = bpy.data.meshes.new_from_object(o2.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            col.objects.unlink(o2)
        me.calc_loop_triangles()
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        w = np.array(o.matrix_world)
        v = v @ w[:3, :3].T + w[:3, 3]
        i = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", i)
        V.append(v)
        T.append(i + n0)
        n0 += len(v)
        cuenta[nombre(o)] = cuenta.get(nombre(o), 0) + len(i) // 3
    def suma(v, t, n0):
        V.append(np.asarray(v, np.float32))
        T.append(np.asarray(t, np.int32).ravel() + n0)
        return n0 + len(v)

    # cada tecla, un prisma: sin ellas los teclados salen dobles al moverse la cámara
    caras = [(4, 5, 6), (4, 6, 7)] + [f for i in range(4) for f in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))]
    for o in list(bpy.data.objects):
        if o.type == "MESH" and nombre(o) in ("tec", "tn_tecla"):
            c = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", c)
            c = c.reshape(-1, 3)
            w, p = np.array(o.matrix_world), []
            for s in (c[c[:, 2] < 1e-5], c[c[:, 2] > c[:, 2].max() * .96]):
                (x0, y0), (x1, y1) = s[:, :2].min(0), s[:, :2].max(0)
                p += [(x, y, s[:, 2].max()) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            n0 = suma(np.array(p) @ w[:3, :3].T + w[:3, 3], caras, n0)
            cuenta["teclas"] = cuenta.get("teclas", 0) + 10
    # los tubos de los neones, de cuatro caras y sin los puntos que sobran
    for o in list(bpy.data.objects):
        if nombre(o) == "neon_tubo":
            r, w = o.data.bevel_depth, np.array(o.matrix_world)
            for s in o.data.splines:
                p = np.array([q.co[:3] for q in s.points]) @ w[:3, :3].T + w[:3, 3]
                deja, d = [0], None
                for i in range(1, len(p) - 1):  # se queda un punto cuando la línea ya se ha separado 0,3 mm
                    a, b = p[deja[-1]], p[i + 1]
                    m, u = p[deja[-1] + 1:i + 1] - a, (b - a) / max(np.linalg.norm(b - a), 1e-9)
                    if np.linalg.norm(m - (m @ u)[:, None] * u, axis=1).max() > .0003:
                        deja.append(i)
                p = p[deja + [len(p) - 1]]
                g = np.gradient(p, axis=0)
                g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
                l = np.cross(g, (0, 1, 0))
                l /= np.maximum(np.linalg.norm(l, axis=1, keepdims=True), 1e-9)
                h = np.array([0, r, 0])
                v = np.stack([p + l * r, p - h, p - l * r, p + h], 1).reshape(-1, 3)
                n0 = suma(v, [f for i in range(len(p) - 1) for j in range(4) for f in ((i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4), (i * 4 + j, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j))], n0)
                cuenta["neones"] = cuenta.get("neones", 0) + (len(p) - 1) * 8
    import pegatinas
    n0 = suma(*pegatinas.contornos(aparatos.FM), n0)
    for c in aparatos.VENT:  # un disco por ventilador: tapa el hueco para que las palas y el aro de luz se proyecten donde están
        for r, y in ((.0372, .0045), (.0402, -.0030)):
            g = np.linspace(0, 2 * np.pi, 33)[:-1]
            if y > 0:
                p = np.vstack([[0, 0, 0], np.c_[r * np.cos(g), 0 * g, r * np.sin(g)]])
                t = [(0, 1 + j, 1 + (j + 1) % 32) for j in range(32)]
            else:
                p = np.vstack([np.c_[q * np.cos(g), 0 * g, q * np.sin(g)] for q in (.0366, r)])
                t = [f for j in range(32) for f in ((j, 32 + j, 32 + (j + 1) % 32), (j, 32 + (j + 1) % 32, (j + 1) % 32))]
            w = np.array(aparatos.FM)
            V.append(((p + [c[0], c[1] + y, c[2]]) @ w[:3, :3].T + w[:3, 3]).astype(np.float32))
            T.append(np.array(t, np.int32).ravel() + n0)
            n0 += len(p)
    print("OFICINA reparto", sorted(cuenta.items(), key=lambda x: -x[1])[:24])
    V, T = np.concatenate(V), np.concatenate(T).astype(np.uint32)
    lo, hi = V.min(0), V.max(0)
    q = np.round((V - lo) / (hi - lo) * 65535).astype(np.uint16)
    import struct
    with open(os.path.join(SALIDA, "malla.bin"), "wb") as f:
        f.write(struct.pack("<II6f", len(q), len(T), *lo, *hi) + q.tobytes() + (b"\0" * (len(q) * 6 % 4)) + T.tobytes())
    print("OFICINA malla: %d vértices, %d triángulos" % (len(q), len(T) // 3))


# lo que la web necesita saber: encuadres y dónde está cada pantalla
json.dump(dict(camaras=PARADAS, pantallas={n[5:]: dict(inv=[list(f) for f in o.matrix_world.inverted()], tam=[a, b]) for n, (o, a, b) in TAM.items()},
               ventiladores=[[list(aparatos.FM @ Vector(c)), list(aparatos.FM.to_3x3() @ Vector((0, -1, 0)))] for c in aparatos.VENT], neones=sala.neones.CENTROS), open(os.path.join(SALIDA, "sala.json"), "w"))
if CAPAS == ["malla"]:
    malla()
    sys.exit(0)

for n in CUALES:
    json.dump(marco({**PARADAS, **MEDIAS}[n], MARGEN), open(os.path.join(SALIDA, n + ".json"), "w"))
    for c in CAPAS:
        t = time.time()
        enciende(c)
        grafica(scene, SPP, ANCHO, round(ANCHO / RAZON / 2) * 2, os.path.join(SALIDA, f"{n}_{c}"), .012, (8, 4, 5))
        scene.render.film_transparent = True
        scene.render.use_persistent_data = True
        scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 1.0
        scene.frame_set(1)
        scene.cycles.transparent_max_bounces = 14
        bpy.ops.render.render(write_still=True)
        print("OFICINA %s %s en %.0f s" % (n, c, time.time() - t))
print("OFICINA hecho en %.0f s" % (time.time() - T0))
