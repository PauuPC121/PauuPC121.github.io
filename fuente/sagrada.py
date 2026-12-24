# La Sagrada Família, modelada sobre la planta y los perfiles medidos por el ICGC, con el remate de 2026 (172,5 m).
# Ejes propios: x = lado de la Pasión, y = hacia la fachada de la Gloria, z = altura sobre la calle. Lo usa barcelona.py.
import math

import numpy as np

TAU = 2 * math.pi
rng = np.random.default_rng(33)
PIEDRA, OSCURA, HUECO, BLANCO, MOSAICO, LUZ = range(6)  # materiales, en este orden
CX, CY, MY = 3.2, 2.5, -22.0  # crucero y torre de María


class Malla:
    """Acumula cuadriláteros sueltos con material y color."""

    def __init__(s):
        s.v, s.m, s.c = [], [], []

    def quads(s, q, mat=PIEDRA, col=(1, 1, 1)):
        q = np.asarray(q, np.float32).reshape(-1, 4, 3)
        s.v.append(q)
        s.m.append(np.broadcast_to(np.asarray(mat, np.int32), (len(q),)).copy())
        s.c.append(np.broadcast_to(np.asarray(col, np.float32), (len(q), 3)).copy())

    def rejilla(s, p, mat=PIEDRA, col=(1, 1, 1)):
        """p: puntos (filas, columnas, 3) de una superficie continua."""
        q = np.stack([p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]], 2).reshape(-1, 4, 3)
        s.quads(q, np.asarray(mat).ravel() if np.ndim(mat) else mat, np.asarray(col).reshape(-1, 3) if np.ndim(col) > 1 else col)

    def caja(s, c, t, giro=0.0, mat=PIEDRA, col=(1, 1, 1)):
        x, y, z = (np.array([-1, 1]) * k / 2 for k in t)
        P = np.array([[a, b, d] for d in z for b in y for a in x])
        cs, sn = math.cos(giro), math.sin(giro)
        P = np.column_stack([P[:, 0] * cs - P[:, 1] * sn, P[:, 0] * sn + P[:, 1] * cs, P[:, 2]]) + c
        s.quads(P[np.array([[0, 1, 5, 4], [1, 3, 7, 5], [3, 2, 6, 7], [2, 0, 4, 6], [4, 5, 7, 6], [1, 0, 2, 3]])], mat, col)

    def torno(s, c, perfil, n=20, mat=PIEDRA, col=(1, 1, 1), lados=0.0):
        r, z = np.array(perfil, float).T
        t = np.linspace(0, TAU, n + 1)
        rr = r[:, None] * (1 + lados * np.cos(t * 4))[None]
        s.rejilla(np.stack([c[0] + rr * np.cos(t), c[1] + rr * np.sin(t), np.broadcast_to(c[2] + z[:, None], rr.shape)], -1), mat, col)

    def fin(s):
        return np.concatenate(s.v), np.concatenate(s.m), np.concatenate(s.c)


def curva(tabla, z):
    a = np.array(tabla, float)
    # interpolación suave entre las medidas
    from numpy import interp
    f = interp(z, a[:, 0], a[:, 1])
    k = np.array([1, 4, 6, 4, 1]) / 16
    return np.convolve(np.pad(f, 2, mode="edge"), k, "valid")


def diente(x):
    return x - np.floor(x)


