# Primer escritorio, en baja resolución. Ya no se renderiza: de aquí salen las formas y las medidas que usan taller.py, aparatos.py y retro.py.
# Unidades: metros. x = derecha, y = hacia la ventana, z = arriba. El tablero está en z = 0.
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = args[0] if args else "."
MODE = args[1] if len(args) > 1 else "vista"
os.makedirs(OUT, exist_ok=True)
random.seed(7)
rad = math.radians

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection

# ------------------------------------------------------------------ materiales
# nombre: (color base, metal, rugosidad). El aspecto final se ajusta en Three.js por nombre.
MATS = {
    "laca": ((.012, .012, .016), 0, .25), "cromo": ((.80, .82, .86), 1, .12), "metal": ((.055, .058, .068), 1, .42),
    "aluminio": ((.32, .33, .36), 1, .34), "negro": ((.018, .018, .021), 0, .45), "goma": ((.010, .010, .012), 0, .8),
    "tecla": ((.022, .022, .026), 0, .5), "beis": ((.60, .54, .42), 0, .5), "beis2": ((.40, .36, .28), 0, .55),
    "papel": ((.86, .84, .79), 0, .9), "carton": ((.42, .28, .16), 0, .85), "ceramica": ((.045, .048, .06), 0, .22),
    "placa": ((.012, .03, .03), 0, .5), "pared": ((.03, .03, .036), 0, .9), "cuero": ((.05, .022, .016), 0, .6),
}
mats = {}
for n, (c, m, r) in MATS.items():
    mt = bpy.data.materials.new(n)
    mt.use_nodes = True
    b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Metallic"].default_value = m
    b.inputs["Roughness"].default_value = r
    mats[n] = mt


def emisor(n, c=(1, 1, 1), s=1.0):
    mt = bpy.data.materials.new(n)
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission")
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value = (*c, 1)
    e.inputs[1].default_value = s
    nt.links.new(e.outputs[0], o.inputs[0])
    mats[n] = mt
    return mt


# ------------------------------------------------------------------ utilidades
STATIC, MOVING, SCREENS = [], [], []


def obj(name, bm, mat, dens=1.0, smooth=True, group="static", loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    me.materials.append(mats[mat])
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o.location = loc
    o.rotation_euler = rot
    o["dens"] = dens
    col.objects.link(o)
    {"static": STATIC, "moving": MOVING, "screen": SCREENS}[group].append(o)
    return o


def shade(o, ang=35):
    bpy.context.view_layer.objects.active = o
    for x in bpy.context.selected_objects:
        x.select_set(False)
    o.select_set(True)
    bpy.ops.object.shade_auto_smooth(angle=rad(ang))
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    return o


def box(name, size, loc, mat, rot=(0, 0, 0), bev=.003, seg=2, dens=1.0, group="static"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bev:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, min(size) * .49), segments=seg, profile=.5, affect="EDGES")
    return shade(obj(name, bm, mat, dens, True, group, loc, rot))


