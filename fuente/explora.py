# La Barcelona que se puede recorrer (explora.js): edificios, terreno, árboles, foto aérea y monumentos, listos para dibujarse en el navegador.
# Datos: ICGC (LiDAR Territorial v3.1, CC BY 4.0) y Dirección General del Catastro. Los originales no se publican: aquí solo salen volúmenes simplificados.
# Uso (con el Python de portfolio-datos-ciudad/venv, después de «lidar.py leer»):
#   python explora.py <carpeta_datos> <capas/explora> [volumenes|modelos|foto|vias|lejos|empaqueta|todo]
# Ejes: metros hacia el este y hacia el norte desde la esquina ESQ (UTM 31N), y altura sobre el mar.
import glob
import gzip
import json
import math
import os
import pickle
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import shapely
from scipy import ndimage as nd
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

import catastro
import lidar as L

D, S = sys.argv[1:3]
QUE = sys.argv[3] if len(sys.argv) > 3 else "todo"
ESQ, ANCHO, ALTO = (430000, 4581000), 6000, 5000  # zona en metros
P = L.PASO
TR, TESELA = 10, 500  # paso del terreno y lado de cada trozo, en metros
TMP = os.path.join(D, "mapas")  # aquí deja este programa sus pasos intermedios; los .pkl solo los escribe y los lee él, en este PC
T0 = time.time()
os.makedirs(S, exist_ok=True)


def paso(*a):
    print("%6.1fs" % (time.time() - T0), *a, flush=True)


def aqui(x, y):
    """De los ejes de los mapas (x = derecha de la ventana) a los de este programa."""
    e, n = L.a_utm(np.asarray(x, float), np.asarray(y, float))
    return e - ESQ[0], n - ESQ[1]


