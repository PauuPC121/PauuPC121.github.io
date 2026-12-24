# Los aparatos del escritorio, rehechos con detalle. Mismo tamaño y sitio que en escritorio.py; sin marcas ni logotipos.
# Cada función deja su aparato colocado. Las pantallas se llaman pant_*: la web dibuja en ellas lo que enseñan.
from taller import *

MX, SX, NX, LX, QX, TX, CX = -1.30, -.70, -.255, .56, .235, 1.33, 2.05
RECURSOS = os.path.join(AQUI, "recursos")
YA = lambda: set(bpy.data.objects)


class Grupo:
    """Todo lo que se crea dentro se coloca junto al salir."""

    def __init__(s, loc, rot=(0, 0, 0)):
        s.m = Matrix.LocRotScale(Vector(loc), Euler(rot), None)

    def __enter__(s):
        s.antes = YA()
        return s

    def __exit__(s, *a):
        s.o = [o for o in bpy.data.objects if o not in s.antes]
        for o in s.o:
            if not o.parent:  # lo que cuelga de otro objeto ya se mueve con él
                o.matrix_basis = s.m @ o.matrix_basis


def tecla_alta(w, d, h, mat, loc, rot=(0, 0, 0), arriba=.80, name="tec"):
    """Tecla de perfil trapezoidal con la cara de arriba hundida."""
    bm = bmesh.new()
    a, b = .0004, 6
    base = [bm.verts.new((x, y, 0)) for x, y in rrect(w, d, .0012, 3)]
    k = w - (d * (1 - arriba))
    alto = [bm.verts.new((x, y + d * .03, h - .0009)) for x, y in rrect(k, d * arriba, .0020, 3)]
    alto2 = [bm.verts.new((x, y + d * .03, h)) for x, y in rrect(k - .0012, d * arriba - .0012, .0018, 3)]
    hondo = [bm.verts.new((x, y + d * .03, h - .0007)) for x, y in rrect((k - .0012) * .55, (d * arriba - .0012) * .55, .0012, 3)]
    n = len(base)
    for p, q in ((base, alto), (alto, alto2), (alto2, hondo)):
        for i in range(n):
            bm.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
    bm.faces.new(hondo)
    return junta(name, bm, mat, 48, loc, rot)


# ---------------------------------------------------------------- móvil, soporte, mancuernas y botella
def movil(x, y, rz, pant="pant_movil", lado=-1):
    """Teléfono en su soporte. lado = por dónde se va el cable hacia la ventana."""
    W, H, D = .0735, .152, .0082
    with Grupo((x, y, 0), (0, 0, rz)):
        with Grupo((0, 0, .083), (rad(68), 0, 0)):
            slab("movil_marco", W, H, .0125, D, (0, 0, 0), "titanio", bev=.0019, seg=5, n=14)
            slab("movil_cristal", W - .0022, H - .0022, .0115, .0009, (0, 0, D / 2), "negro_brillo", bev=.00042, seg=3, n=14)
            slab("movil_dorso", W - .0022, H - .0022, .0115, .0009, (0, 0, -D / 2), "negro_brillo", bev=.00042, seg=3, n=14)
            for s in (-1, 1):
                box("movil_banda", (W + .00006, .0011, D - .0036), (0, s * (H / 2 - .0190), 0), "silicona", bev=0)
                box("movil_banda", (.0011, H + .00006, D - .0036), (s * (W / 2 - .0190), 0, 0), "silicona", bev=0)
            slab("movil_boton", .0180, .0030, .0014, .0014, (W / 2 + .0002, .026, 0), "titanio", rot=(rad(90), 0, rad(90)), bev=.0004, seg=3)
            for y, l in ((.045, .0085), (.028, .0135), (.0105, .0135)):
                slab("movil_boton", l, .0030, .0014, .0014, (-W / 2 - .0002, y, 0), "titanio", rot=(rad(90), 0, rad(90)), bev=.0004, seg=3)
            slab("movil_auricular", .0125, .0009, .0004, .0003, (0, H / 2 - .0022, D / 2 + .0004), "goma", bev=0)
            slab("movil_camaras", .034, .036, .009, .0030, (.0145, .0525, -D / 2 - .0015), "titanio", bev=.0010, seg=3, n=8)
            slab("movil_usb", .0088, .0028, .0013, .0016, (0, -H / 2 + .0006, 0), "goma", rot=(rad(90), 0, 0), bev=0)
            panel(pant, W - .0062, H - .0062, .0095, (0, 0, D / 2 + .00055), "pant_movil", n=10)
            # cable enchufado por debajo
            slab("usb_clavija", .0112, .0062, .0029, .017, (0, -H / 2 - .0092, 0), "trenza_clara", rot=(rad(90), 0, 0), bev=.0008, seg=3)
            lathe("usb_cuello", [(.0024, 0), (.0024, .010), (.0017, .013)], (0, -H / 2 - .017, 0), "silicona", seg=20, rot=(rad(90), 0, 0))
        # soporte de aluminio pulido: base pesada, brazo con bisagra, placa y dos uñas con silicona
        slab("soporte_base", .098, .108, .022, .0085, (0, .020, .0052), "cromo", bev=.0022, seg=4, n=12)
        slab("soporte_goma", .090, .100, .020, .0014, (0, .020, .0007), "goma", bev=0, n=12)
        lathe("bisagra", [(0, -.024), (.0052, -.024), (.0060, -.0232), (.0060, .0232), (.0052, .024), (0, .024)], (0, .0545, .0135), "cromo", seg=32, rot=(0, rad(90), 0))
        for s in (-1, 1):
            tornillo((s * .0241, .0545, .0135), .0030, (0, s * rad(90), 0))
        slab("soporte_brazo", .034, .100, .006, .0058, (0, .0405, .063), "cromo", rot=(rad(106), 0, 0), bev=.0016, seg=3)
        slab("soporte_placa", .058, .078, .010, .0044, (0, .0195, .0835), "cromo", rot=(rad(68), 0, 0), bev=.0014, seg=3, n=8)
        slab("soporte_almohadilla", .050, .070, .008, .0016, (0, .0163, .0822), "silicona", rot=(rad(68), 0, 0), bev=.0004, seg=2, n=8)
        for s in (-1, 1):
            q = rad(-22)
            box("soporte_una", (.0135, .034, .0050), (s * .0195, -.0195, .0088), "cromo", rot=(q, 0, 0), bev=.0016, seg=3)
            box("soporte_tope", (.0135, .0046, .0135), (s * .0195, -.0362, .0205), "cromo", rot=(q, 0, 0), bev=.0016, seg=3)
            box("soporte_almohadilla", (.0112, .0012, .0100), (s * .0195, -.0338, .0212), "silicona", rot=(q, 0, 0), bev=.0004, seg=2)
    a = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, "Z")
    pt = [a @ Vector((lado * -p[0], p[1], p[2])) for p in ((0, -.0165, .0055), (0, -.030, .0030), (-.022, -.048, .0024), (-.060, -.030, .0024), (-.066, .030, .0024), (-.058, .110, .0024))]
    fx = x + lado * .055
    cable([tuple(p) for p in pt] + [(fx, .30, .0024), (fx + lado * .010, .432, .0024), (fx + lado * .010, .463, -.006), (fx + lado * .010, .468, -.14)], .0016, "trenza_clara")


def pulsera(x, y, rz):
    """Reloj inteligente en su soporte: la correa abraza un taco de nogal entre dos placas."""
    R1, R2 = .0262, .0290  # hueco de la correa: alto y fondo
    W, H, D = .0400, .0465, .0092
    with Grupo((x, y, 0), (0, 0, rz)):
        slab("soporte_base", .066, .074, .016, .0070, (0, .012, .0045), "cromo", bev=.0020, seg=4, n=12)
        slab("soporte_goma", .060, .068, .014, .0012, (0, .012, .0006), "goma", bev=0, n=12)
        for s in (-1, 1):
            slab("pulsera_placa", .022, .064, .0095, .0032, (s * .0178, .018, .036), "cromo", rot=(rad(90), 0, rad(90)), bev=.0008, seg=3, n=10)
            tornillo((s * .0195, .0180, .0600), .0026, (0, s * rad(90), 0))
        with Grupo((0, -.0085, .0655), (rad(74), 0, 0)):
            slab("pulsera_caja", W, H, .0122, D, (0, 0, 0), "titanio", bev=.0030, seg=7, n=16)
            slab("pulsera_cristal", W - .0030, H - .0030, .0108, .0018, (0, 0, D / 2 - .0002), "negro_brillo", bev=.0008, seg=5, n=16)
            panel("pant_pulsera", W - .0072, H - .0072, .0088, (0, 0, D / 2 + .00085), "pant_movil", n=12)
            lathe("pulsera_corona", [(0, .0034), (.0030, .0034), (.0036, .0028), (.0036, .0004), (.0030, 0), (0, 0)], (W / 2 - .0003, .0088, .0004), "moleteado", seg=48, rot=(0, rad(90), 0))
            lathe("pulsera_corona", [(0, .0037), (.0022, .0036), (.0026, .0033)], (W / 2 - .0003, .0088, .0004), "goma", seg=32, rot=(0, rad(90), 0))
            slab("pulsera_boton", .0120, .0030, .0014, .0012, (W / 2 + .0002, -.0078, .0002), "titanio", rot=(rad(90), 0, rad(90)), bev=.0004, seg=3)
            lathe("pulsera_sensor", [(0, -.0068), (.0120, -.0066), (.0145, -.0046), (0, -.0046)], (0, 0, 0), "negro_brillo", seg=48)
            zc = -.0045 - R2 * .92
            ov = [(0, R1 * math.sin(rad(a)), zc + R2 * math.cos(rad(a))) for a in range(50, 311, 5)]
            cam = [(0, .0222, .0004), (0, .0243, -.0040)] + ov[2:-2] + [(0, -.0243, -.0040), (0, -.0222, .0004)]
            barre("pulsera_correa", cam, [(-.0011, -.0100), (-.0007, -.0108), (.0007, -.0108), (.0011, -.0100), (.0011, .0100), (.0007, .0108), (-.0007, .0108), (-.0011, .0100)], "correa", lado=(1, 0, 0), ang=50)
            k = [((R1 - .0014) * math.cos(rad(a)), zc + (R2 - .0014) * math.sin(rad(a))) for a in range(0, 360, 6)]
            barre("pulsera_taco", [(-.0160, 0, 0), (.0160, 0, 0)], [(-min(max(a, -1), 1), min(b, -.0072)) for a, b in k], "nogal", lado=(0, 0, 1), ang=30)


