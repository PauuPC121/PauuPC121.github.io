# Revela los renders de barcelona.py y oficina.py: niebla según la distancia, exposición y curva de película (AgX).
# Uso (con el Python de Blender, que trae OpenImageIO):  python revelar.py <entrada.exr> <salida.png|jpg> <dia|noche> [exposición] [niebla_km]
import sys

import numpy as np
import OpenImageIO as oiio


def lee(ruta):
    i, n, o = oiio.ImageInput.open(ruta), 0, {}
    while i.seek_subimage(n, 0):
        nombre = i.spec().channelnames[0].split(".")
        o[".".join(nombre[1:-1]) or "Combined"] = i.read_image(n, 0, 0, i.spec().nchannels, "float")
        n += 1
    i.close()
    return o


M1 = np.array([[.842479062253094, .0423282422610123, .0423756549057051], [.0784335999999992, .878468636469772, .0784336], [.0792237451477643, .0791661274605434, .879142973793104]])
M2 = np.array([[1.19687900512017, -.0528968517574562, -.0529716355144438], [-.0980208811401368, 1.15190312990417, -.0980434501171241], [-.0990297440797205, -.0989611768448433, 1.15107367264116]])


def agx(c, contraste=1.16, saturacion=1.18):
    x = np.clip(np.log2(np.maximum(c @ M1, 1e-10)), -12.47393, 4.026069)
    x = (x + 12.47393) / 16.5
    x = 15.5 * x**6 - 40.14 * x**5 + 31.96 * x**4 - 6.868 * x**3 + .4298 * x**2 + .1191 * x - .00232
    x = np.maximum(x, 0) ** contraste
    g = (x * [.2126, .7152, .0722]).sum(-1, keepdims=True)
    return np.clip((g + (x - g) * saturacion) @ M2, 0, 1)


def horizonte(c, cielo):
    """Color del cielo a ras de horizonte, columna a columna: la niebla lejana se funde con él."""
    y = np.where(cielo.any(1), 1, 0).nonzero()[0].max() if cielo.any() else 0
    f = c[max(0, y - c.shape[0] // 40):y + 1]
    w = cielo[max(0, y - c.shape[0] // 40):y + 1, :, None]
    a = (f * w).sum(0) / np.maximum(w.sum(0), 1)
    vacio = w.sum(0)[:, 0] == 0
    a[vacio] = a[~vacio].mean(0)
    k = np.ones(c.shape[1] // 6 | 1)
    p = len(k) // 2
    return np.stack([np.convolve(np.pad(a[:, i], p, mode="edge"), k / k.sum(), "valid") for i in range(3)], 1)[None]


def niebla(c, z, noche, km, aire=None):
    """Perspectiva aérea: el azul se dispersa antes que el rojo; el cielo no cambia."""
    d = np.clip(z, 0, 60000)[..., None] / 1000
    k = np.array([.80, 1.0, 1.30]) / km
    t = np.where(z[..., None] > 1e6, 1, np.exp(-d * k) * np.clip((26 - d) / 14, 0, 1))  # el mar se funde del todo antes del horizonte
    if aire is None:
        aire = np.array([.0125, .0110, .0125]) if noche else np.array([.50, .60, .72])
    return c * t + aire * (1 - t)


def guarda(ruta, x, calidad=92):
    x = (np.clip(x, 0, 1) * 255 + np.random.default_rng(1).random(x.shape) * .999).astype(np.uint8)
    s = oiio.ImageSpec(x.shape[1], x.shape[0], x.shape[2], "uint8")
    s.attribute("CompressionQuality", calidad)
    o = oiio.ImageOutput.create(ruta)
    o.open(ruta, s)
    o.write_image(np.ascontiguousarray(x))
    o.close()


def difumina(x, s):
    """Desenfoque gaussiano separable, a menor tamaño cuando es grande."""
    r = max(1, int(s // 3))
    h, w = x.shape[:2]
    y = x[:h // r * r, :w // r * r].reshape(h // r, r, w // r, r, 3).mean((1, 3)) if r > 1 else x
    k = np.exp(-.5 * (np.arange(-int(3 * s / r) - 1, int(3 * s / r) + 2) / (s / r)) ** 2)
    k /= k.sum()
    p = len(k) // 2
    for e in (0, 1):
        q = np.pad(y, [(p, p) if i == e else (0, 0) for i in range(3)], mode="edge")
        y = sum(k[i] * (q[i:i + y.shape[0]] if e == 0 else q[:, i:i + y.shape[1]]) for i in range(len(k)))
    if r == 1:
        return y
    gy, gx = np.clip((np.arange(h) + .5) / r - .5, 0, y.shape[0] - 1.001), np.clip((np.arange(w) + .5) / r - .5, 0, y.shape[1] - 1.001)
    iy, ix = gy.astype(int), gx.astype(int)
    fy, fx = (gy - iy)[:, None, None], (gx - ix)[None, :, None]
    f = lambda a: y[a][:, ix] * (1 - fx) + y[a][:, ix + 1] * fx
    return (f(iy) * (1 - fy) + f(iy + 1) * fy).astype(np.float32)


def resplandor(c, fuerza, ppg):
    """Halo de la lente y del aire alrededor de las luces. ppg: píxeles por grado."""
    b = np.minimum(c, 40)
    return c * (1 - fuerza) + fuerza * (.55 * difumina(b, ppg * .05) + .28 * difumina(b, ppg * .22) + .17 * difumina(b, ppg * .9))


if __name__ == "__main__":
    e, s, modo = sys.argv[1:4]
    ev = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
    km = float(sys.argv[5]) if len(sys.argv) > 5 else 7.0
    P = lee(e)
    c, z = P["Combined"][..., :3], P["Depth"][..., 0]
    cielo = z > 1e6
    print("cielo medio", c[cielo].mean(0).round(3) if cielo.any() else "-", "| ciudad media", c[~cielo].mean(0).round(3), "| p99", np.percentile(c, 99).round(2))
    c = niebla(c, z, modo == "noche", km, horizonte(c, cielo) if cielo.any() else None)
    ppg = float(sys.argv[6]) if len(sys.argv) > 6 else c.shape[1] / 48
    c = resplandor(c, .16 if modo == "noche" else .05, ppg)
    if s.endswith(".exr"):  # lineal, para iluminar la oficina o para montar las capas de la web
        o = oiio.ImageOutput.create(s)
        o.open(s, oiio.ImageSpec(c.shape[1], c.shape[0], 3, "half"))
        o.write_image(np.ascontiguousarray(c, np.float32))
        o.close()
    else:
        guarda(s, agx(c * 2**ev))
