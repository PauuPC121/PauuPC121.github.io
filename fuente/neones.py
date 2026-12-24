# Los tres neones de la pared: los símbolos de CVclick, PromptNow y Vekral con su nombre, en tubo de vidrio doblado.
# Las formas salen de los SVG de cada producto. Van en el machón de ladrillo que queda a la izquierda de la ventana.
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from taller import FIN, box, junta, mats, rad, rehace, tornillo, tube

PARED, X = .55, -2.72  # cara del ladrillo y eje de los letreros
Y = PARED - .036  # los tubos van separados de la pared: así la luz la baña
SITIOS = {"cvclick": 1.800, "promptnow": 1.260, "vekral": .720}  # altura del centro de cada símbolo
CENTROS = [[X, Y, z - .03] for z in SITIOS.values()]
COLOR = dict(blanco=((1, .94, .86), 9.0), tenue=((1, .94, .86), 3.4), verde=((.05, 1, .70), 9.0), violeta=((.26, .045, 1), 30.0), lila=((.50, .30, 1), 17.0), oro=((1, .47, .085), 11.0))
_tubos, _puntas = {}, []


def materiales():
    for n, (c, _) in COLOR.items():
        M = rehace("neon_" + n)
        M.pon("Base Color", tuple(.52 + .16 * v for v in c))  # apagado es un vidrio lechoso
        M.pon("Roughness", .14)
        M.pon("Coat Weight", .6)
        M.pon("Emission Color", c)
        M.pon("Emission Strength", 0.0)


def enciende(si):
    for n, (_, f) in COLOR.items():
        for q in mats["neon_" + n].node_tree.nodes:
            if q.type == "BSDF_PRINCIPLED":
                q.inputs["Emission Strength"].default_value = f if si else 0.0


def dobla(p, r, n=7):
    """Redondea las esquinas de un camino: el vidrio no se dobla en ángulo vivo."""
    p = [Vector(q) for q in p]
    s = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = a - b, c - b
        if u.length < 1e-6 or v.length < 1e-6 or u.angle(v) > rad(172):
            s.append(b)
            continue
        d = min(r, u.length * .49, v.length * .49)
        q0, q1 = b + u.normalized() * d, b + v.normalized() * d
        s += [q0.lerp(b, t).lerp(b.lerp(q1, t), t) for t in (i / n for i in range(n + 1))]
    return s + [p[-1]]


def trazo(pts, color, r=.0050, codo=.010, cerrado=False):
    """Un tubo: pts en (x, z) de la pared. Las puntas se doblan hacia el ladrillo y acaban en un capuchón de goma."""
    if cerrado:  # deja un hueco pequeño donde se juntan las dos puntas, a mitad del primer lado
        a, b = Vector(pts[0]), Vector(pts[1])
        m, d = (a + b) / 2, (b - a).normalized() * r * 1.5
        pts = [tuple(m + d)] + list(pts[1:]) + [pts[0]] + [tuple(m - d)]
    q = [(x, Y, z) for x, z in pts]
    f = PARED - .012
    q = [(q[0][0], f, q[0][2])] + q + [(q[-1][0], f, q[-1][2])]
    _tubos.setdefault((color, r), []).append(dobla(q, codo))
    _puntas.extend(((q[0][0], q[0][2], r), (q[-1][0], q[-1][2], r)))