def mancuerna(loc, rz, vuelta=30):
    r, ap = .0475, math.cos(rad(30))
    with Grupo((loc[0], loc[1], r * ap), (rad(vuelta), 0, rz)):
        for s in (-1, 1):
            lathe("disco", [(0, -.0300), (r * .50, -.0300), (r * .54, -.0288), (r * .80, -.0282), (r * .95, -.0215), (r, -.0150), (r, .0150), (r * .95, .0215), (r * .80, .0282), (r * .54, .0288), (0, .0288)], (s * .088, 0, 0), "caucho", seg=6, rot=(0, s * rad(90), 0), ang=24)
            lathe("aro", [(.0165, -.0045), (.0235, -.0045), (.0250, -.0030), (.0250, .0020), (.0230, .0036), (.0165, .0050)], (s * .0545, 0, 0), "cromo", seg=48, rot=(0, s * rad(-90), 0))
            texto("10", .034, (s * .1181, 0, .0), "letra2", (rad(90), 0, s * rad(90)), grueso=.0005)
            texto("KG", .0085, (s * .1181, 0, -.0205), "letra2", (rad(90), 0, s * rad(90)), grueso=.0005)
        pr = []
        for i in range(49):
            t = i / 48
            pr.append((.0128 + .0036 * math.sin(math.pi * t) ** 1.4, (t - .5) * .104))
        lathe("mango", pr, (0, 0, 0), "moleteado", seg=96, rot=(0, rad(90), 0), ang=80)


def botella(x, y):
    lathe("botella", [(0, .0008), (.0335, .0008), (.0362, .0032), (.0368, .0075), (.0368, .178), (.0358, .190), (.0322, .202), (.0262, .210), (.0248, .214), (.0248, .219)], (x, y, 0), "metal", seg=96, ang=30)
    lathe("botella_aro", [(.0252, .2185), (.0262, .2192), (.0262, .2222), (.0252, .2230)], (x, y, 0), "cromo", seg=72)
    lathe("botella_tapon", [(.0258, .2226), (.0282, .2236), (.0288, .2256), (.0288, .2520), (.0274, .2550), (.0200, .2562), (0, .2564)], (x, y, 0), "goma", seg=72, ang=30)
    barre("botella_asa", arco(0, .2560, .0190, 8, 172, 24), [(-.0050, -.0016), (.0050, -.0016), (.0058, 0), (.0050, .0016), (-.0050, .0016), (-.0058, 0)], "cromo", lado=lambda t: (math.cos(rad(8 + 164 * t)), 0, math.sin(rad(8 + 164 * t)))).matrix_basis = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rad(35), 4, "Z")


def auriculares(x, y, rz):
    with Grupo((x, y, 0), (0, 0, rz)):
        lathe("sop_base", [(0, .0140), (.050, .0140), (.0535, .0118), (.0540, .0095), (.0540, .0020), (.0525, 0), (0, 0)], (0, 0, 0), "nogal", seg=96, ang=30)
        lathe("sop_vara", [(.0085, .0140), (.0085, .0165), (.0048, .0180), (.0048, .2300), (0, .2300)], (0, 0, 0), "cromo", seg=32)
        barre("sop_cuna", arco(0, .1970, .0370, 25, 155, 24), [(-.015, -.0022), (.015, -.0022), (.015, .0022), (-.015, .0022)], "cromo", lado=lambda t: (math.cos(rad(25 + 130 * t)), 0, math.sin(rad(25 + 130 * t))))
        R, z0 = .0800, .1590
        f = lambda t: (math.cos(rad(-6 + 192 * t)), 0, math.sin(rad(-6 + 192 * t)))
        barre("aur_diadema", arco(0, z0, R, -6, 186, 72), [(-.0120, -.0011), (.0120, -.0011), (.0130, 0), (.0120, .0011), (-.0120, .0011), (-.0130, 0)], "metal", lado=f)
        f2 = lambda t: (math.cos(rad(38 + 104 * t)), 0, math.sin(rad(38 + 104 * t)))
        barre("aur_acolchado", arco(0, z0, R - .0062, 38, 142, 48), [(.0150 * math.cos(a), .0058 * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(16))], "almohadilla", lado=f2, ang=60)
        for s in (-1, 1):
            xo = s * R
            barre("aur_horquilla", [(xo + s * .004, .046 * math.sin(rad(a)), z0 - .064 + .046 * math.cos(rad(a)) * 1.12) for a in range(-98, 99, 7)], [(-.0030, -.0014), (.0030, -.0014), (.0030, .0014), (-.0030, .0014)], "cromo", lado=(1, 0, 0))
            box("aur_brazo", (.0030, .0125, .040), (xo + s * .0012, 0, z0 + .002), "cromo", bev=.0008, seg=2)
            with Grupo((xo, 0, z0 - .064), (0, s * rad(90), 0)):
                o = lathe("aur_copa", [(0, .0180), (.0150, .0178), (.0270, .0160), (.0345, .0120), (.0372, .0060), (.0372, -.0020), (.0355, -.0040), (0, -.0040)], (0, 0, 0), "negro", seg=96, ang=30)
                o.scale = (1.14, .98, 1)
                o = lathe("aur_aro", [(.0215, .0172), (.0222, .0182), (.0235, .0179), (.0240, .0166)], (0, 0, 0), "cromo", seg=96)
                o.scale = (1.14, .98, 1)
                o = lathe("aur_cojin", [(.0195 + .0085 * math.cos(a) + .0070, -.0125 + .0092 * math.sin(a)) for a in (2 * math.pi * i / 18 for i in range(19))], (0, 0, 0), "almohadilla", seg=96, ang=70)
                o.scale = (1.14, .98, 1)
                o = lathe("aur_malla", [(0, -.0080), (.0200, -.0080)], (0, 0, 0), "lino_oscuro", seg=48)


# ---------------------------------------------------------------- servidor con tres gráficas
FM = Matrix.LocRotScale(Vector((SX, .10, 0)), Euler((0, 0, rad(7))), None)
VENT = []  # centros de los ventiladores, en ejes del servidor


def grafica3(gx, gy, gz, GW, GH, GD):
    """Una tarjeta gráfica vista de frente: carcasa recortada, aletas, tubos y tres ventiladores."""
    hx = [gx + (f - 1) * .0815 for f in range(3)]
    R0 = .0368
    w, h = GW / 2, GH / 2
    c = .010
    cont = [(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c * 2.2), (w - c * 2.2, h), (-w + c, h), (-w, h - c), (-w, -h + c)]
    placa("gpu_carcasa", cont, .0150, "grafito", (gx, gy + .0150, gz), (rad(90), 0, 0), .0010, [(x - gx, 0, R0) for x in hx])
    # segunda piel: placas anguladas que dejan ver la carcasa entre medias
    for s in (-1, 1):
        a = [(s * w * .985, -h * .84), (s * w * .985, h * .55), (s * w * .80, h * .93), (s * w * .40, h * .93), (s * w * .335, h * .80), (s * w * .335, -h * .80), (s * w * .40, -h * .93), (s * w * .90, -h * .93)]
        placa("gpu_piel", a[::s], .0030, "aluminio", (gx, gy, gz), (rad(90), 0, 0), .0007, [(x - gx, 0, R0 + .0030) for x in hx])
    placa("gpu_piel", [(-w * .295, -h * .93), (w * .295, -h * .93), (w * .295, h * .93), (-w * .295, h * .93)], .0022, "metal", (gx, gy, gz), (rad(90), 0, 0), .0007, [(x - gx, 0, R0 + .0030) for x in hx])
    # aletas del disipador y tubos de calor
    n = int((GW - .012) / .0036)
    cubos("gpu_aletas", [((.00045, .030, GH - .014), (gx - w + .006 + i * .0036, gy + .0335, gz)) for i in range(n + 1)], "aluminio")
    for dz in (-.030, -.012, .012, .030):
        tube("gpu_tubo", [(gx - w + .010, gy + .026, gz + dz), (gx, gy + .026, gz + dz), (gx + w - .010, gy + .026, gz + dz)], .0030, "cobre", seg=12, res=4)
    box("gpu_placa", (GW + .004, .0018, GH + .006), (gx, gy + GD + .0036, gz), "pcb", bev=.0004)
    box("gpu_dorsal", (GW + .004, .0014, GH + .006), (gx, gy + GD + .0062, gz), "grafito", bev=.0004)
    for sx_, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        tornillo((gx + sx_ * (w - .0085), gy - .0028, gz + sz * (h - .0125)), .0021, (rad(90), 0, 0))
    for x in hx:
        lathe("gpu_aro", [(R0 + .0030, .0004), (R0 + .0030, .0036), (R0 + .0022, .0046), (R0 + .0008, .0046), (R0 - .0002, .0030), (R0 - .0002, -.0150)], (x, gy, gz), "cromo", seg=128, rot=(rad(90), 0, 0), ang=30)
        lathe("gpu_luz", [(R0 + .0009, .0047), (R0 + .0013, .0052), (R0 + .0019, .0052), (R0 + .0023, .0047)], (x, gy, gz), "pant_led", seg=128, rot=(rad(90), 0, 0))
        cubos("gpu_araña", [((.0700, .0012, .0036), (0, 0, 0)), ((.0036, .0012, .0700), (0, 0, 0))], "negro", (x, gy + .0165, gz), (0, rad(22), 0))
        ventilador((x, gy + .0030, gz))
        VENT.append((x, gy, gz))
    # franja de luz y conector de corriente con su mazo de cables enfundados
    box("gpu_luz", (GW * .52, .0012, .0022), (gx - GW * .16, gy - .0034, gz + h - .0052), "pant_led", bev=.0003)


