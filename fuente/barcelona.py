# La Barcelona real en Blender: fachadas con huecos de verdad, tejados medidos, árboles, Sagrada Família y luz.
# Datos: ICGC (LiDAR Territorial, CC BY 4.0) y Dirección General del Catastro, preparados con lidar.py y planos.py.
# Uso:  blender -b --factory-startup -P fuente/barcelona.py -- <carpeta_datos> <salida> <luz> [ancho] [muestras] [campo_grados | lon0,lon1,lat0,lat1] [giro] [alto/ancho] [cabeceo]
# Con cuatro ángulos separados por comas la imagen es una panorámica equirectangular (lo que usa la web).
# Luz: «dia» y «noche» son vistas completas de prueba. Para la web se saca cada luz por separado y en blanco, y allí se colorea y se suma:
#   cielo (bóveda uniforme; lleva también la distancia), sol:azimut,altura, calle (farolas y focos), ventanas, azar (cuándo se enciende cada ventana),
#   mascaras (rojo = cielo, verde = mar, azul = calzada). El mar lo dibuja la web, así que en las capas sale negro.
# Deja <salida>.exr con la imagen lineal y la distancia; la niebla y el revelado se hacen después (revelar.py).
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lidar
import piezas
import sagrada
from nodos import Mat, grafica

A = sys.argv[sys.argv.index("--") + 1:]
D, SALIDA, MODO = A[0], A[1], A[2]
num = lambda i, d: type(d)(A[i]) if len(A) > i else d
ANCHO, SPP, GIRO, RAZON, CABECEO = num(3, 1920), num(4, 96), num(6, 0.0), num(7, .5625), num(8, -4.0)
CAMPO = [float(x) for x in A[5].split(",")] if len(A) > 5 else [62.0]
PANO = len(CAMPO) == 4
if PANO:
    GIRO, CABECEO, RAZON = 0.0, 0.0, (CAMPO[3] - CAMPO[2]) / (CAMPO[1] - CAMPO[0])
CAPA = MODO not in ("dia", "noche")
CALLE, VENTANAS, AZAR = MODO in ("noche", "calle"), MODO in ("noche", "ventanas"), MODO == "azar"
NOCHE = MODO == "noche"
T0 = time.time()
rng = np.random.default_rng(11)
rad = math.radians
Mat.carpeta = os.path.join(D, "materiales")


def paso(*a):
    print("CIUDAD %6.1fs" % (time.time() - T0), *a, flush=True)


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
scene = bpy.context.scene
col = scene.collection
C = np.load(os.path.join(D, "mapas", "ciudad.npz"))
OJO, SF = float(C["ojo"]), C["sf"]
MIR, GIRO_M = np.array(lidar.MIRADOR), lidar.RUMBO_MIRADOR - lidar.RUMBO  # el ojo no está en el origen de los datos
AZ = float(C["az"])
E0N0, ORI, (NY, NX) = C["este_norte"], C["origen"], C["forma"]
F, R_ = np.array([math.sin(AZ), math.cos(AZ)]), np.array([math.cos(AZ), -math.sin(AZ)])


def uv_mapa(x, y):
    e, n = E0N0[0] + x * R_[0] + y * F[0], E0N0[1] + x * R_[1] + y * F[1]
    return np.stack([(e - ORI[0]) / (NX * .5), (n - ORI[1]) / (NY * .5)], -1)


# ---------------------------------------------------------------- mallas y materiales
def malla(nombre, q, mats, mat=None, col_=None, uv=None, extra=None, suave=False):
    """q: (n, lados, 3). Un material por cara, color por cara y coordenadas por esquina."""
    q = np.asarray(q, np.float32)
    n, k = q.shape[:2]
    m = bpy.data.meshes.new(nombre)
    m.vertices.add(n * k)
    m.vertices.foreach_set("co", q.ravel())
    m.loops.add(n * k)
    m.loops.foreach_set("vertex_index", np.arange(n * k, dtype=np.int32))
    m.polygons.add(n)
    m.polygons.foreach_set("loop_start", np.arange(0, n * k, k, dtype=np.int32))
    if mat is not None:
        m.polygons.foreach_set("material_index", np.asarray(mat, np.int32))
    if col_ is not None:
        a = m.attributes.new("tono", "FLOAT_COLOR", "FACE")
        a.data.foreach_set("color", np.column_stack([np.broadcast_to(np.asarray(col_, np.float32), (n, 3)), np.ones(n, np.float32)]).astype(np.float32).ravel())
    if uv is not None:
        m.uv_layers.new(name="uv").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    for c, v in (extra or {}).items():
        m.attributes.new(c, "FLOAT", "FACE").data.foreach_set("value", np.asarray(v, np.float32))
    for t in mats:
        m.materials.append(t)
    m.update(calc_edges=True)
    o = bpy.data.objects.new(nombre, m)
    col.objects.link(o)
    return o


def uvn(M, e=1.0):
    u = M.n("UVMap", uv_map="uv").outputs[0]
    return M.n("Mapping", {"Vector": u, "Scale": (e, e, e)}).outputs[0]


def simple(nombre, c=None, rug=.7, metal=0.0, tono=False, esp=.5):
    M = Mat(nombre)
    M.pon(M.b.inputs["Base Color"], M.attr("tono") if tono else (*c, 1))
    M.b.inputs["Roughness"].default_value = rug
    M.b.inputs["Metallic"].default_value = metal
    M.b.inputs["Specular IOR Level"].default_value = esp
    return M


def mat_muro():
    M = Mat("muro")
    uv = M.n("UVMap", uv_map="uv").outputs[0]
    # manchas grandes, chorretones verticales y suciedad fina sobre el color de cada finca
    gr = M.n("TexNoise", {"Vector": M.n("Mapping", {"Vector": uv, "Scale": (.12, .12, 1)}).outputs[0], "Detail": 6.0, "Roughness": .62}).outputs[0]
    ch = M.n("TexNoise", {"Vector": M.n("Mapping", {"Vector": uv, "Scale": (1.7, .10, 1)}).outputs[0], "Detail": 4.0}).outputs[0]
    f = M.cuenta("MULTIPLY", M.cuenta("MULTIPLY_ADD", gr, .55, .72), M.cuenta("MULTIPLY_ADD", ch, .50, .75))
    c = M.mezcla(M.attr("tono"), M.n("CombineColor", {0: f, 1: M.cuenta("POWER", f, 1.05), 2: M.cuenta("POWER", f, 1.12)}).outputs[0], 1.0, "MULTIPLY")
    M.pbr("painted_plaster_wall", M.n("Mapping", {"Vector": uv, "Scale": (.4, .4, 1)}).outputs[0], c, .55)
    return M.m


def mat_ladrillo():
    M = Mat("ladrillo")
    M.pbr("red_bricks_02", uvn(M, .40), M.attr("tono"), .9)
    return M.m


def mat_vidrio():
    """Cristal con el interior oscuro; de noche, cada hueco encendido tiene su propia luz y cortinas."""
    M = Mat("vidrio")
    az = M.attr("azar", True)
    M.b.inputs["Roughness"].default_value = .04
    M.b.inputs["Specular IOR Level"].default_value = .9
    uv = M.n("UVMap", uv_map="uv").outputs[0]
    u = M.n("SeparateXYZ", {0: uv})
    # cortina clara en una parte de las ventanas
    vis = M.cuenta("GREATER_THAN", M.cuenta("FRACT", M.cuenta("MULTIPLY", az, 17.3)), .52)
    pl = M.cuenta("MULTIPLY_ADD", M.cuenta("SINE", M.cuenta("MULTIPLY", u.outputs[0], 60.0)), .10, .42)
    M.pon(M.b.inputs["Base Color"], M.mezcla((.016, .019, .022), M.n("CombineColor", {0: pl, 1: pl, 2: M.cuenta("MULTIPLY", pl, .93)}).outputs[0], M.cuenta("MULTIPLY", vis, .75)))
    # marco y parteluz
    if AZAR:  # un número por ventana: la web la enciende cuando la hora pasa de ese valor
        M.pon(M.b.inputs["Base Color"], (0, 0, 0, 1))
        M.b.inputs["Specular IOR Level"].default_value = 0
        M.pon(M.b.inputs["Emission Color"], (1, 1, 1, 1))
        M.pon(M.b.inputs["Emission Strength"], M.cuenta("MULTIPLY_ADD", M.cuenta("FRACT", M.cuenta("MULTIPLY", az, 53.7)), .94, .04))
    if VENTANAS:
        luz = M.attr("luz", True)
        k = M.n("Blackbody", {0: M.cuenta("MULTIPLY_ADD", M.cuenta("FRACT", M.cuenta("MULTIPLY", az, 91.7)), 2600.0, 2500.0)}).outputs[0]
        v = M.cuenta("MULTIPLY_ADD", u.outputs[1], .7, .45)
        v = M.cuenta("MULTIPLY", v, M.n("TexNoise", {"Vector": M.n("Mapping", {"Vector": uv, "Scale": (3.1, 2.3, 1), "Location": (0, 0, 0)}).outputs[0], "Detail": 2.0}).outputs[0])
        M.pon(M.b.inputs["Emission Color"], k)
        M.pon(M.b.inputs["Emission Strength"], M.cuenta("MULTIPLY", luz, v))
    return M.m


def mat_lamas():
    M = Mat("persiana")
    u = M.n("SeparateXYZ", {0: M.n("UVMap", uv_map="uv").outputs[0]})
    s = M.cuenta("FRACT", M.cuenta("MULTIPLY", u.outputs[1], 18.0))
    M.pon(M.b.inputs["Base Color"], M.mezcla(M.attr("tono"), (.02, .02, .02), M.cuenta("MULTIPLY", M.cuenta("LESS_THAN", s, .16), .6)))
    M.b.inputs["Roughness"].default_value = .55
    return M.m