def rrect(w, h, r, n=6):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = rad(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def slab(name, w, h, r, d, loc, mat, rot=(0, 0, 0), bev=.001, seg=2, dens=1.0, group="static", n=6):
    """Losa de esquinas redondeadas en el plano local XY, con grosor d en Z (centrada)."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, -d / 2)) for x, y in rrect(w, h, r, n)]
    f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, d), verts=[v for v in ex["geom"] if isinstance(v, bmesh.types.BMVert)])
    if bev:
        ed = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(bm, geom=ed, offset=bev, segments=seg, profile=.5, affect="EDGES")
    return shade(obj(name, bm, mat, dens, True, group, loc, rot))


def panel(name, w, h, r, loc, mat, rot=(0, 0, 0), group="screen", curve=0, n=6):
    """Pantalla plana (o abombada) con UV 0..1."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    if curve:
        nx, ny = 24, 18
        g = [[None] * (nx + 1) for _ in range(ny + 1)]
        for j in range(ny + 1):
            for i in range(nx + 1):
                u, v = i / nx * 2 - 1, j / ny * 2 - 1
                k = 1 - .035 * (v * v) if True else 1
                l = 1 - .035 * (u * u)
                g[j][i] = bm.verts.new((u * w / 2 * k, v * h / 2 * l, curve * (1 - .5 * (u * u + v * v))))
        for j in range(ny):
            for i in range(nx):
                f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
                for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    lp[uv].uv = (a / nx, b / ny)
    else:
        vs = [bm.verts.new((x, y, 0)) for x, y in rrect(w, h, max(r, 1e-5), n)]
        f = bm.faces.new(vs)
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x / w + .5, lp.vert.co.y / h + .5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if me.polygons[0].normal.z < 0:
        me.flip_normals()
    o = bpy.data.objects.new(name, me)
    me.materials.append(mats[mat])
    o.location, o.rotation_euler = loc, rot
    if curve:
        for p in me.polygons:
            p.use_smooth = True
    o["dens"] = 1.0
    col.objects.link(o)
    {"screen": SCREENS, "static": STATIC, "moving": MOVING}[group].append(o)
    return o


def lathe(name, prof, loc, mat, seg=48, rot=(0, 0, 0), dens=1.0, group="static", ang=35):
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    return shade(obj(name, bm, mat, dens, True, group, loc, rot), ang)


def tube(name, pts, r, mat, seg=12, res=10, dens=.5, closed=False):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = max(1, seg // 4)
    cu.resolution_u = res
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    sp.use_cyclic_u = closed
    o = bpy.data.objects.new(name, cu)
    col.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    o = bpy.data.objects.new(name, me)
    me.materials.clear()
    me.materials.append(mats[mat])
    for p in me.polygons:
        p.use_smooth = True
        p.material_index = 0
    o["dens"] = dens
    col.objects.link(o)
    STATIC.append(o)
    return o


def place(objs, loc, rot=(0, 0, 0)):
    """Coloca un grupo modelado alrededor del origen."""
    m = Matrix.LocRotScale(Vector(loc), Euler(rot), None)
    for o in objs:
        o.matrix_basis = m @ o.matrix_basis


for n in ("pant_movil", "pant_monitor", "pant_portatil", "pant_tpv", "pant_crt", "pant_lector", "pant_reloj", "etiqueta", "pant_led", "pant_bombilla"):
    emisor(n)

# ------------------------------------------------------------------ habitación
DX0, DX1 = -1.85, 2.45
tb = box("tablero", (DX1 - DX0, .86, .042), ((DX0 + DX1) / 2, 0, -.021), "laca", bev=.004, seg=3, dens=1.8)
bm = bmesh.new()
bm.from_mesh(tb.data)
for k in (-1, 1):
    c = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(k * (DX1 - DX0) / 6, 0, 0), plane_no=(1, 0, 0))
    bmesh.ops.split_edges(bm, edges=[e for e in c["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
bm.normal_update()
bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > .99 and f.calc_center_median().z < -.01], context="FACES")
bm.to_mesh(tb.data)
bm.free()
for x in (DX0 + .25, DX1 - .25):
    box("pata", (.06, .74, .68), (x, 0, -.042 - .34), "metal", bev=.004, dens=.2)
box("suelo", (9, 4, .02), (.3, -.6, -.76), "pared", bev=0, dens=.07)
box("alfeizar", (9, .16, .05), (.3, .86, -.06), "metal", bev=.004, dens=.25)
for i in range(7):
    box("montante", (.034, .07, 2.9), (-3.55 + i * 1.32, .86, .75), "metal", bev=.003, dens=.2)
box("dintel", (9, .08, .06), (.3, .86, 1.62), "metal", bev=.004, dens=.15)

# ------------------------------------------------------------------ móvil + mancuerna
MX = -1.30
TILT = rad(68)
W, H, D = .0735, .152, .0082
ph = [slab("movil_marco", W, H, .0125, D, (0, 0, 0), "cromo", bev=.0016, seg=3, dens=4, n=10),
      slab("movil_cristal", W - .0022, H - .0022, .0115, .0006, (0, 0, D / 2 + .0001), "negro", bev=.0002, seg=1, dens=2, n=10),
      box("movil_boton", (.0012, .017, .003), (W / 2 + .0002, .025, 0), "cromo", bev=.0005, dens=1),
      box("movil_camara", (.032, .034, .0022), (.015, .051, -D / 2 - .001), "negro", bev=.001, dens=1)]
s = panel("pant_movil", W - .0062, H - .0062, .0095, (0, 0, D / 2 + .00055), "pant_movil", n=10)
ph.append(s)
place(ph, (0, 0, .083), (TILT, 0, 0))
st = [slab("soporte_base", .098, .105, .02, .007, (0, .018, .0036), "cromo", bev=.002, seg=3, dens=3, n=8),
      box("soporte_labio", (.05, .016, .006), (0, -.030, .0105), "cromo", rot=(TILT - rad(90), 0, 0), bev=.0024, seg=3, dens=2),
      box("soporte_tope", (.05, .005, .013), (0, -.0375, .0165), "cromo", rot=(TILT - rad(90), 0, 0), bev=.002, seg=3, dens=2),
      box("soporte_brazo", (.036, .006, .112), (0, .034, .058), "cromo", rot=(rad(-16), 0, 0), bev=.0025, seg=3, dens=2)]
place(ph + st, (MX, -.10, 0), (0, 0, rad(9)))


def mancuerna(loc, rz):
    r = .046
    parts = []
    for sx in (-1, 1):
        o = lathe("disco", [(0, -.029), (r * .60, -.029), (r * .92, -.021), (r, -.013), (r, .013), (r * .92, .021), (r * .60, .029), (0, .029)], (sx * .083, 0, 0), "cromo", seg=6, rot=(0, rad(90), 0), dens=2.5, ang=20)
        parts.append(o)
        parts.append(lathe("aro", [(.0205, -.004), (.0225, 0), (.0205, .004)], (sx * .052, 0, 0), "cromo", seg=32, rot=(0, rad(90), 0), dens=1))
    prof = []
    for i in range(33):
        t = i / 32
        rr = .0135 + .0032 * math.sin(math.pi * t)
        prof.append((rr + (.0005 if i % 2 else 0), (t - .5) * .108))
    parts.append(lathe("mango", prof, (0, 0, 0), "aluminio", seg=40, rot=(0, rad(90), 0), dens=1.5, ang=70))
    place(parts, loc, (rad(30), 0, rz))


mancuerna((MX - .205, -.02, .0405), rad(24))

# ------------------------------------------------------------------ servidor con 3 gráficas
SX = -.70
sv = []
SW, SH, SD = .30, .43, .30
sv += [box("caja_base", (SW, SD, .016), (0, 0, .020), "metal", bev=.004, seg=3, dens=1.2),
       box("caja_techo", (SW, SD, .016), (0, 0, SH), "metal", bev=.004, seg=3, dens=1.6),
       box("caja_fondo", (SW - .01, .008, SH - .03), (0, SD / 2 - .006, SH / 2 + .01), "metal", bev=.002, dens=.5)]
for sx in (-1, 1):
    sv.append(box("caja_lado", (.008, SD - .004, SH - .02), (sx * (SW / 2 - .004), 0, SH / 2 + .01), "metal", bev=.002, dens=1))
    sv.append(box("caja_canto", (.010, .010, SH - .02), (sx * (SW / 2 - .005), -SD / 2 + .006, SH / 2 + .01), "cromo", bev=.003, seg=3, dens=1.2))
    for y in (-.11, .11):
        sv.append(lathe("pata", [(0, 0), (.014, 0), (.014, .012), (0, .012)], (sx * .12, y, 0), "goma", seg=20, dens=.6))
for i in range(13):
    sv.append(box("rejilla", (.007, .17, .002), (-.09 + i * .015, .01, SH + .0085), "goma", bev=.0005, seg=1, dens=.5))
sv.append(box("placa", (SW - .03, .003, SH - .06), (0, SD / 2 - .02, SH / 2), "placa", bev=0, dens=.5))
FANS = []
GW, GH, GD = .272, .108, .046
for g in range(3):
    gz = .083 + g * .124
    gy = -.082
    sv += [slab("gpu_carcasa", GW, GH, .010, GD, (0, gy + GD / 2, gz), "negro", rot=(rad(90), 0, 0), bev=.003, seg=2, dens=1.6),
           box("gpu_placa", (GW + .006, .004, GH + .004), (0, gy + GD + .003, gz), "aluminio", bev=.001, dens=.8)]
    for k in range(24):
        sv.append(box("aleta", (.0016, .030, GH - .012), (-GW / 2 + .016 + k * .0105, gy + GD + .022, gz), "aluminio", bev=0, dens=.18))
    for sx in (-1, 1):
        sv.append(box("gpu_filo", (.0025, .003, GH - .03), (sx * (GW / 2 - .0045), gy - .0012, gz), "cromo", bev=.001, dens=.6))
    for f in range(3):
        fx = (f - 1) * .0885
        sv.append(lathe("aro_vent", [(.0405, -.001), (.0425, -.0025), (.0432, 0), (.0425, .0012), (.0395, .0045), (.0395, .012)], (fx, gy, gz), "cromo", seg=56, rot=(rad(90), 0, 0), dens=1))
        sv.append(lathe("pozo_vent", [(.0395, .0008), (0, .0008)], (fx, gy, gz), "goma", seg=40, rot=(rad(90), 0, 0), dens=.6))
        FANS.append((fx, gy, gz))
sv.append(box("led_barra", (SW - .06, .003, .0035), (0, -SD / 2 + .006, .038), "pant_led", bev=0, group="screen"))
for g in range(3):
    gz = .083 + g * .124
    sv.append(box("led_gpu", (GW - .036, .002, .0026), (0, -.0835, gz + GH / 2 - .0055), "pant_led", bev=0, group="screen"))
place(sv, (SX, .10, 0), (0, 0, rad(7)))
FM = Matrix.LocRotScale(Vector((SX, .10, 0)), Euler((0, 0, rad(7))), None)

# rotor de ventilador: una sola malla, se repite 9 veces en Three.js
bm = bmesh.new()
for b in range(9):
    a0 = 2 * math.pi * b / 9
    rows = []
    for i in range(6):
        t = i / 5
        r = .011 + .0265 * t
        a = a0 + .55 * t * t
        w = .28 + .12 * t
        row = []
        for j in range(4):
            q = j / 3 - .5
            ang = a + q * w * (1.25 - .35 * t) * 1.25
            row.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), .0058 + q * .0085 * (1.1 - .4 * t))))
        rows.append(row)
    for i in range(5):
        for j in range(3):
            bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