HOJAS = []
for ruta in sorted(glob.glob(os.path.join(D, "mapas", "hoja_*.npz"))):
    h = int(re.search(r"(\d{6})", os.path.basename(ruta))[1])
    HOJAS.append((ruta, h // 1000 * 1000 - ESQ[0], 4000000 + h % 1000 * 1000 - ESQ[1]))
N = int(1000 / P)
NX, NY = int(ANCHO / P), int(ALTO / P)
SF_XY = [float(v) for v in aqui(-157.01, 940.39)]


def en(la, lo):
    return np.array(L.utm(la, lo)) - ESQ


def agua_de(M):
    """El láser casi no vuelve del agua: zonas amplias, bajas y sin puntos."""
    k = 8
    c = sum((M["n_" + g] > 0).astype(np.float32) for g in L.GRUPOS)
    c = (c > 0).reshape(N // k, k, N // k, k).mean((1, 3))
    a = nd.binary_opening(np.pad(c < .12, 4, mode="edge"), np.ones((3, 3)))
    a = nd.binary_closing(a, np.ones((5, 5)), iterations=2)[4:-4, 4:-4]
    lb, n = nd.label(a)
    t = np.bincount(lb.ravel(), minlength=n + 1) * (k * P) ** 2
    return np.kron(a & (t > 9000)[lb], np.ones((k, k), bool))


# ------------------------------------------------------------------------------------------------ volúmenes
def volumenes():
    partes, info = catastro.lee(D, 6500)
    paso("Catastro:", len(partes), "volúmenes")
    hay_hoja = {(a // 1000, b // 1000) for _, a, b in HOJAS}
    cajas = {}
    for r, n, f, h in partes:
        if n < 1:
            continue
        c = np.stack(aqui(f[:, 0], f[:, 1]), 1)
        m = c.mean(0)
        k = (int(m[0] // 1000), int(m[1] // 1000))
        if k not in hay_hoja:
            continue
        p = shapely.make_valid(Polygon(c, [np.stack(aqui(q[:, 0], q[:, 1]), 1) for q in h]))
        for q in getattr(p, "geoms", [p]):
            if q.geom_type == "Polygon" and q.area > 7:
                cajas.setdefault(k, []).append((r, n, q))
    del partes
    altura = np.zeros((NY, NX), np.uint16)  # lo más alto de cada celda en decímetros + 100: dice qué parte de cada pared asoma
    terr = np.full((ALTO // TR, ANCHO // TR), np.nan, np.float32)
    agua = np.zeros((ALTO // TR, ANCHO // TR), np.uint8)
    fuera, arboles = [], []
    for ruta, x0, y0 in HOJAS:
        with np.load(ruta) as d:
            M = {k: d[k] for k in ("n_suelo", "z_suelo", "n_techo", "z_techo", "n_arbol", "alto_arbol", "n_encima", "n_fachada")}
        suelo, _ = L.terreno(M)
        ag = agua_de(M)
        k = int(TR / P)
        iy, ix = y0 // TR, x0 // TR
        n = 1000 // TR
        terr[iy:iy + n, ix:ix + n] = suelo.reshape(n, k, n, k).mean((1, 3))
        agua[iy:iy + n, ix:ix + n] = ag.reshape(n, k, n, k).mean((1, 3)) > .5
        mia = cajas.get((x0 // 1000, y0 // 1000), [])
        eti = np.zeros((N, N), np.int32)
        for j, (_, _, q) in enumerate(mia, 1):
            an = [(np.asarray(c.coords) - (x0, y0)) / P - .5 for c in (q.exterior, *q.interiors)]
            cv2.fillPoly(eti, [np.round(c * 16).astype(np.int32) for c in an], j, shift=4)
        # árboles: cumbres de la copa medida
        copa = np.where(M["n_arbol"] > 0, M["alto_arbol"] - suelo, 0)
        liso = nd.gaussian_filter(nd.grey_closing(copa, 3), 1.7)
        ay, ax = np.nonzero((liso == nd.maximum_filter(liso, 11)) & (liso > 2.4) & (eti == 0))
        ocupa = nd.uniform_filter((copa > 2).astype(np.float32), 15)
        arboles.append(np.column_stack([x0 + (ax + .5) * P, y0 + (ay + .5) * P, suelo[ay, ax], np.minimum(nd.maximum_filter(copa, 5)[ay, ax], 26), np.clip(1.3 + 3.3 * ocupa[ay, ax], 1.3, 4.8)]))
        # alturas: mediana de los puntos de tejado que caen dentro de cada volumen
        J = len(mia)
        if J:
            hay, ids = M["n_techo"] > 0, np.arange(1, J + 1)
            area = np.maximum(np.bincount(eti.ravel(), minlength=J + 1)[1:], 1)
            con = np.bincount(eti[hay], minlength=J + 1)[1:]
            z = np.array(nd.median(np.nan_to_num(M["z_techo"]), np.where(hay, eti, 0), ids), float)
            b = np.array(nd.minimum(suelo, eti, ids), float)
            pl = np.array([q[1] for q in mia])
            malo = (con < 6) | (con / area < .15) | ~np.isfinite(z)
            b = np.where(np.isfinite(b) & (b > -5) & (b < 200), b, np.nanmedian(suelo))
            z[malo] = b[malo] + 3.1 * pl[malo] + .4
            z = np.maximum(z, b + 2.6)
            # los trozos de un mismo edificio con la misma altura se funden en uno
            por = {}
            for j, (r, _, _) in enumerate(mia):
                por.setdefault(r, []).append(j)
            for r, js in por.items():
                js.sort(key=lambda j: z[j])
                gr = [[js[0]]]
                for j in js[1:]:
                    if z[j] - z[gr[-1][0]] < .9:
                        gr[-1].append(j)
                    else:
                        gr.append([j])
                for g in gr:
                    a = np.array([mia[j][2].area for j in g])
                    zz, bb = float((z[g] * a).sum() / a.sum()), float(min(b[j] for j in g))
                    u = shapely.union_all([mia[j][2].buffer(.12, join_style="mitre") for j in g]).buffer(-.12, join_style="mitre") if len(g) > 1 else mia[g[0]][2]
                    for q in getattr(u, "geoms", [u]):
                        if q.geom_type != "Polygon" or q.area < 10:
                            continue
                        q = Polygon(q.exterior, [i for i in q.interiors if Polygon(i).area > 4]).simplify(.35)
                        if q.geom_type == "Polygon" and q.is_valid and q.area > 9:
                            anio, uso = info.get(r, (0, ""))
                            fuera.append((r, zz, bb, max(mia[j][1] for j in g), anio, uso, orient(q)))
            alt = np.append(0, np.round(z * 10 + 100)).clip(0, 65535).astype(np.uint16)[eti]
        else:
            alt = np.zeros((N, N), np.uint16)
        s = np.round(suelo * 10 + 100).clip(0, 65535).astype(np.uint16)
        altura[y0 * 2:y0 * 2 + N, x0 * 2:x0 * 2 + N] = np.maximum(alt, s)
        paso("hoja %d,%d: %d volúmenes, %d árboles, agua %.0f%%" % (x0 // 1000, y0 // 1000, J, len(arboles[-1]), 100 * ag.mean()))
    with open(os.path.join(TMP, "explora_vol.pkl"), "wb") as f:
        pickle.dump(fuera, f)
    np.savez_compressed(os.path.join(TMP, "explora_base.npz"), altura=altura, terr=terr, agua=agua, arboles=np.concatenate(arboles).astype(np.float32))
    paso("volúmenes fundidos:", len(fuera), "vértices:", sum(len(q[6].exterior.coords) + sum(len(i.coords) for i in q[6].interiors) for q in fuera))


# ------------------------------------------------------------------------------------------------ monumentos
def aligera(q, mat, col, celda):
    """Agrupa vértices en celdas y deja triángulos: el modelo del render tiene medio millón de caras y aquí no hacen falta."""
    v = q.reshape(-1, 3).astype(np.float64)
    c = np.floor(v / celda).astype(np.int64)
    c -= c.min(0)
    m = np.repeat(mat, 4).astype(np.int64)
    n1, n2 = c[:, 0].max() + 1, c[:, 1].max() + 1
    clave = ((c[:, 2] * n2 + c[:, 1]) * n1 + c[:, 0]) * 32 + m
    _, inv = np.unique(clave, return_inverse=True)
    k = inv.max() + 1
    n = np.bincount(inv, minlength=k)
    vv = np.stack([np.bincount(inv, v[:, i], k) / n for i in range(3)], 1)
    cc = np.stack([np.bincount(inv, np.repeat(col[:, i], 4), k) / n for i in range(3)], 1)
    mm = np.zeros(k, np.uint8)
    mm[inv] = m
    i = inv.reshape(-1, 4)
    t = np.concatenate([i[:, [0, 1, 2]], i[:, [0, 2, 3]]])
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    a = np.linalg.norm(np.cross(vv[t[:, 1]] - vv[t[:, 0]], vv[t[:, 2]] - vv[t[:, 0]]), axis=1)
    t = t[a > 1e-4]
    _, u = np.unique(np.sort(t, 1), axis=0, return_index=True)  # caras repetidas
    usa, t2 = np.unique(t[np.sort(u)], return_inverse=True)
    return vv[usa], cc[usa], mm[usa], t2.reshape(-1, 3)


def modelos():
    import piezas
    import sagrada

    with open(os.path.join(TMP, "explora_vol.pkl"), "rb") as f:
        V = pickle.load(f)
    cen = np.array([q[6].centroid.coords[0] for q in V])
    zt, bs = np.array([q[1] for q in V]), np.array([q[2] for q in V])
    piez, sitios = [], {}
    quita = np.hypot(*(cen - SF_XY).T) < 62
    q, m, c = sagrada.construir()
    b = math.radians(135.55)  # su eje mira al sureste (ver barcelona.py)
    fx, fy = (math.cos(b), -math.sin(b)), (math.sin(b), math.cos(b))
    w = np.stack([q[..., 0] * fx[0] + q[..., 1] * fy[0] + SF_XY[0], q[..., 0] * fx[1] + q[..., 1] * fy[1] + SF_XY[1], q[..., 2] + 31.4], -1)
    piez.append(aligera(w, m, c, .8))
    sitios["sagrada"] = [*SF_XY, 31.4, 172.5]
    for nombre, la, lo, r_, hm, fn in (("glories", 41.4034, 2.1894, 45, 60, piezas.torre_glories), ("arts", 41.3869, 2.1964, 60, 90, piezas.torre_arts), ("mapfre", 41.3877, 2.1975, 60, 90, piezas.torre_mapfre)):
        s = (np.hypot(*(cen - en(la, lo)).T) < r_ + 40) & (zt - bs > hm)
        pts = np.concatenate([np.asarray(V[i][6].exterior.coords)[:-1] for i in np.where(s)[0]])
        z0 = float(np.median(bs[s]))
        quita |= s
        if nombre == "glories":
            x, y = pts.mean(0)
            q, m, c = fn(0, 0, z0)
            q = q + np.array([x, y, 0], q.dtype)
        else:
            x, y = cen[s].mean(0)
            q, m, c = fn(pts, z0, 154.0)
        alto = float(q[..., 2].max() - z0)
        piez.append(aligera(q, m + 10, c, .5))
        sitios[nombre] = [float(x), float(y), z0, alto]
        paso(nombre, "%.0f m de alto, %d volúmenes sustituidos" % (alto, s.sum()))
    # el Arc de Triomf no está en el Catastro: solo lo ve el láser (centro, giro y medidas de la hoja 431582)
    q, m, c = piezas.arco_triunfo(1499.68, 1491.76, 10.9, math.radians(44.4))
    piez.append(aligera(q, m, c, .06))
    sitios["arc"] = [1499.68, 1491.76, 10.9, 29.9]
    for q in piez:
        paso("pieza: %d vértices, %d triángulos" % (len(q[0]), len(q[3])))
    with open(os.path.join(TMP, "explora_mod.pkl"), "wb") as f:
        pickle.dump((piez, quita, sitios), f)


# ------------------------------------------------------------------------------------------------ foto aérea
def foto():
    """Lo que ve el avión desde arriba, a medio metro por píxel: teselas de 500 m y una vista general."""
    os.makedirs(os.path.join(S, "foto"), exist_ok=True)
    gen = np.zeros((ALTO // 2, ANCHO // 2, 3), np.float32)
    peso = np.zeros((ALTO // 2, ANCHO // 2), np.float32)
    tareas, lista = [], []
    lin = (np.arange(256) / 255.0) ** 2.2

    def guarda(im, ruta, crf):
        png = ruta[:-5] + ".png"
        cv2.imencode(".png", im[::-1, :, ::-1])[1].tofile(png)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", png, "-c:v", "libaom-av1", "-still-picture", "1", "-crf", str(crf), "-cpu-used", "4", "-pix_fmt", "yuv420p", ruta], check=True)
        os.remove(png)

    with ThreadPoolExecutor(4) as ex:
        for ruta, x0, y0 in HOJAS:
            with np.load(ruta) as d:
                n = {k: d["n_" + k] for k in L.GRUPOS}
                ks = ["suelo", "techo", "arbol", "encima"]
                top = np.stack([np.where(n[k] > 0, d["alto_" + k], -99) for k in ks]).argmax(0)
                im = np.zeros((N, N, 3), np.uint8)
                for i, k in enumerate(ks):
                    im[top == i] = d["rgb_" + k][top == i]
            ag = agua_de({"n_" + k: n[k] for k in n})
            hay = sum(n[k] > 0 for k in ks) > 0
            im = im[tuple(nd.distance_transform_edt(~hay, return_distances=False, return_indices=True))]
            med = cv2.medianBlur(im, 3)  # sin motas sueltas, pero conservando el detalle
            mota = np.abs(im.astype(int) - med).sum(-1) > 90
            im[mota] = med[mota]
            im[ag] = (52, 78, 84)
            gen[y0 // 2:y0 // 2 + 500, x0 // 2:x0 // 2 + 500] = lin[im].reshape(500, 4, 500, 4, 3).mean((1, 3))
            peso[y0 // 2:y0 // 2 + 500, x0 // 2:x0 // 2 + 500] = 1
            for j in range(2):
                for i in range(2):
                    z = np.s_[j * 1000:(j + 1) * 1000, i * 1000:(i + 1) * 1000]
                    if ag[z].mean() > .97:
                        continue
                    k = "%d_%d" % (x0 // 500 + i, y0 // 500 + j)
                    lista.append(k)
                    tareas.append(ex.submit(guarda, im[z].copy(), os.path.join(S, "foto", k + ".avif"), 26))
            paso("foto %d,%d" % (x0 // 1000, y0 // 1000))
        for t in tareas:
            t.result()
    # alrededor de lo que hay, el color medio va fundiéndose: así no se ve el corte
    f = gen[tuple(nd.distance_transform_edt(peso == 0, return_distances=False, return_indices=True))]
    b = np.stack([nd.gaussian_filter(f[..., c], 60) for c in range(3)], -1)
    im = np.round(np.clip(np.where(peso[..., None] > 0, gen, b), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    guarda(im, os.path.join(S, "general.avif"), 24)
    with open(os.path.join(TMP, "explora_foto.json"), "w") as f:
        json.dump(sorted(lista), f)
    paso("teselas:", len(lista), "%.1f MB" % (sum(os.path.getsize(os.path.join(S, "foto", k + ".avif")) for k in lista) / 1e6), "| general %.0f KB" % (os.path.getsize(os.path.join(S, "general.avif")) / 1e3))


# ------------------------------------------------------------------------------------------------ calles por las que pasan coches
def vias():
    """Pasillos rectos y largos sin edificios: salen de barrer la ciudad en todas las direcciones."""
    B = np.load(os.path.join(TMP, "explora_base.npz"))
    terr = B["terr"]
    k = int(2 / P)
    alt = B["altura"].reshape(ALTO // 2, k, ANCHO // 2, k).max((1, 3)) / 10.0 - 10
    hay = np.isfinite(terr)
    g = np.kron(np.where(hay, terr, 0), np.ones((TR // 2, TR // 2)))
    tapa = (alt - g > 2.6) | np.kron(~hay | (B["agua"] > 0), np.ones((TR // 2, TR // 2), bool))
    dist = cv2.distanceTransform((~tapa).astype(np.uint8), cv2.DIST_L2, 5) * 2
    h, w = tapa.shape
    lado = int(math.hypot(h, w)) + 4
    cand = []
    for a in np.arange(0, 180, .5):
        M = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1)
        M[:, 2] += lado / 2 - w / 2, lado / 2 - h / 2
        r = cv2.warpAffine(dist.astype(np.float32), M, (lado, lado), flags=cv2.INTER_LINEAR, borderValue=0)  # las rectas buscadas quedan horizontales
        inv = cv2.invertAffineTransform(M)
        for y in range(0, lado):
            f = r[y]
            if (f > 6).sum() < 200:
                continue
            c = np.diff(np.concatenate([[0], (f > 5).astype(np.int8), [0]]))
            for i, j in zip(np.where(c == 1)[0], np.where(c == -1)[0]):
                if j - i < 210:
                    continue
                m = float(np.median(f[i:j]))
                if m > 27 or (m > 14 and (f[i:j].std() > 4.6 or np.percentile(f[i:j], 92) > 31)):
                    continue  # playas, vías de tren y parques: el ancho cambia mucho; en una avenida no
                p = inv @ np.array([[i + 3, j - 3], [y, y], [1, 1]], float)
                cand.append(((j - i) * min(m, 14) - .4 * (j - i) * f[i:j].std() * (m < 16), m, *(p.T.ravel() * 2)))
    cand.sort(reverse=True)
    usado = np.zeros((h, w), np.uint8)
    sal = []
    for _, m, x0, y0, x1, y1 in cand:
        n = int(math.hypot(x1 - x0, y1 - y0) / 6)
        px, py = np.linspace(x0, x1, n) / 2, np.linspace(y0, y1, n) / 2
        ix, iy = px.astype(int).clip(0, w - 1), py.astype(int).clip(0, h - 1)
        d = usado[iy, ix]
        rumbo = math.degrees(math.atan2(x1 - x0, y1 - y0)) % 180
        if (d == 1 + int(rumbo // 12)).mean() > .3 or (d == 1 + int((rumbo // 12 + 1) % 15)).mean() > .3 or (d == 1 + int((rumbo // 12 - 1) % 15)).mean() > .3 or (m > 14 and (d > 0).mean() > .62):
            continue
        cv2.line(usado, (int(x0 / 2), int(y0 / 2)), (int(x1 / 2), int(y1 / 2)), 1 + int(rumbo // 12), int(max(8, m)))
        sal.append([round(v) for v in (x0, y0, x1, y1)] + [round(m, 1)])
    with open(os.path.join(TMP, "explora_vias.json"), "w") as f:
        json.dump(sal, f)
    paso("calles:", len(sal), "%.0f km" % (sum(math.hypot(q[2] - q[0], q[3] - q[1]) for q in sal) / 1e3), "anchas:", sum(q[4] > 15 for q in sal))


# ------------------------------------------------------------------------------------------------ el resto de la ciudad: contornos y plantas del Catastro, sin láser ni foto
LEJ = (-7000, -4000, 16500, 15000)  # esquina y tamaño
# altitudes conocidas (aproximadas) para levantar el terreno donde no hay láser
COTAS = [(41.4061, 2.1504, 95), (41.4136, 2.1527, 135), (41.4172, 2.1575, 262), (41.4193, 2.1617, 258), (41.4187, 2.1470, 245), (41.3990, 2.1216, 120), (41.4046, 2.1352, 125), (41.4096, 2.1379, 142), (41.4225, 2.1187, 512), (41.4184, 2.1239, 411),
         (41.4174, 2.1142, 445), (41.4277, 2.1427, 170), (41.4305, 2.1605, 88), (41.4417, 2.1662, 130), (41.4300, 2.1745, 62), (41.4382, 2.1747, 75), (41.4498, 2.1905, 55), (41.4355, 2.1897, 28), (41.4590, 2.1790, 190), (41.4560, 2.1840, 110), (41.3925, 2.1438, 65),
         (41.3878, 2.1177, 80), (41.3809, 2.1228, 50), (41.3853, 2.1318, 55), (41.3793, 2.1400, 28), (41.3751, 2.1490, 26), (41.3758, 2.1180, 35), (41.3843, 2.1118, 70), (41.3870, 2.1701, 18), (41.3758, 2.1778, 3), (41.3858, 2.1640, 22), (41.3634, 2.1660, 172),
         (41.3684, 2.1534, 62), (41.3648, 2.1557, 105), (41.3610, 2.1490, 60), (41.3500, 2.1400, 5), (41.3400, 2.1350, 4), (41.3600, 2.1300, 8), (41.4300, 2.2180, 10), (41.4370, 2.2050, 12), (41.4450, 2.2300, 15), (41.4700, 2.2500, 60), (41.4900, 2.2300, 220),
         (41.4332, 2.1647, 132), (41.4440, 2.1720, 110), (41.4478, 2.1765, 165), (41.3975, 2.1580, 50), (41.4440, 2.1350, 330), (41.4520, 2.1500, 300), (41.4600, 2.1650, 260), (41.4350, 2.1300, 380), (41.4300, 2.1150, 330), (41.4160, 2.1080, 360), (41.3930, 2.1010, 398),
         (41.3955, 2.1120, 135), (41.4050, 2.1100, 280), (41.4100, 2.1200, 270), (41.4130, 2.1330, 190), (41.4220, 2.1330, 260), (41.4400, 2.1530, 160), (41.4600, 2.1300, 230), (41.4700, 2.1500, 90), (41.4650, 2.1900, 45), (41.4750, 2.2050, 200), (41.3750, 2.0950, 90)]
COSTA = [(41.3720, 2.1908), (41.3672, 2.1900), (41.3680, 2.1885), (41.3735, 2.1868), (41.3795, 2.1858), (41.3795, 2.1830), (41.3752, 2.1795), (41.3700, 2.1800), (41.3610, 2.1720), (41.3500, 2.1620), (41.3380, 2.1560), (41.3100, 2.1500), (41.2900, 2.1300), (41.2000, 2.1300), (41.2000, 2.6000),
         (41.5600, 2.6000), (41.4800, 2.3250), (41.4680, 2.2880), (41.4470, 2.2520), (41.4300, 2.2440), (41.4190, 2.2330), (41.4110, 2.2290), (41.4070, 2.2235), (41.3985, 2.2130), (41.3925, 2.2070), (41.3870, 2.2030), (41.3830, 2.1975), (41.3780, 2.1924)]


def lejos():
    from scipy.interpolate import RBFInterpolator
    B = np.load(os.path.join(TMP, "explora_base.npz"))
    terr = B["terr"]
    hay = np.isfinite(terr)
    x0, y0, an, al = LEJ
    paso_t = 100
    # terreno: las altitudes conocidas, y el terreno medido en el borde de lo que hay para que case
    pts = [(*en(a, b), z) for a, b, z in COTAS]
    b = hay[::20, ::20]
    pts += [(i * 200 + 5, j * 200 + 5, float(terr[j * 20, i * 20])) for j, i in zip(*np.nonzero(b))]
    pts = np.array([p for n, p in enumerate(pts) if n >= len(COTAS) or not (0 < p[0] < ANCHO and 0 < p[1] < ALTO and hay[int(p[1] // TR), int(p[0] // TR)])])
    nx, ny = an // paso_t + 1, al // paso_t + 1
    gx, gy = np.meshgrid(x0 + np.arange(nx) * paso_t, y0 + np.arange(ny) * paso_t)
    q = np.column_stack([gx.ravel(), gy.ravel()])
    z = RBFInterpolator(pts[:, :2], pts[:, 2], neighbors=40, kernel="linear", smoothing=2)(q).reshape(ny, nx)
    z = np.clip(nd.gaussian_filter(z, .7), 1.2, 520)
    mar = np.zeros((ny, nx), np.uint8)
    cv2.fillPoly(mar, [np.round((np.array([en(*c) for c in COSTA]) - (x0, y0)) / paso_t * 16).astype(np.int32)], 1, shift=4)
    dentro = (gx >= 0) & (gx < ANCHO) & (gy >= 0) & (gy < ALTO)
    iy, ix = (gy // TR).astype(int).clip(0, ALTO // TR - 1), (gx // TR).astype(int).clip(0, ANCHO // TR - 1)
    medido = dentro & hay[iy, ix]
    mar = np.where(medido, B["agua"][iy, ix] > 0, mar > 0)
    z = np.where(medido & ~mar, terr[iy, ix], z)
    # edificios fuera de las hojas del láser: un volumen por finca (dos si tiene una parte mucho más alta)
    partes, info = catastro.lee(D, 6500)
    hojas = {(a // 1000, b // 1000) for _, a, b in HOJAS}
    por = {}
    for r, n, f, h in partes:
        if n < 1:
            continue
        c = np.stack(aqui(f[:, 0], f[:, 1]), 1)
        m = c.mean(0)
        if (int(m[0] // 1000), int(m[1] // 1000)) in hojas and 0 < m[0] < ANCHO and 0 < m[1] < ALTO:
            continue
        p = shapely.make_valid(Polygon(c))
        por.setdefault(r, []).extend((n, g) for g in getattr(p, "geoms", [p]) if g.geom_type == "Polygon" and g.area > 14)
    del partes
    sal = []
    rng = np.random.default_rng(3)
    for r, l in por.items():
        if not l:
            continue
        top = max(n for n, _ in l)
        bajo, alto = [g for g in l if g[0] < top * .55], [g for g in l if g[0] >= top * .55]
        for g in (alto, bajo):
            if not g or (g is bajo and max(n for n, _ in g) < 2):
                continue
            a = np.array([v.area for _, v in g])
            n = float((np.array([n for n, _ in g]) * a).sum() / a.sum())
            u = shapely.union_all([v.buffer(.6, join_style="mitre") for _, v in g]).buffer(-.6, join_style="mitre")
            for v in getattr(u, "geoms", [u]):
                if v.geom_type != "Polygon" or v.area < 60:
                    continue
                v = Polygon(v.exterior, [i for i in v.interiors if Polygon(i).area > 60]).simplify(1.2)
                if v.geom_type != "Polygon" or not v.is_valid or v.area < 60:
                    continue
                c = v.centroid
                zb = float(z[int((c.y - y0) / paso_t + .5), int((c.x - x0) / paso_t + .5)])
                anio, uso = info.get(r, (0, ""))
                sal.append((r, zb + 3.15 * n + .8 + rng.uniform(-.4, .4), zb, round(n), anio, uso, orient(v)))
    with open(os.path.join(TMP, "explora_lejos.pkl"), "wb") as f:
        pickle.dump((sal, z, mar), f)
    paso("lejos:", len(sal), "volúmenes,", sum(len(q[6].exterior.coords) for q in sal), "puntos")


# ------------------------------------------------------------------------------------------------ paquete para la web
def contornos(V, lado, tapado, sep=1.0):
    """Pasa los volúmenes a listas de números por trozos de «lado» metros. tapado(puntos, base) = altura de lo que hay delante de cada pared."""
    t = (np.array([q[6].centroid.coords[0] for q in V]) // lado).astype(int)
    _, nr = np.unique([v[0] for v in V], return_inverse=True)
    orden = np.lexsort((nr, t[:, 0], t[:, 1]))
    refs, anillos, puntos, asoma, cab, trozos = {}, [], [], [], [], {}
    for i in orden:
        r, z, b, pl, anio, uso, q = V[i]
        k = (int(t[i, 0]), int(t[i, 1]))
        o = np.array(k) * lado
        an = [np.asarray(c.coords)[:-1] for c in (q.exterior, *q.interiors)]
        an = [a for a in an if 3 <= len(a) <= 255]
        if not an or len(an) > 255:
            continue
        tr = trozos.setdefault(k, [0, 0, 0])
        tr[0] += 1
        cab.append((refs.setdefault(r, len(refs)), round((z + 10) * 10), round((b + 10) * 10), min(pl, 60), min(255, anio - 1780) if anio > 1780 else 0, int(catastro.estilo(np.array([anio]), [uso])[0]), len(an)))
        for a in an:
            anillos.append(len(a))
            puntos.append(np.round((a - o) * 10).astype(np.int32))
            sg = np.roll(a, -1, 0) - a
            nor = np.stack([sg[:, 1], -sg[:, 0]], 1) / np.maximum(np.hypot(*sg.T), 1e-6)[:, None]
            v = []
            for f in (.2, .5, .8):
                p = a + sg * f + nor * sep
                v.append(tapado(p, b))
            d = z - np.minimum(np.median(v, 0), z)
            asoma.append(np.where(d < .35, 0, np.ceil(d * 2 + 3)).clip(0, 255).astype(np.uint8))  # medios metros de pared a la vista, con un poco de más
            tr[1] += 1
            tr[2] += len(a)
    cab = np.array(cab)
    pt = np.concatenate(puntos)
    ini = np.cumsum([0] + anillos[:-1])
    dl = np.diff(pt, axis=0, prepend=np.zeros((1, 2), int))
    dl[ini[1:]] = pt[ini[1:]] - pt[ini[:-1]]  # el primer punto de cada contorno, respecto al del anterior
    return cab, np.array(anillos, np.uint8), dl, np.concatenate(asoma), [[*k, *v] for k, v in trozos.items()], len(refs)


def empaqueta():
    with open(os.path.join(TMP, "explora_vol.pkl"), "rb") as f:
        V = pickle.load(f)
    with open(os.path.join(TMP, "explora_mod.pkl"), "rb") as f:
        piez, quita, sitios = pickle.load(f)
    B = np.load(os.path.join(TMP, "explora_base.npz"))
    altura, terr, agua, arb = B["altura"], B["terr"], B["agua"], B["arboles"]
    V = [v for v, q in zip(V, quita) if not q]

    def delante(p, b):
        ix, iy = (p[:, 0] / P).astype(int).clip(0, NX - 1), (p[:, 1] / P).astype(int).clip(0, NY - 1)
        return np.where(altura[iy, ix] == 0, b, altura[iy, ix] / 10.0 - 10)

    cab, anillos, dl, asoma, trozos, nref = contornos(V, TESELA, delante)
    trozo, datos, pos = {}, [], 0

    def zz(x):  # con signo → sin signo, para que los números pequeños sigan siéndolo
        x = np.asarray(x, np.int32)
        return ((x << 1) ^ (x >> 31)).astype(np.uint32)

    def mete(nombre, arr):
        nonlocal pos
        a = np.ascontiguousarray(arr)
        trozo[nombre] = [pos, a.nbytes]
        datos.append(a.tobytes())
        pos += a.nbytes

    def mete2(nombre, x, n=2):  # se separan bytes altos y bajos: comprime mejor
        for i in range(n):
            mete(nombre + str(i), ((np.asarray(x, np.uint32) >> (8 * i)) & 255).astype(np.uint8))

    def mete_edificios(cab, anillos, dl, asoma):
        mete2("ref", zz(np.diff(cab[:, 0], prepend=0)))
        mete2("z", cab[:, 1])
        mete2("alto", cab[:, 1] - cab[:, 2])
        for i, n in ((3, "plantas"), (4, "anio"), (5, "estilo"), (6, "anillos")):
            mete(n, cab[:, i].astype(np.uint8))
        mete("lados", anillos)
        mete2("x", zz(dl[:, 0]))
        mete2("y", zz(dl[:, 1]))
        mete("asoma", asoma)

    mete_edificios(cab, anillos, dl, asoma)
    paso("edificios: %d volúmenes de %d edificios, %d puntos" % (len(cab), nref, len(dl)))
    # terreno: decímetros, con la diferencia respecto a la celda de la izquierda. Donde no hay datos sigue, alisado
    hay = np.isfinite(terr)
    g = np.where(hay, terr, 0)
    with open(os.path.join(TMP, "explora_lejos.pkl"), "rb") as f:
        lejanos, zl, marl = pickle.load(f)
    fy, fx = np.mgrid[0:ALTO // TR, 0:ANCHO // TR] * TR + TR / 2.0
    lug = [(fy - LEJ[1]) / 100, (fx - LEJ[0]) / 100]  # donde no hay láser, el mismo terreno que en lejos()
    lej = nd.map_coordinates(zl, lug, order=1)
    marn = nd.map_coordinates(marl.astype(np.float32), lug, order=1) > .5
    z = np.round((np.clip(np.where(hay, g, lej), -5, 400) + 10) * 10).astype(np.int32)
    mete2("terreno", zz(np.diff(z, axis=1, prepend=0)))
    mete("tierra", np.where(~hay, np.where(marn, 3, 0), np.where(agua > 0, 2, 1)).astype(np.uint8))  # 0 tierra sin datos, 1 tierra, 2 agua, 3 agua sin datos
    # árboles, por trozos
    ta = (arb[:, :2] // TESELA).astype(int)
    o = np.lexsort((arb[:, 0] // 40, arb[:, 1] // 40, ta[:, 0], ta[:, 1]))
    arb, ta = arb[o], ta[o]
    u, n = np.unique(ta[:, 1] * 100 + ta[:, 0], return_counts=True)
    mete2("ax", np.round((arb[:, 0] - ta[:, 0] * TESELA) * 10))
    mete2("ay", np.round((arb[:, 1] - ta[:, 1] * TESELA) * 10))
    mete("ah", np.round(arb[:, 3] * 8).clip(0, 255).astype(np.uint8))
    mete("ar", np.round(arb[:, 4] * 40).clip(0, 255).astype(np.uint8))
    paso("árboles:", len(arb))
    # monumentos
    mod = []
    for (v, c, m, t3), nombre in zip(piez, ("sagrada", "glories", "arts", "mapfre", "arc")):
        lo = np.floor(v.min(0))
        w = np.round((v - lo) * 50).astype(np.int64)  # 2 cm
        o = np.lexsort((w[:, 0] // 100, w[:, 1] // 100, w[:, 2] // 100))
        inv = np.empty(len(o), int)
        inv[o] = np.arange(len(o))
        t3 = inv[t3]
        t3 = np.take_along_axis(t3, (np.argmin(t3, 1)[:, None] + np.arange(3)) % 3, 1)
        t3 = t3[np.lexsort((t3[:, 1], t3[:, 0]))]
        for i, e in enumerate("xyz"):
            mete2("m_%s_%s" % (nombre, e), w[o, i])
        mete("m_%s_c" % nombre, np.round(np.clip(c[o], 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).T)
        mete("m_%s_m" % nombre, m[o])
        for i, x in enumerate((np.diff(t3[:, 0], prepend=0), t3[:, 1] - t3[:, 0], t3[:, 2] - t3[:, 0])):
            mete2("m_%s_t%d" % (nombre, i), x, 3)
        mod.append({"n": nombre, "base": lo.tolist(), "v": len(v), "t": len(t3)})
    crudo = b"".join(datos)
    with open(os.path.join(S, "ciudad.gz"), "wb") as f:
        f.write(gzip.compress(crudo, 9, mtime=0))
    cerca, trozo, datos, pos = trozo, {}, [], 0
    # el resto de la ciudad va en otro archivo, que se baja después
    V, mar = lejanos, marl
    x0, y0, an, al = LEJ
    tapa = np.zeros((al // 3, an // 3), np.uint16)
    for v in sorted(V, key=lambda v: v[1]):
        cv2.fillPoly(tapa, [np.round((np.asarray(v[6].exterior.coords) - (x0, y0)) / 3 * 16 - 8).astype(np.int32)], round(v[1] * 10 + 100), shift=4)

    def delante2(p, b):
        h = tapa[((p[:, 1] - y0) / 3).astype(int).clip(0, al // 3 - 1), ((p[:, 0] - x0) / 3).astype(int).clip(0, an // 3 - 1)]
        return np.where(h == 0, b, h / 10.0 - 10)

    cab, anillos, dl, asoma, tl, nref = contornos(V, 1000, delante2, 4.0)
    mete_edificios(cab, anillos, dl, asoma)
    z = np.round((zl + 10) * 10).astype(np.int32)
    mete2("terreno", zz(np.diff(z, axis=1, prepend=0)))
    mete("mar", mar.astype(np.uint8))
    with open(os.path.join(TMP, "explora_vias.json")) as f:
        calles = json.load(f)
    orilla = nd.distance_transform_edt(agua == 0) * TR
    parque = Polygon([(1640, 1230), (2000, 1560), (2650, 900), (2250, 640)])

    def vale(c):  # ni por la arena ni por dentro de la Ciutadella
        t = np.linspace(.05, .95, 20)
        x, y = c[0] + (c[2] - c[0]) * t, c[1] + (c[3] - c[1]) * t
        m = orilla[(y // TR).astype(int).clip(0, ALTO // TR - 1), (x // TR).astype(int).clip(0, ANCHO // TR - 1)]
        return (m < 150).mean() < .5 and np.mean([parque.contains(shapely.Point(a, b)) for a, b in zip(x, y)]) < .3

    calles = [c for c in calles if vale(c)]
    lej = {"zona": LEJ, "paso": 100, "trozos": tl, "bytes": trozo}
    crudo2 = b"".join(datos)
    with open(os.path.join(S, "lejos.gz"), "wb") as f:
        f.write(gzip.compress(crudo2, 9, mtime=0))
    trozo = cerca
    ojo = aqui(*L.MIRADOR)
    with open(os.path.join(TMP, "explora_foto.json")) as f:
        fotos = json.load(f)
    with open(os.path.join(S, "ciudad.json"), "w") as f:
        json.dump({"zona": [ANCHO, ALTO], "tesela": TESELA, "terreno": TR, "trozos": trozos, "arboles": [[int(k % 100), int(k // 100), int(c)] for k, c in zip(u, n)], "modelos": mod, "vias": calles, "lejos": lej, "bytes": trozo, "fotos": fotos,
                   "sitios": {k: [round(x, 1) for x in v] for k, v in sitios.items()}, "ojo": [round(float(ojo[0]), 2), round(float(ojo[1]), 2), 131.49], "giro": round(math.degrees(L.AZ) + L.RUMBO_MIRADOR - L.RUMBO, 4), "esquina": list(ESQ)}, f, separators=(",", ":"))
    paso("ciudad.gz %.2f MB (sin comprimir %.1f)" % (os.path.getsize(os.path.join(S, "ciudad.gz")) / 1e6, len(crudo) / 1e6))


for f in (volumenes, modelos, foto, vias, lejos, empaqueta):
    if QUE in ("todo", f.__name__):
        f()