def ventilador(c):
    """Once palas curvas girando: la cámara las ve movidas, como en una foto."""
    bm = bmesh.new()
    for b in range(11):
        a0 = 2 * math.pi * b / 11
        fi = []
        for i in range(9):
            t = i / 8
            r = .0112 + .0232 * t
            a = a0 + .62 * t ** 1.6
            w = .30 + .16 * t
            fi.append([bm.verts.new((r * math.cos(a + q * w), r * math.sin(a + q * w), .0036 + q * .0088 * (1.1 - .35 * t))) for q in (-.5, -.25, 0, .25, .5)])
        for i in range(8):
            for j in range(4):
                bm.faces.new((fi[i][j], fi[i + 1][j], fi[i + 1][j + 1], fi[i][j + 1]))
    m = Matrix.Translation(c) @ Euler((rad(90), 0, 0)).to_matrix().to_4x4()
    o = junta("pala", bm, "pala", 60)
    o.modifiers.new("s", "SOLIDIFY").thickness = .0007
    r = lathe("pala_aro", [(.0344, .0002), (.0354, .0002), (.0354, .0062), (.0344, .0062), (.0344, .0002)], (0, 0, 0), "pala", seg=96)
    e = bpy.data.objects.new("eje", None)
    col.objects.link(e)
    e.matrix_basis = m
    for x in (o, r):
        x.parent = e
    e.rotation_mode = "XYZ"
    k = random.uniform(0, 360)
    for fr, g in ((0, k - 10), (2, k + 10)):
        q = (m @ Matrix.Rotation(rad(g), 4, "Z"))
        e.rotation_mode = "QUATERNION"
        cu = q.to_quaternion()
        if fr:
            cu.make_compatible(e.rotation_quaternion)
        e.rotation_quaternion = cu
        e.keyframe_insert("rotation_quaternion", frame=fr)
    h = lathe("cubo_vent", [(0, .0098), (.0085, .0094), (.0112, .0082), (.0120, .0060), (.0120, -.0010)], c, "negro", seg=64, rot=(rad(90), 0, 0), ang=30)
    lathe("cubo_vent", [(.0040, .0099), (.0072, .0100), (.0076, .0096)], c, "cromo", seg=48, rot=(rad(90), 0, 0))
    return e


def servidor():
    SW, SH, SD = .30, .43, .30
    with Grupo((SX, .10, 0), (0, 0, rad(7))) as gr:
        yf = -SD / 2
        slab("caja_base", SW, SD, .006, .020, (0, 0, .023), "metal", bev=.0018, seg=3)
        # techo con lamas
        for s in (-1, 1):
            box("caja_techo", (SW, .036, .014), (0, s * (SD / 2 - .018), SH), "metal", bev=.0018, seg=3)
            box("caja_techo", (.030, SD - .07, .014), (s * (SW / 2 - .015), 0, SH), "metal", bev=.0012, seg=2)
        cubos("rejilla", [((.0042, SD - .070, .0090), (-.1155 + i * .0110, 0, SH + .0005)) for i in range(22)], "metal")
        box("caja_fondo", (SW - .01, .004, SH - .03), (0, SD / 2 - .004, SH / 2 + .01), "metal", bev=.001)
        for s in (-1, 1):
            box("caja_lado", (.0022, SD - .024, SH - .036), (s * (SW / 2 - .0030), 0, SH / 2 + .012), "chapa_perf", bev=.0004, seg=1)
            box("caja_canto", (.0095, .0095, SH - .036), (s * (SW / 2 - .0050), yf + .0060, SH / 2 + .012), "cromo", bev=.0022, seg=4)
            box("caja_canto", (.0095, .0095, SH - .036), (s * (SW / 2 - .0050), -yf - .0060, SH / 2 + .012), "metal", bev=.0022, seg=3)
            for y in (-.11, .11):
                lathe("pata", [(0, 0), (.0125, 0), (.0140, .0022), (.0140, .0105), (.0120, .0130), (0, .0130)], (s * .120, y, 0), "goma", seg=40)
                lathe("pata_aro", [(.0141, .0060), (.0148, .0066), (.0148, .0090), (.0141, .0096)], (s * .120, y, 0), "cromo", seg=48)
        # placa base al fondo: disipadores, memorias y conectores
        box("placa_base", (SW - .034, .0018, SH - .070), (0, SD / 2 - .020, SH / 2 + .010), "pcb", bev=0)
        cubos("vrm", [((.0016, .022, .034), (-.112 + i * .0034, SD / 2 - .033, SH - .055)) for i in range(16)], "grafito")
        for i in range(4):
            box("memoria", (.0036, .034, .100), (.050 + i * .0088, SD / 2 - .039, SH - .085), "negro", bev=.0008)
            box("memoria_luz", (.0030, .0022, .096), (.050 + i * .0088, SD / 2 - .057, SH - .085), "pant_led", bev=.0006)
        # las tres gráficas
        GW, GH, GD = .2560, .1080, .0480
        for k in range(3):
            gz = .0940 + k * .1190
            grafica3(-.0140, -.0880, gz, GW, GH, GD)
            for f in range(8):  # mazo: dos filas de cuatro cables
                a, b = f % 4, f // 4
                x0, y0 = .1165, -.0660 + a * .0042
                z0 = gz + .034 - b * .0042
                tube("mazo", [(x0 - .008, y0, z0), (x0 + .006 + b * .0036, y0, z0 - .001), (.1335 + b * .0034, y0 + .006, z0 - .020 - a * .001), (.1330 + b * .0034, .020 + a * .004, z0 - .034), (.120, .100, z0 - .040)], .00150, "trenza" if (a + b) % 3 else "trenza_clara", seg=10, res=10)
            box("conector", (.0120, .0205, .0110), (.1125, -.0597, gz + .0319), "goma", bev=.0008)
            box("peine", (.0075, .0190, .0022), (.1352, -.0560, gz + .0140), "silicona", bev=.0008)
        # cristal templado delantero con cuatro tornillos de mano
        fr = yf - .0062
        z0, z1 = .040, SH - .014
        placa("caja_cristal", [(-.139, z0), (.139, z0), (.139, z1), (-.139, z1)], .0034, "vidrio", (0, fr + .0017, 0), (rad(90), 0, 0), .0006)
        for (x, z) in ((-.129, z0 + .010), (.129, z0 + .010), (-.129, z1 - .010), (.129, z1 - .010)):
            lathe("pomo", [(0, .0078), (.0046, .0078), (.0056, .0068), (.0056, .0008), (.0048, 0), (0, 0)], (x, fr - .0017, z), "cromo", seg=40, rot=(rad(90), 0, 0))
            lathe("pomo", [(0, .0060), (.0042, .0060), (.0042, 0), (0, 0)], (x, fr + .0080, z), "goma", seg=24, rot=(rad(90), 0, 0))
        # frontal de abajo: botón con aro de luz, puertos y franja
        lathe("boton", [(0, .0024), (.0052, .0024), (.0058, .0016), (.0058, 0)], (-.118, yf, .0230), "cromo", seg=48, rot=(rad(90), 0, 0))
        lathe("boton_luz", [(.0064, .0004), (.0068, .0010), (.0074, .0010), (.0078, .0004)], (-.118, yf, .0230), "pant_led", seg=48, rot=(rad(90), 0, 0))
        for i, (w, h) in enumerate(((.0130, .0050), (.0130, .0050), (.0088, .0030))):
            slab("puerto", w + .0024, h + .0024, .0014, .0010, (-.090 + i * .0205, yf - .0002, .0230), "cromo", rot=(rad(90), 0, 0), bev=.0003, seg=2)
            slab("puerto", w, h, .0009, .0014, (-.090 + i * .0205, yf - .0004, .0230), "goma", rot=(rad(90), 0, 0), bev=0)
        box("led_barra", (.128, .0016, .0022), (.066, yf - .0004, .0230), "pant_led", bev=.0004)
    pegatinas()
    for o in gr.o:  # los ejes animados se mueven con la caja
        if nombre(o) == "eje":
            for ly in o.animation_data.action.layers:
                for st in ly.strips:
                    for cb in st.channelbags:
                        fc = {f.array_index: f for f in cb.fcurves}
                        for i in range(2):
                            q = FM.to_quaternion() @ __import__("mathutils").Quaternion([fc[k].keyframe_points[i].co[1] for k in range(4)])
                            for k in range(4):
                                fc[k].keyframe_points[i].co[1] = q[k]
                        for f in fc.values():
                            for kp in f.keyframe_points:
                                kp.interpolation = "LINEAR"
    cable(cae((SX + .03, .262, .060), (SX - .04, .432), lado=-.03), .0040)
    cable(cae((SX + .075, .262, .110), (SX + .10, .432), lado=.02), .0030, "trenza")


def pegatinas():
    """Los modelos de IA, pegados en el cristal del servidor. Medidas y sitio en pegatinas.py."""
    import pegatinas as pg
    with Grupo((SX, .10, 0), (0, 0, rad(7))):
        for n, (px, pz, g, w) in pg.SITIO.items():
            pegatina("peg_" + n, os.path.join(pg.CARPETA, n + ".png"))
            panel("pegatina", w / 1000, pg.alto(n, w) / 1000, .0002, (px / 1000, pg.Y, pz / 1000), "peg_" + n, rot=(rad(90), rad(g), 0), group="static", n=1)