rotor = obj("rotor", bm, "tecla", group="moving")
hub = lathe("hub", [(0, .0118), (.008, .0114), (.0118, .0096), (.0125, .0015)], (0, 0, 0), "cromo", seg=32, group="moving")

# ------------------------------------------------------------------ monitor
NX = -.17
mo = []
NW, NH = .562, .324
mo += [slab("mon_marco", NW, NH, .007, .010, (0, 0, 0), "negro", bev=.0015, dens=1.6),
       slab("mon_canto", NW + .002, NH + .002, .008, .006, (0, 0, -.004), "cromo", bev=.0015, dens=1),
       slab("mon_dorso", NW * .55, NH * .6, .02, .022, (0, 0, -.017), "negro", bev=.006, seg=3, dens=.4)]
mo.append(panel("pant_monitor", NW - .012, NH - .012, .004, (0, 0, .0056), "pant_monitor"))
place(mo, (0, 0, .285), (rad(86), 0, 0))
ma = [box("mon_brazo", (.046, .012, .24), (0, .040, .150), "cromo", bev=.005, seg=3, dens=1.2),
      slab("mon_pie", .235, .165, .02, .008, (0, .035, .004), "cromo", bev=.0025, seg=3, dens=2.4, n=8)]
place(mo + ma, (NX, .15, 0), (0, 0, rad(-5)))

