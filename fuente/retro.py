# Dibuja lo que usa la versión retro (xp.html): el paisaje del fondo y los iconos, todo original.
# Uso:  blender -b --factory-startup -P fuente/retro.py -- <carpeta_salida> fondo|iconos [ancho] [muestras] [iconos sueltos]
import bpy, bmesh, sys, os, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler, noise

AQUI = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index("--") + 1:]
OUT, QUE = args[0], args[1]
ANCHO = int(args[2]) if len(args) > 2 else (1920 if QUE == "fondo" else 192)
SPP = int(args[3]) if len(args) > 3 else 128
SOLO = args[4:]
os.makedirs(OUT, exist_ok=True)
rad = math.radians


def cycles(scene):
    scene.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.samples = SPP
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"


def camara(scene, p, t, lente):
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(c)
    c.location = p
    c.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    c.data.lens = lente
    scene.camera = c
    return c


def mat(n, color, rug=.5, metal=0.0, emis=0.0):
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rug
    b.inputs["Metallic"].default_value = metal
    if emis:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emis
    return m


# ================================================================== paisaje: prado, colinas y sierra dentada
if QUE == "fondo":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cycles(scene)
    scene.render.resolution_x, scene.render.resolution_y = ANCHO, int(ANCHO * .625)
    rng = np.random.default_rng(5)

    def alto(x, y):
        """Altura del terreno: una loma suave a la derecha, un collado y colinas que se alejan."""
        z = 3.4 * np.exp(-(((x - 15) / 19) ** 2 + ((y - 34) / 17) ** 2))
        z += 1.5 * np.exp(-(((x + 21) / 15) ** 2 + ((y - 25) / 12) ** 2))
        z += 6.0 * np.exp(-(((x + 52) / 34) ** 2 + ((y - 104) / 26) ** 2)) + 7.5 * np.exp(-(((x - 72) / 40) ** 2 + ((y - 128) / 26) ** 2))
        z += .22 * np.sin(x * .16 + 1.2) * np.cos(y * .13) + .05 * np.sin(x * .55 + y * .31)
        return z - .0009 * np.maximum(0, y - 60) ** 2 * .35

    def malla(n, v, f, m, liso=True):
        me = bpy.data.meshes.new(n)
        me.vertices.add(len(v))
        me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        k = f.shape[1]
        me.loops.add(f.size)
        me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype=np.int32))
        me.update(calc_edges=True)
        if liso:
            me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        o = bpy.data.objects.new(n, me)
        me.materials.append(m)
        scene.collection.objects.link(o)
        return o

    # hierba: color con manchas grandes, más clara donde da el sol
    hierba = bpy.data.materials.new("hierba")
    hierba.use_nodes = True
    nt = hierba.node_tree
    b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    ru = nt.nodes.new("ShaderNodeTexNoise")
    ru.inputs["Scale"].default_value = .11
    ru.inputs["Detail"].default_value = 6
    ra = nt.nodes.new("ShaderNodeValToRGB")
    ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = .34, .68
    ra.color_ramp.elements[0].color = (.050, .175, .012, 1)
    ra.color_ramp.elements[1].color = (.170, .360, .026, 1)
    nt.links.new(geo.outputs["Position"], ru.inputs["Vector"])
    nt.links.new(ru.outputs["Fac"], ra.inputs[0])
    nt.links.new(ra.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .62
    b.inputs["Specular IOR Level"].default_value = .25
    nx, ny = 520, 620
    X, Y = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, ny) ** 1.7)
    Yw = -2 + Y * 190
    Xw = X * (14 + Yw * 1.05)
    V = np.stack([Xw, Yw, alto(Xw, Yw)], -1).reshape(-1, 3)
    i = np.arange((ny - 1) * nx).reshape(ny - 1, nx)[:, :-1].ravel()
    malla("terreno", V, np.stack([i, i + 1, i + nx + 1, i + nx], -1), hierba)

    # briznas: densidad pareja en pantalla, así que hay muchas cerca y pocas lejos
    N = 1500000
    d = 1.6 * (62 / 1.6) ** rng.random(N)
    a = (rng.random(N) - .5) * 1.75
    x, y = np.sin(a) * d, np.cos(a) * d - 1.0
    esc = .55 + d * .075
    h = (.045 + .065 * rng.random(N) ** 1.6) * np.minimum(esc, 1.7)
    w = (.0022 + .0016 * rng.random(N)) * esc * 1.5
    g = rng.random(N) * 6.283
    incl = .55 * rng.random(N) * h
    di = rng.normal(.6, .8, N)
    p0 = np.stack([x - np.cos(g) * w, y - np.sin(g) * w, alto(x, y) - .004], -1)
    p1 = np.stack([x + np.cos(g) * w, y + np.sin(g) * w, alto(x, y) - .004], -1)
    p2 = np.stack([x + np.cos(di) * incl, y + np.sin(di) * incl, alto(x, y) + h], -1)
    V = np.stack([p0, p1, p2], 1).reshape(-1, 3)
    malla("briznas", V, np.arange(3 * N).reshape(-1, 3), hierba, False)

    # florecillas amarillas y blancas, pocas
    for nom, c, n in (("flor_a", (.95, .62, .03), 900), ("flor_b", (.92, .92, .88), 700)):
        d = 2.6 * (40 / 2.6) ** rng.random(n)
        a = (rng.random(n) - .5) * 1.7
        x, y = np.sin(a) * d, np.cos(a) * d - 1
        r = .011 * (.7 + d * .05)
        z = alto(x, y) + .085
        t = np.arange(6) * math.pi / 3
        V = np.stack([x[:, None] + np.cos(t) * r[:, None], y[:, None] + np.sin(t) * r[:, None], np.repeat(z[:, None], 6, 1)], -1).reshape(-1, 3)
        malla(nom, V, np.arange(6 * n).reshape(-1, 6), mat(nom, c, .7), False)

    # sierra al fondo: agujas redondeadas de roca, como las de Montserrat
    roca = bpy.data.materials.new("roca")
    roca.use_nodes = True
    nt = roca.node_tree
    b = nt.nodes["Principled BSDF"]
    ru = nt.nodes.new("ShaderNodeTexNoise")
    ru.inputs["Scale"].default_value = .11
    ru.inputs["Detail"].default_value = 8
    ra = nt.nodes.new("ShaderNodeValToRGB")
    ra.color_ramp.elements[0].color = (.16, .15, .18, 1)
    ra.color_ramp.elements[1].color = (.66, .52, .42, 1)
    ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = .32, .66
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(geo.outputs["Position"], ru.inputs["Vector"])
    nt.links.new(ru.outputs["Fac"], ra.inputs[0])
    nt.links.new(ra.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    # bruma azulada de la distancia
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (.36, .55, .88, 1)
    em.inputs[1].default_value = .72
    mx = nt.nodes.new("ShaderNodeMixShader")
    mx.inputs[0].default_value = .42
    out = nt.nodes["Material Output"]
    nt.links.new(b.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    random.seed(11)
    for k in range(210):
        u = random.uniform(-1, 1)
        perfil = math.exp(-((u + .10) / .50) ** 2) * (.80 + .20 * math.sin(u * 13 + 1)) + .06
        atras = random.random()                                   # las de atrás forman el macizo; las de delante, las agujas
        hz = 92 * perfil * (random.uniform(.80, 1.0) if atras > .5 else random.uniform(.45, .82))
        r = random.uniform(13, 24) if atras > .5 else random.uniform(10, 17)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=44, radius=1)
        s = random.uniform(0, 99)
        for v in bm.verts:
            t = (v.co.z + 1) / 2
            q = noise.fractal(Vector((v.co.x * 1.6 + s, v.co.y * 1.6, v.co.z * 2.2)), 1, 2.1, 6)
            estr = .05 * math.sin(v.co.z * 21 + s + q * 3)
            f = (abs(v.co.x) ** 2 + abs(v.co.y) ** 2) ** .5
            hom = 1.0 if f < 1e-4 else min(1, f ** .55 / f)         # cimas romas y paredes verticales
            v.co = Vector((v.co.x * hom * r * (.86 + q * .20 + estr) * (1.30 - .42 * t), v.co.y * hom * r * (.9 + q * .2), v.co.z * hz * .60 + hz * .40 + q * 3))
        me = bpy.data.meshes.new("aguja")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(roca)
        o = bpy.data.objects.new("aguja", me)
        o.location = (-70 + u * 270, 600 + atras * 60, -30)
        scene.collection.objects.link(o)

    # cielo con nubes de nubosidad baja, proyectadas en un plano
    w = bpy.data.worlds.new("cielo")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    N_, L = nt.nodes.new, nt.links.new
    tc = N_("ShaderNodeTexCoord")
    sep = N_("ShaderNodeSeparateXYZ")
    L(tc.outputs["Generated"], sep.inputs[0])

    def op(o, a, b=None, clamp=False):
        n = N_("ShaderNodeMath")
        n.operation = o
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    z = op("MAXIMUM", sep.outputs[2], .0)
    zz = op("ADD", z, .16)
    comb = N_("ShaderNodeCombineXYZ")
    L(op("DIVIDE", sep.outputs[0], zz), comb.inputs[0])
    L(op("DIVIDE", sep.outputs[1], zz), comb.inputs[1])
    n1 = N_("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = 1.05, 12, .56
    n1.inputs["Distortion"].default_value = .25
    mp = N_("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (3.35, 1.1, 0)
    mp.inputs["Scale"].default_value = (.74, 1.0, 1)
    L(comb.outputs[0], mp.inputs[0])
    L(mp.outputs[0], n1.inputs["Vector"])
    dens = op("MULTIPLY", op("SUBTRACT", n1.outputs["Fac"], .515), 6.5, True)
    dens = op("MULTIPLY", dens, op("MULTIPLY", z, 14, True))
    grad = N_("ShaderNodeValToRGB")
    e = grad.color_ramp.elements
    e[0].position, e[0].color = 0, (.60, .78, .97, 1)
    e[1].position, e[1].color = .62, (.045, .17, .62, 1)
    m1 = e.new(.16)
    m1.color = (.27, .50, .90, 1)
    L(z, grad.inputs[0])
    nube = N_("ShaderNodeValToRGB")
    nube.color_ramp.elements[0].color = (.92, .95, 1, 1)
    nube.color_ramp.elements[1].color = (.99, .99, .99, 1)
    L(dens, nube.inputs[0])
    mz = N_("ShaderNodeMix")
    mz.data_type = "RGBA"
    L(op("MULTIPLY", dens, .92), mz.inputs[0])
    L(grad.outputs[0], mz.inputs[6])
    L(nube.outputs[0], mz.inputs[7])
    L(mz.outputs[2], bg.inputs[0])
    bg.inputs[1].default_value = 1.0
    sol = bpy.data.lights.new("sol", "SUN")
    sol.energy, sol.angle, sol.color = 4.6, rad(1.2), (1, .93, .78)
    so = bpy.data.objects.new("sol", sol)
    so.rotation_euler = (rad(52), 0, rad(-62))
    scene.collection.objects.link(so)
    ojo = float(alto(np.array(0.0), np.array(-1.0))) + 1.5
    c = camara(scene, (0, -1, ojo), (.6, 40, ojo + 3.6), 27)
    c.data.dof.use_dof = True
    c.data.dof.focus_distance = 26
    c.data.dof.aperture_fstop = .9
    c.data.clip_end = 3000
    scene.render.filepath = os.path.join(OUT, "fondo.png")
    bpy.ops.render.render(write_still=True)
    sys.exit(0)

# ================================================================== iconos: los aparatos del escritorio, en pequeño
sys.argv = ["", "--", OUT, "modelo"]
exec(open(os.path.join(AQUI, "escritorio.py"), encoding="utf8").read().split("# ------------------------------------------------------------------ luces por grupo")[0])
cycles(scene)
scene.render.resolution_x = scene.render.resolution_y = ANCHO
scene.render.film_transparent = True
scene.render.image_settings.color_mode = "RGBA"
# colores más vivos que en la escena nocturna: aquí hay luz de día
for n, c in {"negro": (.075, .08, .10), "metal": (.13, .15, .20), "goma": (.05, .05, .06), "tecla": (.09, .09, .11), "aluminio": (.62, .65, .70), "beis": (.78, .72, .58)}.items():
    mats[n].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1)
    mats[n].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = .25 if n in ("aluminio", "metal") else 0


def pantalla(n, archivo, fuerza=1.0, corte=None):
    nt = mats[n].node_tree
    im = nt.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(os.path.join(AQUI, "recursos", archivo))
    im.extension = "EXTEND"
    nt.links.new(im.outputs[0], nt.nodes["Emission"].inputs[0])
    nt.nodes["Emission"].inputs[1].default_value = fuerza


pantalla("pant_movil", "vekral_0.webp", 1.5)
pantalla("pant_monitor", "promptnow.webp")
pantalla("pant_portatil", "cvclick.webp")


def dibujo(n, w, h, fn, fuerza=1.0):
    """Pantalla dibujada a mano: fn devuelve el color en cada punto (u, v de abajo arriba)."""
    v, u = np.mgrid[0:h, 0:w]
    a = np.ones((h, w, 4), np.float32)
    a[..., :3] = fn(u / w, v / h)
    im = bpy.data.images.new(n, w, h)
    im.pixels.foreach_set(a.ravel())
    nt = mats[n].node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = im
    nt.links.new(t.outputs[0], nt.nodes["Emission"].inputs[0])
    nt.nodes["Emission"].inputs[1].default_value = fuerza


def p_tpv(u, v):
    c = np.full(u.shape + (3,), (.93, .95, .97))
    c[v > .88] = (.06, .20, .42)
    for i in range(3):
        for j in range(3):
            c[(u > .04 + i * .19) & (u < .21 + i * .19) & (v > .08 + j * .26) & (v < .30 + j * .26)] = (1, .66, .20) if (i, j) == (1, 1) else (.12, .42, .80)
    c[(u > .66) & (u < .96) & (v > .08) & (v < .22)] = (.10, .56, .34)
    for j in range(4):
        c[(u > .66) & (u < .96 - .07 * (j % 3)) & (v > .40 + j * .11) & (v < .43 + j * .11)] = (.55, .60, .68)
    return c


def p_crt(u, v):
    c = np.stack([.16 + .5 * (1 - v), .42 + .36 * (1 - v), .92 + .04 * (1 - v)], -1)
    c[v < .34 + .10 * np.sin(u * 4.2 + .4)] = (.28, .62, .14)
    c[v < .09] = (.10, .30, .85)
    c[(v < .09) & (u < .22)] = (.20, .60, .22)
    c[(u > .34) & (u < .84) & (v > .36) & (v < .80)] = (.95, .94, .88)
    c[(u > .34) & (u < .84) & (v > .71) & (v < .80)] = (.03, .28, .92)
    return c


dibujo("pant_tpv", 352, 216, p_tpv)
dibujo("pant_crt", 288, 220, p_crt)
for n, c, s in (("pant_lector", (.16, .60, .45), 1.2), ("pant_led", (.62, .30, 1), 9), ("pant_reloj", (1, .5, .1), 1), ("etiqueta", (.9, .9, .9), .8)):
    e = mats[n].node_tree.nodes["Emission"]
    e.inputs[0].default_value = (*c, 1)
    e.inputs[1].default_value = s
for fx, gy, gz in FANS:
    for src in (rotor, hub):
        c = src.copy()
        col.objects.link(c)
        c.name = "srv_" + src.name
        c.matrix_basis = FM @ Matrix.Translation((fx, gy, gz)) @ Euler((rad(90), 0, 0)).to_matrix().to_4x4()
rotor.location.z = hub.location.z = -50
bpy.context.view_layer.update()


def grupo(pref, dentro=None):
    r = []
    for o in col.objects:
        c = o.matrix_basis @ (sum((Vector(q) for q in o.bound_box), Vector()) / 8)
        if any(o.name.startswith(p) for p in pref) and c.z > -.05 and (dentro is None or abs(c.x - dentro) < .2):
            r.append(o)
    return r


M = {"amarillo": mat("amarillo", (1.0, .60, .10), .38), "amarillo2": mat("amarillo2", (.86, .42, .04), .45), "hoja": mat("hoja", (.95, .96, .98), .6),
     "azul": mat("azul", (.05, .25, .82), .28), "piel": mat("piel", (.95, .62, .40), .45), "rojo": mat("rojo", (.80, .07, .05), .35), "crema": mat("crema", (.98, .93, .80), .55)}
for n, m in M.items():
    mats[n] = m
nuevos = {}


def aparte(nombre, x, objs):
    for o in objs:
        o.matrix_basis = Matrix.Translation((x, 0, 0)) @ o.matrix_basis
        o.name = "ico_" + nombre + "_" + o.name
    nuevos[nombre] = objs


# carpeta con dos hojas
aparte("carpeta", 20, [
    box("a", (.30, .012, .21), (0, .030, .105), "amarillo2", bev=.006, seg=3), box("b", (.12, .012, .03), (-.082, .030, .218), "amarillo2", bev=.006, seg=3),
    box("c", (.26, .003, .20), (.006, .018, .122), "hoja", rot=(rad(-3), rad(2), 0), bev=.001), box("d", (.26, .003, .19), (-.004, .008, .115), "hoja", rot=(rad(1), rad(-2), 0), bev=.001),
    box("e", (.31, .012, .185), (0, -.026, .090), "amarillo", rot=(rad(12), 0, 0), bev=.006, seg=3)])
# sobre
bm = bmesh.new()
v = [bm.verts.new(p) for p in ((-.155, 0, .205), (.155, 0, .205), (0, -.012, .085))]
bm.faces.new(v)
sol = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
bmesh.ops.translate(bm, verts=[q for q in sol["geom"] if isinstance(q, bmesh.types.BMVert)], vec=(0, -.006, 0))
aparte("sobre", 22, [box("a", (.31, .022, .21), (0, 0, .105), "crema", bev=.006, seg=3), obj("solapa", bm, "hoja", smooth=False, loc=(0, -.0115, 0)), lathe("sello", [(0, .010), (.020, .009), (.025, .004), (.025, 0), (0, 0)], (0, -.0265, .098), "rojo", seg=40, rot=(rad(90), 0, 0))])
# persona
aparte("persona", 24, [
    lathe("cuerpo", [(0, 0), (.112, 0), (.120, .012), (.116, .060), (.094, .105), (.055, .134), (.030, .142), (0, .142)], (0, 0, 0), "azul", seg=64),
    lathe("cuello", [(.034, .13), (.030, .165), (0, .165)], (0, 0, 0), "piel", seg=40),
    lathe("cabeza", [(0, -.066)] + [(.066 * math.sin(math.pi * i / 20) * .95, -.070 * math.cos(math.pi * i / 20)) for i in range(1, 20)] + [(0, .070)], (0, 0, .218), "piel", seg=48, ang=80)])

# sol y nube
def bola(n, R, p, m):
    return lathe(n, [(0, -R)] + [(R * math.sin(math.pi * i / 24), -R * math.cos(math.pi * i / 24)) for i in range(1, 24)] + [(0, R)], p, m, seg=56, ang=80)


aparte("cielo", 26, [bola("s", .082, (.062, .06, .205), "amarillo")] + [bola("n%d" % i, R, (x, y, z), "hoja") for i, (R, x, y, z) in enumerate(((.070, -.030, 0, .118), (.056, .048, -.004, .100), (.046, -.095, -.004, .080), (.046, -.040, -.022, .066), (.044, .030, -.020, .062), (.040, .092, -.006, .070)))])

w = bpy.data.worlds.new("w")
scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.80, .88, 1, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = .85


def luz(n, tipo, rot, e, c=(1, 1, 1)):
    l = bpy.data.lights.new(n, tipo)
    l.energy, l.color = e, c
    l.angle = rad(12)
    o = bpy.data.objects.new(n, l)
    o.rotation_euler = rot
    col.objects.link(o)


luz("clave", "SUN", (rad(48), 0, rad(-38)), 3.4, (1, .97, .92))
luz("contra", "SUN", (rad(-50), 0, rad(30)), 1.6, (.75, .86, 1))
ICONOS = [("persona", nuevos["persona"], (-.35, -1, .30)), ("carpeta", nuevos["carpeta"], (-.45, -1, .42)), ("sobre", nuevos["sobre"], (-.45, -1, .35)),
          ("movil", grupo(["movil_", "pant_movil", "soporte_"]), (-.30, -1, .28)), ("servidor", [o for o in grupo(["caja_", "pata", "rejilla", "placa", "gpu_", "aleta", "aro_vent", "pozo_vent", "led_", "srv_"], SX) if not o.name.startswith("led_crt")], (-.62, -1, .42)),
          ("portatil", grupo(["port_", "tecla", "bisagra", "tapa", "pant_portatil"], LX), (-.45, -1, .52)), ("monitor", grupo(["mon_", "pant_monitor"]), (-.45, -1, .30)),
          ("tpv", grupo(["tpv_", "pant_tpv"]), (-.45, -1, .42)), ("crt", grupo(["crt_", "pant_crt", "led_crt"]), (-.50, -1, .34)), ("lector", grupo(["lec_", "pant_lector", "cuna"]), (.10, -1, .55)), ("cielo", nuevos["cielo"], (-.20, -1, .22))]
if SOLO:  # solo los que se nombran
    ICONOS = [i for i in ICONOS if i[0] in SOLO]
cam = camara(scene, (0, -3, 1), (0, 0, 0), 50)
cam.data.type = "ORTHO"
todos = [o for o in col.objects if o.type == "MESH"]
for n, objs, d in ICONOS:
    for o in todos:
        o.hide_render = o not in objs
    pts = [o.matrix_basis @ Vector(q) for o in objs for q in o.bound_box]
    c = (Vector([min(p[i] for p in pts) for i in range(3)]) + Vector([max(p[i] for p in pts) for i in range(3)])) / 2
    d = Vector(d).normalized()
    q = (-d).to_track_quat("-Z", "Y")
    R = q.to_matrix().inverted()
    loc = [R @ (p - c) for p in pts]
    x0, x1, y0, y1 = min(p.x for p in loc), max(p.x for p in loc), min(p.y for p in loc), max(p.y for p in loc)
    cam.rotation_euler = q.to_euler()
    cam.location = c + d * 3 + q @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    cam.data.ortho_scale = max(x1 - x0, y1 - y0) * 1.08
    scene.render.filepath = os.path.join(OUT, "ico_%s.png" % n)
    bpy.ops.render.render(write_still=True)
