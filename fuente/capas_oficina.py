# Convierte los renders de oficina.py en las imágenes que usa la web (AVIF de 10 bits a color completo) y escribe oficina.json.
# Con el Python de Blender:  python fuente/capas_oficina.py <carpeta de renders> <carpeta de salida> [calidad crf] [grande|media|movil] [paradas]
#   grande  tal como salió de Blender, para pantallas grandes o de mucha densidad
#   media   1840 px de ancho, para ventanas pequeñas y móviles en horizontal
#   movil   solo la franja vertical que se ve en un móvil de pie, a toda resolución, y aparte una vista general pequeña («fondo»)
# Con paradas (intro,sobre…) solo rehace esas y conserva el resto de oficina.json.
# No subir de crf 4: por encima se borra la veta de la mesa y la textura del cuero.
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import OpenImageIO as oiio

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import revelar as rv

E, S = sys.argv[1:3]
CRF = int(sys.argv[3]) if len(sys.argv) > 3 else 4
JUEGO = sys.argv[4] if len(sys.argv) > 4 else "grande"
FRANJA, MARGEN = .40, 1.15  # ancho de la franja respecto al encuadre de 16:9 (una parada puede pedir otro con "franja"), y margen con que se renderiza (oficina.py)
CAPAS = ("cielo", "sol", "lampara", "pantalla", "neon")
# Brillo mínimo que cuenta como «blanco» en cada luz: una décima de lo que se ve una vez aplicada su fuerza en oficina.js.
# Sin esto, donde una luz casi no llega se guardaría su ruido como si fuera textura.
PISO = {"lampara": .1 / 2.3, "pantalla": .1 / .72, "neon": .1 / 1.25}
SOLO = sys.argv[5].split(",") if len(sys.argv) > 5 else None
os.makedirs(S, exist_ok=True)
sala = json.load(open(os.path.join(E, "sala.json")))
HECHO = sala["camaras"]  # con qué encuadre se renderizó
sala["camaras"] = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "paradas.json"), encoding="utf8"))  # los ajustes de móvil se pueden cambiar sin volver a renderizar
_n = list(sala["camaras"])
MEDIAS = {"v%d" % i: p for i, p in enumerate(zip(_n, _n[1:])) if os.path.exists(os.path.join(E, "v%d_cielo.exr" % i))}
antes = json.load(open(os.path.join(S, "oficina.json"))) if SOLO and os.path.exists(os.path.join(S, "oficina.json")) else {}


def avif(nombre, x, crf, gris=False):
    h, w = x.shape[0] // 2 * 2, x.shape[1] // 2 * 2
    b = np.round(np.clip(x[:h, :w], 0, 1) * 65535).astype("<u2").tobytes()
    ruta = os.path.join(S, nombre + ".avif")
    p = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray16le" if gris else "rgb48le", "-s", "%dx%d" % (w, h), "-color_range", "pc", "-i", "-", "-frames:v", "1",
         "-vf", "scale=out_color_matrix=bt709:out_range=pc" + (",format=gray" if gris else ",format=yuv444p10le"), "-c:v", "libaom-av1", "-still-picture", "1", "-crf", str(crf), "-b:v", "0", "-cpu-used", "4", "-row-mt", "1", "-tiles", "2x2",
         "-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-colorspace", "bt709", "-color_range", "pc", ruta]
    r = subprocess.run(p, input=b, capture_output=True)
    if r.returncode:
        raise RuntimeError(nombre + ": " + r.stderr.decode()[-400:])
    return os.path.getsize(ruta)


def tamano(x, w):
    """Reduce en luz lineal, con lanczos."""
    h = round(x.shape[0] * w / x.shape[1])
    b = oiio.ImageBuf(np.ascontiguousarray(x.astype(np.float32)))
    return oiio.ImageBufAlgo.resize(b, filtername="lanczos3", roi=oiio.ROI(0, w, 0, h, 0, 1, 0, x.shape[2])).get_pixels(oiio.FLOAT)


