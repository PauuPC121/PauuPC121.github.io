# Barcelona real: convierte las hojas LiDAR del ICGC en suelo, tejados, edificios y árboles.
# Datos: LiDAR Territorial v3.1 (2021-2023), Institut Cartogràfic i Geològic de Catalunya, CC BY 4.0.
# Uso:  python fuente/lidar.py leer    <carpeta_laz> <carpeta_salida>      una matriz por hoja de 1 x 1 km
#       python fuente/lidar.py montar  <carpeta_salida> [radio_m]          edificios y árboles en coordenadas de la ventana
#       python fuente/lidar.py mirar   <carpeta_salida> <imagen.png>       lo que se ve desde la ventana (solo procesador)
# Necesita numpy, scipy, opencv, scikit-image, shapely y laspy[lazrs]. No usa la gráfica.
# Coordenadas de salida, en metros: x = derecha de la ventana, y = hacia el mar, z = altitud.
import glob
import json
import math
import os
import re
import sys
import time

import numpy as np

VENTANA, RUMBO, SOBRE_SUELO = (41.4065, 2.1636), 119.0, 70.0
# Desde dónde se mira de verdad: 55 m al lado del origen de los datos y girado 3 grados, para que una calle del Eixample
# quede de frente hasta el mar. Los mapas conservan sus ejes; solo se mueve el ojo.
MIRADOR, RUMBO_MIRADOR = (-54.0, 14.0), 122.0
PASO = .5  # metros por celda
T0 = time.time()


def paso(*a):
    print("%6.1fs" % (time.time() - T0), *a, flush=True)


def utm(la, lo, l0=3):
    """Grados a UTM 31N (ETRS89), en metros."""
    a, f, k = 6378137, 1 / 298.257222101, .9996
    e2 = f * (2 - f)
    p, ep = math.radians(la), e2 / (1 - e2)
    n = a / math.sqrt(1 - e2 * math.sin(p) ** 2)
    t, c, A = math.tan(p) ** 2, ep * math.cos(p) ** 2, math.radians(lo - l0) * math.cos(p)
    m = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64) * p - (3 * e2 / 8 + 3 * e2 ** 2 / 32) * math.sin(2 * p) + 15 * e2 ** 2 / 256 * math.sin(4 * p))
    return 500000 + k * n * (A + (1 - t + c) * A ** 3 / 6), k * (m + n * math.tan(p) * (A * A / 2 + (5 - t + 9 * c + 4 * c * c) * A ** 4 / 24))


E0, N0 = utm(*VENTANA)
# el norte de la cuadrícula UTM no es el geográfico: aquí se separan medio grado
AZ = math.radians(RUMBO - (VENTANA[1] - 3) * math.sin(math.radians(VENTANA[0])))


def a_local(e, n):
    e, n = e - E0, n - N0
    return e * math.cos(AZ) - n * math.sin(AZ), e * math.sin(AZ) + n * math.cos(AZ)


def al_mirador(x, y):
    """De los ejes de los mapas a los del mirador (x = derecha de la ventana, y = hacia fuera)."""
    g = math.radians(RUMBO_MIRADOR - RUMBO)
    x, y = x - MIRADOR[0], y - MIRADOR[1]
    return x * math.cos(g) - y * math.sin(g), x * math.sin(g) + y * math.cos(g)


def a_utm(x, y):
    return E0 + x * math.cos(AZ) + y * math.sin(AZ), N0 - x * math.sin(AZ) + y * math.cos(AZ)


# ---------------------------------------------------------------- leer
GRUPOS = {"suelo": (2, 8), "techo": (6,), "encima": (77,), "arbol": (5,), "fachada": (76,)}


def leer(origen, salida):
    os.makedirs(salida, exist_ok=True)
    for ruta in sorted(glob.glob(os.path.join(origen, "*.laz"))):
        hoja = re.search(r"(\d{6})", os.path.basename(ruta))[1]
        destino = os.path.join(salida, "hoja_%s.npz" % hoja)
        if os.path.exists(destino):
            continue
        d, clases, total = una_hoja(ruta, hoja, GRUPOS)
        if clases[6] < total * .002 and clases[1] > total * .08:
            # hay hojas publicadas sin clasificar los edificios: sus tejados están repartidos entre «sin clasificar» y «vegetación»
            paso(hoja, "sin edificios clasificados: se leen de los puntos sin clasificar (valen solo dentro de un plano del Catastro)")
            d, clases, total = una_hoja(ruta, hoja, {**GRUPOS, "techo": (1, 5, 6)})
        np.savez_compressed(destino, **d)
        paso(hoja, "%.1f M puntos, %.1f por m2 |" % (total / 1e6, total / 1e6), {int(k): "%.1f%%" % (100 * clases[k] / total) for k in np.nonzero(clases)[0] if clases[k] > total * .002})


