# Las pegatinas del servidor: medidas, sitio en el cristal y silueta. Lo usan aparatos.py (las modela) y oficina.py (su silueta va en la geometría de la web).
# La silueta es imprescindible: si una pegatina no está en la geometría, la web pega su imagen en los ventiladores de detrás y al moverse la cámara sale doble.
import os

import numpy as np
import OpenImageIO as oiio

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recursos", "pegatinas")
Y = -.15 - .0062 - .0021  # delante del cristal, en ejes del servidor
# nombre: centro (x, z), giro en grados y ancho, en milímetros. Van en los huecos entre las filas de ventiladores, sin taparlos
SITIO = dict(claude=(-90, 391, 3.5, 56), gemini=(-38, 388, -9, 28), chatgpt=(101, 390, 7, 28), google=(-107, 273, -8, 26), qwen=(-72, 271, 8, 26), deepseek=(77, 273, -3, 62),
             muse=(-91, 153, -4, 52), mistral=(100, 153, 8, 25))


def _lee(n):
    return oiio.ImageBuf(os.path.join(CARPETA, n + ".png"))


def alto(n, ancho):
    s = _lee(n).spec()
    return ancho * s.height / s.width


def contornos(FM, sitio=SITIO, lados=96):
    """Vértices y triángulos de la silueta de cada pegatina: un abanico desde el centro hasta el borde del troquel."""
    M, V, T, n0 = np.array(FM), [], [], 0
    g = np.linspace(0, 2 * np.pi, lados, endpoint=False)
    for n, (x, z, giro, w) in sitio.items():
        a = _lee(n).get_pixels(oiio.FLOAT)[..., 3] > .5
        h, k = a.shape[0], a.shape[1]
        r = np.arange(0, np.hypot(h, k) / 2, .5)[:, None]
        X, Z = k / 2 + r * np.cos(g), h / 2 - r * np.sin(g)
        dentro = (X >= 0) & (X < k) & (Z >= 0) & (Z < h)
        R = np.where(dentro & a[np.clip(Z, 0, h - 1).astype(int), np.clip(X, 0, k - 1).astype(int)], r, 0).max(0) * w / k / 1000 + .0008  # un pelo más grande: el borde blanco no debe caer en lo de detrás
        u, v, q = np.r_[0, R * np.cos(g)], np.r_[0, R * np.sin(g)], np.radians(giro)
        p = np.c_[x / 1000 + u * np.cos(q) + v * np.sin(q), np.full(len(u), Y), z / 1000 - u * np.sin(q) + v * np.cos(q)]
        V.append((p @ M[:3, :3].T + M[:3, 3]).astype(np.float32))
        T.append(np.array([(0, 1 + i, 1 + (i + 1) % lados) for i in range(lados)], np.int32).ravel() + n0)
        n0 += len(p)
    return np.concatenate(V), np.concatenate(T)