def mat_tejado():
    """Color medido por el avión sobre baldosa real."""
    M = Mat("tejado")
    p = M.n("Attribute", attribute_name="mapa").outputs["Vector"]
    c = M.img(os.path.join(D, "mapas", "color_techo.png"), p, ext="EXTEND")
    c = M.n("HueSaturation", {"Saturation": 1.18, "Value": .92, "Color": c}).outputs[0]
    # la baldosa roja que los datos dejan apagada
    c = M.mezcla(c, M.attr("tono"), .38)
    g = M.n("NewGeometry").outputs["Position"]
    gr = M.n("TexNoise", {"Vector": M.n("Mapping", {"Vector": g, "Scale": (.35, .35, .35)}).outputs[0], "Detail": 7.0, "Roughness": .65}).outputs[0]
    f = M.cuenta("MULTIPLY_ADD", gr, .8, .58)
    c = M.mezcla(c, M.n("CombineColor", {0: f, 1: f, 2: f}).outputs[0], 1.0, "MULTIPLY")
    M.pbr("clay_floor_001", M.n("Mapping", {"Vector": g, "Scale": (.5, .5, .5)}).outputs[0], c, .7, .1)
    return M.m


def mat_suelo():
    M = Mat("suelo")
    c = M.img(os.path.join(D, "mapas", "color_suelo.png"), M.n("UVMap", uv_map="uv").outputs[0], ext="EXTEND")
    c = M.n("HueSaturation", {"Saturation": .8, "Value": .62, "Color": c}).outputs[0]
    g = M.n("NewGeometry").outputs["Position"]
    gr = M.n("TexNoise", {"Vector": M.n("Mapping", {"Vector": g, "Scale": (.9, .9, .9)}).outputs[0], "Detail": 8.0}).outputs[0]
    f = M.cuenta("MULTIPLY_ADD", gr, .6, .68)
    M.pon(M.b.inputs["Base Color"], M.mezcla(c, M.n("CombineColor", {0: f, 1: f, 2: f}).outputs[0], 1.0, "MULTIPLY"))
    M.b.inputs["Roughness"].default_value = .82
    return M.m


def mat_piedra():
    M = Mat("piedra")
    g = M.n("NewGeometry")
    p = g.outputs["Position"]
    gr = M.n("TexNoise", {"Vector": M.n("Mapping", {"Vector": p, "Scale": (.22, .22, .09)}).outputs[0], "Detail": 8.0, "Roughness": .68}).outputs[0]
    fi = M.n("TexNoise", {"Vector": M.n("Mapping", {"Vector": p, "Scale": (1.8, 1.8, 1.8)}).outputs[0], "Detail": 6.0}).outputs[0]
    f = M.cuenta("MULTIPLY", M.cuenta("MULTIPLY_ADD", gr, .9, .52), M.cuenta("MULTIPLY_ADD", fi, .5, .75))
    # hiladas de sillares
    z = M.n("SeparateXYZ", {0: p}).outputs[2]
    h = M.cuenta("MULTIPLY_ADD", M.cuenta("LESS_THAN", M.cuenta("FRACT", M.cuenta("MULTIPLY", z, 1.25)), .09), -.22, 1.0)
    f = M.cuenta("MULTIPLY", f, h)
    M.pon(M.b.inputs["Base Color"], M.mezcla(M.attr("tono"), M.n("CombineColor", {0: f, 1: f, 2: f}).outputs[0], 1.0, "MULTIPLY"))
    M.b.inputs["Roughness"].default_value = .86
    M.pon(M.b.inputs["Normal"], M.n("Bump", {"Strength": .5, "Distance": .25, "Height": fi}).outputs[0])
    return M.m


def mat_luz(nombre, k, fuerza, color=None):
    M = Mat(nombre)
    M.pon(M.b.inputs["Base Color"], (.6, .6, .6, 1))
    M.pon(M.b.inputs["Emission Color"], (*color, 1) if color else M.n("Blackbody", {0: float(k)}).outputs[0])
    M.b.inputs["Emission Strength"].default_value = fuerza if CALLE else 0.0
    return M.m


# ---------------------------------------------------------------- paredes: dónde hay fachada y dónde medianera
W = C["paredes"].astype(np.float64)
P0, d = W[:, :2], W[:, 2:4] - W[:, :2]
L = np.hypot(*d.T)
u = d / L[:, None]
nor = np.stack([u[:, 1], -u[:, 0]], 1)
med = (W[:, :2] + W[:, 2:4]) / 2
dist = np.hypot(*(med - MIR).T)
cara = -(nor * (med - MIR)).sum(1) / dist  # >0 si mira hacia la ventana
quien = W[:, 7].astype(int)
otro = W[:, 9].astype(int)
edi, estilo, plantas = C["edificio"], C["estilo"].astype(int), C["plantas"]
propio = (otro >= 0) & (edi[np.maximum(otro, 0)] == edi[quien])
fachada = (otro < 0) | propio
z0, z1, zb = W[:, 4], W[:, 5], W[:, 6]
# paredes que nunca se ven desde la ventana: fuera (la luz que quitan la quitan los tejados)
ve = (cara > -.02) | (dist < 60)
paso("paredes que miran hacia la ventana:", int(ve.sum()), "de", len(W))

# color de cada finca: los estucos del Eixample y Gràcia, en reflectancia lineal
PAL = np.array([[.60, .48, .32], [.62, .53, .40], [.55, .39, .24], [.66, .60, .49], [.50, .43, .35], [.56, .35, .24], [.68, .64, .56], [.48, .46, .41], [.62, .51, .28], [.52, .32, .21], [.46, .45, .43], [.70, .67, .60],
                [.74, .72, .67], [.72, .69, .62], [.75, .74, .71]])
ne = edi.max() + 1


def tonos(n, est):
    c = PAL[rng.integers(0, len(PAL), n)] * rng.uniform(.74, 1.06, (n, 1)) * rng.uniform(.96, 1.04, (n, 3))
    l = rng.random(n) < np.where(est == 1, .27, .05)
    c[l] = np.array([.42, .21, .125]) * rng.uniform(.75, 1.25, (l.sum(), 1))
    # medianeras: rasilla naranja, revoco crema o pintura blanca
    m = np.array([[.50, .27, .15], [.60, .52, .41], [.60, .52, .41], [.70, .67, .61], [.46, .40, .33]])[rng.integers(0, 5, n)] * rng.uniform(.75, 1.08, (n, 1))
    return c, l, m


finca, lad, col_med = tonos(ne, np.where(np.bincount(edi, estilo == 1, ne) > 0, 1, 0))

MURO, LADR, VID, LAM, MARCO, HIERRO, PIED, TOLDO, METAL = range(9)
Q, QM, QC, QU, QA, QL = [], [], [], [], [], []


def mete(i, U, N, Z, mat, c, uv=None, azar=None, luz=None):
    """Caras en coordenadas de pared: U a lo largo, N hacia fuera, Z altura; cada una (n, 4)."""
    n = len(i)
    if not n:
        return
    U, N, Z = (np.broadcast_to(a, (n, 4)) for a in (U, N, Z))
    p = np.empty((n, 4, 3), np.float32)
    p[..., 0] = P0[i, 0, None] + u[i, 0, None] * U + nor[i, 0, None] * N
    p[..., 1] = P0[i, 1, None] + u[i, 1, None] * U + nor[i, 1, None] * N
    p[..., 2] = Z
    Q.append(p)
    QM.append(np.broadcast_to(np.asarray(mat, np.int32), n).copy())
    QC.append(np.broadcast_to(np.asarray(c, np.float32), (n, 3)).copy())
    QU.append(np.stack([U + (quien[i] % 97)[:, None] * 3.7, Z], -1).astype(np.float32) if uv is None else np.broadcast_to(np.asarray(uv, np.float32), (n, 4, 2)).copy())
    QA.append(np.zeros(n, np.float32) if azar is None else np.asarray(azar, np.float32))
    QL.append(np.zeros(n, np.float32) if luz is None else np.asarray(luz, np.float32))


s4 = lambda *a: np.stack([np.broadcast_to(np.asarray(x, float), np.broadcast_shapes(*(np.shape(y) for y in a), (1,))) for x in a], -1)
UV1 = np.array([[0, 0], [1, 0], [1, 1], [0, 1]])


def frente(i, a, b, c, e, n, mat, co, **k):
    mete(i, s4(a, b, b, a), s4(n, n, n, n), s4(c, c, e, e), mat, co, **k)


def tapa(i, a, b, n0, n1, z, mat, co, arriba=True, **k):
    mete(i, s4(a, b, b, a) if arriba else s4(b, a, a, b), s4(n1, n1, n0, n0), s4(z, z, z, z), mat, co, **k)


def lado(i, a, n0, n1, c, e, mat, co, dcha=True, **k):
    mete(i, s4(a, a, a, a), s4(n1, n0, n0, n1) if dcha else s4(n0, n1, n1, n0), s4(c, c, e, e), mat, co, **k)


def caja(i, a, b, n0, n1, c, e, mat, co):
    frente(i, a, b, c, e, n1, mat, co)
    lado(i, b, n0, n1, c, e, mat, co, True)
    lado(i, a, n0, n1, c, e, mat, co, False)
    tapa(i, a, b, n0, n1, e, mat, co)
    tapa(i, a, b, n0, n1, c, mat, co, False)


# 1) medianeras y muros sin huecos
hueco = fachada & ve & (L > 1.5) & (z1 - z0 > 2.6) & (cara > 0)
i = np.where(ve & ~hueco)[0]
liso = ~fachada[i]
frente(i, 0 * L[i], L[i], z0[i], z1[i], 0, np.where(lad[edi[quien[i]]] & liso, LADR, MURO), np.where(liso[:, None], col_med[edi[quien[i]]], finca[edi[quien[i]]] * .9))