def arco2(cx, cz, rx, rz, a0, a1, n=None):
    n = n or max(4, int(abs(a1 - a0) / 9))
    return [(cx + rx * math.cos(rad(a0 + (a1 - a0) * i / n)), cz + rz * math.sin(rad(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def encoge(p, d):
    """Contorno paralelo por dentro (puntos en el sentido del SVG, con la z hacia abajo)."""
    s = []
    n = len(p)
    ar = sum(p[i][0] * p[(i + 1) % n][1] - p[(i + 1) % n][0] * p[i][1] for i in range(n))
    g = 1 if ar > 0 else -1
    for i in range(n):
        a, b, c = Vector(p[i - 1]), Vector(p[i]), Vector(p[(i + 1) % n])
        u, v = (b - a).normalized(), (c - b).normalized()
        nu, nv = Vector((-u.y, u.x)) * g, Vector((-v.y, v.x)) * g
        k = (nu + nv)
        s.append(tuple(b + k * d / max(.25, k.dot(nu))))
    return s


# letras de un solo trazo: alto de la x = 1. Cada una: (ancho, [caminos])
LETRAS = {
    "C": (1.12, [arco2(.64, .71, .64, .71, 46, 314)]),
    "V": (1.06, [[(0, 1.42), (.53, 0), (1.06, 1.42)]]),
    "P": (.86, [[(0, 0), (0, 1.42), (.44, 1.42)] + arco2(.44, 1.03, .40, .39, 90, -90)[1:] + [(.12, .64)]]),
    "c": (.86, [arco2(.5, .5, .5, .5, 48, 312)]),
    "l": (.02, [[(0, 1.5), (0, 0)]]),
    "i": (.02, [[(0, 1), (0, 0)], [(0, 1.42), (0, 1.34)]]),
    "k": (.66, [[(0, 1.5), (0, 0)], [(.62, 1), (.14, .50), (.66, 0)]]),
    "r": (.52, [[(0, 0), (0, 1)], arco2(.44, .56, .36, .44, 168, 62)]),
    "o": (1.0, [arco2(.5, .5, .5, .5, 258, 258 - 340)]),
    "m": (1.36, [[(0, 0), (0, 1)], [(.12, .72)] + arco2(.40, .70, .28, .30, 150, 0) + [(.68, 0)], [(.80, .72)] + arco2(1.08, .70, .28, .30, 150, 0) + [(1.36, 0)]]),
    "n": (.74, [[(0, 0), (0, 1)], [(.12, .70)] + arco2(.41, .66, .33, .34, 150, 0) + [(.74, 0)]]),
    "p": (.98, [[(0, 1), (0, -.44)], arco2(.55, .5, .43, .5, 172, -172)]),
    "t": (.52, [[(.18, 1.40), (.18, .26)] + arco2(.44, .26, .26, .26, 180, 262)[1:], [(-.04, 1), (.50, 1)]]),
    "w": (1.24, [[(0, 1), (.32, 0), (.62, .92), (.92, 0), (1.24, 1)]]),
    "e": (.98, [[(.06, .52), (.98, .52)] + arco2(.5, .5, .48, .5, 4, 312)[1:]]),
    "a": (.98, [arco2(.43, .5, .43, .5, 8, 352), [(.98, 1), (.98, 0)]]),
}


def palabra(partes, zb, h=.056):
    """partes = [(texto, color, inclinación)], centradas en X con la línea base en zb."""
    todo = [(ch, c, inc) for t, c, inc in partes for ch in t]
    hueco = [.30 + .20 * (a in "alimn" and b in "likrmnpP") for (a, *_), (b, *_) in zip(todo, todo[1:])] + [0]  # dos palos rectos seguidos piden más aire
    an = sum(LETRAS[ch][0] for ch, _, _ in todo) + sum(hueco)
    x = X - an * h / 2
    for (ch, c, inc), g in zip(todo, hueco):
        w, cam = LETRAS[ch]
        for p in cam:
            trazo([(x + (a + b * inc) * h, zb + b * h) for a, b in p], c, .0037, .0060)
        x += (w + g) * h


def cvclick(z):
    e = .270 / 47.6
    q = lambda *p: [(X + (a - 33) * e, z - (b - 33.8) * e) for a, b in p]
    trazo(q((43, 34.5), (43, 10), (13, 10), (13, 48), (31.5, 48)), "blanco", .0052, 5 * e)
    trazo(q((19, 19), (30, 19)), "blanco", .0050)
    for y, x1 in ((26.4, 37), (32.0, 31.5), (37.6, 31.5)):
        trazo(q((19, y), (x1, y)), "tenue", .0034, .0060)
    trazo(q((35, 32), (35, 54.5), (40.6, 49), (44.6, 57.6), (49, 55.6), (45, 47.2), (52.8, 47.2)), "verde", .0052, .0075, True)
    palabra([("CV", "blanco", 0), ("click", "verde", 0)], z - .238)


def promptnow(z):
    e = .270 / 64
    q = lambda *p: [(X + (a - 32) * e, z - (b - 32) * e) for a, b in p]
    trazo(q((32, 64), (0, 64), (0, 0), (64, 0), (64, 64)), "violeta", .0056, 17 * e, True)
    trazo(q((25, 17), (17, 17), (17, 47), (25, 47)), "blanco", .0050, .0085)
    trazo(q((39, 17), (47, 17), (47, 47), (39, 47)), "blanco", .0050, .0085)
    s, P = [], [(32, 20.5), (43.5, 32), (32, 43.5), (20.5, 32)]
    for a, b in zip(P, P[1:] + P[:1]):  # estrella de cuatro puntas con los lados hundidos
        s += [tuple(Vector(a).lerp(Vector((32, 32)), t).lerp(Vector((32, 32)).lerp(Vector(b), t), t)) for t in (i / 10 for i in range(10))]
    s = s[5:] + s[:5]
    trazo(q(*s), "blanco", .0036, .0022, True)
    palabra([("Prompt", "blanco", 0), ("now", "lila", .20)], z - .238)


def vekral(z):
    e = .280 / 101.2
    B = [([(0, 0), (16.72, 16), (16.72, 55.6), (0, 39.6)], "blanco"), ([(21.12, 20.2), (37.84, 36.19), (37.84, 75.79), (21.12, 59.8)], "blanco"),
         ([(42.24, 40.4), (50.6, 48.4), (58.96, 40.4), (58.96, 80), (50.6, 88), (42.24, 80)], "oro"), ([(63.36, 36.19), (80.08, 20.2), (80.08, 59.8), (63.36, 75.79)], "oro"), ([(84.48, 16), (101.2, 0), (101.2, 39.6), (84.48, 55.6)], "oro")]
    for p, c in B:
        p = encoge(p, .0052 / e)
        k = 2 if len(p) == 4 else 3  # el hueco, abajo
        p = p[k:] + p[:k]
        trazo([(X + (a - 50.6) * e, z - (b - 44) * e) for a, b in p], c, .0044, .0080, True)
    palabra([("Vekral", "blanco", 0)], z - .222)


def monta():
    materiales()
    cvclick(SITIOS["cvclick"])
    promptnow(SITIOS["promptnow"])
    vekral(SITIOS["vekral"])
    for (c, r), caminos in _tubos.items():
        cu = bpy.data.curves.new("neon_tubo", "CURVE")
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, 5, True
        for p in caminos:
            s = cu.splines.new("POLY")
            s.points.add(len(p) - 1)
            for b, q in zip(s.points, p):
                b.co = (*q, 1)
            s.use_smooth = True
        cu.materials.append(mats["neon_" + c])
        o = bpy.data.objects.new("neon_tubo", cu)
        FIN.objects.link(o)
    bm = bmesh.new()  # capuchones y pasamuros
    for x, z, r in _puntas:
        for l, k in ((.016, 1.45), (.004, 2.3)):
            bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r * k, radius2=r * k * .92, depth=l, matrix=Matrix.Translation((x, PARED - l / 2, z)) @ Matrix.Rotation(rad(90), 4, "X"))
    junta("neon_goma", bm, "goma", 40)
    # cable de uno a otro, grapado, hasta el transformador que queda detrás de la planta
    xc = X + .325
    for z in SITIOS.values():
        tube("neon_cable", [(xc, PARED - .004, z - .16), (xc - .035, PARED - .004, z - .145), (X + .150, PARED - .004, z - .148)], .0028, "goma", seg=12)
    tube("neon_cable", [(xc, PARED - .004, max(SITIOS.values()) - .160), (xc + .001, PARED - .004, .9), (xc, PARED - .004, .2), (xc, PARED - .004, -.40)], .0032, "goma", seg=12)
    for z in (1.42, .88, .32, -.05):
        box("neon_grapa", (.016, .006, .007), (xc, PARED - .003, z), "cromo", bev=.001)
        tornillo((xc + .0055, PARED - .0062, z), .0018, (rad(90), 0, 0))
    box("neon_trafo", (.17, .055, .10), (xc - .02, PARED - .028, -.44), "metal", bev=.005, seg=3)
    print("NEONES %d tubos, %d puntas" % (sum(map(len, _tubos.values())), len(_puntas)))