def franja(n, ancho):
    """Columnas de la franja del móvil: centrada en el aparato (mx), como la cámara de oficina.js."""
    if n in MEDIAS:  # vista a mitad de viaje: el centro también es el promedio, y va algo más ancha
        c = [sala["camaras"][k] for k in MEDIAS[n]]
        m, w = .5 + (sum(k.get("mx", (k["d"][0] + k["d"][2]) / 2) for k in c) / 2 - .5) / MARGEN, round(ancho * .46 / MARGEN / 2) * 2
        x0 = int(np.clip(round(m * ancho - w / 2), 0, ancho - w))
        return x0, x0 + w
    c = sala["camaras"][n]
    medio = lambda k: (k["d"][0] + k["d"][2]) / 2
    m = .5 + (c.get("mx", medio(c)) + medio(HECHO[n]) - medio(c) - .5) / MARGEN  # si «d» ha cambiado después de renderizar, el aparato está en otra columna
    w = round(ancho * c.get("franja", FRANJA) / MARGEN / 2) * 2
    x0 = int(np.clip(round(m * ancho - w / 2), 0, ancho - w))
    return x0, x0 + w


def una(t):
    n, c = t
    de = "intro" if n == "fondo" else n
    q = np.nan_to_num(rv.lee(os.path.join(E, f"{de}_{c}.exr"))["Combined"])
    if JUEGO == "movil" and n != "fondo":
        x0, x1 = franja(n, q.shape[1])
        q = q[:, x0:x1]
    elif JUEGO != "grande":
        q = tamano(q, 1840 if JUEGO == "media" else 1472)
    elif n in MEDIAS and q.shape[1] > 2560:  # solo se ven con la cámara en marcha
        q = tamano(q, 2560)
    x = np.maximum(q[..., :3], 0)
    s = float(max(np.percentile(x, 99.97), PISO.get(c, 1e-4)))
    p = avif(f"{n}_{c}", np.clip(x / s, 0, 1) ** (1 / 2.2), CRF + (4 if n == "fondo" else 2 if n in MEDIAS else 0))
    if c == "cielo":
        p += avif(n + "_alfa", np.clip(q[..., 3], 0, 1), 24, True)
    return n, c, round(s, 5), p


def camara(n):
    """Proyección de la imagen; al recortar cambian la anchura y el centro."""
    p = json.load(open(os.path.join(E, ("intro" if n == "fondo" else n) + ".json")))
    if JUEGO == "movil" and n != "fondo":
        w = q_ancho
        x0, x1 = franja(n, w)
        p["ox"], p["tx"] = p["ox"] + p["tx"] * ((x0 + x1) / w - 1), p["tx"] * (x1 - x0) / w
    return p


NOMBRES = [n for n in list(sala["camaras"]) + list(MEDIAS) + (["fondo"] if JUEGO == "movil" else []) if not SOLO or n in SOLO or (n == "fondo" and "intro" in SOLO)]
q_ancho = oiio.ImageInput.open(os.path.join(E, NOMBRES[0].replace("fondo", "intro") + "_cielo.exr")).spec().width
hay = [(n, c) for n in NOMBRES for c in (sys.argv[6].split(",") if len(sys.argv) > 6 else CAPAS) if os.path.exists(os.path.join(E, f"{'intro' if n == 'fondo' else n}_{c}.exr"))]
with ThreadPoolExecutor(3) as ex:
    fin = list(ex.map(una, hay))
for n in NOMBRES:
    f = [x for x in fin if x[0] == n]
    print("%-12s %5.0f KB  " % (n, sum(x[3] for x in f) / 1024) + "  ".join("%s %.0f" % (x[1], x[3] / 1024) for x in f))
print("total %.2f MB" % (sum(x[3] for x in fin) / 1e6))
sala.update(escala={**antes.get("escala", {}), **{f"{n}_{c}": s for n, c, s, _ in fin}}, paradas={**antes.get("paradas", {}), **{n: camara(n) for n in NOMBRES}})
json.dump(sala, open(os.path.join(S, "oficina.json"), "w"), separators=(",", ":"))