# 2) fachadas: se reparten en vanos y plantas
i = np.where(hueco)[0]
est = estilo[quien[i]]
azed = rng.random(ne)
ancho = np.select([est == 0, est == 1, est == 2], [2.55, 2.9, 2.7], 3.4) + .5 * (azed[edi[quien[i]]] - .5)
nb = np.maximum(1, np.round(L[i] / ancho)).astype(int)
H = z1[i] - zb[i]
bajo = np.where(est == 0, 4.5, 3.9)
hp = np.where(est == 0, 3.45, 3.05)
np_ = np.maximum(1, np.round((H - bajo) / hp)).astype(int)
hp = np.maximum(2.5, (H - bajo) / np_)
k = np.repeat(np.arange(len(i)), nb * (np_ + 1))
nk = nb * (np_ + 1)
orden = np.arange(len(k)) - np.repeat(np.cumsum(nk) - nk, nk)
v, pl = orden % nb[k], orden // nb[k]
I = i[k]
du = L[I] / nb[k]
ua, ub = v * du, (v + 1) * du
ca = np.where(pl == 0, zb[I], zb[I] + bajo[k] + (pl - 1) * hp[k])
ce = np.where(pl == 0, zb[I] + bajo[k], ca + hp[k])
ce = np.minimum(ce, z1[I])
# lo que tapa el edificio de delante no se construye
vis = ce > z0[I] + .3
k, v, pl, I, du, ua, ub, ca, ce = (a[vis] for a in (k, v, pl, I, du, ua, ub, ca, ce))
ca = np.maximum(ca, z0[I])
est, dis, ed = est[k], dist[I], edi[quien[I]]
n = len(I)
az = rng.random((n, 6)).astype(np.float32)
fi = finca[ed]
mm = np.where(lad[ed], LADR, MURO)
patio = W[I, 8] > .5
alto = ce - ca
# proporciones del hueco según la época: balconera alta, ventana apaisada, corredera moderna
w = np.select([pl == 0, est == 0, est == 1, est == 2], [np.minimum(du - .5, 2.3), np.minimum(1.18, du - .5), np.minimum(1.55 + .5 * (azed[ed] > .5), du - .5), np.minimum(1.9, du - .4)], np.minimum(2.4, du - .5))
w = np.maximum(w, .5)
puerta = (est == 0) & (pl > 0) | (est == 1) & (azed[ed] > .45) & (v % 2 == 0) & (pl > 0)
va = ca + np.where(pl == 0, .1, np.where(puerta, .12, .95))
ve_ = np.minimum(ce - np.where(pl == 0, .7, .38), va + np.where(puerta, 2.45, np.where(pl == 0, 3.2, 1.45)))
con = (alto > 2.1) & (ve_ - va > .7)
a, b = (ua + ub) / 2 - w / 2, (ua + ub) / 2 + w / 2
j = np.where(~con)[0]
frente(I[j], ua[j], ub[j], ca[j], ce[j], 0, mm[j], fi[j])
j = np.where(con)[0]
J = I[j]
FR = np.where(est == 0, .26, .16)
frente(J, ua[j], a[j], ca[j], ce[j], 0, mm[j], fi[j])
frente(J, b[j], ub[j], ca[j], ce[j], 0, mm[j], fi[j])
frente(J, a[j], b[j], ca[j], va[j], 0, mm[j], fi[j])
frente(J, a[j], b[j], ve_[j], ce[j], 0, mm[j], fi[j])
# luz de cada hueco por la noche: por viviendas, con cocinas, salones y escaleras
prende = (rng.random(n) < np.where(pl == 0, .62, .58)) & (az[:, 5] < .93)  # la web decide cuántas de estas lucen a cada hora
inten = np.where(prende, np.where(pl == 0, 2.4, 1.0) * rng.lognormal(.30, .70, n), .012 * (rng.random(n) < .3))
frente(J, a[j], b[j], va[j], ve_[j], -FR[j], VID, (0, 0, 0), uv=UV1, azar=az[j, 0], luz=inten[j])
paso("vanos:", n, "con hueco:", len(j))
# jambas y dintel, donde llegan a verse
j = np.where(con & (dis < 1000))[0]
J = I[j]
lado(J, a[j], -FR[j], 0, va[j], ve_[j], mm[j], fi[j] * .95, True)
lado(J, b[j], -FR[j], 0, va[j], ve_[j], mm[j], fi[j] * .95, False)
tapa(J, a[j], b[j], -FR[j], 0, ve_[j], mm[j], fi[j] * .9, False)
tapa(J, a[j], b[j], -FR[j], 0, va[j], mm[j], fi[j])
# carpintería: marco y parteluz
cm = np.where((est == 0)[:, None], np.array([[.30, .20, .12], [.55, .53, .48], [.12, .16, .12]])[(azed[ed] * 3).astype(int)], np.array([[.62, .62, .60], [.20, .20, .20], [.45, .36, .26]])[(azed[ed] * 3).astype(int)])
j = np.where(con & (dis < 620) & (pl > 0))[0]
J, m_, f = I[j], (a[j] + b[j]) / 2, -FR[j] + .05
for q0, q1 in ((a[j], a[j] + .075), (m_ - .05, m_ + .05), (b[j] - .075, b[j])):
    frente(J, q0, q1, va[j], ve_[j], f, MARCO, cm[j])
for q0, q1 in ((va[j], va[j] + .10), (ve_[j] - .085, ve_[j])):
    frente(J, a[j], b[j], q0, q1, f + .002, MARCO, cm[j])
# persianas enrollables a medio bajar
baj = np.where(rng.random(n) < .62, rng.beta(1.1, 1.5, n), 0)
baj = np.where((pl == 0) & (rng.random(n) < .45), 1.0, baj)
j = np.where(con & (baj > .06) & ~(prende & (baj > .75)))[0]
cp = np.array([[.55, .52, .45], [.62, .62, .60], [.22, .28, .20], [.40, .28, .17], [.48, .46, .42]])[(rng.random(ne) * 5).astype(int)][ed]
frente(I[j], a[j] + .02, b[j] - .02, ve_[j] - (ve_[j] - va[j]) * baj[j], ve_[j], -FR[j] * .55, LAM, cp[j], uv=UV1 * [1, 1])
# molduras, balcones y barandillas
clas = con & (est == 0) & (pl > 0) & (dis < 800)
j = np.where(clas)[0]
caja(I[j], a[j] - .14, b[j] + .14, 0, .13, ve_[j] + .10, ve_[j] + .28, PIED, fi[j] * 1.12)
j = np.where(clas & (dis < 450))[0]
for q0, q1 in ((a[j] - .14, a[j]), (b[j], b[j] + .14)):
    frente(I[j], q0, q1, va[j], ve_[j] + .1, .035, PIED, fi[j] * 1.1)
# cornisas e impostas a todo lo ancho
j = np.where((est == 0) & (dis < 900) & (pl > 0) & ((pl == 1) | (pl == np_[k])))[0]
caja(I[j], ua[j], ub[j], 0, .22, ce[j] - .16, ce[j], PIED, fi[j] * 1.08)
bal = con & (dis < 1150) & (pl > 0) & ~patio & (puerta | ((est == 2) & (azed[ed] > .5) & (v % 2 == 0)))
corr = (est == 1) & bal
j = np.where(bal)[0]
J = I[j]
sal = np.where(est[j] == 0, .62, 1.15)
g0, g1 = np.maximum(ua[j] + .05, a[j] - np.where(est[j] == 0, .28, .7)), np.minimum(ub[j] - .05, b[j] + np.where(est[j] == 0, .28, .7))
zs = va[j] - .06
caja(J, g0, g1, 0, sal, zs - .16, zs, PIED, fi[j] * np.where(est[j] == 0, 1.1, .95)[:, None])
mac = (est[j] == 1) & (azed[ed[j]] > .74)  # antepecho macizo de los setenta
q = np.where(mac)[0]
caja(J[q], g0[q], g1[q], sal[q] - .08, sal[q], zs[q], zs[q] + 1.0, MURO, fi[j][q] * 1.05)
q = np.where(~mac)[0]
hi = np.array([.035, .038, .036])
caja(J[q], g0[q], g1[q], sal[q] - .05, sal[q] - .01, zs[q] + .98, zs[q] + 1.03, HIERRO, hi)
for nb_, dm, dM in ((16, 0, 330), (8, 330, 560)):
    q2 = q[(dis[j][q] >= dm) & (dis[j][q] < dM)]
    an = .022 if nb_ == 16 else .04
    for t in range(nb_):
        x = g0[q2] + (g1[q2] - g0[q2]) * (t + .5) / nb_
        frente(J[q2], x - an / 2, x + an / 2, zs[q2] + .03, zs[q2] + 1.0, sal[q2] - .03, HIERRO, hi)
    for t in range(4 if nb_ == 16 else 0):
        y = sal[q2] * (t + .5) / 4
        for s_, d_ in ((g0[q2], False), (g1[q2], True)):
            lado(J[q2], s_, y - .011, y + .011, zs[q2] + .03, zs[q2] + 1.0, HIERRO, hi, d_)
q2 = q[dis[j][q] >= 560]
for t in range(3):
    x = g0[q2] + (g1[q2] - g0[q2]) * (t + .5) / 3
    frente(J[q2], x - .05, x + .05, zs[q2] + .03, zs[q2] + 1.0, sal[q2] - .03, HIERRO, hi * 2)
# toldos: verdes, ocres y a rayas; plantas en los balcones; aparatos de aire
ct = np.array([[.05, .16, .08], [.42, .22, .07], [.50, .42, .28], [.10, .14, .24], [.34, .08, .06]])[(rng.random(ne) * 5).astype(int)]
q = np.where((rng.random(len(j)) < np.where(est[j] == 1, .34, .05)) & (ve_[j] - zs > 1.6))[0]
ext = rng.uniform(.25, 1.0, len(q)) * sal[q]
zt_ = ve_[j][q] + .12
mete(J[q], s4(g0[q], g1[q], g1[q], g0[q]), s4(ext, ext, .04, .04), s4(zt_ - ext * .9, zt_ - ext * .9, zt_, zt_), TOLDO, ct[ed[j]][q])
frente(J[q], g0[q], g1[q], zt_ - ext * .9 - .22, zt_ - ext * .9, ext, TOLDO, ct[ed[j]][q] * .9)
q = np.where((rng.random(len(j)) < .30) & (dis[j] < 420))[0]
for t in range(5):
    x = g0[q] + (g1[q] - g0[q]) * rng.uniform(.05, .85, len(q))
    h_ = rng.uniform(.18, .55, len(q))
    caja(J[q], x, x + rng.uniform(.12, .3, len(q)), sal[q] - .28, sal[q] - .06 + rng.uniform(0, .12, len(q)), zs[q] + .2 * (t % 2), zs[q] + .3 + h_, TOLDO, np.array([.045, .085, .025]) * rng.uniform(.6, 1.6, (len(q), 1)))
