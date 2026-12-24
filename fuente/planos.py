# Junta los planos del Catastro (contorno, plantas y año) con las alturas del ICGC y deja la ciudad lista para barcelona.py.
# Datos: Dirección General del Catastro (INSPIRE, edificios) e ICGC (LiDAR Territorial v3.1, CC BY 4.0). El original del Catastro no se publica.
# Uso:  python fuente/planos.py <carpeta_datos> [radio_m]     (después de lidar.py montar)
# Coordenadas de salida como en lidar.py: x = derecha de la ventana, y = hacia el mar, z = altitud.
import json
import math
import os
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
RADIO = float(sys.argv[2]) if len(sys.argv) > 2 else 1500.0
P = L.PASO
T0 = time.time()
rng = np.random.default_rng(7)


def paso(*a):
    print("%6.1fs" % (time.time() - T0), *a, flush=True)


partes, info = catastro.lee(D, RADIO)
paso("Catastro:", len(partes), "volúmenes de", len(info), "edificios")
M = np.load(os.path.join(D, "mapas", "mapa.npz"))
suelo, techo, encima, (e0, n0), ojo = M["suelo"], M["techo"], M["encima"], M["origen"], float(M["ojo"])
ny, nx = suelo.shape
hay = ~np.isnan(techo)


def celda(x, y):
    e, n = L.a_utm(x, y)
    return np.clip(((n - n0) / P).astype(int), 0, ny - 1), np.clip(((e - e0) / P).astype(int), 0, nx - 1)


# ---------------------------------------------------------------- volúmenes con su altura medida
sf = L.a_local(*L.utm(41.40363, 2.17435))
pol, plantas, ref = [], [], []
for r, n, f, h in partes:
    p = shapely.make_valid(Polygon(f, h).simplify(.12))
    for q in getattr(p, "geoms", [p]):
        if q.geom_type == "Polygon" and q.area > 3 and n > 0:
            c = q.centroid
            if math.hypot(c.x, c.y) < RADIO + 20 and abs(math.degrees(math.atan2(c.x, c.y))) < 72 and math.hypot(c.x - sf[0], c.y - sf[1]) > 86:
                pol.append(orient(q))
                plantas.append(n)
                ref.append(r)
eti = np.zeros((ny, nx), np.int32)
for i, q in enumerate(pol, 1):
    an = [np.asarray(a.coords) for a in (q.exterior, *q.interiors)]
    an = [np.stack([(e - e0) / P - .5, (n - n0) / P - .5], 1) for e, n in (L.a_utm(a[:, 0], a[:, 1]) for a in an)]
    cv2.fillPoly(eti, [np.round(a * 16).astype(np.int32) for a in an], i, shift=4)