# ------------------------------------------------------------------ portátil
LX = .56
LW, LD, LT = .322, .226, .0135
lp = [slab("port_base", LW, LD, .012, LT, (0, 0, LT / 2 + .0015), "aluminio", bev=.0024, seg=3, dens=2.6, n=8),
      slab("port_bandeja", LW - .036, .110, .004, .0010, (0, .035, LT + .0014), "goma", bev=.0002, seg=1, dens=1.4),
      slab("port_tactil", .128, .078, .005, .0008, (0, -.066, LT + .0014), "aluminio", bev=.0003, seg=1, dens=2)]
kx0, kw = -(LW - .042) / 2, LW - .042
rows = [[1] * 14, [1] * 13 + [1.6], [1.5] + [1] * 12 + [1.1], [1.8] + [1] * 11 + [1.8], [2.3] + [1] * 10 + [2.3], [1, 1, 1, 1.25, 5.6, 1.25, 1, 1, 1, 1]]
for r, row in enumerate(rows):
    un = kw / sum(row)
    x = kx0
    hh = .0118 if r == 0 else .0165
    y = .0835 - sum([.0118 if q == 0 else .0165 for q in range(r)]) - r * .0014 - hh / 2 + .0035
    for w in row:
        lp.append(box("tecla", (un * w - .0022, hh - .0010, .0018), (x + un * w / 2, y, LT + .0026), "tecla", bev=.0006, seg=1, dens=.9))
        x += un * w
for sx in (-1, 1):
    lp.append(box("port_altavoz", (.008, .108, .0004), (sx * (LW / 2 - .0095), .035, LT + .0016), "goma", bev=0, dens=.5))
lp.append(lathe("bisagra", [(0, -.115), (.0048, -.115), (.0048, .115), (0, .115)], (0, LD / 2 - .004, LT + .001), "goma", seg=20, rot=(0, rad(90), 0), dens=.6))
LRZ = rad(-7)
place(lp, (LX, -.075, 0), (0, 0, LRZ))
# tapa: origen en la bisagra, modelada abierta
OPEN = rad(110)
LH = .218
ld = [slab("tapa", LW, LH, .012, .0052, (0, LH / 2, -.0026), "aluminio", bev=.0016, seg=3, dens=2, n=8, group="moving"),
      slab("tapa_marco", LW - .004, LH - .004, .0105, .0008, (0, LH / 2, .0003), "negro", bev=.0002, seg=1, dens=1.6, n=8, group="moving")]
ps = panel("pant_portatil", LW - .016, (LW - .016) * .625, .006, (0, LH / 2 + .0035, .0008), "pant_portatil", group="screen")
hinge = Matrix.LocRotScale(Vector((LX, -.075, 0)), Euler((0, 0, LRZ)), None) @ Matrix.Translation((0, LD / 2 - .004, LT + .0025)) @ Euler((rad(180) - OPEN, 0, 0)).to_matrix().to_4x4()
LID = ld
for o in ld + [ps]:
    o.matrix_basis = hinge @ o.matrix_basis