# ---------------------------------------------------------------- monitor con barra de luz, teclado y ratón
def monitor():
    NW, NH = .562, .324
    with Grupo((NX, .15, 0), (0, 0, rad(-5))):
        with Grupo((0, 0, .285), (rad(86), 0, 0)):
            slab("mon_marco", NW, NH, .0075, .0088, (0, 0, .0006), "negro", bev=.0011, seg=3, n=8)
            slab("mon_cristal", NW - .0030, NH - .0030, .0062, .0010, (0, 0, .0050), "negro_brillo", bev=.0003, seg=2, n=8)
            slab("mon_canto", NW + .0014, NH + .0014, .0082, .0072, (0, 0, -.0034), "aluminio", bev=.0014, seg=3, n=8)
            slab("mon_dorso", NW * .62, NH * .66, .022, .026, (0, .004, -.0190), "negro", bev=.0080, seg=5, n=10)
            panel("pant_monitor", NW - .012, NH - .012, .004, (0, 0, .0056), "pant_monitor")
            box("mon_led", (.0050, .0009, .0004), (NW / 2 - .030, -NH / 2 + .0030, .0056), "pant_led", bev=0)
            lathe("mon_anclaje", [(0, 0), (.030, 0), (.032, -.002), (.032, -.012), (0, -.012)], (0, -.004, -.032), "aluminio", seg=64)
        # columna con pasacables y pie de aluminio fresado
        slab("mon_brazo", .052, .270, .010, .0125, (0, .0475, .1440), "aluminio", rot=(rad(90), 0, 0), bev=.0022, seg=4, n=8)
        lathe("mon_pasacables", [(.0125, .0070), (.0150, .0074), (.0160, .0066), (.0160, .0056)], (0, .0475, .060), "cromo", seg=64, rot=(rad(90), 0, 0))
        lathe("mon_pasacables", [(0, .0066), (.0126, .0066)], (0, .0475, .060), "goma", seg=48, rot=(rad(90), 0, 0))
        slab("mon_pie", .235, .170, .014, .0075, (0, .034, .0050), "cromo", bev=.0020, seg=4, n=12)
        slab("mon_pie_goma", .225, .160, .012, .0014, (0, .034, .0007), "goma", bev=0, n=12)
        # barra de luz sobre el canto
        lathe("barra", [(0, -.205), (.0092, -.205), (.0104, -.2038), (.0104, .2038), (.0092, .205), (0, .205)], (0, -.020, .4640), "negro", seg=48, rot=(0, rad(90), 0))
        for s in (-1, 1):
            lathe("barra_punta", [(.0105, -.0030), (.0109, -.0024), (.0109, .0024), (.0105, .0030)], (s * .186, -.020, .4640), "cromo", seg=48, rot=(0, rad(90), 0))
        slab("barra_pinza", .038, .046, .005, .0120, (0, .0060, .4600), "negro", bev=.0030, seg=4)
        slab("barra_peso", .036, .044, .006, .0130, (0, .0330, .4390), "negro", rot=(rad(86), 0, 0), bev=.0030, seg=4)
    cable([(NX - .010, .205, .120), (NX - .010, .222, .070), (NX - .004, .200, .020), (NX, .260, .004), (NX + .03, .340, .004), (NX + .02, .432, .004), (NX + .02, .463, -.006), (NX + .02, .468, -.14)], .0030)


LETRAS = ["º1234567890'¡", "QWERTYUIOP`+", "ASDFGHJKLÑ´Ç", "<ZXCVBNM,.-"]


def teclado_negro(x, y, rz):
    """Teclado mecánico compacto, delante del monitor."""
    u = .0190
    with Grupo((x, y, 0), (0, 0, rz)):
        with Grupo((0, 0, .0125), (rad(4.5), 0, 0)):
            slab("tn_base", 16.4 * u, 6.75 * u, .007, .0150, (0, 0, -.0015), "grafito", bev=.0026, seg=4, n=8)
            slab("tn_hueco", 15.6 * u, 6.0 * u, .003, .0010, (0, 0, .0058), "goma", bev=0)
            F = [[1, .3, 1, 1, 1, 1, .3, 1, 1, 1, 1, .3, 1, 1, 1, 1, .4, 1], [1] * 13 + [2, 1], [1.5] + [1] * 12 + [1.5, 1], [1.75] + [1] * 12 + [1.25, 1], [1.25] + [1] * 11 + [1.75, 1, 1], [1.25, 1.25, 1.25, 6.25, 1.25, 1.25, 1, 1, 1]]
            for r, fila in enumerate(F):
                X, k = -7.75 * u + (0 if r else .0), 0
                esc = 15.5 / sum(fila)
                yy = (2.42 - r * 1.0 - (.12 if r else -.10)) * u
                for i, w in enumerate(fila):
                    w *= esc
                    if r == 0 and i in (1, 6, 11, 16):
                        X += w * u
                        continue
                    alto = [.0098, .0100, .0088, .0082, .0084, .0086][r]
                    m = "tecla2" if (w > 1.2 and w < 4) or r == 0 or i == len(fila) - 1 else "tecla"
                    if r == 0 and i == 0:
                        m = "rojo"
                    tecla_alta(w * u - .0010, u - .0010, alto, m, (X + w * u / 2, yy, .0066), (rad([6, 5, 2, -1, -5, -4][r]), 0, 0), .74, "tn_tecla")
                    t = ""
                    if 1 <= r <= 4:
                        j = i - (1 if r in (2, 3) else 0)
                        t = LETRAS[r - 1][j] if 0 <= j < len(LETRAS[r - 1]) and .9 < w < 1.15 else ""
                    if t:
                        texto(t, .0062, (X + w * u / 2 - .0022, yy + .0034, .0066 + alto + .00012), "letra", (rad([6, 5, 2, -1, -5, -4][r]), 0, 0))
                    X += w * u
            lathe("tn_rueda", [(0, .0145), (.0072, .0145), (.0080, .0137), (.0080, 0), (0, 0)], (7.25 * u, 2.52 * u, .0060), "cromo", seg=64)
        for s in (-1, 1):
            box("tn_pata", (.026, .010, .0070), (s * .125, .050, .0036), "goma", bev=.0010)
    cable([(x + .03, y + .068, .0110), (x + .035, y + .100, .0040), (x + .06, y + .135, .0030), (x + .02, y + .20, .0030), (x + .05, y + .30, .0030), (x + .07, .432, .0030), (x + .07, .463, -.006), (x + .07, .468, -.14)], .0021, "trenza")


def raton_negro(x, y, rz):
    with Grupo((x, y, 0), (0, 0, rz)):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1)
        for v in bm.verts:
            a, b, c = v.co
            t = (b + 1) / 2
            an = .0315 * (1 - .10 * math.sin(math.pi * t)) * (1 - .06 * t)
            v.co = (an * (abs(a) ** .72) * (1 if a > 0 else -1), .0600 * (abs(b) ** .85) * (1 if b > 0 else -1), max(-.0002, (.0385 - .0090 * t ** 1.6 + .004 * math.sin(math.pi * t)) * (abs(c) ** .62) if c > 0 else 0))
        junta("raton_n", bm, "negro", 60, (0, 0, .0010))
        box("raton_n_linea", (.0010, .052, .0060), (0, .0310, .0345), "goma", bev=0)
        lathe("raton_n_rueda", [(0, -.0032), (.0096, -.0032), (.0104, -.0022), (.0104, .0022), (.0096, .0032), (0, .0032)], (0, .0300, .0300), "caucho", seg=48, rot=(0, rad(90), 0))


# ---------------------------------------------------------------- portátil
def portatil(x, y, z, rz, pant="pant_portatil", LW=.322, LD=.226, LT=.0135, LH=.218, PH=None, sube=.0035, tactil=(.128, .078, -.066), marco=.016, lado=-1):
    """Portátil de aluminio abierto. tactil = ancho, fondo y centro del panel táctil; marco = lo que no es pantalla a lo ancho; lado = por dónde sale el cable."""
    TW, TD, TY = tactil
    PW = LW - marco
    PH = PH or PW * .625
    filas = ["              ", "º1234567890'¡ ", " QWERTYUIOP`+ç", " ASDFGHJKLÑ´ ", " ZXCVBNM,.- ", "          "]
    rows = [[1] * 14, [1] * 13 + [1.6], [1.5] + [1] * 12 + [1.1], [1.8] + [1] * 11 + [1.8], [2.3] + [1] * 10 + [2.3], [1, 1, 1, 1.25, 5.6, 1.25, 1, 1, 1, 1]]
    with Grupo((x, y, z), (0, 0, rz)):
        slab("port_base", LW, LD, .012, LT, (0, 0, LT / 2 + .0015), "aluminio", bev=.0024, seg=5, n=12)
        slab("port_bandeja", LW - .036, .110, .004, .0010, (0, .035, LT + .0014), "goma", bev=.0002, seg=1)
        slab("port_tactil", TW, TD, .005, .0008, (0, TY, LT + .0014), "aluminio", bev=.0003, seg=2)
        slab("port_surco", TW + .0012, TD + .0012, .0056, .0005, (0, TY, LT + .00128), "goma", bev=0)
        slab("port_muesca", .052, .0030, .0014, .0030, (0, -LD / 2 + .0008, LT + .0006), "goma", rot=(rad(90), 0, 0), bev=0)
        for s in (-1, 1):
            slab("port_altavoz", .0095, .108, .0012, .0003, (s * (LW / 2 - .0100), .035, LT + .00152), "altavoz", bev=0)
        kw = LW - .042
        for r, row in enumerate(rows):
            un, kx = kw / sum(row), -kw / 2
            hh = .0118 if r == 0 else .0165
            ky = .0835 - sum(.0118 if q == 0 else .0165 for q in range(r)) - r * .0014 - hh / 2 + .0035
            for c, w in enumerate(row):
                slab("tecla", un * w - .0022, hh - .0010, .0018, .0018, (kx + un * w / 2, ky, LT + .0026), "tecla", bev=.0005, seg=2, n=3)
                t = filas[r][c] if c < len(filas[r]) else " "
                if t != " ":
                    texto(t, .0062, (kx + un * w / 2, ky, LT + .00356), "letra")
                kx += un * w
        # puertos: dos USB-C y corriente a la izquierda; tarjeta, vídeo y otro USB-C a la derecha
        for s, L in ((-1, ((.078, .0090, .0032), (.058, .0090, .0032), (.022, .0036, .0036))), (1, ((.070, .0240, .0022), (.040, .0150, .0050), (.012, .0090, .0032)))):
            for py, w, h in L:
                slab("port_puerto", w, h, min(w, h) * .48, .0016, (s * (LW / 2 - .0004), py, LT / 2 + .0012), "goma", rot=(rad(90), 0, rad(90)), bev=0)
        lathe("bisagra", [(0, -.115), (.0048, -.115), (.0048, .115), (0, .115)], (0, LD / 2 - .004, LT + .001), "goma", seg=32, rot=(0, rad(90), 0))
        for sx_, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            lathe("port_pie", [(0, 0), (.0060, 0), (.0070, .0018), (0, .0018)], (sx_ * .140, sy * .092, 0), "goma", seg=24)
        slab("mag", .0220, .0068, .0030, .0070, (lado * (LW / 2 + .0036), .092, LT / 2 + .0012), "blanco", rot=(rad(90), 0, rad(90)), bev=.0012, seg=3)
        with Grupo((0, LD / 2 - .004, LT + .0025), (rad(70), 0, 0)):
            slab("tapa", LW, LH, .012, .0052, (0, LH / 2, -.0026), "aluminio", bev=.0018, seg=4, n=12)
            slab("tapa_marco", LW - .0030, LH - .0030, .0108, .0008, (0, LH / 2, .0003), "negro_brillo", bev=.0002, seg=1, n=12)
            slab("tapa_goma", LW - .0012, LH - .0012, .0116, .0007, (0, LH / 2, .0001), "goma", bev=.0002, seg=1, n=12)
            lathe("tapa_camara", [(0, .0002), (.0016, .0002), (.0019, 0)], (0, LH - .0040, .0007), "goma", seg=24)
            panel(pant, PW, PH, .006, (0, LH / 2 + sube, .0008), "pant_portatil")
    a = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z")
    b = LW / 2 + .006
    p = [tuple(a @ Vector((lado * q[0], q[1], q[2] - z))) for q in ((b, .092, z + LT / 2 + .0012), (b + .013, .092, z + .0070), (b + .037, .104, .0036), (b + .048, .150, .0020))]
    fx = p[-1][0]
    cable(p + [(fx - lado * .008, .240, .0020), (fx - lado * .020, .330, .0020), (fx - lado * .016, .432, .0020), (fx - lado * .016, .463, -.006), (fx - lado * .016, .468, -.14)], .0018, "trenza_clara")


