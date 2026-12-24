# La habitación: un piso del Eixample con ladrillo pintado, ventana de acero, bóveda catalana, suelo de roble en espiga,
# la mesa de nogal y lo que hay alrededor. Mismos ejes que la mesa: x derecha, y hacia la ventana, z = 0 en el tablero.
import neones
from taller import *

SUELO, TECHO = -.76, 2.78
VX = [-2.30 + 1.04 * i for i in range(6)]  # montantes: ninguno tapa la Sagrada Família desde las paradas
VZ0, VZ1, TRAV = -.03, 2.05, 1.76
DX0, DX1 = -1.88, 2.66  # mesa
PI, PD, PF = -3.35, 4.05, -7.40  # paredes izquierda, derecha y del fondo


def tabla(y0, y1, vivo=False, n=440, grueso=.046, e=.0016):
    bm = bmesh.new()
    an = []
    for i in range(n + 1):
        x = DX0 + (DX1 - DX0) * i / n
        f = 0
        if vivo:
            f = .016 * noise.noise((x * 1.7, 3.1, 0)) + .006 * noise.noise((x * 6.3, 1.7, 0)) + .0016 * noise.noise((x * 31, 0, 5))
        a = y0 + f
        if vivo:  # canto natural: se mete hacia dentro por debajo, con la veta marcada
            q = [(a + .030, -grueso)] + [(a + .021 * (1 - math.sin(t)) + .0022 * noise.noise((x * 14, t * 5, 9)), -grueso + grueso * (k / 9)) for k, t in ((k, k / 9 * 1.45) for k in range(1, 9))] + [(a + .004, -.0012), (a + .0075, 0)]
        else:
            q = [(a, -grueso), (a, -e), (a + e * .3, -e * .3), (a + e, 0)]
        q += [(y1 - e, 0), (y1 - e * .3, -e * .3), (y1, -e), (y1, -grueso)]
        an.append([bm.verts.new((x, y, z)) for y, z in q])
    for p, q in zip(an, an[1:]):
        for k in range(len(p) - 1):
            bm.faces.new((p[k], q[k], q[k + 1], p[k + 1]))
    bm.faces.new(an[0])
    bm.faces.new(an[-1][::-1])
    o = obj("nogal", bm, "nogal", 1, False)
    if vivo:
        for p in o.data.polygons:
            p.use_smooth = p.center.y < y0 + .024 and p.normal.z < .97
    return o


def mesa():
    cortes = [-.43, -.262, -.075, .095, .262, .43]
    for i in range(5):
        tabla(cortes[i] + (.0004 if i else 0), cortes[i + 1] - .0004, i == 0)
    # patas de acero en marco y una barra que las une
    for x in (DX0 + .34, DX1 - .34):
        for y in (-.33, .33):
            box("mesa_pata", (.060, .030, -SUELO - .046), (x, y, (SUELO - .046) / 2), "acero", bev=.002)
        for z in (-.061, SUELO + .015):
            box("mesa_pata", (.060, .70, .030), (x, 0, z), "acero", bev=.002)
    box("mesa_pata", (DX1 - DX0 - .68, .030, .050), ((DX0 + DX1) / 2, .20, -.075), "acero", bev=.002)
    # bandeja de cables debajo, con regleta
    box("mesa_bandeja", (1.8, .10, .004), (.2, .37, -.17), "acero", bev=.001)
    box("mesa_regleta", (.42, .052, .040), (-.1, .37, -.148), "goma", bev=.005)