# taza
lathe("taza", [(0, .003), (.030, .003), (.036, .004), (.0395, .012), (.0405, .088), (.0398, .0925), (.0378, .0925), (.0368, .088), (.0355, .014), (0, .012)], (LX + .285, .075, 0), "ceramica", seg=56, dens=2)
tube("asa", [(LX + .285 + .038, .062, .074), (LX + .285 + .066, .053, .066), (LX + .285 + .066, .053, .036), (LX + .285 + .038, .062, .024)], .0052, "ceramica", dens=1)
lathe("cafe", [(.0362, .078), (0, .078)], (LX + .285, .075, 0), "cuero", seg=40, dens=1)
# libreta y bolígrafo
nb = [slab("libreta", .148, .21, .008, .014, (0, 0, .0075), "cuero", bev=.0015, dens=2.2),
      box("libreta_hojas", (.140, .203, .0105), (.003, 0, .0075), "papel", bev=.001, dens=.5),
      box("libreta_goma", (.004, .211, .0152), (.058, 0, .0075), "goma", bev=.0005, dens=.5)]
place(nb, (LX - .335, -.17, 0), (0, 0, rad(16)))
lathe("boli", [(0, -.07), (.0014, -.069), (.0042, -.058), (.0046, .058), (.0042, .068), (0, .069)], (LX - .325, -.165, .0195), "cromo", seg=20, rot=(rad(90), 0, rad(-24)), dens=1)

# ------------------------------------------------------------------ lámpara (cálida)
QX = .235
lathe("lamp_base", [(0, 0), (.074, 0), (.078, .003), (.078, .012), (.074, .016), (.012, .018), (.010, .024), (0, .024)], (QX, .24, 0), "cromo", seg=64, dens=2)
tube("lamp_tallo", [(QX, .24, .02), (QX, .24, .22), (QX + .015, .238, .40), (QX + .10, .215, .505), (QX + .205, .17, .50)], .0058, "cromo", seg=14, dens=.8)
LAMPP = Vector((QX + .235, .155, .472))
LAMPR = (rad(-22), rad(-22), 0)
lathe("lamp_pantalla", [(.012, .052), (.022, .050), (.030, .040), (.060, -.022), (.0625, -.026), (.0605, -.0265), (.058, -.022), (.028, .036), (0, .040)], LAMPP, "metal", seg=56, rot=LAMPR, dens=1.2)
lathe("pant_bombilla", [(0, -.012), (.014, -.008), (.021, .004), (.018, .018), (.010, .028)], LAMPP, "pant_bombilla", seg=28, rot=LAMPR, group="screen")

# reloj
rj = [slab("reloj", .125, .054, .012, .042, (0, 0, 0), "negro", rot=(rad(90), 0, 0), bev=.004, seg=3, dens=2)]
rj.append(panel("pant_reloj", .108, .038, .005, (0, -.0216, 0), "pant_reloj", rot=(rad(90), 0, 0)))
place(rj, (QX - .005, .045, .028), (0, 0, rad(-4)))

# ------------------------------------------------------------------ tienda: TPV, impresora, lector y caja
TX = 1.33
tp = [slab("tpv_cuerpo", .372, .236, .010, .024, (0, 0, -.012), "negro", bev=.003, seg=3, dens=1.6, n=8),
      slab("tpv_canto", .376, .240, .011, .008, (0, 0, -.012), "cromo", bev=.002, dens=1)]
tp.append(panel("pant_tpv", .352, .216, .004, (0, 0, .0006), "pant_tpv"))
place(tp, (0, 0, .205), (rad(66), 0, 0))
tq = [box("tpv_cuello", (.085, .045, .155), (0, .062, .092), "metal", rot=(rad(-14), 0, 0), bev=.008, seg=3, dens=.8),
      slab("tpv_pie", .24, .20, .024, .014, (0, .055, .007), "metal", bev=.004, seg=3, dens=2, n=8)]
place(tp + tq, (TX, .10, 0), (0, 0, rad(4)))

im = [box("imp_cuerpo", (.142, .185, .108), (0, 0, .054), "negro", bev=.012, seg=4, dens=1.6),
      box("imp_tapa", (.118, .118, .012), (0, .026, .109), "metal", bev=.004, seg=2, dens=1.2),
      box("imp_ranura", (.092, .006, .006), (0, -.036, .1075), "goma", bev=.001, dens=.6),
      box("imp_filo", (.142, .002, .003), (0, -.0915, .030), "cromo", bev=.0008, dens=.5)]
bm = bmesh.new()
pr = []
for i in range(17):
    t = i / 16
    a = t * 1.15
    pr.append((-.036 - .085 * (1 - math.cos(a)), .105 + .085 * math.sin(a) + .010 * t))
