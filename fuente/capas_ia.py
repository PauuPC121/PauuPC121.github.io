# Relieve de la Barcelona de la ventana: lo que necesitan las transformaciones de revolucion.js para trabajar en tres dimensiones.
# Uso (con el Python de portfolio-datos-ciudad/venv):  python capas_ia.py <carpeta_datos> <salida> [reduce=1]     p. ej. ../capas/ciudad  y  ../capas/ciudad-m 2
#   relieve.webp   distancia de cada punto con 12 bits y sin pérdidas (verde = 8 bits altos, rojo = 4 bajos), en la misma escala logarítmica que dist.avif
#   forma.avif     rojo y verde = orientación de la superficie (x, z); azul = árboles
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
D, S = sys.argv[1:3]
RED = int(sys.argv[3]) if len(sys.argv) > 3 else 1
MARCO, CERCA, LEJOS = [-46, 26, -24, 14], 50.0, 60000.0


def lee(n, pasada="Combined"):  # los originales están en EXR; si este Python no trae OpenImageIO, se pasan antes a .npy con el de Blender
    c = os.environ.get("NPY")
    if c:
        return np.load(os.path.join(c, {"Depth": "z", "Combined": n}[pasada] + ".npy")).astype("f4")
    import revelar
    return revelar.lee(os.path.join(D, "maestros", "fase1", "C_%s.exr" % n))[pasada]


z = lee("cielo", "Depth")
z = np.minimum(z[..., 0] if z.ndim == 3 else z, 1e5)
masc, col = lee("mascaras"), lee("cielo")
h, w = z.shape
cie, mar = masc[..., 0] > .5, masc[..., 1] > .5
lat = np.radians(MARCO[3] - (np.arange(h) + .5) / h * (MARCO[3] - MARCO[2]))[:, None].astype("f4")
lon = np.radians(MARCO[0] + (np.arange(w) + .5) / w * (MARCO[1] - MARCO[0]))[None].astype("f4")
P = np.stack([z * np.sin(lon) * np.cos(lat), z * np.cos(lon) * np.cos(lat), z * np.sin(lat) * np.ones_like(lon)], -1)


def pendiente(eje):  # hacia el vecino que está en la misma superficie: el del salto de distancia menor
    a, k = np.diff(P, axis=eje, append=np.take(P, [-1], eje)), np.abs(np.diff(z, axis=eje, append=np.take(z, [-1], eje)))
    return np.where((k < np.roll(k, 1, eje))[..., None], a, np.roll(a, 1, eje))


N = np.cross(pendiente(1), -pendiente(0))
N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
N[(N * P).sum(-1) > 0] *= -1
N[cie | ~np.isfinite(N).all(-1)] = [0, -1, 0]
# árboles: donde la orientación cambia al azar de un punto a otro (hojas) y el color es oscuro y nada azul ni rojizo
media = np.stack([nd.uniform_filter(N[..., i], 9) for i in range(3)], -1)
caos = 1 - np.linalg.norm(media, axis=-1)
c = np.stack([nd.uniform_filter(col[..., i], 7) for i in range(3)], -1)
s = c.sum(-1) + 1e-4
arbol = np.clip((caos - .30) / .16, 0, 1) * np.clip((.42 - s) / .12, 0, 1) * np.clip((c[..., 1] / s - .315) / .015, 0, 1) * ~cie * ~mar
arbol = nd.uniform_filter(nd.grey_closing(nd.median_filter(arbol, 5), 7), 3)
copa = np.stack([nd.uniform_filter(N[..., i], 5) for i in range(3)], -1) + [0, -.15, .55]
copa /= np.linalg.norm(copa, axis=-1, keepdims=True)
N = np.where(arbol[..., None] > .3, copa, N)

q = np.round(np.clip(np.log2(np.clip(z, CERCA, LEJOS) / CERCA) / math.log2(LEJOS / CERCA), 0, 1) * 4095).astype("i4")
q[cie] = 4095
q = q[::RED, ::RED]
rgb = np.zeros(q.shape + (3,), "u1")
rgb[..., 1], rgb[..., 0] = q >> 4, q & 15
os.makedirs(S, exist_ok=True)
Image.fromarray(rgb).save(os.path.join(S, "relieve.webp"), lossless=True, quality=100, method=6)
f = np.stack([N[..., 0] * .5 + .5, N[..., 2] * .5 + .5, arbol], -1)
M = RED * 2  # la orientación va a la mitad de tamaño: no necesita más y pesa cuatro veces menos
f = f[: h // M * M, : w // M * M].reshape(h // M, M, w // M, M, 3).mean((1, 3))
r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", "%dx%d" % (w // M, h // M), "-color_range", "pc", "-i", "-", "-frames:v", "1", "-vf", "scale=out_color_matrix=bt709:out_range=pc,format=yuv444p10le",
                    "-c:v", "libaom-av1", "-still-picture", "1", "-crf", "24", "-b:v", "0", "-cpu-used", "5", "-row-mt", "1", "-tiles", "2x2", "-threads", "4", "-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-colorspace", "bt709", "-color_range", "pc",
                    os.path.join(S, "forma.avif")], input=np.round(np.clip(f, 0, 1) * 65535).astype("<u2").tobytes(), capture_output=True)
if r.returncode:
    raise SystemExit(r.stderr.decode()[-400:])
for n in ("relieve.webp", "forma.avif"):
    print("%-14s %5.0f KB" % (n, os.path.getsize(os.path.join(S, n)) / 1024))
if os.environ.get("VER"):
    Image.fromarray((np.clip(arbol, 0, 1) * 255).astype("u1")).resize((2160, 1140)).save(os.environ["VER"])