q = np.where(con & (dis < 700) & (pl > 0) & (rng.random(n) < np.where(patio, .22, .09)))[0]
x = np.minimum(b[q] + .1, ub[q] - .85)
caja(I[q], x, x + .8, .05, .36, va[q] + .1, va[q] + .68, METAL, (.62, .62, .60))
# tiendas: rótulo y persiana metálica
q = np.where(con & (pl == 0) & (dis < 600) & ~patio)[0]
cs = rng.random((len(q), 3)) ** 2.2 * .5 + .02
caja(I[q], a[q] - .05, b[q] + .05, 0, .12, ve_[q] + .04, np.minimum(ve_[q] + .55, ce[q] - .05), METAL, cs)
paso("caras de fachada:", sum(len(x) for x in Q))

# 3) pretiles con su remate
PR = C["pretil"].astype(np.float64)
nw = len(P0)
P0 = np.concatenate([P0, PR[:, :2]])
dp = PR[:, 2:4] - PR[:, :2]
lp = np.hypot(*dp.T)
u = np.concatenate([u, dp / lp[:, None]])
nor = np.concatenate([nor, np.stack([dp[:, 1], -dp[:, 0]], 1) / lp[:, None]])
quien = np.concatenate([quien, PR[:, 5].astype(int)])
i = np.arange(len(PR)) + nw
c_ = finca[edi[quien[i]]] * .95
zt = PR[:, 4]
hpr = 1.0 + .25 * azed[edi[quien[i]]]
frente(i, 0 * lp, lp, zt - .02, zt + hpr, 0, MURO, c_)
mete(i, s4(lp, 0 * lp, 0 * lp, lp), s4(-.22, -.22, -.22, -.22), s4(zt, zt, zt + hpr, zt + hpr), MURO, c_ * .92)
caja(i, 0 * lp, lp, -.27, .06, zt + hpr, zt + hpr + .07, PIED, np.array([.46, .30, .22]) * (.8 + .5 * azed[edi[quien[i]]])[:, None])
mats = [mat_muro(), mat_ladrillo(), mat_vidrio(), mat_lamas(), simple("marco", tono=True, rug=.45).m, simple("hierro", tono=True, rug=.5, metal=.4).m, simple("moldura", tono=True, rug=.85).m, simple("toldo", tono=True, rug=.9).m, simple("chapa", tono=True, rug=.42).m]
f = lambda x: np.concatenate(x)
malla("fachadas", f(Q), mats, f(QM), f(QC), f(QU), {"azar": f(QA), "luz": f(QL)})
del Q, QM, QC, QU, QA, QL
paso("fachadas y pretiles listos")

# ---------------------------------------------------------------- tejados, casetones, chimeneas y antenas
TT = np.array([[.42, .20, .12], [.36, .17, .11], [.45, .26, .17], [.38, .34, .30], [.30, .29, .28], [.48, .40, .33]])
tt = TT[rng.choice(6, len(C["zt"]), p=[.30, .22, .20, .12, .08, .08])] * rng.uniform(.8, 1.15, (len(C["zt"]), 1))


def con_mapa(o, q):
    a = o.data.attributes.new("mapa", "FLOAT_VECTOR", "POINT")
    uvm = uv_mapa(q[..., 0].ravel().astype(np.float64), q[..., 1].ravel().astype(np.float64))
    a.data.foreach_set("vector", np.column_stack([uvm, np.zeros(len(uvm))]).astype(np.float32).ravel())


tej = mat_tejado()
q = C["techo_v"].reshape(-1, 3, 3)
con_mapa(malla("tejados", q, [tej], None, tt[C["techo_e"]]), q)
q = C["forma_v"][C["forma_f"]]
con_mapa(malla("tejados_forma", q, [tej], None, tt[C["forma_e"]]), q)


def prismas(x, y, z, w, d, h, g):
    c, s = np.cos(g), np.sin(g)
    e = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) / 2
    px, py = e[:, 0] * w[:, None], e[:, 1] * d[:, None]
    X, Y = x[:, None] + px * c[:, None] - py * s[:, None], y[:, None] + px * s[:, None] + py * c[:, None]
    lo, hi_ = np.stack([X, Y, np.repeat(z[:, None], 4, 1)], -1), np.stack([X, Y, np.repeat((z + h)[:, None], 4, 1)], -1)
    k_ = [1, 2, 3, 0]
    la = np.stack([np.stack([lo[:, a], lo[:, k_[a]], hi_[:, k_[a]], hi_[:, a]], 1) for a in range(4)], 1).reshape(-1, 4, 3)
    return np.concatenate([la, hi_])


def uv_caja(q):
    l = np.linalg.norm(q[:, 1] - q[:, 0], axis=1)
    h = np.linalg.norm(q[:, 3] - q[:, 0], axis=1)
    o = np.zeros_like(l)
    return np.stack([np.stack([o, o], 1), np.stack([l, o], 1), np.stack([l, h], 1), np.stack([o, h], 1)], 1)


K = C["casetones"].astype(np.float64)
kk = K[:, 7].astype(int)
c5 = lambda c: np.concatenate([np.repeat(c, 4, 0), c * .9])
q = prismas(K[:, 0], K[:, 1], K[:, 2], K[:, 3], K[:, 4], np.maximum(K[:, 6], 2.2), K[:, 5])
malla("casetones", q, [mats[0]], None, c5(finca[edi[kk]] * .95), uv_caja(q))
X = C["chimeneas"].astype(np.float64)
r = rng.random(len(X))
dc = np.hypot(X[:, 0], X[:, 1])
ch = X[(X[:, 3] < 3.4) & (r < .30) & (dc < 1300)]
g = rng.uniform(0, 3, len(ch))
an = rng.uniform(.4, .95, len(ch))
q = prismas(ch[:, 0], ch[:, 1], ch[:, 2], an, an * rng.uniform(.7, 1.6, len(ch)), np.maximum(ch[:, 3], 1.1), g)
cc = np.where(rng.random((len(ch), 1)) < .6, np.array([[.45, .24, .15]]), np.array([[.52, .46, .38]])) * rng.uniform(.7, 1.1, (len(ch), 1))
malla("chimeneas", q, [mats[1]], None, c5(cc), uv_caja(q))
# antenas: mástil y peines
an_ = X[(r > .90) & (dc < 700)]
ha = np.maximum(an_[:, 3], 2.6) + rng.uniform(.4, 2.2, len(an_))
g = np.full(len(an_), rad(35.0)) + rng.normal(0, .25, len(an_))
q = [prismas(an_[:, 0], an_[:, 1], an_[:, 2], *(np.full(len(an_), .045),) * 2, ha, g)]
for t in range(7):
    lar = np.full(len(an_), 1.0 - .09 * t)
    o = (t - 3) * .17
    q.append(prismas(an_[:, 0] + np.cos(g + 1.57) * o, an_[:, 1] + np.sin(g + 1.57) * o, an_[:, 2] + ha - .25, lar, np.full(len(an_), .02), np.full(len(an_), .02), g))
malla("antenas", np.concatenate(q), [simple("antena", (.45, .45, .46), .35, .9).m])
# aparatos de aire, claraboyas y depósitos
ap = X[(r > .30) & (r < .46) & (dc < 900)]
n_ = len(ap)
q = prismas(ap[:, 0], ap[:, 1], ap[:, 2], rng.uniform(.7, 1.5, n_), rng.uniform(.35, 1.0, n_), rng.uniform(.5, 1.25, n_), rng.uniform(0, 3, n_))
malla("aparatos", q, [mats[8]], None, c5(np.where(rng.random((n_, 1)) < .7, .58, .25) * rng.uniform(.8, 1.1, (n_, 3)) ** .3))
# lo que hay en cualquier azotea: parabólicas, tendederos, depósitos, sombrillas y macetas
v = C["techo_v"].reshape(-1, 3, 3).astype(np.float64)
ar = np.abs(np.cross(v[:, 1, :2] - v[:, 0, :2], v[:, 2, :2] - v[:, 0, :2])) / 2
dv = np.hypot(*(v[:, :, :2].mean(1) - MIR).T)
ar = np.where(dv < 620, ar, 0)
n_ = int(min(9000, ar.sum() / 46))
t = rng.choice(len(v), n_, p=ar / ar.sum())
b1, b2 = rng.random((2, n_, 1))
b1, b2 = np.where(b1 + b2 > 1, 1 - b1, b1), np.where(b1 + b2 > 1, 1 - b2, b2)
R0 = v[t, 0] + (v[t, 1] - v[t, 0]) * b1 + (v[t, 2] - v[t, 0]) * b2
gi_, ti_ = rng.uniform(0, 6.28, n_), rng.random(n_)
uno = np.ones(n_)
qs, cs_ = [], []


def suelta(m, dx, dy, z, w, d, h, c, giro=None):
    g = gi_[m] if giro is None else np.full(m.sum(), giro)
    x, y = R0[m, 0] + dx * np.cos(g) - dy * np.sin(g), R0[m, 1] + dx * np.sin(g) + dy * np.cos(g)
    f1 = lambda a: np.broadcast_to(np.asarray(a, float), (m.sum(),)).copy()
    qs.append(prismas(x, y, R0[m, 2] + z, f1(w), f1(d), f1(h), g))
    cs_.append(c5(np.broadcast_to(np.asarray(c, float), (m.sum(), 3)).copy()))