def ventana():
    W, cx = VX[-1] - VX[0], (VX[0] + VX[-1]) / 2
    H, cz = VZ1 - VZ0, (VZ0 + VZ1) / 2
    box("alfeizar", (W + .10, .440, .050), (cx, .710, -.061), "piedra", bev=.005, seg=3)
    for x in VX:
        fin = x in (VX[0], VX[-1])
        box("ventana", (.044 if not fin else .060, .030, H), (x, .845, cz), "acero", bev=.0018, seg=2)
        box("ventana", (.018, .060, H), (x, .880, cz), "acero", bev=.0012, seg=2)
        for s in (-1, 1):
            box("ventana", (.012, .014, H - .04), (x + s * .028, .866, cz), "acero", bev=.0015, seg=2)
            box("ventana_goma", (.004, .006, H - .06), (x + s * .035, .868, cz), "goma", bev=.001, seg=1)
    for z, a in ((-.018, .040), (TRAV, .034), (VZ1 - .022, .044)):
        box("ventana", (W, .034, a), (cx, .846, z), "acero", bev=.0018, seg=2)
        box("ventana", (W, .014, a + .024), (cx, .868, z), "acero", bev=.0015, seg=2)
    for i in range(5):  # tornillos de los junquillos
        for z in (.12, .62, 1.12, 1.60):
            for s in (0, 1):
                lathe("tornillo", [(0, .0024), (.0030, .0022), (.0038, 0)], (VX[i + s] + (.0125 if s == 0 else -.0125), .830, z), "acero", seg=16, rot=(rad(90), 0, 0))
    # dos hojas practicables con su manilla de latón cromado y bisagras
    for x, s in ((VX[2], -1), (VX[4], -1)):
        box("manilla", (.026, .010, .130), (x, .826, .52), "cromo", bev=.003, seg=3)
        lathe("manilla", [(0, 0), (.010, 0), (.010, .018), (.008, .026), (0, .026)], (x, .822, .52), "cromo", seg=40, rot=(rad(90), 0, 0))
        tube("manilla", [(x, .798, .52), (x + s * .02, .793, .519), (x + s * .055, .795, .515), (x + s * .110, .797, .510)], .0064, "cromo", seg=20)
        for z in (.18, 1.52):
            lathe("bisagra_v", [(0, -.036), (.0072, -.036), (.0078, -.034), (.0078, .034), (.0072, .036), (0, .036)], (x - s * -1.04 + s * .030, .822, z), "acero", seg=24)
    me = bpy.data.meshes.new("cristal")
    me.from_pydata([(VX[0], .872, VZ0), (VX[-1], .872, VZ0), (VX[-1], .872, VZ1), (VX[0], .872, VZ1)], [], [(0, 1, 2, 3)])
    M = rehace("cristal")
    fr = M.n("Fresnel", {"IOR": 1.52}).outputs[0]
    lp = M.n("LightPath").outputs["Is Camera Ray"]
    gl, tr, sm = M.n("BsdfGlossy", {"Roughness": 0.0, "Color": (1, 1, 1)}), M.n("BsdfTransparent"), M.n("BsdfDiffuse", {"Color": (.55, .55, .55)})
    fz = M.n("Value")
    fz.name, fz.outputs[0].default_value = "reflejo", .5
    su = M.cuenta("MULTIPLY", M.rampa(M.ruido(mundo(M), (3, 3, 1.4), 8, .7), .52, .80), .005)
    m1 = M.n("MixShader", {0: M.cuenta("MULTIPLY", M.cuenta("MULTIPLY", fr, fz.outputs[0]), lp), 1: tr.outputs[0], 2: gl.outputs[0]})
    m2 = M.n("MixShader", {0: M.cuenta("MULTIPLY", su, lp), 1: m1.outputs[0], 2: sm.outputs[0]})
    M.t.links.new(m2.outputs[0], M.sal.inputs[0])
    me.materials.append(M.m)
    col.objects.link(bpy.data.objects.new("cristal", me))
    # estores de lino recogidos arriba, cada uno a su altura
    M = rehace("estor")
    c = M.pbr("rough_linen", M.n("Mapping", {"Vector": mundo(M), "Scale": (5.5,) * 3}).outputs[0], (.46, .43, .37), .8, 0, .5, .2)
    df, tl = M.n("BsdfDiffuse", {0: c}), M.n("BsdfTranslucent", {0: (.50, .45, .36)})
    M.t.links.new(M.n("MixShader", {0: .42, 1: df.outputs[0], 2: tl.outputs[0]}).outputs[0], M.sal.inputs[0])
    for i, z in enumerate((1.885, 1.865, 1.905, 1.872, 1.858)):
        x = (VX[i] + VX[i + 1]) / 2
        bm = bmesh.new()
        n = 48
        fi = [[bm.verts.new((x - .490 + .98 * a / n, .800 + .0022 * math.sin(a * .9 + i) * b, 2.03 + (z - 2.03) * b)) for a in range(n + 1)] for b in (0, .35, .7, 1)]
        for b in range(3):
            for a in range(n):
                bm.faces.new((fi[b][a], fi[b + 1][a], fi[b + 1][a + 1], fi[b][a + 1]))
        junta("estor", bm, "estor", 60)
        lathe("estor_rollo", [(0, -.492), (.026, -.492), (.026, .492), (0, .492)], (x, .800, 2.055), "lino", seg=40, rot=(0, rad(90), 0))
        box("estor_barra", (.984, .010, .022), (x, .800, z), "aluminio", bev=.004, seg=3)
        lathe("estor_cadena", [(.0012, 0), (.0012, 1.05)], (x + .478, .786, .99), "aluminio", seg=8)