for (y0, z0), (y1, z1) in zip(pr, pr[1:]):
    bm.faces.new([bm.verts.new(p) for p in ((-.040, y0, z0), (.040, y0, z0), (.040, y1, z1), (-.040, y1, z1))])
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
im.append(obj("recibo", bm, "papel", dens=2))
place(im, (TX + .275, .06, 0), (0, 0, rad(-8)))

bx = [box("caja_carton", (.205, .15, .135), (0, 0, .0675), "carton", bev=.002, seg=2, dens=1.8),
      box("caja_cinta", (.206, .036, .1355), (0, .0, .0676), "beis", bev=.0015, dens=.8)]
bx.append(panel("etiqueta", .088, .058, .002, (.035, -.0757, .078), "etiqueta", rot=(rad(90), 0, 0)))
place(bx, (TX - .315, -.02, 0), (0, 0, rad(13)))

# lector tipo PDA con empuñadura, apuntando a la caja
sc = [slab("lec_cuerpo", .072, .158, .012, .021, (0, 0, 0), "negro", bev=.004, seg=3, dens=2.2, n=8),
      slab("lec_goma", .076, .040, .012, .025, (0, .062, -.001), "goma", bev=.004, seg=3, dens=1.6, n=8),
      box("lec_gatillo", (.012, .010, .020), (0, .012, -.026), "cromo", bev=.003, seg=3, dens=1),
      box("lec_ventana", (.040, .002, .010), (0, .0825, -.001), "goma", bev=.001, dens=.5),
      box("lec_mango", (.031, .040, .092), (0, -.018, -.055), "negro", rot=(rad(-14), 0, 0), bev=.011, seg=4, dens=1.6)]
