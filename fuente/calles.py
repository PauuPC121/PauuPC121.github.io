# Calles por las que circulan los coches: el eje sale del hueco real entre edificios y se marca qué tramos se ven desde la ventana.
# Datos: ICGC (LiDAR Territorial v3.1, CC BY 4.0) y Dirección General del Catastro.
# Uso:  python fuente/calles.py <carpeta_datos> [alcance_m]     (después de planos.py y lejos.py; deja mapas/calles.npz y mapas/trafico.json)
# Coordenadas como en lidar.py: x = derecha de la ventana, y = hacia el mar, z = altitud.
import glob
import json
import math
import os
import re
import sys
import time

import cv2
import numpy as np
from scipy import ndimage as nd
from skimage.morphology import skeletonize

import lidar as L

D = sys.argv[1]
ALCANCE = float(sys.argv[2]) if len(sys.argv) > 2 else 2700.0
X0, Y0 = -2050.0, 0.0  # rejilla de 1 m en ejes de la ventana
NX, NY = 3400, int(ALCANCE)
OJO = float(np.load(os.path.join(D, "mapas", "ciudad.npz"))["ojo"])
T0 = time.time()
rng = np.random.default_rng(5)


def paso(*a):
    print("%6.1fs" % (time.time() - T0), *a, flush=True)


# ---------------------------------------------------------------- suelo, copas y edificios
xg, yg = np.meshgrid(X0 + np.arange(NX) + .5, Y0 + np.arange(NY) + .5)
radio, ang = np.hypot(xg, yg).astype(np.float32), np.degrees(np.arctan2(xg, yg)).astype(np.float32)
e, n = L.a_utm(xg, yg)
del xg, yg
suelo = np.full((NY, NX), np.nan, np.float32)
copa = np.full((NY, NX), np.nan, np.float32)
for ruta in sorted(glob.glob(os.path.join(D, "mapas", "hoja_*.npz"))):
    h = re.search(r"(\d{6})", os.path.basename(ruta))[1]
    e0, n0 = int(h[:3]) * 1000, 4000000 + int(h[3:]) * 1000
    s = np.nonzero((e >= e0) & (e < e0 + 1000) & (n >= n0) & (n < n0 + 1000) & (radio < ALCANCE) & (ang > -52) & (ang < 32))
    if not len(s[0]):
        continue
    with np.load(ruta) as d:
        M = {k: d[k] for k in ("z_suelo", "n_suelo", "n_arbol", "alto_arbol")}
    t, _ = L.terreno(M)
    iy, ix = ((n[s] - n0) / L.PASO).astype(int).clip(0, 1999), ((e[s] - e0) / L.PASO).astype(int).clip(0, 1999)
    suelo[s] = t[iy, ix]
    c = nd.maximum_filter(np.where(M["n_arbol"] > 0, M["alto_arbol"], -99), 3)
    copa[s] = np.where(c[iy, ix] > t[iy, ix] + 2.2, c[iy, ix], np.nan)
del e, n
alto = np.full((NY, NX), -99, np.float32)
casa = np.zeros((NY, NX), np.uint8)
for archivo in ("ciudad", "lejos"):
    C = np.load(os.path.join(D, "mapas", archivo + ".npz"))
    v = C["techo_v"].reshape(-1, 3, 3)
    if archivo == "ciudad":
        fv = C["forma_v"][C["forma_f"]].reshape(-1, 4, 3)  # cubiertas curvas
        v = np.concatenate([v, fv[:, [0, 1, 2]], fv[:, [0, 2, 3]]])
    v = v[(np.hypot(v[:, 0, 0], v[:, 0, 1]) < ALCANCE)]
    v = v[np.argsort(v[:, :, 2].mean(1))]  # de abajo arriba: manda el tejado más alto
    q = np.round((v[:, :, :2] - (X0 + .5, Y0 + .5)) * 16).astype(np.int32)
    for t, z in zip(q, v[:, :, 2].mean(1)):
        cv2.fillConvexPoly(alto, t, float(z), shift=4)
        cv2.fillConvexPoly(casa, t, 1, shift=4)
paso("rejilla: edificios %.0f%%" % (100 * casa[~np.isnan(suelo)].mean()))