def boveda():
    """Techo de vigas de madera y bóvedas de ladrillo entre ellas."""
    paso = .72
    n = int((PD - PI) / paso) + 1
    x0 = (PI + PD) / 2 - n * paso / 2
    y0, y1 = PF, 1.05
    for i in range(n):
        a, b = x0 + i * paso + .055, x0 + (i + 1) * paso - .055
        bm = bmesh.new()
        N = 14
        fi = [[bm.verts.new((a + (b - a) * k / N, y, TECHO + .115 * math.sin(math.pi * k / N) ** .8)) for k in range(N + 1)] for y in (y0, y1)]
        for k in range(N):
            bm.faces.new((fi[0][k], fi[0][k + 1], fi[1][k + 1], fi[1][k]))
        junta("techo", bm, "boveda", 60)
    for i in range(n + 1):
        box("techo_viga", (.110, y1 - y0, .17), (x0 + i * paso, (y0 + y1) / 2, TECHO + .03), "roble", bev=.006, seg=2)


def habitacion():
    g = .36  # grueso del muro de la ventana
    yv = .79
    mx = (PI + PD) / 2
    H = TECHO + .12 - SUELO
    zc = (TECHO + .12 + SUELO) / 2
    box("sala_suelo", (PD - PI, 1.1 - PF, .04), (mx, (1.1 + PF) / 2, SUELO - .02), "parque", bev=0)
    box("sala_fondo", (PD - PI, .06, H), (mx, PF, zc), "yeso", bev=0)
    for x in (PI, PD):
        box("sala_lado", (.06, 1.2 - PF, H), (x, (1.2 + PF) / 2, zc), "ladrillo", bev=0)
    # muro de la ventana: machones, antepecho y dintel
    for a, b in ((PI, VX[0] - .03), (VX[-1] + .03, PD)):
        box("muro", (b - a, g, H), ((a + b) / 2, yv + g / 2 - .24, zc), "ladrillo", bev=.004)
    yc = yv + g / 2 - .24
    box("muro_antepecho", (VX[-1] - VX[0] + .06, g, -SUELO - .086), ((VX[0] + VX[-1]) / 2, yc + .01, (SUELO - .086) / 2), "ladrillo", bev=0)
    box("muro_dintel", (VX[-1] - VX[0] + .06, g, TECHO + .12 - VZ1), ((VX[0] + VX[-1]) / 2, yc, (TECHO + .12 + VZ1) / 2), "ladrillo", bev=0)
    box("muro_viga", (VX[-1] - VX[0] + .50, .012, .16), ((VX[0] + VX[-1]) / 2, yc - g / 2 - .004, VZ1 + .080), "acero", bev=.002)
    for i in range(13):  # roblones del perfil de acero del dintel
        lathe("tornillo", [(0, .0070), (.0060, .0060), (.0098, .0026), (.0105, 0)], (VX[0] - .10 + i * (VX[-1] - VX[0] + .20) / 12, yc - g / 2 - .010, VZ1 + .080), "acero", seg=24, rot=(rad(90), 0, 0))
    for x, s in ((PI + .04, 1), (PD - .04, -1)):
        box("sala_rodapie", (.018, 7.6, .11), (x, -3.2, SUELO + .055), "metal", bev=.003)


def trae(archivo, filtro=lambda n: True):
    with bpy.data.libraries.load(os.path.join(Mat.datos, "modelos", archivo, archivo + ".blend")) as (a, b):
        b.objects = [n for n in a.objects if filtro(n)]
    for o in b.objects:
        col.objects.link(o)
    return b.objects