m = ti_ < .20  # parabólicas, todas mirando al satélite
suelta(m, 0, 0, 0, .06, .06, 1.1, (.4, .4, .4), 0.0)
for r_, y_ in ((.42, 0), (.33, .05), (.20, .09)):
    for w_, h_ in ((r_ * 2, r_), (r_ * 1.5, r_ * 1.5), (r_, r_ * 1.9)):
        suelta(m, 0, y_, 1.25 - h_ / 2, w_, .035, h_, (.68, .68, .66), rad(35.0))
m = (ti_ > .20) & (ti_ < .36)  # tendederos con ropa
for x_ in (-2.1, 2.1):
    suelta(m, x_, 0, 0, .06, .06, 1.9, (.45, .45, .45))
suelta(m, 0, 0, 1.85, 4.2, .02, .02, (.6, .6, .6))
ropa = np.array([[.78, .78, .76], [.75, .74, .72], [.20, .30, .48], [.50, .10, .08], [.70, .60, .30], [.10, .10, .12], [.40, .52, .60]])
for x_ in np.arange(-1.7, 1.8, .68):
    mm_ = m & (rng.random(n_) < .7)
    suelta(mm_, x_, 0, 1.0 + rng.uniform(0, .3), .56, .025, .82, ropa[rng.integers(0, 7, mm_.sum())])
m = (ti_ > .36) & (ti_ < .46)  # depósitos de fibrocemento
suelta(m, 0, 0, .5, 1.5, 1.1, 1.05, (.42, .42, .40))
suelta(m, 0, 0, 0, 1.1, .9, .5, (.5, .3, .2))
m = (ti_ > .46) & (ti_ < .53)  # sombrillas y mesas
suelta(m, 0, 0, 0, .05, .05, 2.2, (.6, .6, .58))
cp_ = np.array([[.72, .70, .64], [.60, .30, .10], [.10, .24, .16], [.70, .62, .42]])[rng.integers(0, 4, m.sum())]
suelta(m, 0, 0, 2.1, 2.3, 2.3, .10, cp_)
suelta(m, 0, 0, 2.2, 1.2, 1.2, .16, cp_)
suelta(m, 1.2, .2, .4, 1.1, .7, .05, (.55, .52, .46))
m = (ti_ > .53) & (ti_ < .70)  # macetas y jardineras
for x_ in (-.7, 0, .7):
    suelta(m, x_, 0, 0, .42, .42, .40, (.42, .20, .12))
    suelta(m, x_, 0, .38, .55, .5, rng.uniform(.3, .9), np.array([.05, .10, .03]) * rng.uniform(.6, 1.7, (m.sum(), 1)))
m = ti_ > .70  # aparatos de aire y salidas de humo
suelta(m, 0, 0, .15, .9, .36, .72, np.array([.66, .66, .64]) * rng.uniform(.7, 1.05, (m.sum(), 1)))
suelta(m, .0, .19, .25, .5, .02, .5, (.08, .08, .08))
suelta(m & (ti_ > .82), 1.4, .3, 0, .22, .22, 1.6, (.50, .50, .50))
malla("azoteas", np.concatenate(qs), [simple("trastos", tono=True, rug=.6).m], None, np.concatenate(cs_))
del qs, cs_, v, ar
paso("tejados: %d casetones, %d chimeneas, %d antenas" % (len(K), len(ch), len(an_)))

# ---------------------------------------------------------------- suelo
T = np.load(os.path.join(D, "mapas", "terreno.npz"))
z, (te, tn), tp = T["z"], T["origen"], float(T["paso"])
ny, nx = z.shape
ee, nn = np.meshgrid(te + (np.arange(nx) + .5) * tp, tn + (np.arange(ny) + .5) * tp)
de, dn = ee - E0N0[0], nn - E0N0[1]
gx, gy = de * R_[0] + dn * R_[1], de * F[0] + dn * F[1]
p = np.stack([gx, gy, z], -1)
q = np.stack([p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]], 2).reshape(-1, 4, 3)
q = q[~np.isnan(q).any((1, 2))]
q = q[(q[:, :, 1].min(1) > -200) & (np.hypot(q[:, 0, 0], q[:, 0, 1]) < 1560)]
malla("suelo", q, [mat_suelo()], None, None, uv_mapa(q[..., 0].astype(float), q[..., 1].astype(float)))

# ---------------------------------------------------------------- de 1,5 km a la costa: volúmenes reales con fachada sencilla
E = np.load(os.path.join(D, "mapas", "lejos.npz"))
lin = lambda c: np.clip(np.asarray(c, float) / 255, 0, 1) ** 2.2


def desde(ang, d, z=0.0):
    """Punto a d metros del mirador y a ang grados a la derecha del centro de la ventana."""
    a = rad(ang + GIRO_M)
    return MIR[0] + d * math.sin(a), MIR[1] + d * math.cos(a), z


def en_datos(lat, lon):
    return np.array(lidar.a_local(*lidar.utm(lat, lon)))


# torres con modelo propio: se quita su volumen del Catastro y se aprovecha su planta
Zt, Bs, Cn = E["zt"].astype(float), E["base"].astype(float), E["centro"].astype(float)
quita, torres = np.zeros(len(Zt), bool), {}
for nombre, la, lo, r_, hm in (("glories", 41.4034, 2.1894, 45, 60), ("arts", 41.3869, 2.1964, 60, 90), ("mapfre", 41.3877, 2.1975, 60, 90)):
    m = E["vale"] & (np.hypot(*(Cn - en_datos(la, lo)).T) < r_ + 40) & (Zt - Bs > hm)
    pts = E["techo_v"][np.isin(E["techo_e"], np.where(m)[0])][:, :, :2].reshape(-1, 2).astype(float)
    torres[nombre] = (pts, float(np.median(Bs[m])), float((Zt - Bs)[m].max()))
    quita |= m
W2 = E["paredes"].astype(np.float64)
W2 = W2[~quita[W2[:, 7].astype(int)] & (W2[:, 5] - W2[:, 4] > .4)]
p0, dd = W2[:, :2], W2[:, 2:4] - W2[:, :2]
L2 = np.hypot(*dd.T)
u2 = dd / L2[:, None]
n2 = np.stack([u2[:, 1], -u2[:, 0]], 1)
q2_, ed2, es2 = W2[:, 7].astype(int), E["edificio"], E["estilo"].astype(int)
ne2 = ed2.max() + 1
finca2, lad2, med2 = tonos(ne2, np.where(np.bincount(ed2, es2 == 1, ne2) > 0, 1, 0))
otro2 = W2[:, 9].astype(int)
fach2 = (otro2 < 0) | (ed2[np.maximum(otro2, 0)] == ed2[q2_])
d2 = np.hypot(*(p0 + dd / 2 - MIR).T)


def muro2(i, a, b, c, e, n):
    x = lambda s_: p0[i] + u2[i] * np.asarray(s_)[:, None] + n2[i] * n
    A_, B_ = x(a), x(b)
    j = lambda P_, z_: np.column_stack([P_, z_])
    return np.stack([j(A_, c), j(B_, c), j(B_, e), j(A_, e)], 1)


i = np.arange(len(W2))
qm = muro2(i, 0 * L2, L2, W2[:, 4], W2[:, 5], 0)
cm_ = np.where(fach2[:, None], finca2[ed2[q2_]], med2[ed2[q2_]])
uv = np.stack([np.stack([0 * L2, L2, L2, 0 * L2], 1) + (q2_ % 97)[:, None] * 3.7, np.stack([W2[:, 4], W2[:, 4], W2[:, 5], W2[:, 5]], 1)], -1)
malla("lejos_muros", qm, [mats[0]], None, cm_, uv)
h = np.where(fach2 & (L2 > 1.8) & (W2[:, 5] - W2[:, 4] > 3.2))[0]
paso_v = np.where(d2[h] < 3000, 1, 1.6)  # muy lejos, menos huecos y más grandes: ocupan lo mismo en la imagen
nb, nf = np.maximum(1, np.round(L2[h] / (3.0 * paso_v))).astype(int), np.maximum(1, np.floor((W2[h, 5] - W2[h, 4]) / (3.25 * paso_v))).astype(int)
kk = np.repeat(np.arange(len(h)), nb * nf)
o_ = np.arange(len(kk)) - np.repeat(np.cumsum(nb * nf) - nb * nf, nb * nf)
a_, b_ = o_ % nb[kk], o_ // nb[kk]
esc_, I2 = paso_v[kk], h[kk]
du = L2[I2] / nb[kk]
azd = rng.random(ne2)[ed2[q2_[I2]]]  # cada finca, su tamaño de ventana
aw = np.minimum(du * .42, (.52 + .55 * azd) * esc_)
zz = W2[I2, 5] - (b_ + 1) * 3.25 * esc_ + .7
qv = muro2(I2, (a_ + .5) * du - aw, (a_ + .5) * du + aw, zz, zz + (1.35 + .75 * (azd < .4)) * esc_, .05)
pr = rng.random(len(I2)) < .58
malla("lejos_ventanas", qv, [mats[2]], None, None, np.broadcast_to(UV1.astype(np.float32), (len(I2), 4, 2)), {"azar": rng.random(len(I2)), "luz": np.where(pr, rng.lognormal(.30, .72, len(I2)), 0)})
paso("lejos: %d paredes, %d ventanas" % (len(W2), len(I2)))
m = ~quita[E["techo_e"]]
ct_ = lin(E["rgb"]) * .55 + np.array([.36, .20, .13]) * .28 * rng.uniform(.6, 1.4, (len(Zt), 1))
malla("tejados_lejos", E["techo_v"][m], [simple("tejado_lejos", tono=True, rug=.9).m], None, ct_[E["techo_e"][m]])
del qm, qv, uv, W2, p0, dd, u2, n2