def una_hoja(ruta, hoja, grupos):
    import laspy
    n = int(1000 / PASO)
    ex, ny = int(hoja[:3]) * 1000, 4000000 + int(hoja[3:]) * 1000
    cuenta = {g: np.zeros(n * n, np.float32) for g in grupos}
    suma = {g: np.zeros((4, n * n), np.float64) for g in grupos}
    alto = {g: np.full(n * n, -np.inf, np.float32) for g in grupos}
    clases, total = np.zeros(256, np.int64), 0
    with laspy.open(ruta) as f:
        for p in f.chunk_iterator(2_000_000):
            cl = np.asarray(p.classification)
            clases += np.bincount(cl, minlength=256)
            total += len(cl)
            x, y, z = (np.asarray(v, np.float64) for v in (p.x, p.y, p.z))
            i = np.clip(((y - ny) / PASO).astype(np.int64), 0, n - 1) * n + np.clip(((x - ex) / PASO).astype(np.int64), 0, n - 1)
            for g, cs in grupos.items():
                q = np.isin(cl, cs)
                if not q.any():
                    continue
                j, zz = i[q], z[q]
                cuenta[g] += np.bincount(j, minlength=n * n).astype(np.float32)
                for k, v in enumerate((zz, p.red, p.green, p.blue)):
                    suma[g][k] += np.bincount(j, weights=np.asarray(v if k == 0 else v[q], np.float64), minlength=n * n)
                np.maximum.at(alto[g], j, zz.astype(np.float32))
    d = {}
    for g in grupos:
        c = np.maximum(cuenta[g], 1)
        vacio = cuenta[g] == 0
        m = (suma[g][0] / c).astype(np.float32)
        m[vacio] = np.nan
        alto[g][vacio] = np.nan
        d["n_" + g] = np.minimum(cuenta[g], 65535).astype(np.uint16).reshape(n, n)
        d["z_" + g] = m.reshape(n, n)
        d["alto_" + g] = alto[g].reshape(n, n)
        d["rgb_" + g] = np.stack([np.clip(suma[g][k] / c / 256, 0, 255).astype(np.uint8).reshape(n, n) for k in (1, 2, 3)], -1)
    return d, clases, total