def macbook(x, y, rz):
    """El MacBook del entrenador: pantalla casi sin marco (la muesca de la cámara la dibuja la web) y panel táctil grande."""
    portatil(x, y, 0, rz, "pant_macbook", .3126, .2212, .0140, .2060, .2985 * .65, .0002, (.150, .088, -.0635), .0141, 1)


# ---------------------------------------------------------------- lámpara y reloj
LAMPP, LAMPR = Vector((QX + .235, .155, .472)), (rad(-22), rad(-22), 0)


def lampara():
    lathe("lamp_base", [(0, 0), (.0725, 0), (.0725, .0015), (.0770, .0022), (.0785, .0045), (.0785, .0125), (.0770, .0150), (.0740, .0162), (.0160, .0180), (.0120, .0205), (.0112, .0300), (.0090, .0320), (0, .0320)], (QX, .24, 0), "cromo", seg=128, ang=30)
    tube("lamp_tallo", [(QX, .24, .028), (QX, .24, .22), (QX + .015, .238, .40), (QX + .10, .215, .505), (QX + .205, .17, .512)], .0056, "cromo", seg=24, res=24)
    lathe("lamp_pantalla", [(.0125, .0520), (.0210, .0510), (.0265, .0470), (.0300, .0400), (.0600, -.0220), (.0628, -.0262), (.0624, -.0272), (.0612, -.0268), (.0584, -.0222)], LAMPP, "metal", seg=128, rot=LAMPR, ang=40)
    lathe("lamp_dentro", [(.0584, -.0222), (.0284, .0385), (.0200, .0430), (0, .0440)], LAMPP, "esmalte", seg=96, rot=LAMPR, ang=50)
    lathe("lamp_cuello", [(0, .0700), (.0060, .0700), (.0085, .0680), (.0095, .0600), (.0125, .0560), (.0128, .0515)], LAMPP, "cromo", seg=64, rot=LAMPR, ang=40)
    lathe("lamp_casquillo", [(.0110, .0420), (.0110, .0220), (.0100, .0205), (0, .0205)], LAMPP, "esmalte", seg=48, rot=LAMPR)
    lathe("pant_bombilla", [(.0100, .0230), (.0125, .0170), (.0190, .0060), (.0205, -.0010), (.0190, -.0085), (.0130, -.0150), (0, -.0175)], LAMPP, "pant_bombilla", seg=64, rot=LAMPR, ang=60)
    for k in range(8):  # ranuras de ventilación arriba
        a = k * math.pi / 4
        o = box("lamp_ranura", (.0110, .0026, .0006), (0, 0, 0), "goma", bev=.0002)
        o.matrix_basis = Matrix.LocRotScale(LAMPP, Euler(LAMPR), None) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.0238, 0, .0495)) @ Matrix.Rotation(rad(28), 4, "Y")
    lathe("lamp_interruptor", [(0, .0062), (.0058, .0062), (.0066, .0054), (.0066, 0)], (QX + .046, .200, .0166), "negro", seg=48)
    cable(cae((QX, .316, .0060), (QX - .02, .432), lado=.01), .0026, "trenza")


def reloj():
    with Grupo((QX + .013, .040, .0290), (0, 0, rad(-4))):
        slab("reloj", .125, .054, .012, .042, (0, 0, 0), "negro", rot=(rad(90), 0, 0), bev=.0040, seg=5, n=10)
        slab("reloj_frente", .117, .046, .009, .0012, (0, -.0207, 0), "negro_brillo", rot=(rad(90), 0, 0), bev=.0004, seg=2, n=10)
        panel("pant_reloj", .108, .038, .005, (0, -.0216, 0), "pant_reloj", rot=(rad(90), 0, 0))
        slab("reloj_boton", .034, .012, .0055, .0024, (0, 0, .0276), "cromo", bev=.0008, seg=3)
        for s in (-1, 1):
            box("reloj_pie", (.018, .030, .0022), (s * .040, 0, -.0279), "goma", bev=.0006)


def radar(x, y, rz):
    """Radar de vuelos en directo: tubo redondo con aro cromado, rótulo grabado, ficha luminosa del avión más cercano, mando y antena."""
    W, H, F, R = .154, .222, .058, .0620
    with Grupo((x, y, 0), (0, 0, rz)):
        with Grupo((0, 0, .1205), (rad(81), 0, 0)):
            slab("radar_caja", W, H, .017, F, (0, 0, -F / 2), "metal", bev=.0045, seg=5, n=12)
            slab("radar_frente", W - .010, H - .010, .013, .0030, (0, 0, .0006), "negro", bev=.0007, seg=3, n=12)
            slab("radar_placa", .1340, .0170, .0026, .0009, (0, .0955, .0024), "negro_brillo", bev=.0003, seg=2)
            texto("LIVE FLIGHT RADAR", .0128, (0, .0953, .0031), "blanco", estira=1.04, grueso=.0002)
            c = .0160
            lathe("radar_aro", [(R - .0002, .0016), (R + .0006, .0040), (R + .0020, .0068), (R + .0038, .0076), (R + .0058, .0072), (R + .0070, .0058), (R + .0076, .0018)], (0, c, 0), "cromo", seg=160, ang=50)
            lathe("radar_cristal", [(0, .0030), (R + .0006, .0030)], (0, c, 0), "negro_brillo", seg=96)
            panel("pant_radar", R * 2, R * 2, R, (0, c, .0034), "pant_monitor", n=28)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    if sy < 0:
                        tornillo((sx * (W / 2 - .0100), sy * (H / 2 - .0100), .0020), .0022)
            # ficha del vuelo, detrás de su propio cristal
            slab("radar_ficha", .1130, .0450, .0040, .0016, (-.0080, -.0775, .0026), "aluminio", bev=.0005, seg=2)
            slab("radar_ficha_cristal", .1100, .0420, .0028, .0010, (-.0080, -.0775, .0033), "negro_brillo", bev=.0002, seg=1)
            panel("pant_radar_txt", .1040, .1040 * 236 / 640, .0020, (-.0080, -.0775, .0040), "pant_monitor")
            lathe("radar_mando", [(0, .0150), (.0066, .0150), (.0074, .0142), (.0078, .0040), (.0092, .0034), (.0092, .0020)], (.0610, -.0700, 0), "moleteado", seg=64, ang=40)
            lathe("radar_mando", [(0, .0153), (.0058, .0152), (.0062, .0149)], (.0610, -.0700, 0), "negro", seg=48)
            box("radar_raya", (.0010, .0052, .0003), (.0610 + .0030 * math.sin(rad(40)), -.0700 + .0030 * math.cos(rad(40)), .0154), "letra", rot=(0, 0, rad(-40)), bev=0)
            lathe("pant_led", [(0, .0034), (.0012, .0031), (.0018, .0022)], (.0610, -.0520, 0), "pant_led", seg=24)
            for k in range(7):  # rejilla arriba
                box("radar_ranura", (.050, .0008, .0022), (-.020, H / 2 - .0002, -.012 - k * .0056), "goma", bev=0)
        for sx in (-1, 1):
            for sy in (-.006, .032):
                lathe("radar_pie", [(0, .0115 - .15 * max(sy, 0)), (.0062, .0115 - .15 * max(sy, 0)), (.0070, .0050), (.0070, 0), (0, 0)], (sx * .056, sy, 0), "goma", seg=32)
        # antena receptora
        lathe("antena", [(0, 0), (.0072, 0), (.0072, .0050), (.0056, .0068), (.0040, .0130), (.0036, .0150), (0, .0150)], (.050, .046, .2235), "cromo", seg=48)
        lathe("antena", [(.0021, .0140), (.0017, .1120), (.0024, .1130), (.0024, .1160), (0, .1172)], (.050, .046, .2235), "negro", seg=24)
    cable(cae((x + .010, y + .060, .045), (x + .02, .432), lado=.006), .0026)