# terreno, playas y mar: donde el láser marcó agua no hay suelo y asoma el mar
gz, gm, (gx0, gy0, gp) = E["suelo"], E["mar"], E["rejilla"]
gx, gy = np.meshgrid(gx0 + (np.arange(gz.shape[1]) + .5) * gp, gy0 + (np.arange(gz.shape[0]) + .5) * gp)
p = np.stack([gx, gy, np.where(gm == 0, np.maximum(gz, .4), np.nan)], -1)
q = np.stack([p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]], 2).reshape(-1, 4, 3)
q = q[~np.isnan(q).any((1, 2)) & (np.hypot(q[:, 0, 0], q[:, 0, 1]) > 1535)]
SL = Mat("suelo_lejos")
c = SL.img(os.path.join(D, "mapas", "color_lejos.png"), SL.n("UVMap", uv_map="uv").outputs[0], ext="EXTEND")
SL.pon(SL.b.inputs["Base Color"], SL.n("HueSaturation", {"Saturation": .85, "Value": .72, "Color": c}).outputs[0])
SL.b.inputs["Roughness"].default_value = .9
tam_ = np.array([gz.shape[1] * gp, gz.shape[0] * gp])
malla("suelo_lejos", q, [SL.m], None, None, (q[..., :2] - (gx0, gy0)) / tam_)
mar = Mat("mar")
mar.pon(mar.b.inputs["Base Color"], (.012, .035, .050, 1))
mar.b.inputs["Roughness"].default_value = .18
g = mar.n("NewGeometry").outputs["Position"]
mar.pon(mar.b.inputs["Normal"], mar.n("Bump", {"Strength": .55, "Distance": 1.0, "Height": mar.n("TexNoise", {"Vector": mar.n("Mapping", {"Vector": g, "Scale": (.03, .05, .04)}).outputs[0], "Detail": 9.0, "Roughness": .62}).outputs[0]}).outputs[0])
a = np.radians(np.linspace(-80, 80, 161)) + rad(GIRO_M)  # la Tierra es redonda: el horizonte queda a 20 km de cálculo plano (0,37° por debajo)
f_ = lambda r_: np.column_stack([MIR[0] + r_ * np.sin(a), MIR[1] + r_ * np.cos(a), 0 * a])
f0, f1 = f_(2300.0), f_(OJO / math.tan(rad(.368)))
malla("mar", np.stack([f0[:-1], f0[1:], f1[1:], f1[:-1]], 1), [mar.m])


def pieza(nombre, r_, mats_, pos=(0, 0, 0), giro=0.0):
    q, m, c = r_
    cs, sn = math.cos(giro), math.sin(giro)
    q = np.stack([q[..., 0] * cs - q[..., 1] * sn + pos[0], q[..., 0] * sn + q[..., 1] * cs + pos[1], q[..., 2] + pos[2]], -1)
    return malla(nombre, q, mats_, m, c)


vt = simple("vidrio_torre", tono=True, rug=.06, esp=.9)
if VENTANAS:  # oficinas y habitaciones encendidas a trozos
    g = vt.n("NewGeometry").outputs["Position"]
    rv = vt.n("TexWhiteNoise", {0: vt.n("VectorMath", {0: g, 1: (3.6, 3.6, 3.7)}, operation="SNAP").outputs[0]}, noise_dimensions="3D").outputs[0]
    vt.pon(vt.b.inputs["Emission Color"], (1, .80, .56, 1))
    vt.pon(vt.b.inputs["Emission Strength"], vt.cuenta("MULTIPLY", vt.cuenta("GREATER_THAN", rv, .72), 1.1))
mt = [simple("metal_torre", tono=True, rug=.38, metal=.25).m, vt.m, simple("cuerpo_torre", tono=True, rug=.6).m]
pts, b0_, _ = torres["arts"]
pieza("torre_arts", piezas.torre_arts(pts, b0_, 154.0), mt)
pts, b0_, _ = torres["mapfre"]
pieza("torre_mapfre", piezas.torre_mapfre(pts, b0_, 154.0), mt)
GL = simple("glories", tono=True, rug=.22, esp=.8)
if CALLE:  # iluminación propia de la torre: roja abajo, azul arriba
    zz = GL.cuenta("MULTIPLY_ADD", GL.n("SeparateXYZ", {0: GL.n("NewGeometry").outputs["Position"]}).outputs[2], 1 / 145.0, -.05)
    GL.pon(GL.b.inputs["Emission Color"], GL.mezcla((.9, .05, .10), (.05, .18, .9), zz))
    GL.b.inputs["Emission Strength"].default_value = .65
x, y = torres["glories"][0].mean(0)
pieza("torre_glories", piezas.torre_glories(0, 0, torres["glories"][1]), [GL.m, vt.m, mt[2]], (x, y, 0))
paso("torres: " + ", ".join("%s de %.0f m a %.0f m" % (k, v[2], math.hypot(*(v[0].mean(0) - MIR))) for k, v in torres.items()))

# barcos: dos mercantes esperando turno, un crucero, veleros y los amarres del Port Olímpic
mb = [simple(n_, tono=True, rug=r_).m for n_, r_ in (("casco", .35), ("cubierta", .6), ("cristal_barco", .1), ("vela", .8), ("contenedor", .6))]
for k, (pz, an, di, gi) in enumerate(((piezas.portacontenedores(285, 1), -13.5, 8600, 15), (piezas.portacontenedores(230, 4), 1.8, 11800, 160), (piezas.crucero(), 16.5, 6900, 200))):
    pieza("barco_%d" % k, pz, mb, desde(an, di), rad(gi))
for k in range(16):
    e_ = rng.uniform(9, 16)
    pieza("velero_%d" % k, piezas.velero(e_), mb, desde(rng.uniform(-30, 24), rng.uniform(4600, 7600)), rad(rng.normal(60, 25)))
for k in range(5):
    pieza("lancha_%d" % k, piezas.lancha(rng.uniform(10, 24)), mb, desde(rng.uniform(-22, 22), rng.uniform(4400, 6400)), rng.uniform(0, 6.28))
po = en_datos(41.3860, 2.2010)
agua = (gm == 1)
cerca = agua & (np.hypot(gx - po[0], gy - po[1]) < 260)
borde = cerca & ~(np.roll(agua, 1, 0) & np.roll(agua, -1, 0) & np.roll(agua, 1, 1) & np.roll(agua, -1, 1) & np.roll(agua, 2, 0) & np.roll(agua, -2, 0))
yy, xx = np.nonzero(borde)
if len(yy):
    am = [piezas.velero(11, False), piezas.velero(14, False), piezas.lancha(12), piezas.lancha(18)]
    qa, ma, ca = [], [], []
    for x, y in zip(gx[yy, xx], gy[yy, xx]):
        for o in (-2.6, 2.4):
            q, m, c = am[rng.integers(0, 4)]
            g = rad(60) + rng.normal(0, .04)
            qa.append(np.stack([q[..., 0] * math.cos(g) - q[..., 1] * math.sin(g) + x + o, q[..., 0] * math.sin(g) + q[..., 1] * math.cos(g) + y - o * .5, q[..., 2]], -1))
            ma.append(m)
            ca.append(c)
    malla("amarres", np.concatenate(qa), mb, np.concatenate(ma), np.concatenate(ca))
    paso("amarres:", len(qa))

# ---------------------------------------------------------------- carrer de Nàpols: aceras, calzada, carriles y pasos de peatones
CL = np.load(os.path.join(D, "mapas", "calles.npz"))
AV = CL["avenidas"].astype(np.float64)
eje_, z_, calz, med_, cru = AV[:, :2], AV[:, 2], float(np.median(AV[:, 3])), float(np.median(AV[:, 4])), AV[:, 5] > .5
t_ = np.gradient(eje_, axis=0)
t_ /= np.hypot(*t_.T)[:, None]
no_ = np.stack([t_[:, 1], -t_[:, 0]], 1)


def banda(o0, o1, dz, sel, a=0.0, b=1.0):
    """Franja a lo largo de la calle entre dos distancias al eje; a y b recortan cada tramo de 2 m."""
    i = np.nonzero(sel[:-1] & sel[1:])[0]
    f0, f1 = eje_[i] * (1 - a) + eje_[i + 1] * a, eje_[i] * (1 - b) + eje_[i + 1] * b
    g0, g1 = z_[i] * (1 - a) + z_[i + 1] * a + dz, z_[i] * (1 - b) + z_[i + 1] * b + dz
    j = lambda P_, o, z: np.column_stack([P_ + no_[i] * o, z])
    return np.stack([j(f0, o1, g0), j(f1, o1, g1), j(f1, o0, g1), j(f0, o0, g0)], 1)


todo, tramo_ = np.ones(len(eje_), bool), ~cru
AS = Mat("calzada")
g = AS.n("NewGeometry").outputs["Position"]
f_ = AS.cuenta("ADD", AS.cuenta("MULTIPLY", AS.ruido(g, .35, 6.0), .055), AS.cuenta("MULTIPLY", AS.ruido(g, 7.0, 3.0), .03))
AS.pon(AS.b.inputs["Base Color"], AS.gris(f_))
AS.b.inputs["Roughness"].default_value = .82
malla("calzada", np.concatenate([banda(-calz, calz, .10, todo), banda(-med_ + .2, -calz, .10, cru), banda(calz, med_ - .2, .10, cru)]), [AS.m])
AC = Mat("acera")
g = AC.n("NewGeometry").outputs["Position"]
AC.pon(AC.b.inputs["Base Color"], AC.gris(AC.cuenta("MULTIPLY_ADD", AC.ruido(g, 1.2, 6.0), .16, .20)))
AC.b.inputs["Roughness"].default_value = .85
malla("acera", np.concatenate([banda(-med_ + .1, -calz, .24, tramo_), banda(calz, med_ - .1, .24, tramo_)]), [AC.m])
pinta = [banda(2.10, 2.22, .115, tramo_), banda(3.98, 4.10, .115, tramo_)]
n4 = np.arange(len(eje_)) % 4
pinta.append(banda(-1.06, -.94, .115, tramo_ & (n4 < 2)))
fin_ = np.nonzero(np.diff(cru.astype(int)))[0]
for i in fin_:  # pasos de peatones a los dos lados de cada cruce
    i0 = i - 3 if cru[i + 1] else i + 2
    s_ = np.zeros(len(eje_), bool)
    s_[max(0, i0):i0 + 3] = True
    for o in np.arange(-calz + .4, calz - .4, 1.0):
        pinta.append(banda(o, o + .5, .118, s_))