# ---------------------------------------------------------------- ejes de las calles
con = ~np.isnan(suelo)
libre = con & (casa == 0)
ancho = cv2.distanceTransform(libre.astype(np.uint8), cv2.DIST_L2, 5)
nucleo = ancho > 3.2  # los patios de manzana quedan sueltos: solo cuenta lo que está unido a la calle
lb, k = nd.label(nucleo)
t = np.bincount(lb.ravel())
t[0] = 0
calle = lb == t.argmax()
paso("trozos de espacio libre: %d; el mayor ocupa %.0f%%" % (k, 100 * t.max() / t.sum()))
hueso = skeletonize(nd.binary_opening(calle, np.ones((3, 3))))
V8 = np.ones((3, 3), int)


def cruces(h):
    c = nd.convolve(h.astype(np.uint8), V8, mode="constant") - 1
    return h & (c >= 3)


def tramos(h):
    """Trozos de eje entre cruces, con sus píxeles en orden."""
    j = cruces(h)
    lb, k = nd.label(h & ~nd.binary_dilation(j, V8), V8)
    out = []
    for i, s in enumerate(nd.find_objects(lb), 1):
        p = np.argwhere(lb[s] == i) + (s[0].start, s[1].start)
        if len(p) < 12:
            continue
        quedan = {tuple(q) for q in p}
        fin = [q for q in quedan if sum((q[0] + a, q[1] + b) in quedan for a in (-1, 0, 1) for b in (-1, 0, 1)) <= 2]
        q = fin[0] if fin else tuple(p[0])
        o = [q]
        quedan.discard(q)
        while quedan:
            v = [(q[0] + a, q[1] + b) for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)) if (q[0] + a, q[1] + b) in quedan]
            if not v:
                break
            q = v[0]
            quedan.discard(q)
            o.append(q)
        out.append(np.array(o, float)[:, ::-1] + (X0 + .5, Y0 + .5))
    return out


T = [p for p in tramos(hueso) if len(p) > 18]
# en cada cruce se sigue recto: se unen los extremos que miran en la misma dirección
ext = []
for i, p in enumerate(T):
    m = min(len(p) - 1, 16)
    for lado, (a, b) in enumerate(((p[0], p[m]), (p[-1], p[-1 - m]))):
        ext.append((i, lado, a, (a - b) / np.hypot(*(a - b))))
E = np.array([x[2] for x in ext])
U = np.array([x[3] for x in ext])
pares = []
for i in range(len(ext)):
    d = E - E[i]
    dist = np.hypot(*d.T)
    for j in np.where((dist < 46) & (np.arange(len(ext)) > i))[0]:
        if ext[i][0] == ext[j][0]:
            continue
        recto = -U[i] @ U[j]
        en_linea = (d[j] / max(dist[j], 1e-6)) @ U[i] if dist[j] > 6 else 1
        if recto > .92 and en_linea > .90:
            pares.append((2 * (1 - recto) + (1 - en_linea) + dist[j] / 200, i, j))
liga = {}
for c, i, j in sorted(pares):
    if i not in liga and j not in liga:
        liga[i], liga[j] = j, i
usado, rutas = set(), []
for i0 in range(len(T)):
    if i0 in usado:
        continue
    # hasta un extremo de la cadena y después de vuelta
    i, lado, vist = i0, 0, set()
    while (2 * i + lado) in liga and i not in vist:
        vist.add(i)
        j = liga[2 * i + lado]
        i, lado = j // 2, 1 - j % 2
    cad, sal = [], 1 - lado
    while i not in usado:
        usado.add(i)
        cad.append(T[i] if sal == 1 else T[i][::-1])
        j = liga.get(2 * i + sal)
        if j is None:
            break
        i, sal = j // 2, 1 - j % 2
    p = np.concatenate(cad)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    if s[-1] < 70:
        continue
    u = np.arange(0, s[-1], 2.0)
    q = np.column_stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])])
    rutas.append(nd.gaussian_filter1d(q, 6, axis=0, mode="nearest"))
paso("calles:", len(rutas), "| longitud total %.1f km" % (sum(len(q) for q in rutas) * 2 / 1000))

# ---------------------------------------------------------------- qué suelo se ve desde la ventana
MX, MY = L.MIRADOR
AZ_ = np.radians(np.arange(-43, 30, .02))
R_ = np.arange(25, ALCANCE - 60, .8)


