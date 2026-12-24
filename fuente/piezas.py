# Piezas sueltas de la ciudad, solo con numpy: torres del puerto, Torre Glòries, barcos y coches. Las usan barcelona.py y coche_web.py.
# Cada función devuelve (caras, material, color): caras (n, 4, 3) en metros, material un índice de la lista de cada pieza.
import math

import numpy as np

from sagrada import Malla

TAU = math.tau
CLARO, VIDRIO, OSCURO = 0, 1, 2  # torres
CASCO, CUBIERTA, CRISTAL, VELA, CAJA = range(5)  # barcos
PINTURA, LUNA, GOMA, FARO, PILOTO = range(5)  # coches


def marco(planta):
    """Centro, ejes y medidas del rectángulo que mejor abarca la planta (esquinas en metros)."""
    p = np.asarray(planta, float)
    mejor = None
    for d in np.diff(np.vstack([p, p[:1]]), axis=0):
        l = np.hypot(*d)
        if l < 2:
            continue
        u = d / l
        v = np.array([-u[1], u[0]])
        a, b = p @ u, p @ v
        m = (np.ptp(a) * np.ptp(b), u, v, (a.min() + a.max()) / 2, (b.min() + b.max()) / 2, np.ptp(a), np.ptp(b))
        if mejor is None or m[0] < mejor[0]:
            mejor = m
    _, u, v, ca, cb, la, lb = mejor
    return u * ca + v * cb, u, v, la, lb


def lados(c, u, v, la, lb):
    """Las cuatro caras de una torre: origen, dirección, normal y largo."""
    out = []
    for d, n, l, f in ((u, -v, la, lb), (v, u, lb, la), (-u, v, la, lb), (-v, -u, lb, la)):
        out.append((c + n * f / 2 - d * l / 2, d, n, l))
    return out


def tira(M, o, d, n, l0, l1, z0, z1, f0, f1, mat, col):
    """Franja de fachada entre l0 y l1; f0 y f1 son cuánto sale abajo y arriba."""
    P = lambda l, f, z: (*(o + d * l + n * f), z)
    M.quads([[P(l0, f0, z0), P(l1, f0, z0), P(l1, f1, z1), P(l0, f1, z1)]], mat, col)


def torre_mapfre(planta, z0, alto):
    """Oscura: en cada planta, un vidrio que se inclina hacia fuera y una visera metálica que sobresale. Remate en caja."""
    M = Malla()
    c, u, v, la, lb = marco(planta)
    g = math.atan2(u[1], u[0])
    cuerpo = alto - 13.5
    n = max(8, round(cuerpo / 3.75))
    h = cuerpo / n
    la, lb = la - 1.6, lb - 1.6
    visera, hueco = (.26, .27, .285), (.030, .036, .042)
    for o, d, nor, l in lados(c, u, v, la, lb):
        for i in range(n):
            z = z0 + i * h
            tira(M, o, d, nor, 1.6, l - 1.6, z, z + h * .72, 0, .55, VIDRIO, (.040, .052, .062))
            tira(M, o, d, nor, 1.2, l - 1.2, z + h * .72, z + h * .80, .55, 1.05, CLARO, visera)
            tira(M, o, d, nor, 1.2, l - 1.2, z + h * .80, z + h, 1.05, 0, CLARO, (.17, .18, .19))
        # esquina entrante, con sus ventanas claras
        for i in range(n):
            z = z0 + i * h
            tira(M, o, d, nor, 0, 1.6, z, z + h * .55, -.9, -.9, VIDRIO, hueco)
            tira(M, o, d, nor, 0, 1.6, z + h * .55, z + h, -.9, -.9, CLARO, (.30, .31, .32))
    M.caja((*c, z0 + cuerpo + .5), (la, lb, 1.0), g, OSCURO, (.15, .155, .16))
    a, b = la * .66, lb * .66
    M.caja((*c, z0 + cuerpo + 7), (a, b, 13), g, CLARO, (.30, .315, .33))
    for o, d, nor, l in lados(c, u, v, a, b):  # chapa nervada
        for k in np.arange(.5, l, 1.0):
            tira(M, o, d, nor, k - .12, k + .12, z0 + cuerpo + .6, z0 + cuerpo + 13.4, .10, .10, OSCURO, (.19, .20, .21))
    for s in (-1, 1):
        M.caja((*(c + u * s * a * .3), z0 + alto + 3), (.35, .35, 6), 0, CLARO, (.4, .4, .4))
    return M.fin()