N = len(pol)
ids = np.arange(1, N + 1)
area = np.maximum(np.bincount(eti.ravel(), minlength=N + 1)[1:], 1)
cubre = np.bincount(eti.ravel(), hay.ravel(), N + 1)[1:] / area
base = nd.minimum(suelo, eti, ids)
dentro = np.where(hay, eti, 0)
zt = np.array(nd.median(np.nan_to_num(techo), dentro, ids), float)
plantas = np.array(plantas)
sin = (cubre < .3) | ~np.isfinite(zt)
zt[sin] = base[sin] + 3.1 * plantas[sin] + .4
zt = np.maximum(zt, base + 2.6)
vale = (cubre > .12) & np.isfinite(base) & (area * P * P > 3)
alt = np.append(np.nan, np.where(vale, zt, np.nan))[eti]
malo = np.abs(np.nan_to_num(techo, nan=1e9) - alt) > .8
raro = np.bincount(eti.ravel(), (malo & hay).ravel(), N + 1)[1:] / np.maximum(np.bincount(dentro.ravel(), minlength=N + 1)[1:], 1)
# Un volumen del Catastro puede tener varias alturas (áticos retirados, cajas, patios cubiertos): se parte en terrazas rectas.
# Solo las cubiertas de verdad curvas o inclinadas conservan la forma medida.
curvo = np.zeros(N, bool)
quita, mas = [], []
for i, s in enumerate(nd.find_objects(eti)):
    if s is None or not vale[i] or sin[i] or raro[i] < .16 or area[i] * P * P < 18:
        continue
    m = np.pad(eti[s] == i + 1, 2)
    z = np.pad(np.where(eti[s] == i + 1, techo[s], np.nan), 2, constant_values=np.nan)
    if np.isfinite(z).sum() < 30:
        continue
    k = nd.distance_transform_edt(np.isnan(z), return_distances=False, return_indices=True)
    z = cv2.medianBlur(z[tuple(k)].astype(np.float32), 5)
    gy, gx = np.gradient(cv2.GaussianBlur(z, (0, 0), 1.0), P)
    g = np.hypot(gy, gx)
    den = nd.binary_erosion(m, iterations=2)
    if den.sum() * P * P > 180 and ((g > .16) & (g < 2.4))[den].mean() > .80:
        curvo[i] = True
        continue
    # zonas llanas; el resto de celdas se une a la más próxima
    lla, n = nd.label(m & (g < .45))
    if n:
        t = np.bincount(lla.ravel(), minlength=n + 1)
        lla[(t < 14)[lla]] = 0
    if not lla.any():
        continue
    k = nd.distance_transform_edt(lla == 0, return_distances=False, return_indices=True)
    zona = np.where(m, lla[tuple(k)], 0)
    v = np.unique(zona[zona > 0])
    h = np.array([np.median(z[(zona == a) & (g < .45)]) for a in v])
    niv = np.round((h - h.min()) / .9).astype(int)  # alturas parecidas son la misma terraza
    if niv.max() == 0:
        continue
    q0, resto, sub = pol[i], pol[i], []
    y0, x0 = s[0].start - 2, s[1].start - 2
    for a in np.unique(niv)[1:]:
        ms = np.isin(zona, v[niv == a]).astype(np.uint8)
        ms = cv2.morphologyEx(ms, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        for c in cv2.findContours(ms, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
            if len(c) < 6 or cv2.contourArea(c) * P * P < 5:
                continue
            r = cv2.minAreaRect(c)
            c = cv2.boxPoints(r) if cv2.contourArea(c) > .74 * r[1][0] * r[1][1] else cv2.approxPolyDP(c, 2.2, True)[:, 0].astype(float)
            if len(c) < 3:
                continue
            x, y = L.a_local(e0 + (c[:, 0] + x0 + .5) * P, n0 + (c[:, 1] + y0 + .5) * P)
            t = shapely.make_valid(Polygon(np.stack([x, y], 1))).buffer(.28, join_style="mitre").intersection(resto)
            for t in getattr(t, "geoms", [t]):
                if t.geom_type == "Polygon" and t.area > 5:
                    sub.append((t, float(np.median(h[niv == a]))))
                    resto = resto.difference(t)
    if not sub:
        continue
    bajo = float(np.median(z[np.isin(zona, v[niv == 0])]))
    for t in getattr(resto, "geoms", [resto]):
        if t.geom_type == "Polygon" and t.buffer(-.35).area > 1:
            sub.append((t, bajo))
    quita.append(i)
    mas += [(orient(t.simplify(.10)), zz, i) for t, zz in sub]
queda = np.setdiff1d(np.arange(N), quita)
pol = [pol[i] for i in queda] + [t for t, _, _ in mas]
ori = np.array([i for _, _, i in mas], int)
une = lambda x: np.concatenate([x[queda], x[ori]])
zt = np.concatenate([zt[queda], np.array([z for _, z, _ in mas])])
base, plantas, sin, vale, curvo, raro = (une(np.asarray(x)) for x in (base, plantas, sin, vale, curvo, raro))
ref = [ref[i] for i in queda] + [ref[i] for i in ori]
zt = np.maximum(zt, base + 2.6)
raro[len(queda):] = 0
eti[:] = 0
for i, q in enumerate(pol, 1):
    an = [np.asarray(a.coords) for a in (q.exterior, *q.interiors)]
    an = [np.stack([(e - e0) / P - .5, (n - n0) / P - .5], 1) for e, n in (L.a_utm(a[:, 0], a[:, 1]) for a in an)]
    cv2.fillPoly(eti, [np.round(a * 16).astype(np.int32) for a in an], i, shift=4)
N = len(pol)
ids = np.arange(1, N + 1)
area = np.maximum(np.bincount(eti.ravel(), minlength=N + 1)[1:], 1)
alt = np.append(np.nan, np.where(vale, zt, np.nan))[eti]
paso("volúmenes partidos en terrazas:", len(quita), "->", len(mas), "| cubiertas curvas o inclinadas:", int(curvo.sum()))
paso("con altura medida: %d | plantas x 3,1 m frente a lo medido: diferencia mediana %.1f m" % (vale.sum(), np.median(np.abs((zt - base - 3.1 * plantas)[vale & ~sin]))))

anio = np.array([info.get(r, (0, ""))[0] for r in ref])
uso = [info.get(r, (0, ""))[1] for r in ref]
estilo = catastro.estilo(anio, uso)
_, edi = np.unique(ref, return_inverse=True)

# ---------------------------------------------------------------- paredes a la vista
fila, B = [], []
for i, q in enumerate(pol):
    if not vale[i]:
        continue
    for k, a in enumerate((q.exterior, *q.interiors)):
        c = np.asarray(a.coords)
        d = np.diff(c, axis=0)
        s = np.hypot(*d.T)
        ok = s > .25
        c0, c1, d, s = c[:-1][ok], c[1:][ok], d[ok], s[ok]
        nor = np.stack([d[:, 1], -d[:, 0]], 1) / s[:, None]  # hacia fuera: exterior antihorario, patios horarios
        z = []
        for t in (.12, .5, .88):
            for o in (.8, 1.5):
                g = c0 + d * t + nor * o
                iy, ix = celda(g[:, 0], g[:, 1])
                z.append(np.where(np.isnan(alt[iy, ix]), suelo[iy, ix], alt[iy, ix]))
        z = np.median(np.array(z), 0)
        g = c0 + d * .5 + nor * 1.2
        iy, ix = celda(g[:, 0], g[:, 1])
        fila.append(np.column_stack([c0, c1, np.minimum(z, zt[i]), np.full(len(s), zt[i]), np.full(len(s), base[i]), np.full(len(s), i), np.full(len(s), k > 0), np.where(np.isnan(alt[iy, ix]), -1, eti[iy, ix] - 1)]))  # última: volumen de enfrente o -1
W = np.concatenate(fila)
W = W[W[:, 5] - W[:, 4] > .35]
paso("paredes a la vista:", len(W))

# ---------------------------------------------------------------- tejados
planos_v, planos_t, planos_e = [], [], []
pret = []
nv = 0
forma_v, forma_f, forma_e = [], [], []
nf = 0
PRETIL = 1.05
es_forma = curvo & (raro > .16)
# de cerca la nube de puntos se ve derretida: hasta 650 m todas las cubiertas van en terrazas limpias
es_forma &= np.array([bool(v) and math.hypot(q.centroid.x, q.centroid.y) > 650 for v, q in zip(vale, pol)])
cajas_z = nd.find_objects(eti)
liso = cv2.GaussianBlur(np.nan_to_num(np.where(hay, techo, alt), nan=0).astype(np.float32), (3, 3), .7)
for i, q in enumerate(pol):
    if not vale[i]:
        continue
    lejos = math.hypot(q.centroid.x, q.centroid.y)
    if es_forma[i]:
        s = cajas_z[i]
        y0, x0 = max(0, s[0].start - 1), max(0, s[1].start - 1)
        m = eti[y0:s[0].stop + 1, x0:s[1].stop + 1] == i + 1
        z = np.where(m & hay[y0:y0 + m.shape[0], x0:x0 + m.shape[1]], liso[y0:y0 + m.shape[0], x0:x0 + m.shape[1]], np.nan)
        k = nd.distance_transform_edt(np.isnan(z), return_distances=False, return_indices=True)
        z = cv2.GaussianBlur(cv2.medianBlur(z[tuple(k)].astype(np.float32), 3), (3, 3), .6)
        z = np.maximum(z, base[i] + 2)
        gy, gx = np.nonzero(m)
        # una celda por cuadro, con esquinas compartidas
        idx = np.full((m.shape[0] + 1, m.shape[1] + 1), -1)
        for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)):
            idx[gy + a, gx + b] = 0
        vy, vx = np.nonzero(idx == 0)
        idx[vy, vx] = np.arange(len(vy))
        zz = np.pad(z, 1, mode="edge")
        ww = np.pad(m, 1).astype(np.float32)
        num = sum((zz * ww)[a:a + z.shape[0] + 1, b:b + z.shape[1] + 1] for a in (0, 1) for b in (0, 1))
        den = sum(ww[a:a + z.shape[0] + 1, b:b + z.shape[1] + 1] for a in (0, 1) for b in (0, 1))
        h = (num / np.maximum(den, 1))[vy, vx]
        x, y = L.a_local(e0 + (vx + x0) * P, n0 + (vy + y0) * P)
        forma_v.append(np.column_stack([x, y, h]))
        forma_f.append(np.column_stack([idx[gy, gx], idx[gy, gx + 1], idx[gy + 1, gx + 1], idx[gy + 1, gx]]) + nf)
        forma_e.append(np.full(len(gy), i))
        nf += len(vy)
        # faldón: del borde de la cubierta a la pared, para que no queden huecos
        pm = np.pad(m, 1)
        xy = np.stack([x, y], 1)
        fv, fz = [], []
        for dy, dx, a, b in ((-1, 0, (0, 0), (0, 1)), (1, 0, (1, 1), (1, 0)), (0, -1, (1, 0), (0, 0)), (0, 1, (0, 1), (1, 1))):
            s_ = ~pm[gy + 1 + dy, gx + 1 + dx]
            ia, ib = idx[gy[s_] + a[0], gx[s_] + a[1]], idx[gy[s_] + b[0], gx[s_] + b[1]]
            ba = np.minimum(np.minimum(h[ia], h[ib]), zt[i]) - 1.2
            fv.append(np.stack([np.column_stack([xy[ia], ba]), np.column_stack([xy[ib], ba]), np.column_stack([xy[ib], h[ib]]), np.column_stack([xy[ia], h[ia]])], 1).reshape(-1, 3))
        fv = np.concatenate(fv)
        forma_v.append(fv)
        forma_f.append(np.arange(len(fv)).reshape(-1, 4) + nf)
        forma_e.append(np.full(len(fv) // 4, i))
        nf += len(fv)
        continue
    dentro_p = q.buffer(-.24, join_style="mitre") if lejos < 700 else q
    if dentro_p.is_empty:
        dentro_p = q
    for g in getattr(dentro_p, "geoms", [dentro_p]):
        for t in shapely.constrained_delaunay_triangles(g).geoms:
            c = np.asarray(t.exterior.coords)[:3]
            if (c[1, 0] - c[0, 0]) * (c[2, 1] - c[0, 1]) - (c[1, 1] - c[0, 1]) * (c[2, 0] - c[0, 0]) < 0:
                c = c[::-1]
            planos_v.append(np.column_stack([c, np.full(3, zt[i])]))
            planos_e.append(i)
    if lejos < 700:
        for a in (q.exterior, *q.interiors):
            c = np.asarray(a.coords)
            s = np.hypot(*np.diff(c, axis=0).T)
            for (p0, p1), l in zip(zip(c[:-1], c[1:]), s):
                if l > .25:
                    pret.append((*p0, *p1, zt[i], i))
pret = np.array(pret)
paso("tejados planos:", len(set(planos_e)), "| con forma medida:", len(forma_v), "| pretiles:", len(pret))

# casetones de escalera, chimeneas y antenas que el avión vio sobre los tejados planos
plano_ok = np.append(False, vale & ~es_forma)[eti]
alto = np.where(plano_ok & hay, techo - alt, 0)
lb, n = nd.label(alto > 1.5)
cas = []
for s in nd.find_objects(lb):
    m = (lb[s] > 0)
    if m.sum() * P * P < 3.5:
        continue
    gy, gx = np.nonzero(m)
    h = float(np.median(alto[s][m]))
    pts = np.stack([gx + s[1].start, gy + s[0].start], 1).astype(np.float32)
    (cx, cy), (w, d), an = cv2.minAreaRect(pts)
    w, d = (w + 1) * P, (d + 1) * P
    if min(w, d) < 1.2 or h > 14:
        continue
    k = eti[gy[0] + s[0].start, gx[0] + s[1].start] - 1
    x, y = L.a_local(e0 + (cx + .5) * P, n0 + (cy + .5) * P)
    lleno = min(1.0, m.sum() * P * P / (w * d))
    cas.append((x, y, zt[k], w * lleno ** .5, d * lleno ** .5, math.radians(an) - (math.pi / 2 - L.AZ) + math.pi / 2 - 0.0, h, k))
cas = np.array(cas)
cosa = np.where(plano_ok & ~np.isnan(encima), encima - np.fmax(np.where(hay, techo, -99), alt), 0)
pico = (cosa > .9) & (cosa == nd.maximum_filter(cosa, 5))
gy, gx = np.nonzero(pico)
x, y = L.a_local(e0 + (gx + .5) * P, n0 + (gy + .5) * P)
z0 = np.fmax(np.where(hay, techo, -99), alt)[gy, gx]
chim = np.column_stack([x, y, z0, np.minimum(cosa[gy, gx], 9), eti[gy, gx] - 1])
paso("casetones:", len(cas), "| chimeneas y antenas:", len(chim))

# ---------------------------------------------------------------- suelo, color y árboles
ix = nd.distance_transform_edt(M["n_suelo"] == 0, return_distances=False, return_indices=True)
cs = cv2.medianBlur(M["rgb_suelo"][tuple(ix)], 3)
cv2.imencode(".png", cs[::-1, :, ::-1])[1].tofile(os.path.join(D, "mapas", "color_suelo.png"))
ix = nd.distance_transform_edt(M["rgb_techo"].sum(-1) == 0, return_distances=False, return_indices=True)
ct = cv2.medianBlur(M["rgb_techo"][tuple(ix)], 3)
cv2.imencode(".png", ct[::-1, :, ::-1])[1].tofile(os.path.join(D, "mapas", "color_techo.png"))
arb = np.load(os.path.join(D, "mapas", "arboles.npz"))["arboles"]
iy, ix = celda(arb[:, 0], arb[:, 1])
libre = eti[iy, ix] == 0
arb = arb[libre & (np.hypot(arb[:, 0] - sf[0], arb[:, 1] - sf[1]) > 40)]
paso("árboles en calle, patio o plaza:", len(arb))
c = np.array([[q.centroid.x, q.centroid.y] for q in pol])
np.savez_compressed(os.path.join(D, "mapas", "ciudad.npz"), paredes=W.astype(np.float32), techo_v=np.concatenate(planos_v).astype(np.float32), techo_e=np.array(planos_e, np.int32),
                    forma_v=np.concatenate(forma_v).astype(np.float32), forma_f=np.concatenate(forma_f).astype(np.int32), forma_e=np.concatenate(forma_e).astype(np.int32), pretil=pret.astype(np.float32),
                    casetones=cas.astype(np.float32), chimeneas=chim.astype(np.float32), arboles=arb, centro=c.astype(np.float32), zt=zt.astype(np.float32), base=np.array(base, np.float32), plantas=plantas.astype(np.int16),
                    anio=anio.astype(np.int16), estilo=estilo.astype(np.int8), edificio=edi.astype(np.int32), ojo=ojo, sf=np.array(sf), origen=np.array([e0, n0]), forma=np.array([ny, nx]), az=L.AZ, este_norte=np.array([L.E0, L.N0]))
años = anio[vale & (anio > 0)]
paso("estilos (clásico, 50-80, moderno, equipamiento):", np.bincount(estilo[vale], minlength=4).tolist(), "| año mediano", int(np.median(años)))