for k in range(12):
    sc.append(box("lec_tecla", (.012, .0065, .002), (-.022 + (k % 4) * .0147, -.040 - (k // 4) * .0095, .0112), "metal", bev=.0007, seg=1, dens=.5))
sc.append(panel("pant_lector", .058, .078, .003, (0, .012, .0109), "pant_lector"))
place(sc, (0, 0, .125), (rad(8), 0, 0))
sd = [slab("cuna", .088, .092, .02, .020, (0, -.010, .010), "metal", bev=.005, seg=3, dens=1.4, n=8),
      box("cuna_torre", (.046, .052, .030), (0, -.012, .030), "metal", bev=.008, seg=3, dens=1)]
place(sc + sd, (TX - .085, -.225, 0), (0, 0, rad(52)))

# ------------------------------------------------------------------ CRT, teclado y ratón
CX = 2.05
cr = []
CW, CHH = .372, .335


def tronco(name, pts, mat, bev=.012, dens=1.0):
    """Une secciones rectangulares (w, h, y, dz) de delante hacia atrás."""
    bm = bmesh.new()
    rings = []
    for w, h, y, dz in pts:
        rings.append([bm.verts.new((x * w / 2, y, z * h / 2 + dz)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[-1])
    ed = [e for e in bm.edges if not e.is_boundary]
    bmesh.ops.bevel(bm, geom=ed, offset=bev, segments=4, profile=.5, affect="EDGES")
    return shade(obj(name, bm, mat, dens, True), 50)


def marco(name, w, h, iw, ih, y0, y1, mat, off=0, dens=1.0, r=.014, ir=.020):
    """Marco frontal con hueco para el tubo, con el borde hundido hacia dentro."""
    bm = bmesh.new()
    n = 8
    loops = [(rrect(w, h, r, n), 0, y0 + .010), (rrect(w, h, r, n), 0, y0 + .004), (rrect(w - .008, h - .008, r, n), 0, y0),
             (rrect(iw + .020, ih + .020, ir + .006, n), off, y0), (rrect(iw + .014, ih + .014, ir + .003, n), off, y0 + .003), (rrect(iw, ih, ir, n), off, y1)]
    rs = [[bm.verts.new((x, y, z + o)) for x, z in pts] for pts, o, y in loops]
    m = len(rs[0])
    for a, b in zip(rs, rs[1:]):
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((a[i], a[j], b[j], b[i]))
    return shade(obj(name, bm, mat, dens, True), 40)


cr += [marco("crt_marco", CW, CHH, .284, .216, -.17, -.148, "beis", off=.022, dens=2),
       tronco("crt_carcasa", [(CW, CHH, -.160, 0), (CW, CHH, -.075, 0), (CW * .93, CHH * .90, -.055, .004), (CW * .70, CHH * .62, .150, .012), (CW * .62, CHH * .55, .170, .012)], "beis", bev=.010, dens=1.1)]
for k in range(9):
    cr.append(box("crt_rejilla", (.0045, .11, .002), (-.07 + k * .0175, -.005, CHH / 2 * .885 - .008), "beis2", rot=(rad(-11), 0, 0), bev=.0005, seg=1, dens=.4))
cr.append(box("crt_boton", (.020, .006, .012), (CW / 2 - .040, -.1715, -CHH / 2 + .026), "beis2", bev=.002, seg=2, dens=1))
for k in range(4):
    cr.append(box("crt_mando", (.009, .004, .006), (-CW / 2 + .036 + k * .015, -.1708, -CHH / 2 + .026), "beis2", bev=.001, seg=1, dens=.6))
cr.append(box("led_crt", (.005, .0022, .0028), (CW / 2 - .062, -.1710, -CHH / 2 + .026), "pant_led", bev=0, group="screen"))
cr.append(panel("pant_crt", .288, .220, 0, (0, -.1515, .022), "pant_crt", rot=(rad(90), 0, 0), curve=.011))
place(cr, (0, 0, .222), (rad(-3), 0, 0))
cb = [lathe("crt_peana", [(0, 0), (.128, 0), (.132, .004), (.132, .016), (.118, .024), (.07, .034), (.066, .052), (0, .052)], (0, -.02, 0), "beis", seg=56, dens=1.4)]
place(cr + cb, (CX, .165, 0), (0, 0, rad(-9)))

kb = [box("tec_base", (.42, .150, .020), (0, 0, .013), "beis", rot=(rad(4), 0, 0), bev=.006, seg=3, dens=1.6)]
KR = [[1] * 15 + [1, 1, 1], [1] * 13 + [2] + [1, 1, 1], [1.5] + [1] * 12 + [1.5] + [1, 1, 1], [1.8] + [1] * 11 + [2.2] + [0, 0, 0], [2.3] + [1] * 10 + [2.7] + [0, 1, 0], [1.5, 1, 1.5, 7, 1.5, 1, 1.5] + [1, 1, 1]]
for r, row in enumerate(KR):
    un = .392 / 18.6
    x = -.196
    y = .055 - r * .0205 - (.004 if r else 0)
    acc = 0
    for k, w in enumerate(row):
        if k >= len(row) - 3 and acc < 15.4:
            x = -.196 + 15.5 * un
            acc = 99
        if w:
            kb.append(box("tec", (un * w - .0024, .0168, .0085), (x + un * w / 2, y, .0275 + y * .07), "beis2" if (w > 1.2 and w < 6) or r == 0 else "beis", rot=(rad(4), 0, 0), bev=.0022, seg=2, dens=.7))
            x += un * w
        else:
            x += un
        acc += w
place(kb, (CX - .03, -.205, 0), (0, 0, rad(-6)))
ra = [slab("raton", .060, .102, .026, .030, (0, 0, .017), "beis", bev=.011, seg=4, dens=1.6, n=10),
      box("raton_linea", (.0012, .040, .001), (0, .030, .0318), "beis2", bev=0, dens=.4)]
place(ra, (CX + .285, -.20, 0), (0, 0, rad(-14)))
tube("raton_cable", [(CX + .27, -.145, .012), (CX + .255, -.08, .004), (CX + .275, .02, .004), (CX + .22, .16, .004), (CX + .20, .40, .004), (CX + .20, .45, -.05)], .0019, "beis2", seg=8, dens=.3)

# cables que se van por detrás de la mesa
for i, (x, y) in enumerate(((SX + .05, .26), (NX, .22), (LX + .02, .06), (TX, .26), (TX + .27, .16), (CX + .02, .33))):
    j = random.uniform(-.05, .05)
    tube("cable", [(x, y, .006 if i != 2 else .010), (x + j, y + .06, .0042), (x + j * 1.6, .39, .0042), (x + j * 1.6, .436, -.004), (x + j * 1.7, .45, -.12)], .0028, "goma", seg=8, dens=.3)

# ------------------------------------------------------------------ luces por grupo
LG = {}


def area(name, size, loc, rot, power, shape="RECTANGLE", spread=180):
    l = bpy.data.lights.new(name, "AREA")
    l.shape = shape
    l.size = size[0]
    l.size_y = size[1] if len(size) > 1 else size[0]
    l.energy = power
    l.spread = rad(spread)
    o = bpy.data.objects.new(name, l)
    o.location, o.rotation_euler = loc, rot
    col.objects.link(o)
    return o


def desde(screen, power, dz=.004):
    """Luz de área pegada a una pantalla, mirando hacia fuera (las luces emiten hacia -Z local)."""
    bb = [Vector(c) for c in screen.bound_box]
    w, h = max(c.x for c in bb) - min(c.x for c in bb), max(c.y for c in bb) - min(c.y for c in bb)
    o = area("luz_" + screen.name, (w, h), (0, 0, 0), (0, 0, 0), power)
    m = screen.matrix_basis
    o.matrix_basis = m @ Matrix.Translation((0, 0, dz + max(c.z for c in bb))) @ Euler((math.pi, 0, 0)).to_matrix().to_4x4()
    return o


by = {o.name: o for o in SCREENS}
sp = bpy.data.lights.new("lampara", "SPOT")
sp.energy, sp.spot_size, sp.spot_blend, sp.shadow_soft_size = 26, rad(118), .55, .022
so = bpy.data.objects.new("lampara", sp)
so.matrix_basis = Matrix.LocRotScale(LAMPP, Euler(LAMPR), None) @ Matrix.Translation((0, 0, -.004))
col.objects.link(so)
LG["lampara"] = [so]
LG["ventana"] = [area("cielo", (7.5, 1.7), (.3, 1.25, .75), (rad(-90), 0, 0), 42), area("relleno", (4.5, 1.2), (.3, -1.5, 1.9), (rad(38), 0, 0), 5)]
LG["movil"] = [desde(by["pant_movil"], .9)]
sl = []
for g in range(3):
    o = area("gpu", (.25, .09), (0, 0, 0), (0, 0, 0), 1.1)
    o.matrix_basis = FM @ Matrix.Translation((0, -.100, .083 + g * .124)) @ Euler((rad(-90), 0, 0)).to_matrix().to_4x4()
    sl.append(o)
    o = area("gpu2", (.25, .012), (0, 0, 0), (0, 0, 0), .16)
    o.matrix_basis = FM @ Matrix.Translation((0, -.125, .083 + g * .124 + .040)) @ Euler((rad(62), 0, 0)).to_matrix().to_4x4()
    sl.append(o)
LG["servidor"] = sl
LG["monitor"] = [desde(by["pant_monitor"], 6.5)]
LG["portatil"] = [desde(by["pant_portatil"], 3.4)]
LG["tpv"] = [desde(by["pant_tpv"], 3.6), desde(by["pant_lector"], .25)]
LG["crt"] = [desde(by["pant_crt"], 3.6, .012)]
ORDEN = ["lampara", "ventana", "movil", "servidor", "monitor", "portatil", "tpv", "crt"]


def solo(names):
    for n, ls in LG.items():
        for l in ls:
            l.hide_render = n not in names


tris = sum(len(p.vertices) - 2 for o in STATIC + MOVING for p in o.data.polygons)
print("OBJETOS", len(STATIC), len(MOVING), len(SCREENS), "TRIS", tris)

# ------------------------------------------------------------------ Cycles
scene.render.engine = "CYCLES"
pr = bpy.context.preferences.addons["cycles"].preferences
pr.compute_device_type = "OPTIX"
pr.get_devices()
for d in pr.devices:
    d.use = d.type == "OPTIX"
scene.cycles.device = "GPU"
w = bpy.data.worlds.new("w")
scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)

if MODE == "vista":
    # rotores en su sitio para la vista previa
    for fx, gy, gz in FANS:
        for src in (rotor, hub):
            c = src.copy()
            col.objects.link(c)
            c.matrix_basis = FM @ Matrix.Translation((fx, gy, gz)) @ Euler((rad(90), 0, 0)).to_matrix().to_4x4()
    rotor.hide_render = hub.hide_render = True
    cols = {"lampara": (1, .72, .42), "ventana": (.42, .55, 1), "movil": (1, .75, .4), "servidor": (.62, .36, 1), "monitor": (.8, .7, 1), "portatil": (.75, 1, .9), "tpv": (.6, .85, 1), "crt": (.6, .8, 1)}
    for n, ls in LG.items():
        for l in ls:
            l.data.color = cols[n]
    ecol = {"pant_movil": (1, .7, .3), "pant_monitor": (.6, .4, 1), "pant_portatil": (.6, .9, .8), "pant_tpv": (.4, .7, 1), "pant_crt": (.2, .5, .9), "pant_led": (.6, .3, 1), "pant_bombilla": (1, .8, .5)}
    for n, c in ecol.items():
        e = mats[n].node_tree.nodes["Emission"]
        e.inputs[0].default_value = (*c, 1)
        e.inputs[1].default_value = .8
    w.node_tree.nodes["Background"].inputs[0].default_value = (.010, .014, .03, 1)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = .9
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    col.objects.link(cam)
    scene.camera = cam
    vistas = {
        "general": ((.30, -2.45, .85), (.30, .1, .12), 32), "movil": ((MX + .10, -.58, .20), (MX - .02, -.06, .075), 40),
        "servidor": ((-.40, -1.02, .34), (-.43, .1, .2), 36), "portatil": ((LX - .12, -.78, .33), (LX, 0, .09), 38),
        "tienda": ((TX - .10, -.98, .38), (TX - .02, 0, .11), 38), "crt": ((CX - .14, -.98, .33), (CX, 0, .16), 40),
    }
    for n, (p, t, f) in vistas.items():
        cam.location = p
        cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = f
        scene.render.filepath = os.path.join(OUT, "v_%s.png" % n)
        bpy.ops.render.render(write_still=True)
    sys.exit(0)