def se_ve(copa):
    """Celdas donde se vería un coche: se mira a .8 m del suelo, y no vale lo que está bajo un árbol."""
    sup = np.fmax(np.fmax(np.where(con, suelo, 0), alto), copa)
    out = np.zeros((NY, NX), np.uint8)
    for a in np.array_split(AZ_, 40):
        x, y = np.sin(a)[:, None] * R_ + MX, np.cos(a)[:, None] * R_ + MY
        iy, ix = (y - Y0).astype(int).clip(0, NY - 1), (x - X0).astype(int).clip(0, NX - 1)
        tope = np.maximum.accumulate((sup[iy, ix] - OJO) / R_, 1)
        aqui = (suelo[iy, ix] + .8 - OJO) / R_
        v = (aqui >= np.concatenate([np.full((len(a), 1), -9.0), tope[:, :-1]], 1) - 2e-4) & (casa[iy, ix] == 0) & np.isnan(copa[iy, ix])
        out[iy[v], ix[v]] = 1
    return nd.binary_closing(out, np.ones((3, 3))).astype(np.uint8)


# En el Eixample los plátanos cierran la calle y desde arriba casi nunca se ve la calzada. En las vías que están de frente
# se deja libre: los árboles se quedan en las aceras. Es la única licencia que se toma con los datos.
en = lambda A, x, y: A[(y - Y0).astype(int).clip(0, NY - 1), (x - X0).astype(int).clip(0, NX - 1)]
sin_arboles = se_ve(np.full_like(copa, np.nan))
acera = lambda a: 4.6 if a > 8 else 2.4 if a > 5 else 1.4
abiertas, hueco = [], np.zeros((NY, NX), np.uint8)
for k, q in enumerate(rutas):
    lej = np.hypot(q[:, 0] - MX, q[:, 1] - MY) > 200
    if (en(sin_arboles, *q.T).astype(bool) & lej).sum() * 2 > 300:
        abiertas.append(k)
# los cruces grandes parten la calle en trozos: si están alineados, es una sola vía recta
pts = np.concatenate([rutas[k][(en(sin_arboles, *rutas[k].T) > 0) & (np.hypot(rutas[k][:, 0] - MX, rutas[k][:, 1] - MY) > 200)] for k in abiertas])
c0 = np.median(pts, 0)
for _ in range(4):  # recta ajustada sin los puntos que se desvían en las plazas
    d0 = np.linalg.svd(pts - c0)[2][0] if len(pts) < 3000 else np.linalg.svd((pts - c0)[::3])[2][0]
    f = np.abs((pts - c0) @ np.array([-d0[1], d0[0]]))
    pts = pts[f < max(1.0, np.median(f) * 3)]
    c0 = pts.mean(0)
d0 = d0 if d0[1] > 0 else -d0
l = (pts - c0) @ d0
recta = c0 + np.arange(l.min() - 40, l.max() + 20, 2.0)[:, None] * d0
paso("vía despejada: recta de %.0f m, desvío medio de los ejes medidos %.1f m" % (len(recta) * 2, np.median(np.abs((pts - c0) @ np.array([-d0[1], d0[0]])))))
rutas = [q for q in (r[np.abs((r - c0) @ np.array([-d0[1], d0[0]])) > 9] for r in rutas) if len(q) > 30 and np.hypot(*np.diff(q, axis=0).T).max() < 12] + [recta]
abiertas = [len(rutas) - 1]
a = np.median(en(ancho, *recta.T))
cv2.polylines(hueco, [np.round(recta - (X0, Y0)).astype(np.int32)], False, 1, int(round(2 * (a - acera(a)) + 1)))
copa[hueco > 0] = np.nan
visto = se_ve(copa)
paso("calles despejadas:", len(abiertas), "| suelo a la vista: %.2f ha" % (visto.sum() / 1e4))