# ---------------------------------------------------------------- montar
def mosaico(salida, radio):
    """Une las hojas y recorta el sector que se ve desde la ventana."""
    ang = np.radians(np.arange(-64, 65))
    e, n = a_utm(np.append(radio * np.sin(ang), 0), np.append(radio * np.cos(ang), 0))
    e0, e1, n0, n1 = (int(v) for v in (e.min() - 20, e.max() + 20, n.min() - 20, n.max() + 20))
    ny, nx = int((n1 - n0) / PASO), int((e1 - e0) / PASO)
    M, faltan = {}, []
    for eh in range(e0 // 1000, e1 // 1000 + 1):
        for nh in range(n0 // 1000, n1 // 1000 + 1):
            r = os.path.join(salida, "hoja_%d%03d.npz" % (eh, nh - 4000))
            if not os.path.exists(r):
                faltan.append("%d%03d" % (eh, nh - 4000))
                continue
            with np.load(r) as d:
                fx, fy = int((eh * 1000 - e0) / PASO), int((nh * 1000 - n0) / PASO)
                for k in d.files:
                    a = d[k]
                    if k not in M:
                        M[k] = np.full((ny, nx) + a.shape[2:], np.nan if a.dtype.kind == "f" else 0, a.dtype)
                    h = a.shape[0]
                    y0, y1, x0, x1 = max(0, fy), min(ny, fy + h), max(0, fx), min(nx, fx + h)
                    if y1 > y0 and x1 > x0:
                        M[k][y0:y1, x0:x1] = a[y0 - fy:y1 - fy, x0 - fx:x1 - fx]
    return M, e0, n0, faltan


def rellena(z, hay, s):
    """Rellena huecos con medias cada vez más anchas."""
    from scipy import ndimage as nd
    r, w = np.where(hay, z, 0).astype(np.float32), hay.astype(np.float32)
    v = np.where(hay, z, np.nan).astype(np.float32)
    while np.isnan(v).any() and s < 400:
        a, b = nd.gaussian_filter(r, s), nd.gaussian_filter(w, s)
        q = np.isnan(v) & (b > 1e-3)
        v[q] = a[q] / b[q]
        s *= 2
    return np.nan_to_num(v, nan=float(np.nanmedian(v)))


def terreno(M):
    import cv2
    k = 8  # celdas de 4 m
    z, hay = M["z_suelo"], M["n_suelo"] > 0
    h, w = (d // k * k for d in z.shape)
    s = np.where(hay, z, 0)[:h, :w].reshape(h // k, k, w // k, k).sum((1, 3))
    c = hay[:h, :w].reshape(h // k, k, w // k, k).sum((1, 3))
    g = rellena(s / np.maximum(c, 1), c > 0, 1)
    return cv2.resize(g.astype(np.float32), (z.shape[1], z.shape[0]), interpolation=cv2.INTER_LINEAR), g


def endereza(p, tol=16):
    """Gira cada lado casi alineado con la dirección dominante y recalcula las esquinas."""
    from shapely.geometry import Polygon
    n = len(p)
    d = np.roll(p, -1, 0) - p
    L = np.hypot(*d.T)
    if n < 4 or L.min() < 1e-6:
        return p
    t = np.arctan2(d[:, 1], d[:, 0])
    dom = np.angle((L * np.exp(4j * t)).sum()) / 4
    des = (t - dom + math.pi / 4) % (math.pi / 2) - math.pi / 4
    t2 = np.where(np.abs(des) < math.radians(tol), t - des, t)
    c, u = p + d / 2, np.stack([np.cos(t2), np.sin(t2)], 1)
    out = []
    for i in range(n):
        j = (i - 1) % n
        cr = u[j, 0] * u[i, 1] - u[j, 1] * u[i, 0]
        if abs(cr) > .35:
            w = c[i] - c[j]
            out.append(c[j] + u[j] * ((w[0] * u[i, 1] - w[1] * u[i, 0]) / cr))
        else:  # lados paralelos: escalón
            for q in (j, i):
                out.append(c[q] + u[q] * np.dot(p[i] - c[q], u[q]))
    out = np.array(out)
    a, b = Polygon(p), Polygon(out)
    if b.is_valid and a.is_valid and a.symmetric_difference(b).area < .18 * a.area:
        return out
    return p


def montar(salida, radio=1500.0):
    import cv2
    from scipy import ndimage as nd
    from skimage.segmentation import watershed
    M, e0, n0, faltan = mosaico(salida, radio)
    ny, nx = M["z_techo"].shape
    paso("mosaico %d x %d celdas; hojas fuera de la descarga: %s" % (nx, ny, faltan or "ninguna"))
    suelo, suelo4 = terreno(M)

    # tejados: se separan donde hay un escalón de más de 1,1 m
    hay = M["n_techo"] > 0
    lleno = nd.binary_closing(hay, np.ones((3, 3)), iterations=2)
    d, idx = nd.distance_transform_edt(~hay, return_indices=True)
    z = M["z_techo"][tuple(idx)]
    z = cv2.medianBlur(np.nan_to_num(z).astype(np.float32), 3)
    mask = lleno & (z - suelo > 1.8)
    salto = nd.maximum_filter(z, 3) - nd.minimum_filter(z, 3)
    nucleo, _ = nd.label(mask & (salto < 1.1))
    tam = np.bincount(nucleo.ravel())
    nucleo[tam[nucleo] < 24] = 0  # menos de 6 m2 no es un tejado propio
    zona = watershed(salto, nucleo, mask=mask)
    paso("tejados separados:", len(np.unique(zona)) - 1)

    # plano inclinado de cada tejado, sin los puntos que se salen
    yy, xx = np.nonzero(zona)
    q, zz = zona[yy, xx], z[yy, xx].astype(np.float64)
    m = q.max() + 1
    cnt = np.maximum(np.bincount(q, minlength=m), 1)
    cx, cy = np.bincount(q, xx, m) / cnt, np.bincount(q, yy, m) / cnt
    peso = np.ones(len(q))
    for _ in range(3):
        s = np.maximum(np.bincount(q, peso, m), 1e-9)
        mz = np.bincount(q, peso * zz, m) / s
        dx, dy, dz = (xx - cx[q]) * PASO, (yy - cy[q]) * PASO, zz - mz[q]
        A = np.empty((m, 3, 3))
        b = np.empty((m, 3))
        F = (np.ones(len(q)), dx, dy)
        for i in range(3):
            b[:, i] = np.bincount(q, peso * F[i] * dz, m)
            for j in range(3):
                A[:, i, j] = np.bincount(q, peso * F[i] * F[j], m)
        A[:, range(3), range(3)] += (1e-6, 2.0, 2.0)  # sin puntos suficientes, plano horizontal
        co = np.linalg.solve(A, b[..., None])[..., 0]
        res = np.abs(dz - (co[q] * np.stack(F, 1)).sum(1))
        peso = (res < .6).astype(float) + 1e-3
    # cúpulas, tejados a cuatro aguas y bóvedas: un plano no basta y conservan la forma medida
    curvo = (np.bincount(q, np.minimum(res, 3), m) / cnt > .38) & (cnt * PASO ** 2 > 14)
    forma = np.full((ny, nx), np.nan, np.float32)  # altura suavizada sin mezclar tejados vecinos
    pend = np.hypot(co[:, 1], co[:, 2])
    co[(pend > 1.2) & ~curvo, 1:] = 0
    rgb = np.stack([np.bincount(q, M["rgb_techo"][..., k][yy, xx] * (M["n_techo"][yy, xx] > 0), m) / np.maximum(np.bincount(q, M["n_techo"][yy, xx] > 0, m), 1) for k in range(3)], 1)
    base = np.full(m, np.inf)
    np.minimum.at(base, q, suelo[yy, xx])

    # contorno de cada tejado
    cajas = nd.find_objects(zona)
    edif, malla = [], []
    for k, caja in enumerate(cajas, 1):
        if caja is None:
            continue
        r = zona[caja] == k
        if curvo[k]:
            g = np.pad(r, 3).astype(np.float32)
            a = np.pad(np.where(r, z[caja] - mz[k], 0), 3).astype(np.float32)
            v = (cv2.GaussianBlur(a, (5, 5), .9) / np.maximum(cv2.GaussianBlur(g, (5, 5), .9), 1e-3) + mz[k])[3:-3, 3:-3]
            forma[caja][r] = v[r]
        r = np.pad(r.astype(np.uint8), 1)
        r = cv2.resize(r, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
        cs, jer = cv2.findContours(r, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        anillos = []
        for c, h in zip(cs, jer[0]):
            if cv2.contourArea(c) < (24 if h[3] < 0 else 60) * 4 * .6:
                continue
            c = cv2.approxPolyDP(c, 1.5 / PASO, True)[:, 0].astype(float)
            if len(c) < 3:
                continue
            p = ((c + .5) / 2 - 1 + (caja[1].start, caja[0].start)) * PASO + (e0, n0)
            p = endereza(p)
            anillos.append((h[3] < 0, np.stack(a_local(*p.T), 1)))
        fuera = [a for f, a in anillos if f]
        if not fuera:
            continue
        c0 = a_local(e0 + (cx[k] + .5) * PASO, n0 + (cy[k] + .5) * PASO)
        # pendiente en los ejes de la ventana
        sx = co[k, 1] * math.cos(AZ) - co[k, 2] * math.sin(AZ)
        sy = co[k, 1] * math.sin(AZ) + co[k, 2] * math.cos(AZ)
        edif.append({"fuera": [np.round(a, 2).tolist() for a in fuera], "patios": [np.round(a, 2).tolist() for f, a in anillos if not f],
                     "base": round(float(base[k]), 2), "z": round(float(mz[k] + co[k, 0]), 2), "centro": [round(float(v), 2) for v in c0],
                     "pend": [round(float(sx), 4), round(float(sy), 4)], "rgb": [int(v) for v in rgb[k]], "m2": round(float(cnt[k] * PASO ** 2), 1), "curvo": int(curvo[k]), "n": k})
    paso("edificios:", len(edif), "| con forma medida:", sum(e["curvo"] for e in edif), "| esquinas por tejado: %.1f" % np.mean([sum(map(len, e["fuera"])) for e in edif]))

    # árboles: cimas de la capa de vegetación alta
    copa = np.where(M["n_arbol"] > 0, M["alto_arbol"] - suelo, 0)
    liso = nd.gaussian_filter(nd.grey_closing(copa, 3), 1.6)
    cima = (liso == nd.maximum_filter(liso, 9)) & (liso > 2.6) & ~mask
    ay, ax = np.nonzero(cima)
    ocupa = nd.uniform_filter((copa > 2).astype(np.float32), 13)[ay, ax]
    tx, ty = a_local(e0 + (ax + .5) * PASO, n0 + (ay + .5) * PASO)
    alto = nd.maximum_filter(copa, 5)[ay, ax]
    arb = np.stack([tx, ty, suelo[ay, ax], np.minimum(alto, 32), np.clip(1.2 + 3.2 * ocupa, 1.2, 4.6), *M["rgb_arbol"][ay, ax].T], 1).astype(np.float32)
    paso("árboles:", len(arb), "| altura media %.1f m" % arb[:, 3].mean())

    # comprobación: el modelo de polígonos contra los tejados medidos
    mod = np.full((ny, nx), np.nan, np.float32)
    for e in edif:
        pts = [np.array(a) for a in e["fuera"] + e["patios"]]
        im = [np.stack([(g[0] - e0) / PASO - .5, (g[1] - n0) / PASO - .5], 1) for g in (a_utm(p[:, 0], p[:, 1]) for p in pts)]
        t = np.concatenate(im)
        x0, y0 = (int(max(0, v)) for v in np.floor(t.min(0)) - 1)
        x1, y1 = (int(v) for v in np.ceil(t.max(0)) + 2)
        x1, y1 = min(nx, x1), min(ny, y1)
        if x1 <= x0 or y1 <= y0:
            continue
        r = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.fillPoly(r, [np.round((i - (x0, y0)) * 16).astype(np.int32) for i in im], 1, shift=4)
        gy, gx = np.nonzero(r)
        lx, ly = a_local(e0 + (gx + x0 + .5) * PASO, n0 + (gy + y0 + .5) * PASO)
        h = e["z"] + e["pend"][0] * (lx - e["centro"][0]) + e["pend"][1] * (ly - e["centro"][1])
        if e["curvo"]:
            f = forma[gy + y0, gx + x0]
            h = np.where((zona[gy + y0, gx + x0] == e["n"]) & ~np.isnan(f), f, h)
        s = mod[y0:y1, x0:x1]
        s[gy, gx] = np.fmax(s[gy, gx], h)
    en = ~np.isnan(mod)
    err = np.abs(mod - z)[en & hay]
    paso("coincidencia de planta: %.1f%% | error de altura: mediana %.2f m, 90%% por debajo de %.2f m" % (100 * (en & mask).sum() / (en | mask).sum(), np.median(err), np.percentile(err, 90)))

    iy, ix = int((N0 - n0) / PASO), int((E0 - e0) / PASO)
    ojo = float(suelo[iy, ix]) + SOBRE_SUELO
    np.savez_compressed(os.path.join(salida, "mapa.npz"), suelo=suelo, techo=np.where(mask, z, np.nan).astype(np.float32), encima=M["alto_encima"], arbol=np.where(copa > 1.5, M["alto_arbol"], np.nan),
                        modelo=mod, forma=forma, zona=zona.astype(np.int32), rgb_techo=M["rgb_techo"], rgb_suelo=M["rgb_suelo"], n_suelo=M["n_suelo"], rgb_arbol=M["rgb_arbol"], rgb_fachada=M["rgb_fachada"], n_fachada=M["n_fachada"], origen=np.array([e0, n0]), ojo=ojo)
    np.savez_compressed(os.path.join(salida, "arboles.npz"), arboles=arb)
    np.savez_compressed(os.path.join(salida, "terreno.npz"), z=suelo4.astype(np.float32), origen=np.array([e0, n0]), paso=PASO * 8)
    json.dump({"fuente": "ICGC, LiDAR Territorial v3.1, CC BY 4.0", "ventana": VENTANA, "rumbo": RUMBO, "ojo": round(ojo, 2), "radio": radio, "edificios": edif}, open(os.path.join(salida, "edificios.json"), "w"), separators=(",", ":"))
    paso("ventana: suelo a %.1f m, ojos a %.1f m sobre el mar" % (ojo - SOBRE_SUELO, ojo))


# ---------------------------------------------------------------- mirar
def mirar(salida, imagen, capa="medido", W=1920, H=1080, fov=27.0, giro=0.0, alcance=2600.0):
    import cv2
    from scipy import ndimage as nd
    d = np.load(os.path.join(salida, "mapa.npz"))
    suelo, ojo, (e0, n0) = d["suelo"], float(d["ojo"]), d["origen"]
    techo = d["modelo"] if capa == "modelo" else np.fmax(d["techo"], d["encima"])
    es_techo = ~np.isnan(techo)
    z = np.fmax(np.fmax(suelo, techo), d["arbol"])
    es_arbol = ~np.isnan(d["arbol"]) & (np.nan_to_num(techo, nan=-99) < d["arbol"])
    # color medido desde el avión; los huecos toman el del vecino más próximo
    ix = nd.distance_transform_edt(d["n_suelo"] == 0, return_distances=False, return_indices=True)
    col = d["rgb_suelo"][tuple(ix)].astype(np.float32)
    sin = (d["rgb_techo"].sum(-1) == 0)
    ix = nd.distance_transform_edt(sin, return_distances=False, return_indices=True)
    col[es_techo] = d["rgb_techo"][tuple(ix)][es_techo]
    col[es_arbol] = d["rgb_arbol"][es_arbol]
    ix = nd.distance_transform_edt(d["n_fachada"] == 0, return_distances=False, return_indices=True)
    muro = cv2.blur(d["rgb_fachada"][tuple(ix)], (9, 9)).astype(np.float32)
    gy, gx = np.gradient(nd.gaussian_filter(z, .8), PASO)
    paso("mapa listo")
    f = H / 2 / math.tan(math.radians(fov / 2))
    hz = H * .47  # línea del horizonte, como en la portada
    c = (np.arange(W) + .5 - W / 2) / f
    dirx, diry = c * math.cos(math.radians(giro)) + math.sin(math.radians(giro)), math.cos(math.radians(giro)) - c * math.sin(math.radians(giro))
    pro = [8.0]
    while pro[-1] < alcance:
        pro.append(pro[-1] + max(.3, pro[-1] * 4e-4))
    pro = np.array(pro, np.float32)
    ny, nx = z.shape
    Y = np.empty((len(pro), W), np.float32)
    I = np.empty((len(pro), W), np.int32)
    for k, p in enumerate(pro):
        e, n = a_utm(dirx * p, diry * p)
        i, j = ((n - n0) / PASO).astype(np.int64), ((e - e0) / PASO).astype(np.int64)
        ok = (i >= 0) & (i < ny) & (j >= 0) & (j < nx)
        q = np.where(ok, i * nx + j, 0)
        I[k] = np.where(ok, q, -1)
        Y[k] = np.where(ok, hz - (z.ravel()[q] - ojo) / p * f, 1e6)
    Y = np.minimum.accumulate(Y, 0)
    im = np.zeros((H, W, 3), np.float32)
    t = np.clip(np.arange(H) / hz, 0, 1)[:, None]
    im[:] = (np.array([92, 140, 196]) * (1 - t) + np.array([206, 219, 230]) * t)[:, None]
    im[int(hz):] = (150, 152, 156)  # gris: zona sin hojas descargadas
    filas = np.arange(H) + .5
    for x in range(W):
        k = np.searchsorted(-Y[:, x], -filas)
        v = k < len(pro)
        k = k[v]
        q, p = I[k, x], pro[k]
        zc = ojo + (hz - filas[v]) / f * p
        pared = z.ravel()[q] - zc > .5
        nxx, nyy = -gx.ravel()[q], -gy.ravel()[q]
        L = np.hypot(nxx, nyy) + 1e-6
        # sol de media mañana, desde la izquierda
        s = math.radians(RUMBO - 48)
        lum = np.where(pared, .42 + .58 * np.clip((nxx * math.sin(s) + nyy * math.cos(s)) / L, 0, 1), .92 + np.clip((nxx * math.sin(s) + nyy * math.cos(s)) / np.sqrt(1 + L * L), -.4, .25))
        cc = np.where((pared & ~es_arbol.ravel()[q])[:, None], muro.reshape(-1, 3)[q] * .75 + 38, col.reshape(-1, 3)[q]) * lum[:, None]
        b = (1 - np.exp(-p / 5200))[:, None]
        im[v, x] = cc * 1.12 * (1 - b) + np.array([186, 202, 216]) * b
    cv2.imencode(".png", np.clip(im[..., ::-1], 0, 255).astype(np.uint8))[1].tofile(imagen)
    paso("imagen", imagen)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["leer"]:
        leer(a[1], a[2])
    elif a[:1] == ["montar"]:
        montar(a[1], *(float(v) for v in a[2:3]))
    elif a[:1] == ["mirar"]:
        mirar(a[1], a[2], *a[3:4], **{k: float(v) for k, v in (s.split("=") for s in a[4:])})
    else:
        print(__doc__ or "Uso: leer | montar | mirar (ver la cabecera del archivo)")