malla("pintura", np.concatenate(pinta), [simple("blanco_vial", (.55, .55, .53), .7).m])

# ---------------------------------------------------------------- Sagrada Família
v_, m_, c_ = sagrada.construir()
b = rad(135.55)  # su eje mira al sureste; aquí el norte está girado con la ventana
fx, fy = np.array([math.sin(b), math.cos(b)]), np.array([math.cos(b), -math.sin(b)])
loc = lambda e, n_: (e * R_[0] + n_ * R_[1], e * F[0] + n_ * F[1])
ax, ay = loc(*fy), loc(*fx)
x, y = v_[..., 0] * ax[0] + v_[..., 1] * ay[0] + SF[0], v_[..., 0] * ax[1] + v_[..., 1] * ay[1] + SF[1]
q = np.stack([x, y, v_[..., 2] + 31.4], -1)
hu = Mat("hueco")
hu.pon(hu.b.inputs["Base Color"], (.015, .013, .012, 1))
if CALLE:
    hu.pon(hu.b.inputs["Emission Color"], (1, .55, .22, 1))
    hu.b.inputs["Emission Strength"].default_value = .10
lu = Mat("vidrio_blanco")
lu.pon(lu.b.inputs["Base Color"], (.55, .62, .68, 1))
lu.b.inputs["Roughness"].default_value = .08
if CALLE:
    lu.pon(lu.b.inputs["Emission Color"], (1, .93, .82, 1))
    lu.b.inputs["Emission Strength"].default_value = 5.0
pi_ = mat_piedra()
malla("sagrada", q, [pi_, pi_, hu.m, simple("ceramica", tono=True, rug=.35).m, simple("mosaico", tono=True, rug=.3).m, lu.m], m_, c_)
paso("templo en su sitio, caras:", len(q))

# ---------------------------------------------------------------- árboles
gris_ = Mat("hoja")
i_ = gris_.n("ObjectInfo").outputs["Random"]
gris_.pon(gris_.b.inputs["Base Color"], gris_.mezcla(gris_.mezcla((.060, .082, .026), (.170, .115, .034), i_), (.02, .03, .01), gris_.cuenta("MULTIPLY", gris_.n("TexNoise", {"Scale": 2.0}).outputs[0], .5)))
gris_.b.inputs["Roughness"].default_value = .62
gris_.b.inputs["Subsurface Weight"].default_value = 0
tr = simple("tronco", (.16, .13, .10), .9).m
arcs, arcs_c = bpy.data.collections.new("arboles_tipo"), bpy.data.collections.new("arboles_cerca")
for t in range(10):
    cerca_ = t >= 5  # a menos de 1.200 m se distinguen las hojas: ocho veces más y más pequeñas
    N_ = 125000 if cerca_ else 15000
    dirs = rng.normal(size=(N_, 3))
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    bol = rng.normal(size=(11, 3)) * [.30, .30, .20]
    c = bol[rng.integers(0, 11, N_)] + dirs * rng.uniform(.62, 1.0, (N_, 1)) * [.52, .52, .40]
    if cerca_:  # las hojas se juntan en ramas, con huecos entre ellas
        ram = c[rng.integers(0, N_, 900)]
        c = ram[rng.integers(0, 900, N_)] + rng.normal(size=(N_, 3)) * [.052, .052, .036]
        c = c[np.hypot(c[:, 0], c[:, 1]) < .57]  # sin ramas sueltas por encima de la calzada
        c = c[rng.integers(0, len(c), N_)] + rng.normal(size=(N_, 3)) * .006
    a_ = np.cross(dirs + rng.normal(size=(N_, 3)) * .6, rng.normal(size=(N_, 3)))
    a_ /= np.linalg.norm(a_, axis=1, keepdims=True)
    b_ = np.cross(a_, dirs + rng.normal(size=(N_, 3)) * .5)
    b_ /= np.linalg.norm(b_, axis=1, keepdims=True)
    e_ = rng.uniform(.0045, .0105, (N_, 1)) if cerca_ else rng.uniform(.013, .032, (N_, 1))
    q = np.stack([c - a_ * e_ - b_ * e_, c + a_ * e_ - b_ * e_, c + a_ * e_ + b_ * e_, c - a_ * e_ + b_ * e_], 1)
    S = sagrada.Malla()
    S.torno((0, 0, -1.25), [(.035, 0), (.025, .7), (.012, 1.25)], 6)
    v2, _, _ = S.fin()
    o = malla("arbol_%d" % t, np.concatenate([q, v2]), [gris_.m, tr], np.r_[np.zeros(N_, int), np.ones(len(v2), int)])
    col.objects.unlink(o)
    (arcs_c if cerca_ else arcs).objects.link(o)
AR = C["arboles"].astype(np.float64)
AR = np.concatenate([AR[np.hypot(AR[:, 0], AR[:, 1]) < 1500][:, :5], E["arboles"][:, :5].astype(np.float64)])
ta = (AR[:, :2] - eje_[0]) @ t_.mean(0)
oa = (AR[:, :2] - eje_[0]) @ no_.mean(0)
junto = (ta > -10) & (ta < len(eje_) * 2 + 10) & (np.abs(oa) < 14)
AR = AR[~(junto & (np.abs(oa) < calz - .4))]
junto = junto[~(junto & (np.abs(oa) < calz - .4))]
h_ = AR[:, 3]
rc = np.clip(np.maximum(AR[:, 4] * 1.15, h_ * .30), 1.4, 7.5) * rng.uniform(.9, 1.12, len(AR))
oa = np.abs((AR[:, :2] - eje_[0]) @ no_.mean(0))
rc = np.where(junto, np.minimum(rc, np.maximum(oa - calz + 1.9, 1.3)), rc)  # copas recortadas sobre la acera
esc = np.column_stack([rc * 1.6, rc * 1.6, np.maximum(h_ * .56, 2.2)])  # la copa ocupa .6 del tipo


