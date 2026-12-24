# Comprime sin pérdidas la geometría de la oficina para la web: diferencias entre vecinos, por planos de bytes, y gzip.
# Uso:  python fuente/malla_web.py <malla.bin> <malla.gz>      (la abre abreMalla() en la página)
import gzip, struct, sys
import numpy as np

b = open(sys.argv[1], "rb").read()
nv, ni = struct.unpack("<II", b[:8])
q = np.frombuffer(b, np.uint16, nv * 3, 32).reshape(-1, 3)
t = np.frombuffer(b, np.uint32, ni, 32 + -(-nv * 6 // 4) * 4).astype(np.int64)
zz = lambda d: np.where(d < 0, -2 * d - 1, 2 * d)
dq = np.diff(q.astype(np.int32), axis=0, prepend=0).astype(np.int16).astype(np.int32)  # con vuelta a 16 bits
a = zz(dq).astype(np.uint16)
i = zz(np.diff(t, prepend=0)).astype(np.uint32)
assert i.max() < 1 << 24
planos = [((a[:, k] >> s) & 255).astype(np.uint8).tobytes() for k in range(3) for s in (0, 8)] + [((i >> s) & 255).astype(np.uint8).tobytes() for s in (0, 8, 16)]
with open(sys.argv[2], "wb") as f:
    f.write(gzip.compress(b[:32] + b"".join(planos), 9, mtime=0))