def campanario(M, x, y, tabla, alto, tono, fase=0.0, nac=False):
    """Torre de apóstol: nervios verticales y persianas de piedra entre ellos."""
    n, zs = 12, np.arange(18, alto - 13, .34)
    t = np.linspace(0, TAU, n * 9 + 1)
    r = curva(tabla, zs)
    T, Z = np.meshgrid(t, zs)
    u = diente(T / TAU * n + fase)
    nervio = np.abs(u - .5) > .27
    # tramos: huecos altos separados por anillos macizos, como en la obra
    tramo = diente((Z - 21) / 9.6)
    abierto = ~nervio & (tramo > .10) & (tramo < .93) & (Z > 27) & (Z < alto - 24)
    lama = diente((Z + (np.floor(T / TAU * n + fase) % 2) * .7) / 1.36)
    d = np.where(nervio, .10, -.16)
    d = np.where(abierto, -.25 - .55 * (1 - lama), d)
    d += np.where(~nervio & (tramo <= .10), .16, 0)
    alta = Z > alto - 24  # remate calado
    d = np.where(alta & ~nervio, -.12 - .25 * (diente(Z / 1.9) > .45), d)
    R = np.maximum(r[:, None] + d * np.clip(r[:, None] / 3.4, .3, 1), .2)
    P = np.stack([x + R * np.cos(T), y + R * np.sin(T), Z], -1)
    q = lambda a: a[:-1, :-1]
    mat = np.where(q(abierto) & (q(lama) < .42), HUECO, PIEDRA)
    mat = np.where(q(alta) & ~q(nervio) & (diente(q(Z) / 1.9) > .55) & (q(Z) < alto - 15), HUECO, mat)
    var = 1 + .10 * (rng.random((len(zs) // 6 + 2, n * 3 + 1)) - .5)
    v = var[(np.arange(len(zs) - 1) // 6)[:, None], (np.arange(len(t) - 1) // 3)[None]]
    M.rejilla(P, mat, np.asarray(tono)[None, None] * v[..., None])
    # pináculo de mosaico: tallo, mitra con cruz y bolas
    z0 = alto - 13.2
    r0 = float(r[-1])
    M.torno((x, y, z0), [(r0, 0), (r0 * .82, 1.6), (r0 * .95, 2.2), (r0 * .62, 3.4), (.62, 6.2), (.5, 8.4)], 16, MOSAICO, (.82, .60, .30), .06)
    a = math.atan2(MY - y, CX - x) if False else 0.0
    for k in range(-3, 4):
        w = 2.05 * math.cos(k / 3 * 1.05)
        M.caja((x, y, z0 + 10.6 + k * .62), (2 * w, .62, .64), a, MOSAICO, (.86, .30, .16) if k % 2 else (.90, .74, .34))
    M.caja((x, y, z0 + 10.6), (.7, .70, 4.3), a, BLANCO, (.95, .93, .86))
    M.caja((x, y, z0 + 10.6), (4.2, .70, .7), a, BLANCO, (.95, .93, .86))
    for sx in (-1, 1):
        for sz in (-1, 1):
            esfera(M, (x + sx * 1.95, y, z0 + 10.6 + sz * 1.75), .52, BLANCO, (.97, .96, .92))


def esfera(M, c, r, mat=BLANCO, col=(1, 1, 1), e=(1, 1, 1), n=10):
    a = np.linspace(-math.pi / 2, math.pi / 2, n // 2 + 2)
    t = np.linspace(0, TAU, n + 1)
    M.rejilla(np.stack([c[0] + r * e[0] * np.cos(a)[:, None] * np.cos(t), c[1] + r * e[1] * np.cos(a)[:, None] * np.sin(t), np.broadcast_to(c[2] + r * e[2] * np.sin(a)[:, None], (len(a), len(t)))], -1), mat, col)


def cimborrio(M, x, y, tabla, z0, z1, n, tono, paso=4.4, ancho=.30, fondo=.55, fase=0.0, tono2=None, giro=0.0):
    """Torre central: paños cóncavos entre aristas y ventanas triangulares en filas alternas."""
    zs = np.arange(z0, z1, .36)
    t = np.linspace(0, TAU, n * 14 + 1)
    r = curva(tabla, zs)
    T, Z = np.meshgrid(t, zs)
    g = T / TAU * n + giro
    u = np.abs(diente(g) - .5) * 2  # 0 en el centro del paño, 1 en la arista
    fila = np.floor((Z - z0) / paso)
    h = diente((Z - z0) / paso)
    par = (np.floor(g) + fila) % 2
    # triángulos: base ancha que se cierra hacia arriba o hacia abajo según la fila
    k = np.where(par > .5, 1 - h, h)
    hueco = (u < ancho * 1.5 * np.clip(k * 1.25 - .12, 0, 1)) & (h > .12) & (h < .90) & (Z > z0 + 3)
    R = r[:, None] * (1 - .055 * (1 - u ** 2)) + np.where(u > .90, .30, 0) - np.where(hueco, fondo, 0) + np.where((h < .10), .10, 0)
    P = np.stack([x + R * np.cos(T), y + R * np.sin(T), Z], -1)
    q = lambda a: a[:-1, :-1]
    var = 1 + .12 * (rng.random((len(zs) // 5 + 2, n * 5 + 2)) - .5)
    v = var[(np.arange(len(zs) - 1) // 5)[:, None], (np.arange(len(t) - 1) // 3)[None]]
    c = np.asarray(tono)[None, None] * v[..., None]
    if tono2 is not None:
        f = np.clip((q(Z) - (z1 - 26)) / 18, 0, 1)[..., None]
        c = c * (1 - f) + np.asarray(tono2) * f * v[..., None]
    M.rejilla(P, np.where(q(hueco), HUECO, PIEDRA), c)
    return float(r[-1])


def pinaculo(M, x, y, z0, alto, r, tono, fruta):
    M.torno((x, y, z0), [(r, 0), (r * .92, alto * .30), (r * .98, alto * .33), (r * .62, alto * .62), (r * .34, alto * .84), (r * .30, alto * .86)], 10, PIEDRA, tono, .10)
    esfera(M, (x, y, z0 + alto * .93), r * .62, MOSAICO, fruta, (1, 1, 1.25), 8)


def ventanal(M, p, giro, an, al, tono):
    """Paño con dos lancetas y rosetón bajo un gablete. p = centro de la base; la cara mira hacia fuera."""
    n = np.array([math.cos(giro), math.sin(giro)])
    u = np.array([-n[1], n[0]])
    P = lambda a, b, c: np.concatenate([np.asarray(p[:2]) + u * a + n * c, [p[2] + b]])
    for a in (-an * .23, an * .23):
        for k in range(6):
            y0, y1 = al * (.06 + .085 * k), al * (.06 + .085 * (k + 1)) - .28
            M.quads([[P(a - an * .15, y0, .06), P(a + an * .15, y0, .06), P(a + an * .15, y1, .06), P(a - an * .15, y1, .06)]], HUECO)
        t = np.linspace(0, math.pi, 7)
        for i in range(6):
            M.quads([[P(a, al * .57, .06), P(a + an * .15 * math.cos(t[i]), al * .57 + an * .30 * math.sin(t[i]), .06), P(a + an * .15 * math.cos(t[i + 1]), al * .57 + an * .30 * math.sin(t[i + 1]), .06), P(a, al * .57, .06)]], HUECO)
    t = np.linspace(0, TAU, 13)
    for i in range(12):
        M.quads([[P(0, al * .80, .07), P(an * .20 * math.cos(t[i]), al * .80 + an * .20 * math.sin(t[i]), .07), P(an * .20 * math.cos(t[i + 1]), al * .80 + an * .20 * math.sin(t[i + 1]), .07), P(0, al * .80, .07)]], HUECO)
    # gablete calado
    for a0, a1 in ((-.5, 0), (.5, 0)):
        A, B = P(an * a0, al * .92, .55), P(an * a1, al * 1.42, .55)
        d = np.array([0, 0, .8])
        f = np.append(n * .7, 0)
        M.quads([[A, B, B + d, A + d], [A - f, B - f, B - f + d, A - f + d], [A + d, B + d, B + d - f, A + d - f]], PIEDRA, tono)
    M.quads([[P(-an * .46, al * .93, .1), P(an * .46, al * .93, .1), P(0, al * 1.38, .1), P(0, al * 1.38, .1)]], PIEDRA, np.asarray(tono) * .8)
    for a in (-.5, .5):
        c = P(an * a, 0, .3)
        M.torno(c, [(.55, 0), (.5, al * .95), (.62, al * .98), (.40, al * 1.2), (.12, al * 1.5)], 8, PIEDRA, tono, .1)


def construir():
    M = Malla()
    arena, gris, clara, vieja = (.46, .335, .215), (.44, .355, .265), (.52, .41, .29), (.315, .225, .150)  # piedra tostada; los campanarios viejos, más oscuros
    # torres de los apóstoles, con el radio medido a cada altura
    PAS = [(18, 5.5), (45, 5.25), (63, 5.2), (69, 5.05), (75, 4.8), (81, 4.3), (87, 3.7), (93, 3.0), (99, 2.4), (105, 1.95), (112, 1.6)]
    NAC = [(18, 5.0), (39, 4.8), (57, 4.6), (69, 4.25), (75, 3.9), (81, 3.3), (87, 2.7), (93, 2.2), (99, 1.8), (105, 1.55), (112, 1.4)]
    baja = lambda T, k: [(z if z < 50 else 50 + (z - 50) * k, r) for z, r in T]
    for y, h in ((-4.4, 116.5), (10.6, 116.5), (-11.1, 106.5), (17.8, 106.5)):
        campanario(M, 39.0, y, PAS if h > 110 else baja(PAS, .85), h, clara, .5 * (y > 0))
    for y, h in ((-4.6, 111.4), (10.6, 111.4), (-11.2, 103.2), (17.9, 103.2)):
        campanario(M, -30.4, y, NAC if h > 110 else baja(NAC, .87), h, vieja, .5 * (y > 0), True)

    # Jesús: hasta 142 m de torre, después el nudo y la cruz de cuatro brazos
    J = [(40, 11.4), (60, 10.6), (75, 9.9), (90, 9.1), (105, 8.1), (120, 6.9), (132, 5.7), (142, 4.5), (150, 3.6)]
    r = cimborrio(M, CX, CY, J, 40, 149, 12, arena, 5.2, .34, .7, tono2=(.60, .53, .43))
    M.torno((CX, CY, 149), [(r, 0), (r * 1.12, .8), (r * .9, 2.0), (2.5, 4.2), (2.3, 6.5)], 24, BLANCO, (.88, .88, .86), .05)
    for g in range(2):
        cruz(M, CX, CY, 155.5, 17.0, 13.5, g * math.pi / 2)
    # María: 138 m con la estrella de doce puntas
    V = [(28, 14.0), (45, 11.4), (57, 9.9), (69, 8.6), (81, 7.0), (93, 5.3), (105, 3.8), (117, 2.4), (126, 1.45), (131, 1.0)]
    cimborrio(M, CX, MY, V, 28, 130.4, 12, clara, 4.6, .30, .5, tono2=(.50, .53, .57), giro=.5)
    estrella(M, CX, MY, 134.2, 3.8)
    # evangelistas: 135 m, coronados por figuras blancas con alas
    E = [(34, 6.4), (51, 5.9), (69, 5.35), (87, 4.7), (102, 3.8), (113, 2.7), (121, 1.8)]
    for x, y in ((-9.1, -8.4), (14.4, -8.4), (-9.1, 14.0), (14.4, 14.0)):
        r = cimborrio(M, x, y, E, 34, 121, 8, arena, 4.0, .34, .5, tono2=(.56, .49, .39), giro=.25)
        M.torno((x, y, 121), [(r, 0), (r * 1.25, .7), (1.1, 1.8), (1.0, 4.2)], 14, BLANCO, (.9, .9, .88))
        esfera(M, (x, y, 127.6), 1.9, BLANCO, (.95, .95, .93), (1, 1, 1.25))
        esfera(M, (x, y, 131.4), 1.1, BLANCO, (.95, .95, .93))
        d = np.array([x - CX, y - CY]) / math.hypot(x - CX, y - CY)
        for s in (-1, 1):
            u = np.array([-d[1], d[0]]) * s
            for k in range(5):
                a, b = np.array([x, y]) + u * (1.2 + .75 * k), np.array([x, y]) + u * (1.95 + .75 * k)
                z0, z1 = 125.6 + k * .9, 131.2 + k * .75 - .12 * k * k
                M.quads([[(*a, z0), (*b, z0 + .9), (*b, z1), (*a, z1)]], BLANCO, (.95, .95, .93))

    # cuerpo: naves, crucero y ábside con las alturas medidas
    M.caja((2.5, 38, 17), (47, 40, 34), 0, PIEDRA, gris)
    M.caja((2.5, 36, 45), (17.6, 45, 24), 0, PIEDRA, gris)
    M.caja((3.5, 3, 29), (62, 26, 58), 0, PIEDRA, gris)
    for k in range(6):  # cubiertas piramidales de la nave
        M.torno((2.5, 22 + k * 6.4, 57), [(7.6, 0), (4.4, 4.5), (1.3, 9.2), (.3, 10.5)], 8, PIEDRA, clara)
    for x in (-22, -14, 20.5, 28.5):
        M.torno((x, 3, 58), [(6.4, 0), (3.2, 5), (.9, 9), (.2, 10)], 8, PIEDRA, clara)
    for s in (-1, 1):  # ventanales altos y bajos de las naves
        for k in range(5):
            y = 22 + k * 8
            ventanal(M, (2.5 + s * 23.6, y, 9), 0 if s > 0 else math.pi, 6.2, 17, gris)
            ventanal(M, (2.5 + s * 8.9, y, 35), 0 if s > 0 else math.pi, 6.0, 15, clara)
            pinaculo(M, 2.5 + s * 23.4, y + 4, 33, 13, 1.25, gris, [(.75, .30, .14), (.80, .62, .18), (.36, .50, .20), (.62, .16, .20)][k % 4])
    for x in (-24.5, -18.5, 23.5, 30.5):  # brazos del crucero: ventanales en dos pisos, pináculos y cornisa
        for cara, y in ((-math.pi / 2, -10.05), (math.pi / 2, 16.05)):
            ventanal(M, (x, y, 33), cara, 4.8, 15.5, clara)
            ventanal(M, (x, y, 9), cara, 4.8, 15.5, gris)
            pinaculo(M, x + 3.1, y, 56, 9.5, .9, clara, (.80, .62, .18))
    for z in (28.5, 57.6):
        M.caja((3.5, 3, z), (62.8, 26.8, .7), 0, PIEDRA, clara)
    # ábside: girola baja, tambor alto y siete capillas
    M.torno((CX, MY, 0), [(19.4, 0), (19.4, 28), (18.2, 29.2), (15.2, 33)], 42, PIEDRA, vieja)
    M.torno((CX, MY, 28), [(14.6, 0), (14.4, 19), (13.0, 21.5), (11.0, 25)], 36, PIEDRA, gris)
    M.caja((CX, MY + 13, 16), (38.8, 26, 32), 0, PIEDRA, vieja)
    M.caja((CX, MY + 13, 38), (28.8, 24, 20), 0, PIEDRA, gris)
    frutas = [(.72, .28, .12), (.78, .60, .16), (.34, .46, .18), (.60, .18, .20), (.80, .76, .60)]
    for k in range(9):
        a = math.radians(180 + 180 / 8 * k)
        c, s = math.cos(a), math.sin(a)
        ventanal(M, (CX + c * 19.5, MY + s * 19.5, 6), a, 6.0, 18, vieja)
        ventanal(M, (CX + c * 14.7, MY + s * 14.7, 31), a, 4.3, 12.5, clara)
        b = a + math.radians(180 / 16)
        if k < 8:
            M.torno((CX + math.cos(b) * 20.6, MY + math.sin(b) * 20.6, 0), [(1.5, 0), (1.3, 27), (1.55, 28), (1.0, 34), (.55, 40), (.5, 40.5)], 10, PIEDRA, vieja, .12)
            esfera(M, (CX + math.cos(b) * 20.6, MY + math.sin(b) * 20.6, 42), .95, MOSAICO, frutas[k % 5], (1, 1, 1.35), 8)
            pinaculo(M, CX + math.cos(b) * 15.0, MY + math.sin(b) * 15.0, 46, 9, .85, clara, frutas[(k + 2) % 5])
    # fachada de la Pasión: pórtico inclinado, columnata de huesos y frontón
    for y in np.linspace(-9, 15.5, 6):
        q = []
        for k in range(9):
            f = k / 8
            q.append((51 - 9 * f, y + (3.2 - y) * .18 * f, 27 * f, 1.15 - .45 * f + .5 * abs(f - .5) ** 2))
        for a, b in zip(q[:-1], q[1:]):
            t = np.linspace(0, TAU, 9)
            M.rejilla(np.stack([np.stack([c[0] + c[3] * np.cos(t), c[1] + c[3] * np.sin(t), np.full(9, c[2])], -1) for c in (a, b)]), PIEDRA, clara)
    M.quads([[(43, -13, 27), (43, 20, 27), (52.5, 17, 25.5), (52.5, -10, 25.5)], [(52.5, -10, 25.5), (52.5, 17, 25.5), (52.5, 17, 27.8), (52.5, -10, 27.8)], [(43, -13, 34), (52.5, -10, 27.8), (52.5, 17, 27.8), (43, 20, 34)]], PIEDRA, clara)
    for k in range(18):
        y = -11.5 + k * 1.74
        h = 33 + 19 * (1 - abs(y - 3.2) / 16.5)
        M.torno((44.6, y, 30), [(.62, 0), (.30, (h - 30) * .35), (.30, (h - 30) * .65), (.66, h - 30)], 7, PIEDRA, clara)
    M.quads([[(43.6, -13.2, 33), (45.8, -13.2, 33), (45.8, 3.2, 53), (43.6, 3.2, 53)], [(45.8, 19.6, 33), (43.6, 19.6, 33), (43.6, 3.2, 53), (45.8, 3.2, 53)], [(45.8, -13.2, 33), (45.8, -13.2, 34.6), (45.8, 3.2, 54.8), (45.8, 3.2, 53)], [(45.8, 3.2, 53), (45.8, 3.2, 54.8), (45.8, 19.6, 34.6), (45.8, 19.6, 33)]], PIEDRA, clara)
    M.caja((44.8, 3.2, 57.5), (.7, .7, 7.5), 0, BLANCO, (.9, .88, .82))
    M.caja((44.8, 3.2, 58.8), (.7, 4.4, .7), 0, BLANCO, (.9, .88, .82))
    # fachada del Nacimiento: tres pórticos cubiertos de relieve
    for y, w, h in ((3.2, 7.0, 46), (-8.6, 4.8, 34), (15.0, 4.8, 34)):
        t, z = np.meshgrid(np.linspace(-1, 1, 40), np.linspace(0, 1, 90))
        anc = w * np.clip(1.08 - z, 0, 1) ** .55
        rel = 1.6 * np.abs(np.sin(t * 9 + z * 31)) * np.abs(np.sin(z * 47 + t * 5)) + 1.1 * rng.random(t.shape)
        M.rejilla(np.stack([-36.5 - 3.4 * (1 - t * t) * (1 - z) - rel, y + t * anc, z * h], -1)[:, ::-1], PIEDRA, vieja)
    M.torno((-37.4, 3.2, 44), [(2.4, 0), (2.1, 6), (1.2, 11), (.3, 15)], 12, MOSAICO, (.16, .30, .16))
    # sacristía y dependencias bajas
    M.torno((33, -42, 0), [(8.6, 0), (8.4, 14), (7.4, 22), (4.6, 31), (1.5, 37), (.4, 40)], 12, PIEDRA, clara, .02)
    M.caja((38.5, -33, 9.5), (7, 26, 19), 0, PIEDRA, clara)
    M.caja((-37, -20, 9), (7, 18, 18), 0, PIEDRA, gris)
    M.caja((38, 34, 8), (8, 26, 16), 0, PIEDRA, gris)
    M.caja((-37, 32, 8), (7, 22, 16), 0, PIEDRA, gris)
    return M.fin()


def cruz(M, x, y, z0, alto, ancho, giro):
    """Cruz de cuatro brazos: caras que se abren hacia las puntas y ventanas en rejilla."""
    c, s = math.cos(giro), math.sin(giro)
    zc = z0 + alto * .56
    for d, l in ((0, ancho / 2), (math.pi, ancho / 2), (math.pi / 2, alto * .44), (-math.pi / 2, alto * .56)):
        n = 8
        for k in range(n):
            f0, f1 = k / n, (k + 1) / n
            g = lambda f: 1.25 + 1.0 * f * f
            for lado in (-1, 1):
                q = []
                for f, w in ((f0, -1), (f1, -1), (f1, 1), (f0, 1)):
                    a, b = f * l, w * g(f)
                    u, v = a * math.cos(d) - b * math.sin(d), a * math.sin(d) + b * math.cos(d)
                    q.append((x + u * c - lado * g(f) * s * .8, y + u * s + lado * g(f) * c * .8, zc + v))
                q = np.array(q)
                M.quads([q], BLANCO, (.93, .94, .95))
                m = q.mean(0)
                if 0 < k < n - 1:
                    e = np.array([-s, c, 0]) * lado * .05
                    M.quads([m + (q - m) * .52 + e], LUZ, (1, 1, 1))
            for w in (-1, 1):
                q = []
                for f, lado in ((f0, -1), (f1, -1), (f1, 1), (f0, 1)):
                    a, b = f * l, w * g(f)
                    u, v = a * math.cos(d) - b * math.sin(d), a * math.sin(d) + b * math.cos(d)
                    q.append((x + u * c - lado * g(f) * s * .8, y + u * s + lado * g(f) * c * .8, zc + v))
                M.quads([q], BLANCO, (.93, .94, .95))
        f = 1.0
        g1 = 2.25
        q = []
        for w, lado in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            u, v = l * math.cos(d) - w * g1 * math.sin(d), l * math.sin(d) + w * g1 * math.cos(d)
            q.append((x + u * c - lado * g1 * s * .8, y + u * s + lado * g1 * c * .8, zc + v))
        M.quads([q], BLANCO, (.93, .94, .95))


def estrella(M, x, y, z, R):
    """Estrella de doce puntas (dodecaedro estrellado), de vidrio y acero."""
    f = (1 + 5 ** .5) / 2
    V = np.array([(0, s1, s2 * f) for s1 in (-1, 1) for s2 in (-1, 1)] + [(s1, s2 * f, 0) for s1 in (-1, 1) for s2 in (-1, 1)] + [(s2 * f, 0, s1) for s1 in (-1, 1) for s2 in (-1, 1)], float)
    V /= np.linalg.norm(V[0])
    for v in V:
        a = np.cross(v, (0, 0, 1) if abs(v[2]) < .9 else (1, 0, 0))
        a /= np.linalg.norm(a)
        b = np.cross(v, a)
        an = [v * R * .36 + (a * math.cos(t) + b * math.sin(t)) * R * .27 for t in np.linspace(0, TAU, 6)]
        for p, q in zip(an[:-1], an[1:]):
            M.quads([np.array([p, q, v * R, v * R]) + (x, y, z)], LUZ, (.9, .95, 1))
