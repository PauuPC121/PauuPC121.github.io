# Taller de la oficina: formas (las de escritorio.py y otras nuevas) y materiales. Lo usan aparatos.py y sala.py.
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector, noise

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from nodos import Mat, rad

# ---------------------------------------------------------------- formas de escritorio.py
_a = sys.argv
sys.argv = ["blender", "--", os.environ.get("TEMP", ".")]
_g = {"__name__": "base", "__file__": os.path.join(AQUI, "escritorio.py")}
exec(compile(open(os.path.join(AQUI, "escritorio.py"), encoding="utf8").read().split("# ------------------------------------------------------------------ habitación")[0], "escritorio.py", "exec"), _g)
sys.argv = _a
scene, col, mats = _g["scene"], _g["col"], _g["mats"]
FIN = bpy.data.collections.new("terminado")
_shade = _g["shade"]


def shade(o, ang=35):
    """Como la de escritorio.py, pero aparta lo terminado: Blender recalcula la escena entera con cada pieza y así solo ve una."""
    _shade(o, ang)
    for x in list(col.objects):
        FIN.objects.link(x)
        col.objects.unlink(x)
    return o


_g["shade"] = shade
box, slab, lathe, tube, panel, obj, rrect, place = (_g[k] for k in ("box", "slab", "lathe", "tube", "panel", "obj", "rrect", "place"))
random.seed(11)


def nombre(o):
    return o.name.split(".")[0]


def texto(t, tam, loc, mat, rot=(0, 0, 0), alin="CENTER", grueso=0.0, estira=1.0):
    cu = bpy.data.curves.new("letra", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude = t, tam, alin, "CENTER", grueso
    cu.materials.append(mats[mat])
    o = bpy.data.objects.new("letra", cu)
    o.location, o.rotation_euler, o.scale = loc, rot, (estira, 1, 1)
    col.objects.link(o)
    return o


def junta(name, bm, mat, ang=35, loc=(0, 0, 0), rot=(0, 0, 0)):
    return shade(obj(name, bm, mat, 1, True, "static", loc, rot), ang)


def cubos(name, lista, mat, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Muchas cajas rectas en una sola pieza: aletas, lamas, rejillas. lista = [(tamaño, centro)]."""
    bm = bmesh.new()
    for t, c in lista:
        for v in bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*t, 1)))["verts"]:
            pass
    o = obj(name, bm, mat, 1, False, "static", loc, rot)
    return o


def placa(name, pts, t, mat, loc=(0, 0, 0), rot=(0, 0, 0), bev=.0008, huecos=(), seg=2):
    """Plancha recortada: contorno en XY con grosor t hacia +Z y agujeros redondos (x, y, r)."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in pts])
    e = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, t), verts=[v for v in e["geom"] if isinstance(v, bmesh.types.BMVert)])
    o = obj(name, bm, mat, 1, True, "static")
    bpy.context.view_layer.objects.active = o
    cor = []
    for x, y, r in huecos:
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, segments=64, radius1=r, radius2=r, depth=t * 4, matrix=Matrix.Translation((x, y, t / 2)))
        c = obj("corte", b2, mat, 1, False, "static")
        m = o.modifiers.new("b", "BOOLEAN")
        m.object, m.operation, m.solver = c, "DIFFERENCE", "EXACT"
        cor.append(c)
    if bev:
        m = o.modifiers.new("c", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = bev, seg, "ANGLE", rad(50)
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    for c in cor:
        bpy.data.objects.remove(c)
    shade(o, 32)
    o.location, o.rotation_euler = loc, rot
    return o


def barre(name, camino, secc, mat, lado=(0, 0, 1), cerrado=False, ang=40):
    """Lleva una sección 2D (u, v) por un camino de puntos. lado = dirección aproximada de v."""
    P = [Vector(p) for p in camino]
    n = len(P)
    bm = bmesh.new()
    an = []
    for i, p in enumerate(P):
        d = (P[(i + 1) % n] - P[i - 1]) if cerrado else (P[min(i + 1, n - 1)] - P[max(i - 1, 0)])
        d.normalize()
        w = Vector(lado(i / (n - 1)) if callable(lado) else lado)
        u = d.cross(w).normalized()
        v = u.cross(d).normalized()
        an.append([bm.verts.new(p + u * a + v * b) for a, b in secc])
    m = len(secc)
    for a, b in zip(an, an[1:] + ([an[0]] if cerrado else [])):
        for i in range(m):
            bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]))
    if not cerrado:
        bm.faces.new(an[0][::-1])
        bm.faces.new(an[-1])
    return junta(name, bm, mat, ang)


