# Convierte la panorámica de Barcelona (una imagen lineal por luz) en las capas que mezcla la web.
# Uso (con el Python de portfolio-datos-ciudad/venv):  python capas_ciudad.py <carpeta_datos> <renders> <salida> [crf=10] [reduce=1]
# <renders> contiene C_<capa>.exr de barcelona.py, o C_<capa>.npy si vienen de otro sitio:
#   cielo, sol                            color en blanco, sin cielo de fondo (los renderiza render_capas.sh)
#   mascaras                              rojo = cielo, verde = mar, azul = calzada
#   dist                                  distancia en metros (en los EXR es la capa Depth de «cielo»)
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lidar

D, E, S = sys.argv[1:4]
CRF, RED = (int(sys.argv[i]) if len(sys.argv) > i else v for i, v in ((4, 10), (5, 1)))
MARCO = [-46, 26, -24, 14]
CERCA, LEJOS = 50.0, 60000.0
os.makedirs(S, exist_ok=True)


def lee(n, pasada="Combined"):
    r = os.path.join(E, "C_%s.npy" % n)
    if os.path.exists(r):
        return np.load(r).astype(np.float32)
    import revelar
    return revelar.lee(os.path.join(E, "C_%s.exr" % n))[pasada]


def encoge(x):
    if RED == 1:
        return x
    h, w = x.shape[0] // RED * RED, x.shape[1] // RED * RED
    return x[:h, :w].reshape(h // RED, RED, w // RED, RED, -1).mean((1, 3)).reshape((h // RED, w // RED) + x.shape[2:])


srgb = lambda x: np.where(x < .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)


def avif(nombre, x, crf):
    gris = x.ndim == 2
    h, w = x.shape[0] // 2 * 2, x.shape[1] // 2 * 2
    b = np.round(np.clip(x[:h, :w], 0, 1) * 65535).astype("<u2").tobytes()
    ruta = os.path.join(S, nombre + ".avif")
    p = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray16le" if gris else "rgb48le", "-s", "%dx%d" % (w, h), "-color_range", "pc", "-i", "-", "-frames:v", "1",
         "-vf", "scale=out_color_matrix=bt709:out_range=pc" + (",format=gray" if gris else ",format=yuv444p10le"), "-c:v", "libaom-av1", "-still-picture", "1", "-crf", str(crf), "-b:v", "0", "-cpu-used", "5", "-row-mt", "1", "-tiles", "2x2", "-threads", "4",
         "-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-colorspace", "bt709", "-color_range", "pc", ruta]
    r = subprocess.run(p, input=b, capture_output=True)
    if r.returncode:
        raise RuntimeError(nombre + ": " + r.stderr.decode()[-400:])
    return nombre, w, h, os.path.getsize(ruta)


esc = {}


def color(n, crf=CRF, p=99.9, tope=None):
    c = encoge(np.maximum(lee(n)[..., :3], 0))
    s = esc[n] = round(float(tope or max(np.percentile(c, p), 1e-3)), 5)
    return avif(n, srgb(np.clip(c / s, 0, 1)), crf)


def dist():
    d = lee("dist") if os.path.exists(os.path.join(E, "C_dist.npy")) else lee("cielo", "Depth")
    d = (d[..., 0] if d.ndim == 3 else d)[::RED, ::RED]
    return avif("dist", np.log2(np.clip(d, CERCA, LEJOS) / CERCA) / math.log2(LEJOS / CERCA), min(CRF, 8))


tareas = [lambda: color("cielo", tope=1.0), lambda: color("sol", tope=1.0), lambda: avif("mascaras", encoge(lee("mascaras")[..., :3]), min(CRF, 14)), dist]
with ThreadPoolExecutor(2) as ex:
    fin = list(ex.map(lambda f: f(), tareas))
for f in fin:
    print("%-10s %5d x %-5d %6.0f KB" % (f[0], f[1], f[2], f[3] / 1024))
print("total %.2f MB" % (sum(f[3] for f in fin) / 1e6))

# la calle con tráfico, vista desde el mirador: x a la derecha, y hacia el mar, z respecto al ojo
ojo = float(np.load(os.path.join(D, "mapas", "ciudad.npz"))["ojo"])
vias = []
for v in json.load(open(os.path.join(D, "mapas", "trafico.json"))):
    p = np.array(v["p"], float)
    x, y = lidar.al_mirador(p[:, 0], p[:, 1])
    m = sum(b - a for a, b in v["v"])
    if m > 800:
        vias.append([[round(float(a), 2), round(float(b), 2), round(float(c) - ojo + .1, 2)] for a, b, c in zip(x, y, p[:, 2])])
import piezas

partes, pos, mat = [], [], []
for tipo, taxi in piezas.COCHES:
    q, m, _ = piezas.coche(tipo, taxi)
    partes.append([len(pos), len(q), int(taxi)])
    pos += list(q)
    mat += list(m)
b = np.round(np.array(pos).reshape(-1, 3) * 1000).astype("<i2").tobytes() + np.array(mat, np.uint8).tobytes()
open(os.path.join(S, "coches.bin"), "wb").write(b)
json.dump(dict(marco=MARCO, escala=esc, cerca=CERCA, lejos=LEJOS, ojo=round(ojo, 2), vias=vias, coches=partes, caras=len(pos), pinturas=[[round(float(v), 3) for v in c] for c in piezas.PINTURAS]), open(os.path.join(S, "ciudad.json"), "w"), separators=(",", ":"))
print("vías con tráfico: %d; coches: %d caras, %.0f KB" % (len(vias), len(pos), len(b) / 1024))