def maceta(x, y, z, r, h, mat="loza"):
    lathe("maceta", [(0, .003), (r * .70, .003), (r * .74, .006), (r * .98, h * .82), (r, h * .97), (r * .985, h), (r * .93, h), (r * .92, h * .90), (0, h * .90)], (x, y, z), mat, seg=128, ang=40)
    bm = bmesh.new()
    N, K = 48, 12
    c = bm.verts.new((x, y, z + h * .905))
    an = []
    for k in range(1, K + 1):
        an.append([bm.verts.new((x + r * .925 * k / K * math.cos(2 * math.pi * i / N), y + r * .925 * k / K * math.sin(2 * math.pi * i / N), z + h * .90 + .006 * noise.noise((x * 90 + 40 * k / K * math.cos(2 * math.pi * i / N), 40 * k / K * math.sin(2 * math.pi * i / N), z)))) for i in range(N)])
    for i in range(N):
        bm.faces.new((c, an[0][i], an[0][(i + 1) % N]))
        for k in range(K - 1):
            bm.faces.new((an[k][i], an[k + 1][i], an[k + 1][(i + 1) % N], an[k][(i + 1) % N]))
    junta("maceta_tierra", bm, "tierra", 80)


def vida(aparatos):
    """Plantas, libros sin título, estantería, butaca y lámparas."""
    za = -.036
    for o in trae("potted_plant_04"):
        o.location, o.rotation_euler, o.scale = (.415, .690, za), (0, 0, rad(40)), (.98,) * 3
    # calathea en maceta de gres, en el alféizar, a la izquierda
    maceta(-1.98, .660, za, .098, .150)
    for o in trae("calathea_orbifolia_01", lambda n: n.endswith("_b")):
        o.location, o.rotation_euler, o.scale = (-1.98, .650, za + .128), (0, 0, rad(200)), (1.02,) * 3
    # planta grande de suelo en el rincón de la izquierda
    maceta(-2.72, .22, SUELO, .175, .30, "metal")
    for k, (n, e, gi) in enumerate((("_a", 1.75, 20), ("_a", 1.45, 165))):
        for o in trae("calathea_orbifolia_01", lambda q: q.endswith(n)):
            o.visible_glossy = False  # en el cristal del servidor se veía como una mancha verde
            o.location, o.rotation_euler, o.scale = (-2.72, .22, SUELO + .25 + .08 * k), (0, 0, rad(gi)), (e, e, e * 1.05)
    # montón de libros sin título en el alféizar
    z = za
    for w, h, gr, t, gi, dx in ((.200, .270, .026, "tela_d", 86, 0), (.165, .235, .034, "tela_b", 97, .012), (.155, .228, .022, "tela_e", 82, -.006), (.140, .210, .030, "tela_a", 95, .008)):
        aparatos.libro(w, h, gr, t, (1.075 + dx, .670, z), (0, 0, rad(gi)))
        z += gr + .0004
    for o in trae("round_spectacles"):
        o.location, o.rotation_euler = (1.075, .652, z), (0, 0, rad(-28))
    # estantería de acero a la derecha, contra el machón
    for o in trae("steel_frame_shelves_01"):
        o.location, o.rotation_euler = (3.52, .30, SUELO), (0, 0, 0)
        o.name = "estanteria"
    telas = ("tela_a", "tela_b", "tela_c", "tela_d", "tela_e")
    rnd = random.Random(5)

    def fila(x0, x1, y, z, hmax=.30):
        x = x0
        while x < x1:
            g_, h, w = rnd.uniform(.018, .044), rnd.uniform(.19, hmax), rnd.uniform(.135, .19)
            t = rnd.choice(telas)
            with aparatos.Grupo((0, 0, 0)) as gr:
                aparatos.libro(w, h, g_, t, (0, 0, 0), (0, 0, 0))
            for o in gr.o:  # de pie, con el lomo hacia la habitación
                o.matrix_basis = Matrix.Translation((x + g_ / 2, y + w / 2 - .09, z + h / 2)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ Matrix.Translation((0, 0, -g_ / 2)) @ o.matrix_basis
            x += g_ + rnd.uniform(.0006, .003)

    B = [SUELO + z for z in (.115, .600, 1.085, 1.570, 2.060)]
    fila(3.03, 3.44, .30, B[2] + .02)
    fila(3.03, 3.62, .30, B[3] + .02)
    fila(3.30, 3.96, .30, B[1] + .02)
    for x, z, w, h in ((3.78, B[2] + .02, .26, .17), (3.20, B[1] + .02, .22, .20), (3.82, B[3] + .02, .24, .14)):
        box("caja_archivo", (w, .30, h), (x, .30, z + h / 2), "metal", bev=.004, seg=3)
        box("caja_archivo_placa", (.060, .0014, .030), (x, .1495, z + h * .62), "aluminio", bev=.0004)
    # fondo: librería, butaca y lámparas apagadas (dan vida a los reflejos)
    for i in range(5):
        box("sala_balda", (3.8, .30, .036), (-.6, PF + .20, SUELO + .30 + i * .46), "roble", bev=.002)
        x = -2.4
        while x < 1.2:
            if rnd.random() < .12:
                x += rnd.uniform(.08, .3)
                continue
            w, h = rnd.uniform(.02, .05), rnd.uniform(.18, .32)
            box("sala_libro", (w, .19, h), (x + w / 2, PF + .20, SUELO + .318 + i * .46 + h / 2), rnd.choice(telas), bev=0)
            x += w + .002
    for o in trae("mid_century_lounge_chair"):
        o.location, o.rotation_euler = (-2.25, -2.75, SUELO), (0, 0, rad(150))
        o.name = "sala_butaca"
    for x, y in ((-1.4, -3.9), (1.9, -3.9)):
        for o in trae("modern_ceiling_lamp_01"):
            o.location = (x, y, TECHO - .02)
            o.name = "techo_lampara"
    # lámpara de pie con pantalla de lino: en los días grises da el calor de la habitación
    lathe("sala_pie", [(0, .02), (.15, .02), (.16, .012), (.16, 0), (0, 0)], (-2.75, -4.6, SUELO), "acero", seg=64)
    lathe("sala_pie", [(.010, 0), (.010, 1.35)], (-2.75, -4.6, SUELO), "acero", seg=24)
    lathe("sala_pantalla", [(.215, -.16), (.165, .16)], (-2.75, -4.6, .75), "pantalla_tela", seg=96).visible_glossy = False  # alumbra, pero no deja una mancha en los cristales
    box("sala_alfombra", (2.6, 1.9, .012), (-.4, -2.6, SUELO + .006), "lino_oscuro", bev=.004)


# ---------------------------------------------------------------- luces: una por capa
def luces():
    """Crea todas las luces apagadas y devuelve enciende(capa)."""
    grupo = {k: [] for k in ("cielo", "sol", "lampara", "pantalla", "neon")}

    def luz(capa, tipo, energia, color, m, **k):
        l = bpy.data.lights.new(capa, tipo)
        l.energy, l.color = energia, color
        for a, b in k.items():
            setattr(l, a, b)
        o = bpy.data.objects.new("luz_" + capa, l)
        o.matrix_basis = m
        col.objects.link(o)
        grupo[capa].append(o)
        return o

    lugar = lambda p, r=(0, 0, 0): Matrix.LocRotScale(Vector(p), Euler(r), None)
    a, e = rad(68.0), rad(26.0)  # el mismo sol que en la ciudad: rumbo 190°, y la ventana mira a 122°
    d = Vector((-math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), -math.sin(e)))
    luz("sol", "SUN", 6.0, (1, .92, .82), d.to_track_quat("-Z", "Y").to_matrix().to_4x4(), angle=rad(.55))
    # resto de la casa, detrás de la cámara
    luz("cielo", "AREA", 120, (1, .95, .88), lugar((1.9, -6.6, 1.35), (rad(82), 0, rad(12))), shape="RECTANGLE", size=3.0, size_y=1.8).visible_glossy = False
    import aparatos as A
    luz("lampara", "SPOT", 9.0, (1, .62, .32), Matrix.LocRotScale(A.LAMPP, Euler(A.LAMPR), None) @ Matrix.Translation((0, 0, -.019)), spot_size=rad(125), spot_blend=.5, shadow_soft_size=.020)
    luz("lampara", "POINT", 30.0, (1, .60, .32), lugar((-2.75, -4.6, .75)), shadow_soft_size=.05).visible_glossy = False
    # cada pantalla ilumina con su color; las de Vekral no alumbran el servidor, porque sus reflejos en las tarjetas parecían manchas
    pc = bpy.data.collections.new("servidor_sin_moviles")
    for o in list(bpy.data.objects):
        if o.type in ("MESH", "CURVE"):
            c = sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8
            if -.90 < c.x < -.50 and -.09 < c.y < .32 and .003 < c.z < .47:
                pc.objects.link(o)
    for x in pc.collection_objects:
        x.light_linking.link_state = "EXCLUDE"
    TAM = {}
    tono = dict(pant_movil=(1.0, .76, .46), pant_monitor=(.62, .74, 1.0), pant_portatil=(.98, .98, 1.0), pant_tpv=(.86, .93, 1.0), pant_lector=(.80, .92, 1.0), pant_crt=(.42, .66, 1.0), pant_reloj=(1.0, .50, .16), pant_radar=(.24, 1.0, .46), pant_radar_txt=(1.0, .58, .20), pant_macbook=(1.0, .84, .60), pant_movil2=(.94, .90, 1.0), pant_pulsera=(1.0, .80, .52))
    for o in list(bpy.data.objects):
        n = nombre(o)
        if n in tono and o.type == "MESH":
            v = np.array([q.co for q in o.data.vertices])
            t = v.max(0) - v.min(0)
            TAM[n] = (o, float(t[0]), float(t[1]))
            f = .07 if n == "pant_reloj" else .45 if n in ("pant_movil", "pant_radar", "pant_pulsera", "pant_radar_txt", "pant_macbook", "pant_movil2") else .62 if n == "pant_tpv" else 1.0
            luz("pantalla", "AREA", 17.1 * float(t[0] * t[1]) * f, tono[n], o.matrix_world @ Matrix.Translation((0, 0, float(v[:, 2].max()) + .0025)) @ Euler((math.pi, 0, 0)).to_matrix().to_4x4(), shape="RECTANGLE", size=float(t[0]), size_y=float(t[1]))
            grupo["pantalla"][-1].visible_camera = False
            if n in ("pant_movil", "pant_movil2", "pant_pulsera", "pant_macbook"):
                grupo["pantalla"][-1].light_linking.receiver_collection = pc

    wo = bpy.data.worlds.new("fuera")
    scene.world = wo
    wo.use_nodes = True
    t = wo.node_tree
    bg = t.nodes["Background"]
    ev, mp, tc = (t.nodes.new("ShaderNode" + n) for n in ("TexEnvironment", "Mapping", "TexCoord"))
    ims = {k: bpy.data.images.load(os.path.join(Mat.datos, "luz", k + ".exr")) for k in ("dia",)}
    ev.image = ims["dia"]
    mp.inputs["Rotation"].default_value = (0, 0, rad(-90))
    t.links.new(tc.outputs["Generated"], mp.inputs[0])
    t.links.new(mp.outputs[0], ev.inputs[0])
    t.links.new(ev.outputs[0], bg.inputs[0])
    po = bpy.data.lights.new("portal", "AREA")
    po.shape, po.size, po.size_y = "RECTANGLE", VX[-1] - VX[0], VZ1 - VZ0
    po.cycles.is_portal = True
    portal = bpy.data.objects.new("portal", po)
    portal.location, portal.rotation_euler = ((VX[0] + VX[-1]) / 2, .830, (VZ0 + VZ1) / 2), (rad(-90), 0, 0)
    col.objects.link(portal)

    def emite(mat, f):
        for n in mats[mat].node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Emission Strength"].default_value = f

    def enciende(capa):
        for k, L in grupo.items():
            for o in L:
                o.hide_render = k != capa
        fuera = capa == "cielo"
        portal.hide_render = not fuera
        bg.inputs[1].default_value = 1.0 if fuera else 0.0
        emite("pant_bombilla", 60.0 if capa == "lampara" else 0.0)
        emite("pant_led", 2.2 if capa == "pantalla" else 0.0)
        neones.enciende(capa == "neon")
        mats["cristal"].node_tree.nodes["reflejo"].outputs[0].default_value = .22 if capa in ("cielo", "sol") else .5

    return enciende, TAM


def monta(aparatos):
    mesa()
    ventana()
    boveda()
    habitacion()
    vida(aparatos)
    neones.monta()