def arco(cx, cz, r, a0, a1, n=40, y=0.0):
    return [(cx + r * math.cos(rad(a0 + (a1 - a0) * i / n)), y, cz + r * math.sin(rad(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def tornillo(loc, r=.0022, rot=(0, 0, 0), mat="cromo"):
    """Tornillo de cabeza cilíndrica con hueco hexagonal."""
    a = lathe("tornillo", [(0, r * .25), (r * .52, r * .25), (r * .52, r * .62), (r * .86, r * .62), (r, r * .48), (r, 0)], loc, mat, seg=24, rot=rot)
    b = lathe("tornillo", [(0, r * .30), (r * .50, r * .30)], loc, "goma", seg=6, rot=rot)
    return [a, b]


def cable(pts, r=.0024, mat="goma", res=14):
    return tube("cable", pts, r, mat, seg=12, res=res)


def cae(a, b, alto=.004, fuera=True, lado=0.0):
    """Puntos de un cable que baja a la mesa, serpentea y se va por detrás."""
    (x, y, z), (x2, y2) = a, b
    p = [(x, y, z), (x + .002, y + .028, max(alto, z * .35)), (x + lado, y + .075, alto)]
    m = ((x + x2) / 2 + lado * 1.4, (y + y2) / 2 + .02, alto)
    p += [m, (x2, y2, alto)]
    return p + ([(x2 + .004, y2 + .030, -.006), (x2 + .006, y2 + .036, -.14)] if fuera else [])


# ---------------------------------------------------------------- materiales
objeto = lambda M: M.n("TexCoord").outputs["Object"]
mundo = lambda M: M.n("NewGeometry").outputs["Position"]


def rehace(n):
    M = Mat(n, mats[n]) if n in mats else Mat(n)
    mats[n] = M.m
    return M


def huellas(M, base, var=.12, esc=9.0):
    """Rugosidad con zonas tocadas y polvo fino: nada real es uniforme."""
    p = mundo(M)
    a = M.rampa(M.ruido(p, esc, 6, .6), .38, .68)
    b = M.rampa(M.ruido(p, esc * 23, 3, .7), .45, .75)
    return M.cuenta("ADD", M.cuenta("MULTIPLY_ADD", a, var, base - var * .4), M.cuenta("MULTIPLY", b, var * .35))


def polvo(M, color, f=.16):
    """Motas claras sobre lo que mira hacia arriba."""
    p = mundo(M)
    z = M.n("SeparateXYZ", {0: M.n("NewGeometry").outputs["Normal"]}).outputs[2]
    a = M.cuenta("MULTIPLY", M.rampa(M.ruido(p, 1300, 3, .8), .60, .76), M.rampa(M.ruido(p, 7, 4), .35, .8))
    return M.mezcla(color, (.42, .40, .37), M.cuenta("MULTIPLY", M.cuenta("MULTIPLY", a, M.rampa(z, .3, .9)), f))


def liso(n, c, rug, var=.10, grano=0.0, metalico=0.0, capa=0.0, escala=5200, dist=.00006, espec=None, motas=.0):
    M = rehace(n)
    M.pon("Base Color", polvo(M, c, motas) if motas else c)
    M.pon("Metallic", metalico)
    M.pon("Roughness", huellas(M, rug, var))
    if capa:
        M.pon("Coat Weight", capa)
        M.pon("Coat Roughness", .10)
    if espec is not None:
        M.pon("Specular IOR Level", espec)
    if grano:
        M.pon("Normal", M.n("Bump", {"Strength": grano, "Distance": dist, "Height": M.ruido(mundo(M), escala, 2)}).outputs[0])
    return M


liso("aluminio", (.36, .365, .38), .36, .07, .30, 1)
liso("grafito", (.075, .077, .083), .40, .08, .30, 1)
liso("titanio", (.27, .255, .24), .34, .07, .25, 1)
liso("cobre", (.62, .30, .18), .28, .1, 0, 1)
liso("acero", (.022, .023, .025), .46, .12, .5, 1)
liso("cromo", (.80, .81, .83), .07, .10, 0, 1)
liso("metal", (.030, .031, .034), .42, .10, .45, 0, motas=.30)   # chapa pintada al polvo
liso("negro", (.014, .014, .016), .40, .12, .20, motas=.30)
liso("negro_brillo", (.006, .006, .008), .10, .10, 0, motas=.35)
liso("goma", (.012, .012, .013), .72, .12)
liso("caucho", (.020, .020, .021), .66, .14, .9, escala=2600, dist=.0002, motas=.35)
liso("pala", (.17, .175, .19), .34, .08, .1)
liso("silicona", (.055, .056, .060), .55, .08)
liso("tecla", (.016, .016, .018), .62, .12, .25, escala=7000, espec=.12, motas=.15)
liso("tecla2", (.036, .036, .040), .62, .12, .25, escala=7000, espec=.2, motas=.15)
liso("beis", (.56, .50, .375), .50, .10, .55, escala=2600, dist=.00010, motas=.2)
liso("beis2", (.36, .325, .25), .54, .10, .55, escala=2600, dist=.00010, motas=.2)
liso("gris_pc", (.30, .285, .25), .5, .1, .4, escala=2600, dist=.0001)
liso("blanco", (.62, .61, .58), .42, .1)
liso("esmalte", (.78, .76, .70), .22, .06)
liso("letra", (.62, .63, .66), .5, .05)
liso("letra2", (.055, .055, .06), .5, .05)
liso("tinta", (.03, .03, .035), .7, .05)
liso("rojo", (.45, .035, .025), .42, .1)
liso("hueso", (.60, .57, .50), .85, .05)
for n, c in (("tela_a", (.055, .075, .085)), ("tela_b", (.16, .045, .035)), ("tela_c", (.21, .17, .11)), ("tela_d", (.030, .032, .038)), ("tela_e", (.27, .26, .235))):
    liso(n, c, .85, .06, .7, escala=1700, dist=.0004)
liso("floppy", (.018, .019, .024), .42, .1, .4, escala=2600)
M = rehace("cinta")
M.pon("Base Color", (.33, .20, .09))
M.pon("Roughness", M.cuenta("ADD", huellas(M, .12, .1, 40), 0))
M.pon("Normal", M.n("Bump", {"Strength": .25, "Distance": .0008, "Height": M.ruido(mundo(M), (30, 160, 60), 3)}).outputs[0])

M = rehace("papel")
M.pon("Base Color", (.72, .69, .62))
M.pon("Roughness", .9)
M.pon("Normal", M.n("Bump", {"Strength": .35, "Distance": .0004, "Height": M.ruido(objeto(M), (6, 6, 2400), 2)}).outputs[0])
M = rehace("hojas")  # canto de un libro cerrado
M.pon("Base Color", M.mezcla((.66, .61, .50), (.50, .44, .34), M.ruido(objeto(M), (3, 3, 1500), 2)))
M.pon("Roughness", .9)
M.pon("Normal", M.n("Bump", {"Strength": .6, "Distance": .0005, "Height": M.ruido(objeto(M), (3, 3, 1900), 2)}).outputs[0])
M = rehace("carton")
p = mundo(M)
c = M.mezcla((.36, .235, .135), (.25, .155, .085), M.rampa(M.ruido(p, (30, 30, 260), 6, .7), .35, .7))
c = M.mezcla(c, (.20, .12, .065), M.cuenta("MULTIPLY", M.rampa(M.ruido(p, 900, 3, .8), .62, .72), .6))
M.pon("Base Color", c)
M.pon("Roughness", .88)
M.pon("Normal", M.n("Bump", {"Strength": .3, "Distance": .0006, "Height": M.ruido(p, (420, 420, 24), 3)}).outputs[0])


def textura(n, base, esc, tinte, fuerza=.8, seco=0.0, relieve=.6, caja=.3, suma=None, vec=None):
    M = rehace(n)
    M.pbr(base, M.n("Mapping", {"Vector": (vec or mundo)(M), "Scale": (esc,) * 3}).outputs[0], tinte, fuerza, seco, relieve, caja)
    return M


def materiales_foto():
    """Los que salen de fotografías (Poly Haven, CC0): necesitan Mat.carpeta."""
    textura("cuero", "brown_leather", 5, (.085, .040, .024), .8, -.05, .9, vec=objeto)
    textura("alfombrilla", "brown_leather", 3.1, (.030, .029, .031), .7, .02, .8)
    textura("almohadilla", "brown_leather", 9, (.022, .021, .022), .6, .02, .5)
    textura("piedra", "concrete_wall_008", .9, (.42, .40, .375), .7, -.12, .45, .2)
    textura("yeso", "white_plaster_rough_02", .7, (.46, .43, .39), .5, 0, .7, .2)
    textura("lino", "rough_linen", 5.5, (.40, .375, .33), .8, 0, .5, .2)
    textura("lino_oscuro", "rough_linen", 6.5, (.10, .105, .115), .8, 0, .5, .2)
    textura("boveda", "red_bricks_02", .55, (.44, .30, .21), .7, 0, .9, .2)
    textura("tierra", "clay_floor_001", 6, (.045, .032, .022), .9, .1, 1.0, .3)
    # ladrillo pintado de gris carbón, con desconchones donde asoma el barro
    M = rehace("ladrillo")
    v = M.n("Mapping", {"Vector": mundo(M), "Scale": (.62,) * 3, "Rotation": (0, 0, 0)}).outputs[0]
    c = M.pbr("painted_brick", v, (.165, .166, .172), .75, -.10, 1.1, .12)
    M = rehace("parque")  # roble ahumado en espiga
    v = M.n("Mapping", {"Vector": mundo(M), "Scale": (.78,) * 3}).outputs[0]
    c = M.pbr("herringbone_parquet", v, None, 1, -.02, .7, .15)
    M.pon("Base Color", M.mezcla(M.n("HueSaturation", {"Saturation": .62, "Value": .42, "Color": c}).outputs[0], (.30, .29, .27), M.cuenta("MULTIPLY", M.rampa(M.ruido(mundo(M), 3, 6, .7), .5, .8), .05)))
    M.pon("Coat Weight", .22)
    M.pon("Coat Roughness", .20)
    mats["nogal"] = nogal()


def nogal():
    M = Mat("nogal")
    p = mundo(M)
    r = M.n("ObjectInfo").outputs["Random"]
    d = M.n("CombineXYZ", {0: M.cuenta("MULTIPLY", r, 7.31), 1: M.cuenta("MULTIPLY", r, 3.17), 2: 0.0}).outputs[0]
    v = M.n("VectorMath", {0: p, 1: d}, operation="ADD").outputs[0]
    gir = M.n("Mapping", {"Vector": v, "Scale": (.92, 1.0, 1.0), "Rotation": (0, 0, rad(90))}).outputs[0]
    P = Mat.carpeta + "/"
    a = M.img(P + "black_walnut_veneer_01_color.jpg", gir, caja=.25)
    b = M.img(P + "smoked_walnut_veneer_color.jpg", M.n("Mapping", {"Vector": gir, "Location": (.37, .21, 0)}).outputs[0], caja=.25)
    c = M.mezcla(a, b, M.rampa(M.ruido(v, (.8, 2.4, 1), 3), .42, .60))
    k = M.cuenta("MULTIPLY_ADD", M.cuenta("FRACT", M.cuenta("MULTIPLY", r, 13.7)), .26, .44)  # cada tabla tiene su tono
    c = M.mezcla(c, M.gris(k), 1.0, "MULTIPLY")
    # cercos de taza: aros finos y rotos
    for x, y, ra in ((.735, .185, .0385), (.985, -.255, .0385), (-.52, -.205, .0370)):
        q = M.n("VectorMath", {0: p, 1: (x, y, 0)}, operation="DISTANCE").outputs["Value"]
        aro = M.cuenta("SUBTRACT", 1.0, M.rampa(M.cuenta("ABSOLUTE", M.cuenta("SUBTRACT", q, ra)), .0004, .0017))
        c = M.mezcla(c, (.030, .017, .010), M.cuenta("MULTIPLY", M.cuenta("MULTIPLY", aro, M.rampa(M.ruido(p, 34, 3), .40, .62)), .55))
    pol = M.cuenta("MULTIPLY", M.rampa(M.ruido(p, 950, 3, .8), .60, .78), M.rampa(M.ruido(p, 5, 4), .35, .8))
    M.pon("Base Color", M.mezcla(c, (.34, .32, .30), M.cuenta("MULTIPLY", pol, .20)))
    rg = M.n("SeparateColor", {0: M.img(P + "black_walnut_veneer_01_rough.jpg", gir, True, caja=.25)}).outputs[0]
    M.pon("Roughness", M.cuenta("ADD", M.cuenta("MULTIPLY_ADD", rg, .45, .16), M.cuenta("MULTIPLY", huellas(M, .10, .16, 6), .8)))
    M.pon("Normal", M.n("NormalMap", {"Strength": .55, "Color": M.img(P + "black_walnut_veneer_01_normal.jpg", gir, True, caja=.25)}).outputs[0])
    M.pon("Coat Weight", .16)
    M.pon("Coat Roughness", .22)
    return M.m


# cromo moleteado: rombos en relieve alrededor del eje Z de la pieza
M = rehace("moleteado")
s = M.n("SeparateXYZ", {0: objeto(M)}).outputs
an = M.cuenta("MULTIPLY", M.cuenta("ARCTAN2", s[1], s[0]), 26.0)
zz = M.cuenta("MULTIPLY", s[2], 1750.0)
alto = M.cuenta("MINIMUM", M.cuenta("ABSOLUTE", M.cuenta("SINE", M.cuenta("ADD", an, zz))), M.cuenta("ABSOLUTE", M.cuenta("SINE", M.cuenta("SUBTRACT", an, zz))))
alto = M.cuenta("MULTIPLY", alto, M.cuenta("SUBTRACT", 1.0, M.rampa(M.cuenta("ABSOLUTE", s[2]), .042, .045)))
M.pon("Base Color", (.70, .71, .73))
M.pon("Metallic", 1.0)
M.pon("Roughness", huellas(M, .20, .12))
M.pon("Normal", M.n("Bump", {"Strength": .9, "Distance": .0006, "Height": alto}).outputs[0])


def perforado(n, base, paso, radio, plano="XZ", metalico=0.0, rug=.45):
    """Chapa con agujeritos al tresbolillo (dibujados, no modelados)."""
    M = rehace(n)
    s = M.n("SeparateXYZ", {0: objeto(M)}).outputs
    u, v = s["XYZ".index(plano[0])], s["XYZ".index(plano[1])]
    f = M.cuenta("DIVIDE", v, paso * .866)
    fila = M.cuenta("FLOOR", f)
    u2 = M.cuenta("ADD", M.cuenta("DIVIDE", u, paso), M.cuenta("MULTIPLY", fila, .5))
    dx = M.cuenta("SUBTRACT", M.cuenta("FRACT", u2), .5)
    dy = M.cuenta("MULTIPLY", M.cuenta("SUBTRACT", M.cuenta("FRACT", f), .5), .866)
    d = M.cuenta("SQRT", M.cuenta("ADD", M.cuenta("MULTIPLY", dx, dx), M.cuenta("MULTIPLY", dy, dy)))
    k = M.rampa(d, radio * .86, radio * 1.06)
    M.pon("Base Color", M.mezcla((.002, .002, .002), base, k))
    M.pon("Metallic", M.cuenta("MULTIPLY", k, metalico))
    M.pon("Roughness", M.mezcla((1, 1, 1), M.gris(huellas(M, rug, .1)), k))
    M.pon("Specular IOR Level", M.cuenta("MULTIPLY", k, .5))
    M.pon("Normal", M.n("Bump", {"Strength": .8, "Distance": .0006, "Height": k}).outputs[0])


perforado("chapa_perf", (.030, .031, .034), .0060, .36, "YZ")
perforado("altavoz", (.30, .305, .32), .00135, .30, "XY", 1.0, .4)

M = rehace("trenza")  # funda textil trenzada
s = M.n("SeparateXYZ", {0: mundo(M)}).outputs
t = M.cuenta("ADD", M.cuenta("ADD", s[0], s[1]), s[2])
w = M.cuenta("ABSOLUTE", M.cuenta("SINE", M.cuenta("MULTIPLY", t, 2600.0)))
M.pon("Base Color", M.mezcla((.020, .020, .022), (.085, .085, .092), w))
M.pon("Roughness", .75)
M.pon("Normal", M.n("Bump", {"Strength": .7, "Distance": .0004, "Height": w}).outputs[0])
M = rehace("trenza_clara")
s = M.n("SeparateXYZ", {0: mundo(M)}).outputs
w = M.cuenta("ABSOLUTE", M.cuenta("SINE", M.cuenta("MULTIPLY", M.cuenta("ADD", M.cuenta("ADD", s[0], s[1]), s[2]), 2600.0)))
M.pon("Base Color", M.mezcla((.40, .39, .36), (.62, .61, .58), w))
M.pon("Roughness", .8)
M.pon("Normal", M.n("Bump", {"Strength": .7, "Distance": .0004, "Height": w}).outputs[0])

M = rehace("pcb")  # placa base: pistas y soldaduras
p = objeto(M)
v1 = M.n("TexBrick", {"Vector": M.n("Mapping", {"Vector": p, "Scale": (90,) * 3, "Rotation": (rad(90), 0, 0)}).outputs[0], "Color1": (.010, .016, .018, 1), "Color2": (.016, .024, .026, 1), "Mortar": (.05, .055, .05, 1), "Mortar Size": .03}).outputs[0]
M.pon("Base Color", v1)
M.pon("Roughness", .38)

M = rehace("vidrio")  # lámina de cristal fina: transparente con el reflejo justo
fr = M.n("Fresnel", {"IOR": 1.5}).outputs[0]
g1, tr = M.n("BsdfGlossy", {"Roughness": 0.0, "Color": (1, 1, 1)}), M.n("BsdfTransparent", {0: (.93, .945, .95)})
M.t.links.new(M.n("MixShader", {0: fr, 1: tr.outputs[0], 2: g1.outputs[0]}).outputs[0], M.sal.inputs[0])

M = rehace("loza")
p = mundo(M)
pec = M.rampa(M.n("TexVoronoi", {"Vector": p, "Scale": 420.0}).outputs[0], .10, .16)
M.pon("Base Color", M.mezcla((.05, .035, .025), M.mezcla((.50, .47, .41), (.40, .36, .30), M.ruido(p, 60, 4)), pec))
M.pon("Roughness", huellas(M, .26, .12, 30))
M.pon("Coat Weight", .5)
M.pon("Coat Roughness", .08)
M.pon("Normal", M.n("Bump", {"Strength": .25, "Distance": .0006, "Height": M.ruido(p, (30, 30, 320), 3)}).outputs[0])
M = rehace("cafe")
M.pon("Base Color", (.018, .008, .004))
M.pon("Roughness", .06)
M = rehace("pantalla_tela")  # pantalla de lámpara: deja pasar la luz
M.pon("Base Color", (.72, .66, .55))
M.pon("Roughness", .9)
M.pon("Transmission Weight", 0.0)
tl, df = M.n("BsdfTranslucent", {0: (.72, .62, .46)}), M.n("BsdfDiffuse", {0: (.55, .50, .42)})
M.t.links.new(M.n("MixShader", {0: .55, 1: df.outputs[0], 2: tl.outputs[0]}).outputs[0], M.sal.inputs[0])

# pantallas apagadas: cristal negro; la web dibuja encima lo que enseñan
for n in [k for k in mats if k.startswith("pant_") and k not in ("pant_led", "pant_bombilla")]:
    M = rehace(n)
    M.pon("Base Color", (.006, .006, .008))
    M.pon("Roughness", huellas(M, .055, .05, 12))
    M.pon("Coat Weight", .3)
M = rehace("pant_led")
M.pon("Base Color", (.30, .30, .31))
M.pon("Roughness", .35)
M.pon("Emission Color", (1, 1, 1))
M.pon("Emission Strength", 0.0)
M = rehace("pant_bombilla")
M.pon("Base Color", (.75, .72, .66))
M.pon("Roughness", .35)
M.pon("Emission Color", (1, .60, .28))
M.pon("Emission Strength", 0.0)


def pegatina(n, archivo, rug=.30):
    """Vinilo impreso y troquelado: la transparencia del PNG recorta la pegatina."""
    M = rehace(n)
    t = M.n("TexImage", {"Vector": M.n("TexCoord").outputs["UV"]}, image=bpy.data.images.load(archivo, check_existing=True))
    M.pon("Base Color", M.mezcla(M.mezcla((0, 0, 0), t.outputs[0], .82), (.012, .012, .013), M.n("NewGeometry").outputs["Backfacing"]))  # el dorso, oscuro: si no, dentro de la caja se refleja el dibujo del revés
    M.pon("Alpha", t.outputs[1])
    M.pon("Roughness", rug)


def imagen(n, archivo, rug=.55):
    """Papel impreso: la imagen va con las UV del panel."""
    M = rehace(n)
    im = bpy.data.images.load(archivo, check_existing=True)
    M.pon("Base Color", M.mezcla((0, 0, 0), M.n("TexImage", {"Vector": M.n("TexCoord").outputs["UV"]}, image=im).outputs[0], .80))
    M.pon("Roughness", rug)