# ---------------------------------------------------------------- tienda: caja registradora, impresora, lector y paquete
def tpv():
    with Grupo((TX, .10, 0), (0, 0, rad(4))):
        with Grupo((0, 0, .205), (rad(66), 0, 0)):
            slab("tpv_cuerpo", .372, .236, .010, .0210, (0, 0, -.0140), "nacar", bev=.0050, seg=5, n=10)
            slab("tpv_marco", .3740, .2380, .0110, .0062, (0, 0, -.0032), "aluminio", bev=.0014, seg=4, n=10)
            slab("tpv_cristal", .3660, .2300, .0085, .0010, (0, 0, .0001), "negro_brillo", bev=.0003, seg=2, n=10)
            panel("pant_tpv", .352, .216, .004, (0, 0, .0007), "pant_tpv")
            box("tpv_led", (.0060, .0011, .0004), (.160, -.1118, .0007), "pant_led", bev=0)
            # lector de banda en el lateral derecho, con su ranura
            box("tpv_banda", (.0200, .1080, .0240), (.1965, .0100, -.0110), "nacar", bev=.0030, seg=4)
            box("tpv_ranura", (.0022, .1090, .0100), (.1990, .0100, -.0020), "goma", bev=0)
            cubos("tpv_rejilla", [((.0022, .030, .0010), (-.070 + i * .0056, .060, -.0246)) for i in range(26)], "goma")
        slab("tpv_cuello", .092, .150, .012, .0380, (0, .064, .0880), "aluminio", rot=(rad(76), 0, 0), bev=.0060, seg=5, n=8)
        slab("tpv_cuello", .060, .146, .006, .0020, (0, .0438, .0850), "nacar", rot=(rad(76), 0, 0), bev=.0006, seg=2, n=6)
        slab("tpv_pie", .245, .205, .026, .0130, (0, .055, .0078), "nacar", bev=.0040, seg=5, n=14)
        slab("tpv_pie_aro", .2462, .2062, .0266, .0022, (0, .055, .0052), "cromo", bev=.0006, seg=2, n=14)
        slab("tpv_pie_goma", .235, .195, .022, .0014, (0, .055, .0007), "goma", bev=0, n=14)
    cable(cae((TX - .03, .262, .010), (TX - .05, .432), lado=.02), .0030)

    with Grupo((TX + .290, .06, 0), (0, 0, rad(-8))):
        box("imp_cuerpo", (.142, .185, .0520), (0, 0, .0280), "nacar", bev=.0070, seg=5)
        box("imp_tapa", (.1410, .1840, .0540), (0, 0, .0835), "nacar", bev=.0110, seg=6)
        box("imp_junta", (.1402, .1832, .0040), (0, 0, .0553), "goma", bev=.0010)
        box("imp_visor", (.1000, .0820, .0040), (0, .0340, .1096), "negro_brillo", bev=.0018, seg=3)
        box("imp_ranura", (.0860, .0070, .0060), (0, -.0360, .1090), "goma", bev=.0006)
        # cuchilla dentada
        n = 34
        pts = [(-.042, 0)] + [(-.042 + .084 * i / (2 * n), .0024 if i % 2 else .0008) for i in range(2 * n + 1)] + [(.042, 0)]
        placa("imp_cuchilla", pts, .0008, "cromo", (0, -.0326, .1096), (rad(62), 0, 0), 0)
        for i, m in enumerate(("cromo", "cromo")):
            slab("imp_boton", .0150, .0090, .0040, .0030, (-.046 + i * .022, -.0700, .1102), m, bev=.0008, seg=3)
        for i in range(3):
            box("imp_led", (.0040, .0018, .0006), (.030 + i * .0090, -.0690, .1106), "pant_led" if i == 0 else "letra2", bev=.0002)
        slab("imp_ventana", .0980, .0300, .0060, .0016, (0, -.0922, .0835), "negro_brillo", rot=(rad(90), 0, 0), bev=.0005, seg=2)
        box("imp_piloto", (.0300, .0010, .0022), (.0480, -.0930, .0300), "pant_led", bev=.0003)
        slab("imp_tirador", .0420, .0060, .0028, .0016, (0, -.0928, .0480), "aluminio", rot=(rad(90), 0, 0), bev=.0004, seg=2)
        box("imp_filo", (.1424, .0012, .0022), (0, -.0927, .0553), "cromo", bev=.0004)
        # tique impreso, que se riza al salir
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        N, pr = 60, []
        for i in range(N + 1):  # sube recto y se vence hacia atrás
            t = i / N
            pr.append((-.0345 - .006 * math.sin(math.pi * t) + .034 * t ** 3, .1070 + .148 * t - .010 * t ** 4))
        L = [0]
        for (y0, z0), (y1, z1) in zip(pr, pr[1:]):
            L.append(L[-1] + math.hypot(y1 - y0, z1 - z0))
        fi = [[bm.verts.new((x * .0395, y, z + .0015 * math.sin(9 * L[i]) * x * x)) for x in (-1, -.5, 0, .5, 1)] for i, (y, z) in enumerate(pr)]
        for i in range(N):
            for j in range(4):
                f = bm.faces.new((fi[i][j], fi[i][j + 1], fi[i + 1][j + 1], fi[i + 1][j]))
                for lp, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                    lp[uv].uv = (b / 4, L[a] / L[-1])
        o = obj("recibo", bm, "tique", 1, True)
        o.modifiers.new("s", "SOLIDIFY").thickness = .00012
    cable(cae((TX + .30, .160, .020), (TX + .33, .432), lado=.02), .0028)


def paquete():
    w, d, h = .172, .126, .116
    with Grupo((TX - .310, .035, 0), (0, 0, rad(13))):  # termina en x = 1,117; la pantalla del TPV empieza en 1,144
        box("caja_carton", (w, d, h - .0030), (0, 0, h / 2), "carton", bev=.0022, seg=3)
        for s in (-1, 1):  # solapas de arriba, algo levantadas
            box("caja_solapa", (w - .0008, d / 2 - .0008, .0026), (0, s * d / 4, h + .0003), "carton", rot=(rad(s * .9), 0, 0), bev=.0009, seg=2)
        box("caja_cinta", (w + .0008, .046, .00022), (0, 0, h + .00205), "cinta", bev=0)
        for s in (-1, 1):
            box("caja_cinta", (.00022, .046, .042), (s * (w / 2 + .00022), 0, h - .0188), "cinta", bev=0)
        panel("etiqueta", .092, .061, .0014, (.029, -d / 2 - .00025, .066), "etiqueta", rot=(rad(90), 0, 0))
        # flechas de «este lado arriba», impresas en el cartón
        for i in range(2):
            x = -.062 + i * .017
            placa("caja_flecha", [(x - .0060, .064), (x + .0060, .064), (x, .076)], .0002, "tinta", (0, -d / 2, 0), (rad(90), 0, 0), 0)
            placa("caja_flecha", [(x - .0022, .046), (x + .0022, .046), (x + .0022, .064), (x - .0022, .064)], .0002, "tinta", (0, -d / 2, 0), (rad(90), 0, 0), 0)
        placa("caja_flecha", [(-.070, .041), (-.037, .041), (-.037, .0426), (-.070, .0426)], .0002, "tinta", (0, -d / 2, 0), (rad(90), 0, 0), 0)
    # rollo de precinto y cúter
    lathe("precinto", [(.0385, 0), (.0385, .046), (.0500, .046), (.0500, 0), (.0385, 0)], (TX - .075, -.215, 0), "cinta", seg=128, ang=30)
    lathe("precinto_carton", [(.0364, .0006), (.0364, .0454), (.0386, .0454), (.0386, .0006), (.0364, .0006)], (TX - .075, -.215, 0), "carton", seg=96, ang=30)