# ---------------------------------------------------------------- carriles y tramos visibles
zs = nd.gaussian_filter(np.where(con, suelo, np.nanmedian(suelo)), 3)
carriles, aparcados = [], []
for k, q in enumerate(rutas):
    t = np.gradient(q, axis=0)
    t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]
    nor = np.stack([t[:, 1], -t[:, 0]], 1)  # derecha de la marcha
    a = np.median(en(ancho, *q.T))  # media calle, de fachada a eje
    calz = max(3.0, a - acera(a))
    doble = a > 13
    nc = int(np.clip(calz * 2 // 3.3, 1, 6))
    sen = 1 if rng.random() < .5 else -1
    # la vía despejada es el carrer de Nàpols: sentido único hacia el mar y carril bici a la derecha
    lista = [(-2.55, 1), (.55, 1)] if k in abiertas else [((c - (nc - 1) / 2) * 3.3, 0) for c in range(nc)]
    for o, d in lista:
        d = d or ((1 if o > 0 else -1) if doble else sen)
        p = q + nor * o
        ok = (en(ancho, *p.T) > 1.6) & (en(calle, *p.T))
        v = ok & (en(visto, *p.T) > 0)
        v = nd.binary_closing(np.pad(v, 3), np.ones(4))[3:-3]
        if v.sum() < 8:
            continue
        carriles.append(dict(p=p[::d], z=en(zs, *p.T)[::d], v=v[::d], calle=k))
    # coches aparcados en los dos bordillos, con huecos
    if 5 < a < 13:
        for lado in (-1, 1):
            s_ = rng.uniform(0, 6)
            while s_ < len(q) * 2 - 4:
                i = int(s_ / 2)
                p = q[i] + nor[i] * lado * (calz - .1)
                if rng.random() < .62 and en(ancho, *p[:, None])[0] > 2 and en(casa, *p[:, None])[0] == 0 and np.hypot(*p) < 1700:
                    aparcados.append((*p, en(zs, *p[:, None])[0], math.atan2(t[i, 1], t[i, 0]) + (math.pi if lado > 0 else 0)))
                s_ += rng.uniform(5.2, 6.4)
aparcados = np.array(aparcados)
largo = sum(c["v"].sum() for c in carriles) * 2
paso("carriles con tramo a la vista: %d, %.1f km visibles | aparcados: %d" % (len(carriles), largo / 1000, len(aparcados)))
# vías despejadas: eje, cota, media calzada, media calle y si ahí hay un cruce
av = []
for k in abiertas:
    q = rutas[k]
    w = en(ancho, *q.T)
    a = np.median(w)
    cruce = nd.binary_closing(np.pad(nd.uniform_filter1d(w, 5) > a * 1.22, 4), np.ones(5))[4:-4]
    av.append(np.column_stack([q, nd.gaussian_filter1d(en(zs, *q.T), 5), np.full(len(q), a - acera(a)), np.full(len(q), a), cruce, np.full(len(q), k)]))
np.savez_compressed(os.path.join(D, "mapas", "calles.npz"), avenidas=np.concatenate(av).astype(np.float32), aparcados=aparcados.astype(np.float32), visto=np.packbits(visto), forma=np.array(visto.shape), origen=np.array([X0, Y0]),
                    ejes=np.concatenate([np.column_stack([q, np.full(len(q), i)]) for i, q in enumerate(rutas)]).astype(np.float32))
sal = []
for c in sorted(carriles, key=lambda c: -c["v"].sum()):
    v = np.nonzero(c["v"])[0]
    a, b = max(0, v[0] - 12), min(len(c["p"]), v[-1] + 13)
    # un punto cada 8 m y los tramos visibles como parejas de metros
    p, z, m = c["p"][a:b], c["z"][a:b], np.pad(c["v"][a:b], 1).astype(int)
    ini, fin = np.nonzero(np.diff(m) == 1)[0], np.nonzero(np.diff(m) == -1)[0]
    s = [[int(i) * 2, int(f) * 2] for i, f in zip(ini, fin) if f - i >= 4]
    if s:
        i = np.unique(np.r_[np.arange(0, len(p), 4), len(p) - 1])
        sal.append({"p": [[round(float(w), 1) for w in (*p[k], z[k])] for k in i], "s": i.tolist(), "v": s, "c": c["calle"]})
json.dump(sal, open(os.path.join(D, "mapas", "trafico.json"), "w"), separators=(",", ":"))
paso("trafico.json: %d carriles, %.0f KB" % (len(sal), os.path.getsize(os.path.join(D, "mapas", "trafico.json")) / 1024))
# comprobación a la vista: planta con lo libre, lo que se ve y los carriles
im = np.zeros((NY, NX, 3), np.uint8)
im[con] = (38, 38, 42)
im[casa > 0] = (74, 78, 88)
im[visto > 0] = (60, 120, 70)
for q in rutas:
    cv2.polylines(im, [np.round(q - (X0, Y0)).astype(np.int32)], False, (120, 90, 40), 1)
for c in carriles:
    p = np.round(c["p"][c["v"]] - (X0, Y0)).astype(int)
    im[p[:, 1].clip(0, NY - 1), p[:, 0].clip(0, NX - 1)] = (60, 220, 255)
cv2.imencode(".png", im[::-1])[1].tofile(os.path.join(D, "mapas", "calles.png"))
