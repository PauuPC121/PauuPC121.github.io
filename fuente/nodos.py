# Piezas comunes de barcelona.py y oficina.py: materiales con nodos, cámara de la web y ajustes de la gráfica.
import math
import os

import addon_utils
import bpy

rad = math.radians


class Mat:
    """Atajo para montar materiales con nodos."""

    carpeta = "."  # donde están los materiales CC0 de Poly Haven

    def __init__(s, nombre, m=None):
        s.m = m or bpy.data.materials.new(nombre)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        if m:
            s.t.nodes.clear()
            s.b = s.t.nodes.new("ShaderNodeBsdfPrincipled")
            s.sal = s.t.nodes.new("ShaderNodeOutputMaterial")
            s.t.links.new(s.b.outputs[0], s.sal.inputs[0])
        else:
            s.b, s.sal = s.t.nodes["Principled BSDF"], s.t.nodes["Material Output"]

    def n(s, tipo, ent=None, **p):
        x = s.t.nodes.new("ShaderNode" + tipo)
        for k, v in p.items():
            setattr(x, k, v)
        for k, v in (ent or {}).items():
            s.pon(x.inputs[k], v)
        return x

    def pon(s, i, v):
        if isinstance(i, str):
            i = s.b.inputs[i]
        if hasattr(v, "is_output"):
            s.t.links.new(v, i)
        else:
            i.default_value = (*v, 1) if i.type == "RGBA" and len(v) == 3 else v

    def mezcla(s, a, b, f, modo="MIX"):
        x = s.t.nodes.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", modo
        for i, v in ((0, f), (6, a), (7, b)):
            s.pon(x.inputs[i], v)
        return x.outputs[2]

    def cuenta(s, op, a, b=0.0, c=None):
        x = s.t.nodes.new("ShaderNodeMath")
        x.operation = op
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.pon(x.inputs[i], v)
        return x.outputs[0]

    def gris(s, v):
        return s.n("CombineColor", {0: v, 1: v, 2: v}).outputs[0]

    def rampa(s, v, a, b, c=0.0, d=1.0):
        """Lleva v del tramo a-b al tramo c-d, sin salirse."""
        return s.n("MapRange", {"Value": v, "From Min": a, "From Max": b, "To Min": c, "To Max": d}).outputs[0]

    def ruido(s, vec, escala, detalle=5.0, rugosidad=.55):
        e = escala if isinstance(escala, tuple) else (escala,) * 3
        return s.n("TexNoise", {"Vector": s.n("Mapping", {"Vector": vec, "Scale": e}).outputs[0], "Scale": 1.0, "Detail": detalle, "Roughness": rugosidad}).outputs[0]

    def attr(s, nombre, fac=False):
        return s.n("Attribute", attribute_name=nombre).outputs["Fac" if fac else "Color"]

    def img(s, archivo, vec, datos=False, ext="REPEAT", caja=0.0):
        im = bpy.data.images.load(archivo, check_existing=True)
        if datos:
            im.colorspace_settings.name = "Non-Color"
        x = s.n("TexImage", {"Vector": vec}, image=im, extension=ext)
        if caja:
            x.projection, x.projection_blend = "BOX", caja
        return x.outputs[0]

    def pbr(s, base, vec, tinte=None, fuerza=1.0, seco=0.0, relieve=.6, caja=0.0):
        P = os.path.join(s.carpeta, base)
        c = s.img(P + "_color.jpg", vec, caja=caja)
        if tinte is not None:
            # se queda con el dibujo de la textura y toma otro color
            g = s.n("RGBToBW", {0: c}).outputs[0]
            c = s.mezcla(tinte, s.gris(s.cuenta("MULTIPLY_ADD", g, 1.5 * fuerza, 1 - .62 * fuerza)), 1.0, "MULTIPLY")
        s.pon("Base Color", c)
        r = s.n("SeparateColor", {0: s.img(P + "_rough.jpg", vec, True, caja=caja)}).outputs[0]
        s.pon("Roughness", s.cuenta("ADD", r, seco))
        s.pon("Normal", s.n("NormalMap", {"Strength": relieve, "Color": s.img(P + "_normal.jpg", vec, True, caja=caja)}).outputs[0])
        return c


def grafica(scene, muestras, ancho, alto, salida, ruido=.01, rebotes=(5, 3, 3)):
    addon_utils.enable("cycles")
    scene.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == "OPTIX"
    c, r, v = scene.cycles, scene.render, bpy.context.view_layer
    c.device, c.samples = "GPU", muestras
    c.use_adaptive_sampling, c.adaptive_threshold = True, ruido
    c.use_denoising, c.denoiser, c.denoising_use_gpu = True, "OPENIMAGEDENOISE", True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = rebotes
    c.sample_clamp_indirect = 8
    c.use_light_tree = True
    v.use_pass_z = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = ancho, alto, 100
    scene.view_settings.view_transform = "Raw"
    i = r.image_settings
    i.media_type = "MULTI_LAYER_IMAGE"
    i.file_format, i.color_depth, i.exr_codec = "OPEN_EXR_MULTILAYER", "32", "ZIP"
    r.filepath = salida + ".exr"


def encuadre(p, razon):
    """La misma cuenta que plano() en oficina.js: encuadra el objeto en la zona libre de la pantalla."""
    x0, y0, x1, y1 = p["d"]
    tan = math.tan(rad(p["fov"] / 2))
    r = max(p["h"] / (2 * tan * (y1 - y0)), p["w"] / (2 * tan * razon * (x1 - x0)))
    sx, sy = (x0 + x1) / 2 - .5, (y0 + y1) / 2 - .5
    el, inc = p["el"], p.get("inc", p["el"])  # inclinación propia: casi horizontal deja rectas las verticales, como en foto de arquitectura
    sy -= math.tan(rad(el - inc)) / (2 * tan)
    return dict(x=p["t"][0], y=p["t"][1], z=p["t"][2], az=p["az"], el=el, inc=inc, ld=math.log(r), sx=sx, sy=sy, tan=tan)


def camara_web(scene, parada, razon, margen=1.0):
    """Pone la cámara en una parada (como en paradas.json) o en un encuadre ya calculado."""
    e = parada if "ld" in parada else encuadre(parada, razon)
    t, r, sx, sy, tan = (e["x"], e["y"], e["z"]), math.exp(e["ld"]), e["sx"], e["sy"], e["tan"]  # en ejes de Blender: x derecha, y hacia la ventana, z arriba
    az, el, inc = rad(e["az"]), rad(e["el"]), rad(e["inc"])
    pos = (t[0] + r * math.sin(az) * math.cos(el), t[1] - r * math.cos(az) * math.cos(el), t[2] + r * math.sin(el))
    cd = bpy.data.cameras.new("cam")
    cd.sensor_fit, cd.sensor_width = "HORIZONTAL", 36
    cd.clip_start, cd.clip_end = .05, 200
    cd.angle = 2 * math.atan(tan * razon * margen)
    cd.shift_x, cd.shift_y = -sx / margen, sy / razon / margen
    o = bpy.data.objects.new("cam", cd)
    o.location = pos
    o.rotation_euler = (rad(90) - inc, 0, az)
    scene.collection.objects.link(o)
    scene.camera = o
    return o, r
