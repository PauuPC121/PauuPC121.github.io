# Lee los planos de edificios del Catastro (INSPIRE) sin cargar el archivo entero. Lo usan planos.py y lejos.py.
# Datos: Dirección General del Catastro. El original no se publica.
import math
import os
import pickle
import re
import zipfile

import numpy as np

import lidar as L


def miembros(z, nombre):
    """Recorre un GML enorme elemento a elemento sin cargarlo entero."""
    fin, resto = b"</gml:featureMember>", b""
    with z.open(nombre) as f:
        while True:
            b = f.read(1 << 24)
            if not b:
                break
            t = (resto + b).split(fin)
            resto = t.pop()
            yield from t


def lee(D, radio, desde=0.0, sector=None):
    """Volúmenes (referencia, plantas, contorno, patios) y datos de cada edificio, en metros desde la ventana.

    sector: (grados a la izquierda, grados a la derecha) del eje de la ventana; sin él, todo el círculo."""
    guardado = os.path.join(D, "catastro", "partes_%d%s.pkl" % (radio, "_%d_%d_%d" % (desde, *sector) if sector else ""))
    if os.path.exists(guardado):  # copia hecha por este mismo programa para no releer 1,1 GB
        with open(guardado, "rb") as f:
            return pickle.load(f)
    z = zipfile.ZipFile(os.path.join(D, "catastro", "bu.zip"))
    ed, pa = (next(n for n in z.namelist() if n.endswith(s)) for s in (".building.gml", ".buildingpart.gml"))
    rp, rl = re.compile(rb"<gml:(exterior|interior)>.*?<gml:posList[^>]*>([^<]+)<", re.S), re.compile(rb"localId>([^<]+)<")
    rf, r1 = re.compile(rb"numberOfFloorsAboveGround>(\d+)<"), re.compile(rb"<gml:posList[^>]*>\s*([\d.]+)\s+([\d.]+)")
    partes = []
    for t in miembros(z, pa):
        m = r1.search(t)
        if not m:
            continue
        x, y = L.a_local(float(m[1]), float(m[2]))
        r = math.hypot(x, y)
        if r > radio + 60 or r < desde - 60:
            continue
        if sector and not sector[0] <= math.degrees(math.atan2(x, y)) <= sector[1]:
            continue
        an = []
        for k, c in rp.findall(t):
            v = np.array(c.split(), float).reshape(-1, 2)
            an.append((k == b"exterior", np.stack(L.a_local(v[:, 0], v[:, 1]), 1)))
        if not an or not an[0][0] or len(an[0][1]) < 4:
            continue
        n = rf.search(t)
        partes.append((rl.search(t)[1].decode().split("_")[0], int(n[1]) if n else 0, an[0][1], [a for f, a in an[1:] if not f]))
    refs, info = {p[0] for p in partes}, {}
    ra, ru = re.compile(rb"dateOfConstruction>.*?beginning>(\d{4})", re.S), re.compile(rb"currentUse>([^<]+)<")
    for t in miembros(z, ed):
        m = rl.search(t)
        if m and m[1].decode() in refs:
            a, u = ra.search(t), ru.search(t)
            info[m[1].decode()] = (int(a[1]) if a else 0, u[1].decode() if u else "")
    with open(guardado, "wb") as f:
        pickle.dump((partes, info), f)
    return partes, info


def estilo(anio, uso):
    """0 clásico del Eixample, 1 de los 50 a los 80, 2 moderno, 3 equipamiento."""
    e = np.where(anio < 1945, 0, np.where(anio < 1988, 1, 2))
    return np.where([("publicServices" in u) or ("industrial" in u) for u in uso], 3, e)