def reparte(nombre, coleccion, puntos, esc, giro):
    """Una copia de un modelo al azar de la colección en cada punto."""
    n = len(puntos)
    me = bpy.data.meshes.new(nombre)
    me.vertices.add(n)
    me.vertices.foreach_set("co", np.asarray(puntos, np.float32).ravel())
    me.attributes.new("esc", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.broadcast_to(np.asarray(esc, np.float32), (n, 3)).ravel())
    me.attributes.new("giro", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.column_stack([np.zeros((n, 2)), giro]).astype(np.float32).ravel())
    o = bpy.data.objects.new(nombre, me)
    col.objects.link(o)
    ng = bpy.data.node_groups.new(nombre, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    gi, go, iop, ci = N.new("NodeGroupInput"), N.new("NodeGroupOutput"), N.new("GeometryNodeInstanceOnPoints"), N.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = coleccion
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    at = []
    for a in ("esc", "giro"):
        x = N.new("GeometryNodeInputNamedAttribute")
        x.data_type = "FLOAT_VECTOR"
        x.inputs["Name"].default_value = a
        at.append(x)
    ng.links.new(gi.outputs[0], iop.inputs["Points"])
    ng.links.new(ci.outputs[0], iop.inputs["Instance"])
    iop.inputs["Pick Instance"].default_value = True
    ng.links.new(at[1].outputs[0], iop.inputs["Rotation"])
    ng.links.new(at[0].outputs[0], iop.inputs["Scale"])
    ng.links.new(iop.outputs[0], go.inputs[0])
    o.modifiers.new(nombre, "NODES").node_group = ng


pie_, gi_, ce_ = np.column_stack([AR[:, 0], AR[:, 1], AR[:, 2] + h_ - esc[:, 2] * .62]), rng.uniform(0, 6.28, len(AR)), np.hypot(*(AR[:, :2] - MIR).T) < 1200
reparte("arboles", arcs, pie_[~ce_], esc[~ce_], gi_[~ce_])
reparte("arboles_c", arcs_c, pie_[ce_], esc[ce_], gi_[ce_])
paso("árboles:", len(AR))

# coches aparcados
PT = Mat("pintura_coche")
rp = PT.n("ValToRGB")
PT.t.links.new(PT.n("ObjectInfo").outputs["Random"], rp.inputs[0])
rp.color_ramp.interpolation = "CONSTANT"
e = rp.color_ramp.elements
for k, c in enumerate(piezas.PINTURAS):
    x = e[k] if k < 2 else e.new(k / len(piezas.PINTURAS))
    x.position, x.color = k / len(piezas.PINTURAS), (*c, 1)
PT.pon(PT.b.inputs["Base Color"], rp.outputs[0])
PT.b.inputs["Roughness"].default_value = .22
PT.b.inputs["Coat Weight"].default_value = .8
TX = simple("pintura_taxi", tono=True, rug=.25)
mc = [simple("luna", (.02, .024, .028), .05, esp=.9).m, simple("goma", (.02, .02, .02), .8).m, simple("faro", (.62, .62, .60), .2).m, simple("piloto", (.30, .015, .012), .25).m]
coco = bpy.data.collections.new("coches_tipo")
for k, (tp_, tx_) in enumerate(piezas.COCHES):
    q, m, c = piezas.coche(tp_, tx_)
    o = malla("coche_%d" % k, q, [TX.m if tx_ else PT.m, *mc], m, c)
    col.objects.unlink(o)
    coco.objects.link(o)
AP = CL["aparcados"].astype(np.float64)
reparte("aparcados", coco, AP[:, :3] + (0, 0, .11), (1, 1, 1), AP[:, 3] + rng.normal(0, .02, len(AP)))
paso("coches aparcados:", len(AP))

# ---------------------------------------------------------------- farolas
if True:
    # una farola cada 24 m delante de las fachadas que dan a la calle
    w_ = np.where((W[:, 9] < 0) & (W[:, 8] < .5) & (L > 7) & (z0 - zb < 1.5) & (dist < 1560))[0]
    lp_ = []
    for i in w_:
        for t in np.arange(rng.uniform(4, 12), L[i], 24):
            lp_.append((*(P0[i] + u[i] * t + nor[i] * 3.6), zb[i] + 7.0))
    lp_ = np.array(lp_)
    n_ = len(lp_)
    x, y, z_ = lp_.T
    e = .32
    q = np.stack([np.stack([x - e, y + e, z_], 1), np.stack([x + e, y + e, z_], 1), np.stack([x + e, y - e, z_], 1), np.stack([x - e, y - e, z_], 1)], 1)
    malla("farolas", q, [mat_luz("led", 3000, 300.0), mat_luz("sodio", 2050, 260.0)], (rng.random(n_) < .22).astype(int))
    q = prismas(x, y, z_ + .03, np.full(n_, .9), np.full(n_, .4), np.full(n_, .12), np.zeros(n_))
    malla("farolas_cuerpo", q, [mat_luz("bombilla", 3000, 14.0)])
    malla("farolas_palo", prismas(x, y, z_ - 7, np.full(n_, .11), np.full(n_, .11), np.full(n_, 7.0), np.zeros(n_)), [simple("palo", (.10, .10, .11), .5, .5).m])
    # lejos no hace falta cada farola: un punto cada 30 m en las calles, sobre el terreno medido
    lz = rng.uniform((-3600, 1560), (2300, 4300), (26000, 2))
    ix_, iy_ = ((lz[:, 0] - gx0) / gp).astype(int).clip(0, gz.shape[1] - 1), ((lz[:, 1] - gy0) / gp).astype(int).clip(0, gz.shape[0] - 1)
    lz = np.column_stack([lz, gz[iy_, ix_] + 7.5])[(gm[iy_, ix_] == 0) & (np.hypot(*(lz - MIR).T) > 1580)]
    x, y, zl = lz.T
    e = .9
    malla("farolas_lejos", np.stack([np.stack([x - e, y - .1, zl], 1), np.stack([x + e, y - .1, zl], 1), np.stack([x + e, y, zl + .9], 1), np.stack([x - e, y, zl + .9], 1)], 1), [mat_luz("led_lejos", 3000, 60.0), mat_luz("sodio_lejos", 2050, 55.0)], (rng.random(len(lz)) < .3).astype(int))
    # focos del templo
    for a_ in np.linspace(0, 6.28, 9)[:-1] if CALLE else ():
        l = bpy.data.lights.new("foco", "SPOT")
        l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = 95000, (1, .72, .42), rad(75), .8, 1.5
        o = bpy.data.objects.new("foco", l)
        p_ = np.array([SF[0] + 62 * math.cos(a_), SF[1] + 62 * math.sin(a_), 36.0])
        o.location = p_
        from mathutils import Vector
        o.rotation_euler = Vector((SF[0] - p_[0], SF[1] - p_[1], 78.0 - p_[2])).to_track_quat("-Z", "Y").to_euler()
        col.objects.link(o)
    paso("farolas:", n_)

# ---------------------------------------------------------------- cielo, sol y cámara
wo = bpy.data.worlds.new("cielo")
scene.world = wo
wo.use_nodes = True
t = wo.node_tree
bg = t.nodes["Background"]
rumbo = lambda b_: rad(b_ - 119.0)  # respecto al eje de la ventana
if MODO in ("calle", "ventanas", "azar", "mascaras") or MODO.startswith("sol:"):
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0, 0, 0, 1), 0.0
    if MODO.startswith("sol:"):
        az_, el_ = (float(v) for v in MODO[4:].split(","))
        l = bpy.data.lights.new("sol", "SUN")
        l.energy, l.angle, l.color = math.pi, rad(.55), (1, 1, 1)  # un blanco de frente al sol vale 1
        o = bpy.data.objects.new("sol", l)
        from mathutils import Vector
        a_ = rumbo(az_)
        o.rotation_euler = Vector((-math.sin(a_) * math.cos(rad(el_)), -math.cos(a_) * math.cos(rad(el_)), -math.sin(rad(el_)))).to_track_quat("-Z", "Y").to_euler()
        col.objects.link(o)
elif MODO == "cielo":
    # bóveda blanca uniforme; por debajo del horizonte, lo que devolvería el suelo
    tc_, sp = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeSeparateXYZ")
    rp = t.nodes.new("ShaderNodeMapRange")
    t.links.new(tc_.outputs["Generated"], sp.inputs[0])
    t.links.new(sp.outputs[2], rp.inputs[0])
    for k, v in enumerate((-.02, .02, .3, 1.0), 1):
        rp.inputs[k].default_value = v
    bg.inputs[0].default_value = (1, 1, 1, 1)
    t.links.new(rp.outputs[0], bg.inputs[1])
elif NOCHE:
    tc_ = t.nodes.new("ShaderNodeTexCoord")
    sp = t.nodes.new("ShaderNodeSeparateXYZ")
    rp = t.nodes.new("ShaderNodeValToRGB")
    t.links.new(tc_.outputs["Generated"], sp.inputs[0])
    t.links.new(sp.outputs[2], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (.030, .024, .024, 1)
    e[1].position, e[1].color = 1.0, (.0022, .0032, .0065, 1)
    for p_, c in ((.05, (.019, .018, .022, 1)), (.22, (.0065, .0078, .0125, 1))):
        x = e.new(p_)
        x.color = c
    t.links.new(rp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1.0
else:
    # primera hora de la tarde de diciembre; el cielo es una foto (Poly Haven, CC0) girada para que su sol caiga donde el nuestro
    az_, el_ = 196.0, 24.0
    im = bpy.data.images.load(os.path.join(D, "materiales", "kloofendal_48d_partly_cloudy_puresky.exr"))
    ev = t.nodes.new("ShaderNodeTexEnvironment")
    ev.image = im
    mp, tc_ = t.nodes.new("ShaderNodeMapping"), t.nodes.new("ShaderNodeTexCoord")
    mp.inputs["Rotation"].default_value = (0, 0, rad(270.0 - 214.0 + az_ - 119.0 - 180.0))
    t.links.new(tc_.outputs["Generated"], mp.inputs[0])
    t.links.new(mp.outputs[0], ev.inputs[0])
    mn = t.nodes.new("ShaderNodeVectorMath")
    mn.operation = "MINIMUM"
    mn.inputs[1].default_value = (2.2, 2.2, 2.2)  # sin el disco solar: el sol es una luz aparte
    t.links.new(ev.outputs[0], mn.inputs[0])
    t.links.new(mn.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1.0
    l = bpy.data.lights.new("sol", "SUN")
    l.energy, l.angle, l.color = 6.0, rad(.55), (1.0, .83, .63)
    o = bpy.data.objects.new("sol", l)
    from mathutils import Vector
    a_ = rumbo(az_)
    o.rotation_euler = Vector((-math.sin(a_) * math.cos(rad(el_)), -math.cos(a_) * math.cos(rad(el_)), -math.sin(rad(el_)))).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(o)

cd = bpy.data.cameras.new("cam")
cd.clip_start, cd.clip_end = .5, 90000
cam = bpy.data.objects.new("cam", cd)
cam.location = (*MIR, OJO)
cam.rotation_euler = (rad(90 + CABECEO), 0, rad(-GIRO - GIRO_M))
if PANO:
    cd.type = "PANO"
    cd.panorama_type = "EQUIRECTANGULAR"
    cd.longitude_min, cd.longitude_max, cd.latitude_min, cd.latitude_max = (rad(x) for x in CAMPO)
else:
    cd.sensor_width = 36
    cd.angle = rad(CAMPO[0])
col.objects.link(cam)
scene.camera = cam

grafica(scene, SPP, ANCHO, round(ANCHO * RAZON / 2) * 2, SALIDA, .012)
if AZAR:  # números, no luz: sin rebotes ni limpieza de ruido que los mezcle
    c = scene.cycles
    c.max_bounces = c.diffuse_bounces = c.glossy_bounces = 0
    c.use_denoising = False
    c.pixel_filter_type, c.filter_width = "BOX", .01  # cada píxel, una sola ventana
    c.max_bounces = c.diffuse_bounces = c.glossy_bounces = c.transmission_bounces = 0
    for m in bpy.data.materials:  # todo negro mate menos el número de cada ventana: nada refleja nada
        m.cycles.emission_sampling = "NONE"
        for nd in m.node_tree.nodes if m.node_tree else ():
            if nd.type == "BSDF_PRINCIPLED":
                for k in ("Base Color", "Metallic", "Specular IOR Level", "Transmission Weight", "Coat Weight", "Sheen Weight"):
                    for li in list(nd.inputs[k].links):
                        m.node_tree.links.remove(li)
                    nd.inputs[k].default_value = (0, 0, 0, 1) if k == "Base Color" else 0.0
if CAPA:
    scene.render.film_transparent = MODO != "mascaras"  # el cielo no se dibuja: solo ilumina
    bpy.data.objects["mar"].visible_camera = MODO == "mascaras"
if MODO == "mascaras":
    def plano_(n, c):
        m = Mat(n)
        m.b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        m.b.inputs["Specular IOR Level"].default_value = 0
        m.b.inputs["Emission Color"].default_value = (*c, 1)
        m.b.inputs["Emission Strength"].default_value = 1.0
        return m.m
    ne_, ve_m, az_m = plano_("m_negro", (0, 0, 0)), plano_("m_mar", (0, 1, 0)), plano_("m_calzada", (0, 0, 1))
    for me in bpy.data.meshes:
        for i in range(len(me.materials)):
            me.materials[i] = {"mar": ve_m, "calzada": az_m, "pintura": az_m}.get(me.name, ne_)
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 0, 0, 1), 1.0
    c = scene.cycles
    c.max_bounces = c.diffuse_bounces = c.glossy_bounces = 0
    c.use_denoising = False
rd = scene.render
paso("a la gráfica: %d x %d, %d muestras" % (rd.resolution_x, rd.resolution_y, SPP))
bpy.ops.render.render(write_still=True)
paso("hecho")
