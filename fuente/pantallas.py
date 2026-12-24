# Prepara las capturas que se ven en las pantallas. Uso: python fuente/pantallas.py <carpeta_de_capturas> fuente/recursos
import sys, os
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]


def guarda(im, n, q=72):
    f = os.path.join(dst, n + ".webp")
    im.save(f, quality=q, method=6)
    print(n, im.size, os.path.getsize(f) // 1024, "KB")


for i in range(3):
    im = Image.open(os.path.join(src, "vek_%d.png" % i)).convert("RGB")
    guarda(im.resize((640, round(640 * im.height / im.width)), Image.LANCZOS), "vekral_%d" % i)
for a, b, w in (("pn_0", "promptnow", 1280), ("cv_0", "cvclick", 1280), ("fw", "webs", 1100)):
    im = Image.open(os.path.join(src, a + ".png")).convert("RGB")
    guarda(im.resize((w, round(w * im.height / im.width)), Image.LANCZOS), b)
nombres = ["ats", "professional", "tech", "executive", "modern", "compact", "bold", "timeline", "soft", "elegant", "classic", "creative", "column", "minimal"]
AW, AH = 384, 543
at = Image.new("RGB", (AW * 7, AH * 2), "white")
for i, n in enumerate(nombres):
    im = Image.open(os.path.join(src, "cv", n + ".webp")).convert("RGB").resize((AW, AH), Image.LANCZOS)
    at.paste(im, (i % 7 * AW, i // 7 * AH))
guarda(at, "curriculums", 60)
