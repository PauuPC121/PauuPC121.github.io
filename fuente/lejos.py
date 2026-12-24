# La ciudad de 1,5 km al mar: volúmenes del Catastro con la altura medida, terreno, costa y árboles. Va hoja a hoja para gastar poca memoria.
# Datos: Dirección General del Catastro (INSPIRE) e ICGC (LiDAR Territorial v3.1, CC BY 4.0). El original del Catastro no se publica.
# Uso:  python fuente/lejos.py <carpeta_datos> [desde_m] [hasta_m]     (después de lidar.py leer; deja mapas/lejos.npz y mapas/color_lejos.png)
# Coordenadas de salida como en lidar.py: x = derecha de la ventana, y = hacia el mar, z = altitud.
import glob
import math
import os
import re
import sys
import time

import cv2
import numpy as np
import shapely
from scipy import ndimage as nd
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

import catastro
import lidar as L

D = sys.argv[1]
DESDE, HASTA = (float(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((2, 1480.0), (3, 5500.0)))
SECTOR = (-52.0, 32.0)  # la panorámica va de -46 a +26 grados
P, N = L.PASO, int(1000 / L.PASO)
# rejilla común en ejes de la ventana: color cada 2 m, terreno cada 8 m
GX, GY, GP = (-4500.0, 2900.0), (900.0, 5700.0), 2.0
NX, NY = int((GX[1] - GX[0]) / GP), int((GY[1] - GY[0]) / GP)
T0 = time.time()


def paso(*a):
    print("%6.1fs" % (time.time() - T0), *a, flush=True)


def agua_de(M):
    """El láser casi no vuelve del agua: zonas amplias, bajas y sin puntos."""
    k = 8
    c = sum((M["n_" + g] > 0).astype(np.float32) for g in L.GRUPOS)
    c = (c > 0).reshape(N // k, k, N // k, k).mean((1, 3))
    a = nd.binary_opening(np.pad(c < .12, 4, mode="edge"), np.ones((3, 3)))
    a = nd.binary_closing(a, np.ones((5, 5)), iterations=2)[4:-4, 4:-4]
    lb, n = nd.label(a)
    t = np.bincount(lb.ravel(), minlength=n + 1) * (k * P) ** 2
    return (a & (t > 9000)[lb]), k


partes, info = catastro.lee(D, HASTA, DESDE, SECTOR)
paso("Catastro:", len(partes), "volúmenes de", len(info), "edificios")
pol, plantas, ref, cen = [], [], [], []
for r, n, f, h in partes:
    if n < 1:
        continue
    p = shapely.make_valid(Polygon(f, h).simplify(.3))
    for q in getattr(p, "geoms", [p]):
        if q.geom_type == "Polygon" and q.area > 9:
            c = q.centroid
            if DESDE < math.hypot(c.x, c.y) < HASTA:
                pol.append(orient(q))
                plantas.append(n)
                ref.append(r)
                cen.append((c.x, c.y))
plantas, cen = np.array(plantas), np.array(cen)
ce, cn = L.a_utm(cen[:, 0], cen[:, 1])
hoja_de = ((ce // 1000) * 1000 + cn // 1000 - 4000).astype(int)

color = np.zeros((NY, NX, 3), np.uint8)
cz = np.full((NY // 4, NX // 4), np.nan, np.float32)
mar = np.ones((NY // 4, NX // 4), np.uint8) * 2  # 0 tierra, 1 agua, 2 sin datos
xg, yg = np.meshgrid(GX[0] + (np.arange(NX) + .5) * GP, GY[0] + (np.arange(NY) + .5) * GP)
eg, ng = (v.astype(np.float32) for v in (L.a_utm(xg, yg)[0] - L.E0, L.a_utm(xg, yg)[1] - L.N0))
del xg, yg
paredes, tv, te, zt_, base_, rgb_, arboles = [], [], [], {}, {}, {}, []
for ruta in sorted(glob.glob(os.path.join(D, "mapas", "hoja_*.npz"))):
    hoja = int(re.search(r"(\d{6})", os.path.basename(ruta))[1])
    e0, n0 = hoja // 1000 * 1000, 4000000 + hoja % 1000 * 1000
    mia = np.where(hoja_de == hoja)[0]
    gy, gx = np.nonzero((eg >= e0 - L.E0) & (eg < e0 + 1000 - L.E0) & (ng >= n0 - L.N0) & (ng < n0 + 1000 - L.N0))
    if not len(gy) and not len(mia):
        continue
    with np.load(ruta) as d:
        M = {k: d[k] for k in ("n_suelo", "z_suelo", "rgb_suelo", "n_techo", "z_techo", "rgb_techo", "n_arbol", "alto_arbol", "n_encima", "n_fachada")}
    suelo, _ = L.terreno(M)
    agua, k = agua_de(M)
    # terreno y color en la rejilla común
    if len(gy):
        iy, ix = ((ng[gy, gx] + L.N0 - n0) / P).astype(int).clip(0, N - 1), ((eg[gy, gx] + L.E0 - e0) / P).astype(int).clip(0, N - 1)
        q = nd.distance_transform_edt(M["n_suelo"] == 0, return_distances=False, return_indices=True)
        cs = cv2.medianBlur(M["rgb_suelo"][tuple(q)], 5)
        color[gy, gx] = cs[iy, ix]
        del q, cs
        s = (gy % 4 == 2) & (gx % 4 == 2)
        cz[gy[s] // 4, gx[s] // 4] = suelo[iy[s], ix[s]]
        mar[gy[s] // 4, gx[s] // 4] = agua[iy[s] // k, ix[s] // k]
    # planos del Catastro sobre la hoja
    eti = np.zeros((N, N), np.int32)
    for j, i in enumerate(mia, 1):
        an = [np.asarray(c.coords) for c in (pol[i].exterior, *pol[i].interiors)]
        an = [np.stack([(e - e0) / P - .5, (n - n0) / P - .5], 1) for e, n in (L.a_utm(c[:, 0], c[:, 1]) for c in an)]
        cv2.fillPoly(eti, [np.round(c * 16).astype(np.int32) for c in an], j, shift=4)
    # copas de árbol
    copa = np.where(M["n_arbol"] > 0, M["alto_arbol"] - suelo, 0)
    liso = nd.gaussian_filter(nd.grey_closing(copa, 3), 2.0)
    ay, ax = np.nonzero((liso == nd.maximum_filter(liso, 13)) & (liso > 3.0) & (eti == 0))
    tx, ty = L.a_local(e0 + (ax + .5) * P, n0 + (ay + .5) * P)
    r, a = np.hypot(tx, ty), np.degrees(np.arctan2(tx, ty))
    s = (r > 1500) & (r < HASTA) & (a > SECTOR[0]) & (a < SECTOR[1])
    ocupa = nd.uniform_filter((copa > 2).astype(np.float32), 17)
    arboles.append(np.column_stack([tx, ty, suelo[ay, ax], np.minimum(nd.maximum_filter(copa, 5)[ay, ax], 26), np.clip(1.4 + 3.4 * ocupa[ay, ax], 1.4, 5)])[s].astype(np.float32))
    if not len(mia):
        paso(hoja, "sin edificios a la vista; agua %.0f%%" % (100 * agua.mean()))
        continue
    # altura de cada volumen: mediana de los puntos de tejado que caen dentro
    hay = M["n_techo"] > 0
    J = len(mia)
    ids = np.arange(1, J + 1)
    area = np.maximum(np.bincount(eti.ravel(), minlength=J + 1)[1:], 1)
    con = np.bincount(eti[hay], minlength=J + 1)[1:]
    z = np.array(nd.median(np.nan_to_num(M["z_techo"]), np.where(hay, eti, 0), ids), float)
    b = np.array(nd.minimum(suelo, eti, ids), float)
    malo = (con < 6) | (con / area < .15) | ~np.isfinite(z)
    b = np.where(np.isfinite(b) & (b > -5) & (b < 200), b, np.nanmedian(suelo))
    z[malo] = b[malo] + 3.1 * plantas[mia][malo] + .4
    z = np.maximum(z, b + 2.6)
    rgb = np.stack([np.bincount(eti[hay], M["rgb_techo"][..., c][hay], J + 1)[1:] / np.maximum(con, 1) for c in range(3)], 1)
    rgb[con < 6] = (150, 132, 118)
    alt = np.append(np.nan, z)[eti]
    for j, i in enumerate(mia):
        q = pol[i]
        zt_[i], base_[i], rgb_[i] = z[j], b[j], rgb[j]
        for kk, a in enumerate((q.exterior, *q.interiors)):
            c = np.asarray(a.coords)
            v = np.diff(c, axis=0)
            s = np.hypot(*v.T)
            nor = np.stack([v[:, 1], -v[:, 0]], 1) / np.maximum(s, 1e-6)[:, None]
            m = (c[:-1] + c[1:]) / 2
            ok = (s > .4) & (-(nor * m).sum(1) / np.hypot(*m.T) > -.03)  # solo las que miran a la ventana
            if not ok.any():
                continue
            c0, c1, v, s, nor = c[:-1][ok], c[1:][ok], v[ok], s[ok], nor[ok]
            zz = []
            for t in (.15, .5, .85):
                e, n = L.a_utm(*(c0 + v * t + nor * 1.2).T)
                iy, ix = ((n - n0) / P).astype(int).clip(0, N - 1), ((e - e0) / P).astype(int).clip(0, N - 1)
                zz.append(np.where(np.isnan(alt[iy, ix]), suelo[iy, ix], alt[iy, ix]))
                if t == .5:
                    otro = np.where(np.isnan(alt[iy, ix]), -1, mia[np.maximum(eti[iy, ix] - 1, 0)])
            paredes.append(np.column_stack([c0, c1, np.minimum(np.median(zz, 0), z[j]), np.full(len(s), z[j]), np.full(len(s), b[j]), np.full(len(s), i), np.full(len(s), kk > 0), otro]))
        for t in shapely.constrained_delaunay_triangles(q).geoms:
            c = np.asarray(t.exterior.coords)[:3]
            if (c[1, 0] - c[0, 0]) * (c[2, 1] - c[0, 1]) - (c[1, 1] - c[0, 1]) * (c[2, 0] - c[0, 0]) < 0:
                c = c[::-1]
            tv.append(np.column_stack([c, np.full(3, z[j])]))
            te.append(i)
    paso(hoja, "%d volúmenes, %d sin medida, árboles %d, agua %.0f%%" % (J, malo.sum(), len(arboles[-1]), 100 * agua.mean()))

W = np.concatenate(paredes)
W = W[W[:, 5] - W[:, 4] > .4]
vale = np.array([i in zt_ for i in range(len(pol))])
una = lambda d, x: np.array([d.get(i, x) for i in range(len(pol))], np.float32)
anio = np.array([info.get(r, (0, ""))[0] for r in ref])
est = catastro.estilo(anio, [info.get(r, (0, ""))[1] for r in ref])
_, edi = np.unique(ref, return_inverse=True)
arb = np.concatenate(arboles)
# costa: los huecos sin hoja se dejan sin suelo, y el nivel del mar es la cota 0
sin = color.sum(-1) == 0
q = nd.distance_transform_edt(sin, return_distances=False, return_indices=True)
color = color[tuple(q)]
cv2.imencode(".png", color[::-1, :, ::-1])[1].tofile(os.path.join(D, "mapas", "color_lejos.png"))
np.savez_compressed(os.path.join(D, "mapas", "lejos.npz"), paredes=W.astype(np.float32), techo_v=np.array(tv, np.float32), techo_e=np.array(te, np.int32), zt=una(zt_, np.nan), base=una(base_, np.nan),
                    rgb=np.array([rgb_.get(i, (150, 132, 118)) for i in range(len(pol))], np.float32), plantas=plantas.astype(np.int16), estilo=est.astype(np.int8), edificio=edi.astype(np.int32), centro=cen.astype(np.float32),
                    arboles=arb, suelo=cz, mar=mar, rejilla=np.array([GX[0], GY[0], GP * 4]), vale=vale)
paso("volúmenes con altura: %d de %d | paredes %d | tejados %d | árboles %d" % (vale.sum(), len(pol), len(W), len(tv), len(arb)))
paso("más altos:", [(round(float(z - b)), int(p), "%.4f° a %.0f m" % (math.degrees(math.atan2(*c)), math.hypot(*c))) for z, b, p, c in sorted(((zt_[i], base_[i], plantas[i], cen[i]) for i in zt_), key=lambda x: x[1] - x[0])[:14]])