def torre_arts(planta, z0, alto):
    """Vidrio verde azulado dentro de una malla exterior de acero blanco, con aspas de cuatro plantas y corona abierta."""
    M = Malla()
    c, u, v, la, lb = marco(planta)
    g = math.atan2(u[1], u[0])
    ac = (.66, .67, .665)
    corona = 9.0
    cuerpo = alto - corona
    n = max(8, round(cuerpo / 3.45))
    h = cuerpo / n
    sep = 1.7  # la estructura va separada de la fachada
    la, lb = la - 2 * sep, lb - 2 * sep
    r = np.random.default_rng(8)
    for o, d, nor, l in lados(c, u, v, la, lb):
        k = max(4, round(l / 6.2))
        w = l / k
        a_ = math.atan2(d[1], d[0])
        for i in range(n):
            z = z0 + i * h
            tira(M, o, d, nor, 0, l, z, z + h * .26, 0, 0, OSCURO, (.12, .15, .16))
            for j in range(k):
                tira(M, o, d, nor, w * j + .15, w * (j + 1) - .15, z + h * .26, z + h, -.10, -.10, VIDRIO, np.array([.030, .085, .105]) * r.uniform(.6, 1.7))
        for j in range(k + 1):
            p = o + d * w * j + nor * sep
            esq = j in (0, k)
            M.caja((*p, z0 + (alto + (0 if esq else -corona * .55)) / 2), (.62, .62, alto + (0 if esq else -corona * .55)), a_, CLARO, ac)
        for i in range(n + 1):
            p = o + d * l / 2 + nor * sep
            f = .55 if i % 4 == 0 else .20
            M.caja((*p, z0 + i * h), (l, .22, f), a_, CLARO, ac)
        for i in range(0, n - 3, 4):  # aspas en los paños de los extremos y en el central
            for j in sorted({0, k // 2, k - 1}):
                for s in (0, 1):
                    q0, q1 = o + d * w * (j + s) + nor * (sep + .15), o + d * w * (j + 1 - s) + nor * (sep + .15)
                    za, zb, e = z0 + i * h, z0 + (i + 4) * h, .30
                    M.quads([[(*q0, za - e), (*q1, zb - e), (*q1, zb + e), (*q0, za + e)]], CLARO, ac)
        for t in (0, 1):  # corona abierta
            p = o + d * l / 2 + nor * sep
            M.caja((*p, z0 + cuerpo + corona * (.5 + .5 * t)), (l + 2 * sep, .5, .6), a_, CLARO, ac)
    M.caja((*c, z0 + cuerpo + 3), (la * .55, lb * .55, 7), g, VIDRIO, (.06, .10, .12))
    M.caja((*c, z0 + cuerpo + 8), (la * .5, lb * .5, 1), g, CLARO, (.5, .5, .5))
    for a, b in ((-.2, -.15), (.18, .1), (.02, .2)):  # parabólicas
        M.torno((*(c + u * a * la + v * b * lb), z0 + cuerpo + 9), [(.2, 0), (.3, 1.2), (1.6, 2.2)], 10, CLARO, (.72, .72, .72))
    return M.fin()


def torre_glories(x, y, z0):
    """Paneles de color por dentro y lamas de vidrio por fuera: de lejos domina el azul verdoso, con manchas rojas abajo."""
    M = Malla()
    r = np.random.default_rng(3)
    # radio medido sobre fotografía: más ancha a media altura y con la cúpula redonda
    perfil = np.array([(17.6, 0), (18.7, 18), (19.5, 42), (19.7, 62), (19.5, 82), (18.4, 100), (16.6, 114), (13.6, 127), (10.3, 134.5), (6.6, 139.3), (3.0, 141.6), (.2, 142.2)])
    z = np.arange(0, 142.3, 1.422)
    rad_ = np.interp(z, perfil[:, 1], perfil[:, 0])
    rad_[-1] = .1
    t = np.linspace(0, TAU, 101)
    # las lamas salen en cada hilada: dan las líneas horizontales
    P = lambda zz, rr: np.stack([x + rr[:, None] * np.cos(t), y + rr[:, None] * np.sin(t), np.broadcast_to(z0 + zz[:, None], (len(zz), len(t)))], -1)
    F, K = len(z) - 1, len(t) - 1
    f = np.broadcast_to(((np.arange(F) + .5) / F)[:, None], (F, K))
    # manchas: ruido ancho en vertical, como las rachas de color de la real
    def ruido(a, b):
        g = r.normal(size=(a + 1, b))
        yy, xx = np.linspace(0, a - 1e-6, F), np.linspace(0, b, K, endpoint=False)
        i, j = yy.astype(int), xx.astype(int)
        u_, v_ = (yy - i)[:, None], (xx - j)[None]
        G = lambda di, dj: g[(i + di)][:, (j + dj) % b]
        return (G(0, 0) * (1 - u_) + G(1, 0) * u_) * (1 - v_) + (G(0, 1) * (1 - u_) + G(1, 1) * u_) * v_
    mancha = ruido(7, 18) + .5 * ruido(16, 34) + .35 * r.normal(size=(F, K))
    rojo = mancha > .55 + 2.9 * np.clip(f - .10, 0, 1) - .75 * (f < .16)
    azul = np.array([.040, .135, .235]) * (1 - f[..., None] * .2) + np.array([.02, .075, .055]) * f[..., None]
    c = np.where(rojo[..., None], np.array([.30, .062, .050]), azul)
    otra = r.random((F, K))[..., None]
    c = np.where(otra > .82, c * .4 + np.array([.10, .30, .36]) * .6, c)
    c = np.where(otra < .10, c * .5 + np.array([.34, .37, .38]) * .5, c)
    cima = np.clip((f - .84) / .10, 0, 1)[..., None]  # la cúpula es solo vidrio y nervios
    c = c * (1 - cima) + np.array([.19, .235, .235]) * cima
    c = c * r.uniform(.78, 1.2, (F, K))[..., None]
    hueco = (r.random((F, K)) < .22) & (f < .86)
    c = np.where(hueco[..., None], (.02, .028, .034), c)
    M.rejilla(P(z, rad_), np.where(hueco, VIDRIO, CLARO), c)
    for i in range(3, F - 1, 3):
        a = np.array([z[i], z[i] + .30])
        q = P(a, np.array([rad_[i] + .42, rad_[i] + .42]))
        M.rejilla(q, OSCURO, (.24, .30, .31))
    return M.fin()


# ---------------------------------------------------------------- barcos: proa hacia +x, línea de flotación en z = 0
def casco(M, eslora, manga, alto, col, franja=None, proa=.18, popa=.94, n=26):
    s = np.linspace(-.5, .5, n)
    an = manga / 2 * np.where(s > .5 - proa, np.sqrt(np.clip((.5 - s) / proa, 0, 1)), np.where(s < -.42, popa, 1.0))
    al = alto * (1 + .30 * np.clip((s - .25) / .25, 0, 1) ** 2)
    for lado in (-1, 1):
        filas = []
        for k, (fz, fa) in enumerate(((-.02, .86), (.22, .95), (.6, 1.0), (1.0, 1.0))):
            filas.append(np.column_stack([s * eslora * (1 - .02 * (1 - fz)), lado * an * fa, al * fz]))
        g = np.array(filas)
        M.rejilla(g[:, ::lado], CASCO, np.repeat([franja or col, col, col], n - 1, 0).reshape(3, n - 1, 3))
    top = np.stack([np.column_stack([s * eslora, -an, al]), np.column_stack([s * eslora, an, al])])
    M.rejilla(top, CUBIERTA, (.24, .22, .20))
    M.quads([[(-eslora / 2, manga / 2 * popa, 0), (-eslora / 2, -manga / 2 * popa, 0), (-eslora / 2, -manga / 2 * popa, alto), (-eslora / 2, manga / 2 * popa, alto)]], CASCO, col)


def portacontenedores(eslora=290, semilla=1):
    M, r = Malla(), np.random.default_rng(semilla)
    casco(M, eslora, 40, 15, (.035, .07, .13), (.25, .04, .03))
    paleta = np.array([[.42, .10, .05], [.05, .14, .30], [.10, .25, .18], [.48, .46, .42], [.50, .27, .06], [.22, .23, .25], [.38, .06, .07]])
    for b, x in enumerate(np.arange(-eslora * .40, eslora * .40, 13.4)):
        if abs(x + eslora * .22) < 9:
            continue
        cima = r.integers(4, 7)
        for f in range(14):
            for k in range(max(1, cima - r.integers(0, 2))):
                M.caja((x, (f - 6.5) * 2.62, 16.4 + k * 2.65), (12.2, 2.46, 2.55), 0, CAJA, paleta[r.integers(0, 7)] * r.uniform(.6, 1.15))
    x = -eslora * .22
    M.caja((x, 0, 31), (12, 34, 32), 0, CUBIERTA, (.72, .72, .70))
    M.caja((x + 6.1, 0, 44), (.2, 36, 2.2), 0, CRISTAL, (.03, .04, .05))
    M.caja((x, 0, 48), (9, 42, 1.4), 0, CUBIERTA, (.72, .72, .70))
    M.caja((x - 12, 0, 34), (9, 11, 24), 0, CUBIERTA, (.09, .13, .22))
    M.caja((x, 0, 55), (.8, .8, 13), 0, CUBIERTA, (.6, .6, .6))
    return M.fin()


def crucero(eslora=300, plantas=9):
    M = Malla()
    casco(M, eslora, 36, 14, (.70, .71, .72), (.05, .09, .20), .22)
    for k in range(plantas):
        l = eslora * (.80 - .012 * k)
        z = 14 + k * 3.0
        x = -eslora * .02 - k * .8
        M.caja((x, 0, z + 1.5), (l, 34 - (k > 6) * 5, 3.0), 0, CUBIERTA, (.74, .75, .75))
        for s in (-1, 1):
            M.caja((x, s * (17.1 - (k > 6) * 2.5), z + 1.6), (l * .97, .3, 1.5), 0, CRISTAL, (.04, .055, .07))
    M.caja((-eslora * .28, 0, 14 + plantas * 3 + 6), (18, 12, 12), 0, CUBIERTA, (.12, .20, .38))
    M.caja((eslora * .33, 0, 14 + plantas * 3 + .5), (9, 40, 3), 0, CRISTAL, (.04, .05, .06))
    return M.fin()


def velero(eslora=12.0, izada=True, semilla=0):
    M = Malla()
    casco(M, eslora, eslora * .30, eslora * .10, (.74, .74, .72), None, .45, .75, 12)
    M.caja((-eslora * .04, 0, eslora * .13), (eslora * .34, eslora * .16, eslora * .05), 0, CRISTAL, (.20, .20, .20))
    h = eslora * 1.32
    M.caja((eslora * .06, 0, eslora * .1 + h / 2), (.16, .16, h), 0, CUBIERTA, (.55, .55, .55))
    if izada:
        x, z = eslora * .06, eslora * .2
        b = eslora * .09
        t = np.linspace(0, 1, 6)
        for a, c, d in ((x - .15, x - eslora * .44, b), (eslora * .48, x + .1, b * .8)):  # mayor y foque, algo embolsadas
            g = []
            for k in t:
                e0, e1 = a + (x - a) * k, c + (x - c) * k
                u = np.linspace(0, 1, 5)
                g.append(np.column_stack([e0 + (e1 - e0) * u, d * np.sin(u * math.pi) * (1 - k * .8), np.full(5, z + h * .92 * k)]))
            M.rejilla(np.array(g), VELA, (.80, .79, .75))
    return M.fin()


def lancha(eslora=16.0):
    M = Malla()
    casco(M, eslora, eslora * .28, eslora * .13, (.72, .73, .74), (.06, .08, .14), .5, .9, 12)
    M.caja((-eslora * .06, 0, eslora * .19), (eslora * .42, eslora * .2, eslora * .11), 0, CUBIERTA, (.72, .72, .72))
    M.caja((eslora * .16, 0, eslora * .19), (.3, eslora * .19, eslora * .08), 0, CRISTAL, (.03, .04, .05))
    M.caja((-eslora * .1, 0, eslora * .28), (eslora * .2, eslora * .17, .25), 0, CUBIERTA, (.66, .66, .66))
    return M.fin()


# ---------------------------------------------------------------- coches: morro hacia +x, ruedas en z = 0
PERFILES = {  # largo, ancho, alto de la caja, alto total, (luna trasera, techo atrás, techo delante, base del parabrisas) en fracción del largo
    "compacto": (4.05, 1.76, .92, 1.47, (.02, .10, .55, .75)),
    "berlina": (4.65, 1.82, .92, 1.45, (.16, .30, .57, .75)),
    "todocamino": (4.45, 1.86, 1.05, 1.66, (.02, .07, .58, .76)),
    "furgoneta": (5.05, 1.96, 1.15, 1.98, (.004, .012, .66, .84)),
}


def coche(tipo="compacto", taxi=False):
    M = Malla()
    l, w, hb, ht, (a, b, c, d) = PERFILES[tipo]
    x = lambda f: (f - .5) * l
    s = w / 2
    # carrocería: secciones transversales de cola a morro
    sec = [(0, .40, hb * .90, .90), (.02, .30, hb * .98, .96), (.12, .24, hb, 1), (.5, .22, hb * 1.0, 1), (d, .22, hb * .98, 1), (.90, .24, hb * .82, .97), (.985, .28, hb * .72, .90), (1, .36, hb * .60, .82)]
    g = []
    for f, z0, z1, k in sec:
        g.append([(x(f), -s * k * .92, z0), (x(f), -s * k, (z0 + z1) / 2), (x(f), -s * k * .93, z1), (x(f), 0, z1 + .02), (x(f), s * k * .93, z1), (x(f), s * k, (z0 + z1) / 2), (x(f), s * k * .92, z0)])
    g = np.array(g)
    M.rejilla(np.swapaxes(g, 0, 1), PINTURA, (1, 1, 1))
    M.quads([[g[0][6], g[0][5], g[0][1], g[0][0]], [g[0][5], g[0][4], g[0][2], g[0][1]]], PINTURA, (1, 1, 1))
    M.quads([[g[-1][0], g[-1][1], g[-1][5], g[-1][6]], [g[-1][1], g[-1][2], g[-1][4], g[-1][5]]], PINTURA, (1, 1, 1))
    # habitáculo: lunas inclinadas y techo
    i, t = s * .90, s * .72
    A = [(x(a), -i, hb), (x(b), -t, ht), (x(c), -t, ht), (x(d), -i, hb * .97)]
    B = [(p[0], -p[1], p[2]) for p in A]
    cerrada = tipo == "furgoneta"
    M.quads([[A[0], A[3], A[2], A[1]], [B[3], B[0], B[1], B[2]]], PINTURA if cerrada else LUNA, (1, 1, 1))
    M.quads([[A[3], B[3], B[2], A[2]]], LUNA)
    M.quads([[B[0], A[0], A[1], B[1]]], PINTURA if cerrada else LUNA, (1, 1, 1))
    M.quads([[A[1], A[2], B[2], B[1]]], PINTURA, (1, 1, 1))
    if cerrada:
        for y in (-1, 1):
            M.caja((x(.66), y * (t + i) / 2, (hb + ht) / 2 + .02), (l * .14, .12, (ht - hb) * .62), 0, LUNA)
    else:  # montantes
        for y in (-1, 1):
            m = x((b + c) / 2 + .02)
            M.quads([[(m - .05, y * i * 1.004, hb), (m + .05, y * i * 1.004, hb), (m + .05, y * t * 1.004, ht), (m - .05, y * t * 1.004, ht)][::y]], PINTURA, (1, 1, 1))
    for f in (.19, .80):  # ruedas
        for y in (-1, 1):
            th = np.linspace(0, TAU, 13)
            r = .325 if ht < 1.9 else .35
            c0 = np.column_stack([x(f) + r * np.cos(th), np.full(13, y * (s - .02)), r + r * np.sin(th)])
            c1 = c0 - (0, y * .22, 0)
            M.rejilla(np.stack([c0, c1])[:, ::y], GOMA)
            m = np.repeat([[x(f), y * (s - .02), r]], 13, 0)
            M.rejilla(np.stack([m, c0])[:, ::y], GOMA)
    for y in (-1, 1):
        M.caja((x(.978), y * s * .66, hb * .62), (.10, s * .36, .13), 0, FARO)
        M.caja((x(.010), y * s * .72, hb * .76), (.08, s * .30, .16), 0, PILOTO)
    if taxi:
        M.caja((x((b + c) / 2), 0, ht + .09), (.22, .62, .16), 0, FARO)
    q, m, c_ = M.fin()
    if taxi:  # negro con las cuatro puertas en amarillo
        cx, cz, lat = q[..., 0].mean(1), q[..., 2].mean(1), np.abs(q[..., 1].mean(1)) > s * .8
        negro = m == PINTURA
        c_[negro] = (.018, .018, .02)
        c_[negro & lat & (cx > x(.12)) & (cx < x(.74)) & (cz < hb)] = (.78, .50, .02)
    return q, m, c_


COCHES = [("compacto", False), ("berlina", False), ("todocamino", False), ("furgoneta", False), ("berlina", True)]
# colores de un aparcamiento español cualquiera: sobre todo blancos, grises y negros
PINTURAS = np.array([[.62, .62, .60], [.62, .62, .60], [.30, .31, .32], [.30, .31, .32], [.12, .125, .13], [.018, .018, .02], [.018, .018, .02], [.24, .020, .018], [.022, .055, .16], [.10, .12, .14], [.33, .29, .22], [.03, .08, .06]])


def arco_triunfo(x, y, z0, giro):
    """Arc de Triomf: ladrillo rojo, friso de piedra y ocho pináculos con corona. Medidas en planta y alturas sacadas del láser."""
    M = Malla()
    cs, sn = math.cos(giro), math.sin(giro)
    ladrillo, claro, oscuro, piedra = (.37, .150, .085), (.47, .235, .140), (.25, .095, .058), (.56, .47, .37)

    def P(a, b, z):  # a = a lo ancho, b = hacia el paseo
        a, b, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float), np.asarray(z, float))
        return np.stack([x + a * cs - b * sn, y + a * sn + b * cs, z0 + z], -1)

    def caja(a, b, z, la, lb, h, col):
        M.caja(P(a, b, z + h / 2), (la, lb, h), giro, 0, col)

    luz, arranque, alto, medio, fondo = 7.25, 9.4, 18.0, 13.2, 4.4
    t = np.linspace(0, math.pi, 41)
    ca, cz = luz * np.cos(t), arranque + luz * np.sin(t)
    for s in (-1, 1):  # las dos caras: jambas y enjutas
        M.rejilla(P(np.stack([ca, ca]), s * fondo, np.stack([cz, np.full_like(cz, alto)])), 0, ladrillo)
        # dovelas de piedra y ladrillo, algo salientes
        for i in range(40):
            k = [i, i + 1]
            r0, r1 = luz, luz + 1.25
            q = np.stack([P(r * np.cos(t[k]), s * (fondo + .28), arranque + r * np.sin(t[k])) for r in (r0, r1)])
            M.rejilla(q, 0, piedra if i % 4 < 2 else oscuro)
            M.rejilla(np.stack([P(r1 * np.cos(t[k]), s * (fondo + e), arranque + r1 * np.sin(t[k])) for e in (0, .28)]), 0, oscuro)
        for d in (-1, 1):
            q = d * (luz + medio) / 2
            caja(q, s * fondo * .5, 0, medio - luz, fondo, alto, ladrillo)
            for z in (3.4, 5.6, 7.8, 10.6, 12.8, 15.0):  # hiladas claras
                caja(q, s * (fondo + .04), z, medio - luz, .16, .38, claro)
            caja(q, s * (fondo + .10), 10.98, 2.6, .3, 1.8, piedra)  # escudos
    M.rejilla(P(np.stack([ca, ca]), np.array([[-fondo - .28], [fondo + .28]]), np.stack([cz, cz])), 0, claro)  # intradós
    for d in (-1, 1):
        caja(d * (luz + medio) / 2, 0, 0, medio - luz + .5, fondo * 2 + .5, 2.1, piedra)  # zócalo
    # friso de piedra con relieves, cornisa y remate escalonado
    caja(0, 0, alto, medio * 2 + .3, fondo * 2 + .4, 2.3, piedra)
    for s in (-1, 1):
        for i in range(34):
            caja(-12.4 + i * .752, s * (fondo + .28), alto + .35, .40, .34, 1.45 + .25 * math.sin(i * 2.3), (.47, .39, .30))
    caja(0, 0, alto + 2.3, medio * 2 + 1.5, fondo * 2 + 1.5, .55, claro)
    caja(0, 0, alto + 2.85, medio * 2 + .7, fondo * 2 + .7, .45, piedra)
    for s in (-1, 1):
        caja(0, s * (fondo - .1), alto + 3.3, medio * 2, .7, 1.5, ladrillo)
        for i in range(27):
            caja(-13 + i, s * (fondo - .1), alto + 4.8, .5, .7, .55, claro)
        caja(0, s * (fondo - .1), alto + 3.3, 5.4, 1.0, 2.7, piedra)  # escudo del centro
        caja(0, s * (fondo - .1), alto + 6.0, 3.2, 1.0, .8, claro)
    for s in (-1, 1):
        caja(s * (medio - .35), 0, alto + 3.3, .7, fondo * 2, 1.5, ladrillo)
    # pináculos: fuste con hiladas, cuerpo calado y corona
    for a in (-12.5, -8.5, 8.5, 12.5):
        for s in (-1, 1):
            b = s * (fondo + .75)
            for i in range(11):
                M.torno(P(a, b, i * 2.0), [(1.02, 0), (1.02, 1.6)], 14, 0, ladrillo)
                M.torno(P(a, b, i * 2.0 + 1.6), [(1.12, 0), (1.12, .4)], 14, 0, claro)
            M.torno(P(a, b, 0), [(1.45, 0), (1.45, 2.0), (1.1, 2.4)], 14, 0, piedra)
            M.torno(P(a, b, 22), [(1.1, 0), (1.5, .35), (1.5, .75), (1.0, .95), (1.0, 2.9), (1.45, 3.25), (1.55, 4.2), (1.1, 4.6), (.75, 5.6), (.35, 6.4), (.42, 6.8), (.0, 7.9)], 14, 0, piedra)
            for i in range(8):  # puntas de la corona
                g = i * TAU / 8
                M.torno(P(a + 1.45 * math.cos(g), b + 1.45 * math.sin(g), 26.1), [(.24, 0), (.24, .5), (0, 1.15)], 6, 0, claro)
    return M.fin()