def lector():
    with Grupo((TX - .395, -.215, 0), (0, 0, rad(16))):
        with Grupo((0, 0, .150), (rad(46), 0, 0)):
            slab("lec_cuerpo", .072, .158, .012, .0210, (0, 0, 0), "negro", bev=.0046, seg=5, n=12)
            slab("lec_marco", .0680, .1540, .0105, .0012, (0, 0, .0104), "metal", bev=.0004, seg=2, n=12)
            slab("lec_goma", .0766, .0420, .012, .0262, (0, .0605, -.0010), "caucho", bev=.0048, seg=5, n=12)
            slab("lec_goma", .0766, .0200, .009, .0250, (0, -.0700, -.0010), "caucho", bev=.0048, seg=5, n=12)
            slab("lec_cristal", .0620, .0820, .0040, .0010, (0, .0120, .0106), "negro_brillo", bev=.0003, seg=2)
            panel("pant_lector", .058, .078, .003, (0, .012, .0112), "pant_lector")
            box("lec_ventana", (.044, .0016, .0120), (0, .0815, -.0010), "negro_brillo", bev=.0004)
            for s in (-1, 1):
                slab("lec_lateral", .0260, .0080, .0036, .0030, (s * .0362, .0180, .0), "rojo", rot=(rad(90), 0, rad(90)), bev=.0008, seg=3)
            box("lec_gatillo", (.0125, .0090, .0230), (0, .0110, -.0250), "rojo", rot=(rad(-10), 0, 0), bev=.0032, seg=4)
            slab("lec_mango", .0330, .0430, .0120, .0960, (0, -.0185, -.0560), "negro", rot=(rad(-14), 0, 0), bev=.0050, seg=5, n=10)
            for k in range(5):
                slab("lec_estria", .0338, .0440, .0125, .0022, (0, -.0125 - .0035 * k * .9, -.0330 - k * .0120), "caucho", rot=(rad(-14), 0, 0), bev=.0008, seg=2, n=10)
            for k in range(12):
                x, y = -.0222 + (k % 4) * .0148, -.0390 - (k // 4) * .0098
                slab("lec_tecla", .0120, .0070, .0026, .0026, (x, y, .0118), "silicona" if k != 3 else "rojo", bev=.0008, seg=3)
                texto("123C456·7890"[k], .0046, (x, y, .01316), "letra")
        slab("cuna", .092, .098, .022, .0190, (0, .034, .0102), "metal", bev=.0050, seg=5, n=12)
        slab("cuna_aro", .0932, .0992, .0226, .0020, (0, .034, .0050), "cromo", bev=.0005, seg=2, n=12)
        slab("cuna_torre", .0500, .0560, .0120, .0300, (0, .0480, .0340), "metal", bev=.0060, seg=5, n=10)
        box("cuna_led", (.0100, .0016, .0016), (0, -.0152, .0120), "pant_led", bev=.0004)


# ---------------------------------------------------------------- PC antiguo: tubo, torre, teclado, ratón y disquetes
def crt():
    CW, CHH = .372, .335
    src = open(os.path.join(AQUI, "escritorio.py"), encoding="utf8").read()
    ns = dict(globals())
    exec(compile("def tronco" + src.split("def tronco")[1].split("\n\n\ncr += [")[0], "escritorio.py", "exec"), ns)
    with Grupo((CX, .165, 0), (0, 0, rad(-6))):
        with Grupo((0, 0, .222), (rad(-3), 0, 0)):
            ns["marco"]("crt_marco", CW, CHH, .284, .216, -.17, -.146, "beis", off=.022, r=.012, ir=.018)
            ns["tronco"]("crt_carcasa", [(CW - .002, CHH - .002, -.1585, 0), (CW - .002, CHH - .002, -.078, 0), (CW * .93, CHH * .90, -.055, .004), (CW * .70, CHH * .62, .150, .012), (CW * .62, CHH * .55, .170, .012)], "beis", bev=.009)
            box("crt_junta", (CW - .0045, .0016, CHH - .0045), (0, -.1592, 0), "letra2", bev=0)
            panel("pant_crt", .288, .220, 0, (0, -.1609, .022), "pant_crt", rot=(rad(90), 0, 0), curve=.0085)
            for s in (-1, 1):  # ranuras de ventilación arriba, talladas en oscuro
                cubos("crt_rejilla", [((.0032, .098, .0016), (s * (.026 + k * .0098), .0100, CHH / 2 * .885 - .0106 - .0004 * k)) for k in range(9)], "goma", rot=(rad(-11), 0, 0))
            # botonera: tapa, ruedas, interruptor y luz
            box("crt_tapa", (.150, .0022, .0230), (-.060, -.1702, -CHH / 2 + .0290), "beis", bev=.0008)
            for k in range(4):
                lathe("crt_mando", [(0, .0050), (.0046, .0050), (.0052, .0042), (.0052, 0)], (-.112 + k * .034, -.1712, -CHH / 2 + .0290), "beis2", seg=40, rot=(rad(90), 0, 0))
                texto("☀◐↔↕"[k] if False else ("+-", "o", "<>", "=")[k], .0050, (-.0985 + k * .034, -.17145, -CHH / 2 + .0290), "tinta", (rad(90), 0, 0))
            slab("crt_boton", .0230, .0130, .0030, .0070, (CW / 2 - .040, -.1722, -CHH / 2 + .0290), "beis2", rot=(rad(90), 0, 0), bev=.0014, seg=3)
            box("led_crt", (.0060, .0020, .0032), (CW / 2 - .066, -.1708, -CHH / 2 + .0290), "pant_led", bev=.0005)
            slab("crt_placa", .0360, .0100, .0016, .0010, (0, -.1702, -CHH / 2 + .0075), "aluminio", rot=(rad(90), 0, 0), bev=.0003)
        lathe("crt_peana", [(0, 0), (.1290, 0), (.1330, .0022), (.1340, .0060), (.1340, .0150), (.1300, .0190), (.1140, .0250), (.0720, .0345), (.0670, .0390), (.0660, .0540), (0, .0540)], (0, -.02, 0), "beis", seg=128, ang=28)
    cable(cae((CX + .01, .340, .100), (CX - .02, .436), lado=-.01), .0042, "beis2")


def torre_pc(x, y, rz):
    """Torre beis de los noventa: disquetera, lector de discos y botones."""
    W, D, H = .182, .400, .400
    with Grupo((x, y, 0), (0, 0, rz)):
        yf = -D / 2
        box("pc_chapa", (W, D - .016, H - .012), (0, .008, H / 2 + .008), "beis", bev=.0016, seg=2)
        slab("pc_frontal", W + .003, H, .009, .0260, (0, yf + .006, H / 2 + .006), "beis", rot=(rad(90), 0, 0), bev=.0050, seg=5, n=10)
        f = yf - .0072
        for i, z in enumerate((H - .040, H - .086)):  # bahías grandes
            box("pc_bahia", (.1500, .0040, .0425), (0, f + .0006, z), "beis", bev=.0009)
            box("pc_junta", (.1520, .0030, .0445), (0, f + .0016, z), "letra2", bev=0)
        z = H - .040
        box("pc_bandeja", (.1360, .0020, .0145), (0, f - .0016, z + .0070), "beis", bev=.0006)
        box("pc_bandeja", (.1376, .0012, .0160), (0, f - .0010, z + .0070), "letra2", bev=0)
        slab("pc_boton", .0150, .0052, .0014, .0026, (.0560, f - .0022, z - .0110), "beis2", rot=(rad(90), 0, 0), bev=.0006)
        lathe("pc_clavija", [(0, .0004), (.0022, .0004), (.0022, .0014), (.0034, .0014), (.0036, 0)], (-.0620, f - .0014, z - .0110), "goma", seg=32, rot=(rad(90), 0, 0))
        lathe("pc_rueda", [(0, -.0014), (.0052, -.0014), (.0052, .0014), (0, .0014)], (-.0470, f - .0010, z - .0110), "beis2", seg=40, rot=(0, rad(90), 0))
        box("pc_led", (.0050, .0012, .0024), (.0400, f - .0018, z - .0110), "pant_led", bev=.0003)
        texto("CD-ROM 52x", .0052, (-.0050, f - .0015, z - .0112), "tinta", (rad(90), 0, 0))
        z = H - .133  # disquetera
        box("pc_junta", (.1032, .0030, .0276), (0, f + .0016, z), "letra2", bev=0)
        box("pc_bahia", (.1016, .0040, .0260), (0, f + .0006, z), "beis", bev=.0008)
        box("pc_ranura", (.0920, .0030, .0042), (0, f - .0004, z + .0056), "goma", bev=.0004)
        box("pc_ranura", (.0280, .0030, .0110), (0, f - .0002, z + .0050), "goma", bev=.0010)
        slab("pc_boton", .0130, .0070, .0014, .0044, (.0370, f - .0030, z - .0060), "beis2", rot=(rad(90), 0, 0), bev=.0007)
        box("pc_led", (.0046, .0012, .0022), (-.0390, f - .0018, z - .0060), "letra2", bev=.0003)
        z = H - .205  # encendido, reinicio y luces
        slab("pc_encendido", .0300, .0300, .0060, .0080, (-.0400, f - .0020, z), "beis2", rot=(rad(90), 0, 0), bev=.0022, seg=4, n=8)
        slab("pc_boton", .0140, .0100, .0030, .0050, (.0060, f - .0016, z + .0060), "beis2", rot=(rad(90), 0, 0), bev=.0010, seg=3)
        for i in range(2):
            box("pc_led", (.0070, .0014, .0030), (.0380 + i * .0140, f - .0010, z + .0060), "pant_led", bev=.0004)
        cubos("pc_rejas", [((.1240, .0030, .0032), (0, f + .0004, .040 + i * .0092)) for i in range(12)], "letra2")
        slab("pc_placa", .0300, .0110, .0016, .0010, (.0480, f - .0008, H - .235), "aluminio", rot=(rad(90), 0, 0), bev=.0003)


def teclado_beis(x, y, rz):
    KR = [[1, .9, 1, 1, 1, 1, .5, 1, 1, 1, 1, .5, 1, 1, 1, 1], [1] * 13 + [2], [1.5] + [1] * 12 + [1.5], [1.75] + [1] * 11 + [2.25], [1.25] + [1] * 11 + [2.75], [1.5, 1, 1.5, 7, 1.5, 1, 1.5]]
    LE = [None, "º1234567890'¡", "QWERTYUIOP`+", "ASDFGHJKLÑ´", "<ZXCVBNM,.-", None]
    u = .0190
    with Grupo((x, y, 0), (0, 0, rz)):
        with Grupo((0, 0, .0150), (rad(5), 0, 0)):
            W = 15 * u + .060 + .0230
            slab("tec_base", W + .024, .1620, .010, .0200, (.012, -.002, -.0020), "beis", bev=.0055, seg=5, n=8)
            slab("tec_hueco", 15 * u + .006, 6.45 * u + .006, .003, .0008, (-.0310, -.004, .0080), "letra2", bev=0)
            slab("tec_hueco", 3 * u + .004, 6.45 * u + .006, .003, .0008, (.1535, -.004, .0080), "letra2", bev=0)
            for r, fila in enumerate(KR):
                X = -.0310 - 7.5 * u
                esc = 15 / sum(fila)
                yy = (2.75 - r - (.35 if r else 0)) * u - .004
                a = rad([9, 7, 3, 0, -4, -3][r])
                for i, w in enumerate(fila):
                    w *= esc
                    if r == 0 and i in (1, 6, 11):
                        X += w * u
                        continue
                    m = "beis2" if (1.2 < w < 6) or (r == 0 and i > 1) and (i < 7 or i > 11) else "beis"
                    al = [.0112, .0118, .0104, .0098, .0100, .0102][r]
                    tecla_alta(w * u - .0008, u - .0008, al, m, (X + w * u / 2, yy, .0084), (a, 0, 0), .70)
                    j = i - (1 if r in (2, 3, 4) else 0)
                    if LE[r] and 0 <= j < len(LE[r]) and .9 < w < 1.1:
                        texto(LE[r][j], .0062, (X + w * u / 2 - .0020, yy + .0030, .0084 + al + .0002), "tinta", (a, 0, 0))
                    X += w * u
                for i in range(3):
                    if r == 3 or (r == 4 and i != 1):
                        continue
                    al = [.0112, .0118, .0104, .0098, .0100, .0102][r]
                    tecla_alta(u - .0008, u - .0008, al, "beis2", (.1535 + (i - 1) * u, yy, .0084), (a, 0, 0), .70)
            for i in range(3):
                box("tec_led", (.0040, .0022, .0008), (.1400 + i * .0130, .0700, .0084), "pant_led" if i == 0 else "letra2", bev=.0002)
    cable([(x + .02, y + .084, .0130), (x + .03, y + .110, .0040), (x - .03, y + .150, .0034), (x + .05, y + .190, .0034), (x + .10, y + .230, .0034)], .0024, "beis2")


def raton_beis(x, y, rz):
    slab("esterilla", .205, .175, .008, .0030, (x - .004, y - .006, .0015), "lino_oscuro", rot=(0, 0, rz * .5), bev=.0008, seg=2)
    with Grupo((x, y, .0030), (0, 0, rz)):
        slab("raton", .0610, .1040, .0230, .0270, (0, 0, .0150), "beis", bev=.0095, seg=8, n=14)
        for s in (-1, 1):
            slab("raton_boton", .0268, .0400, .0070, .0030, (s * .0140, .0265, .0283), "beis", bev=.0011, seg=3, n=8)
        box("raton_linea", (.0600, .0010, .0100), (0, .0056, .0250), "letra2", bev=0)
    cable([(x - .010, y + .054, .0140), (x - .018, y + .085, .0070), (x + .006, y + .130, .0034), (x - .040, y + .200, .0034), (x - .030, y + .300, .0034)], .0019, "beis2")


def disquetes(x, y):
    """Tres disquetes de 3,5 pulgadas en un montón descuidado."""
    for i, (dx, dy, g, c) in enumerate(((0, 0, 9, "floppy"), (.006, .004, -7, "tela_a"), (-.004, .008, 22, "floppy"))):
        with Grupo((x + dx, y + dy, .0017 + i * .0034), (0, 0, rad(g))):
            h = .0465
            placa("disquete", [(-.045, -h), (.045, -h), (.045, h - .004), (.041, h), (-.045, h)], .0032, c, (0, 0, -.0016), bev=.0005)
            box("disquete_chapa", (.0400, .0255, .0036), (.0040, h - .0135, 0), "aluminio", bev=.0003)
            box("disquete_hueco", (.0090, .0190, .0038), (.0130, h - .0140, 0), "goma", bev=0)
            slab("disquete_etiqueta", .0700, .0480, .002, .0002, (0, -h + .0250, .0017), "hueso", bev=0)
            for k in range(4):
                box("disquete_raya", (.0600, .0003, .0001), (0, -h + .0130 + k * .0080, .00186), "tela_a", bev=0)
            box("disquete_raya", (.0700, .0070, .0001), (0, -h + .0455, .00186), "tela_b" if i != 1 else "tela_c", bev=0)


# ---------------------------------------------------------------- objetos de la mesa
def libreta():
    with Grupo((LX - .335, -.17, 0), (0, 0, rad(16))):
        slab("libreta_tapa", .148, .210, .008, .0016, (0, 0, .0009), "cuero", bev=.0005, seg=2, n=8)
        slab("libreta_tapa", .148, .210, .008, .0016, (0, 0, .0143), "cuero", bev=.0005, seg=2, n=8)
        slab("libreta_lomo", .0050, .209, .0020, .0146, (-.0725, 0, .0076), "cuero", bev=.0014, seg=3)
        slab("libreta_hojas", .1420, .2030, .006, .0116, (.0010, 0, .0076), "hojas", bev=.0002, seg=1, n=8)
        box("libreta_goma", (.0050, .2112, .0162), (.0580, 0, .0076), "goma", bev=.0007)
        box("libreta_cinta", (.0050, .0420, .0003), (-.030, -.122, .0056), "tela_b", rot=(rad(7), 0, rad(6)), bev=0)
    with Grupo((LX - .325, -.165, .0196), (rad(90), 0, rad(-24))):
        lathe("boli", [(0, -.0705), (.0006, -.0700), (.0012, -.0672), (.0021, -.0640), (.0040, -.0540), (.0045, -.0500), (.0046, .0180), (.0044, .0184), (.0044, .0196), (.0046, .0200), (.0045, .0640), (.0036, .0670), (.0024, .0675), (.0024, .0730), (.0016, .0740), (0, .0740)], (0, 0, 0), "cromo", seg=40, ang=30)
        box("boli_clip", (.0030, .0012, .0400), (0, .0062, .0430), "cromo", bev=.0005)


def taza(x, y):
    lathe("loza", [(0, .0025), (.029, .0025), (.031, 0), (.034, .0015), (.0395, .012), (.0412, .040), (.0408, .086), (.0400, .0915), (.0385, .0925), (.0370, .0905), (.0364, .084), (.0362, .016), (.030, .009), (0, .008)], (x, y, 0), "loza", seg=128)
    tube("loza_asa", [(x + .0385, y - .008, .076), (x + .060, y - .014, .074), (x + .069, y - .017, .050), (x + .058, y - .014, .026), (x + .0395, y - .008, .020)], .0050, "loza", seg=24, res=20)
    lathe("cafe", [(.0365, .0765), (.0350, .0752), (0, .0750)], (x, y, 0), "cafe", seg=96)


def libro(w, h, g, tela, loc, rot):
    """Libro de tapa dura sin título: tapas, lomo redondeado, hojas y cabezada. Tumbado: w ancho, h alto, g grosor."""
    with Grupo(loc, rot):
        for z in (.0013, g - .0013):
            slab("libro_tapa", w, h, .0014, .0026, (0, 0, z), tela, bev=.0007, seg=2, n=3)
        barre("libro_lomo", [(-w / 2 + .0008, -h / 2, g / 2), (-w / 2 + .0008, h / 2, g / 2)], [(-.0014, -g / 2 + .0004)] + [(.0014 + .0036 * math.cos(rad(a)), (g / 2 - .0004) * math.sin(rad(a))) for a in range(-90, 91, 15)] + [(-.0014, g / 2 - .0004)], tela, lado=(0, 0, 1))
        box("libro_hojas", (w - .0072, h - .0068, g - .0052), (.0006, 0, g / 2), "hojas", bev=.0006, seg=1)
        for z in (.30, .74):
            box("libro_filete", (.0004, h * .008, g * .80), (-w / 2 - .0043, h * (z - .5), g / 2), "tela_c", bev=0)


def notas(x, y, rz):
    with Grupo((x, y, 0), (0, 0, rz)):
        box("notas", (.076, .076, .0090), (0, 0, .0045), "amarillo", bev=.0002, seg=1)
        for k, (l, o_) in enumerate(((.050, .022), (.038, .010), (.046, -.002))):
            box("nota_raya", (l, .0008, .0001), (-.030 + l / 2, o_, .00905), "tinta", bev=0)
    with Grupo((x + .070, y + .010, .0036), (rad(90), 0, rad(-62))):
        lathe("lapiz", [(.0036, -.0620), (.0036, .0800)], (0, 0, 0), "tela_a", seg=6, ang=20)
        lathe("lapiz", [(0, -.0800), (.0005, -.0795), (.0036, -.0620)], (0, 0, 0), "hueso", seg=24)
        lathe("lapiz", [(0, -.0802), (.0011, -.0745)], (0, 0, 0), "tinta", seg=16)
        lathe("lapiz", [(.0037, .0790), (.0040, .0800), (.0040, .0900), (.0036, .0910), (.0036, .0980), (0, .0990)], (0, 0, 0), "aluminio", seg=32)


def monta():
    """Pone todos los aparatos y objetos de la mesa."""
    imagen("etiqueta", os.path.join(RECURSOS, "etiqueta.png"))
    imagen("tique", os.path.join(RECURSOS, "tique.png"), .5)
    liso("amarillo", (.62, .47, .10), .85, .05, .4, escala=1500, dist=.0002)
    liso("correa", (.50, .235, .055), .60, .08, .15, escala=2600, dist=.00008)
    liso("nacar", (.50, .495, .475), .34, .08, .18, escala=2600, dist=.00005, capa=.25)
    # rincón de Vekral: el móvil del cliente y su reloj, el MacBook del entrenador y, al lado, el móvil de MindAI
    macbook(-1.212, .135, rad(7))
    movil(-1.408, -.125, rad(17))
    pulsera(-1.313, -.150, rad(14))
    movil(-1.022, -.110, rad(4), "pant_movil2", 1)
    mancuerna((-1.665, -.030), rad(24))
    mancuerna((-1.690, .130), rad(-9), -30)
    botella(-1.535, .250)
    auriculares(-1.735, .325, rad(14))
    servidor()
    monitor()
    teclado_negro(-.300, -.165, rad(3))
    raton_negro(-.080, -.170, rad(-6))
    slab("alfombrilla", .69, .405, .012, .0034, (.695, -.148, .0017), "alfombrilla", bev=.0011, seg=2, n=8)
    portatil(LX, -.075, .0034, rad(-7))
    lampara()
    reloj()
    radar(.110, .092, rad(-2))
    libreta()
    taza(LX + .315, .150)
    tpv()
    paquete()
    lector()
    crt()
    torre_pc(CX + .365, .175, rad(-9))
    teclado_beis(CX - .040, -.215, rad(-6))
    raton_beis(CX + .305, -.215, rad(-14))
    disquetes(CX - .285, .075)
    notas(.048, -.078, rad(-12))
