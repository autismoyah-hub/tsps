"""The founder's handbell: a turned ash handle, a bronze bell hanging under the fist, its clapper showing. Made in the body's own space at the right fist
(-31, 96, 1) so that it hangs straight down from a hand at rest; the same mesh is in the founder's hand and the player's."""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
WOOD, WOOD2, BRONZE, BRONZE2, LIP, IRON, IN = h(4, 4, 24), h(4, 3, 16), h(7, 4, 46), h(6, 4, 30), h(9, 4, 70), h(5, 1, 10), h(5, 3, 12)
X, B = -33, -1

def bell(s, x, u, b, k=1.0, n=10):
    def ring(up, r): return s.ring((x, u + up * k, b), r * k, r * k, n)
    R = [ring(*p) for p in ((0, 5), (-4, 9), (-13, 10.5), (-22, 13), (-27, 17))]
    s.cap(R[0], BRONZE2)
    for i, c in enumerate((BRONZE2, BRONZE, BRONZE, LIP)): s.between(R[i], R[i + 1], c, both=False)
    inner = ring(-25, 12.5); s.between(R[-1], inner, BRONZE2, both=False); s.fan(inner, (x, u - 14 * k, b), IN)

def make(label, name, X=X, down=0):
    s = Skin(); s.part('bell', label, priority=10)
    bell(s, X - 2, 93, B, k=.86)
    # handle through the fist
    H = [s.ring((X, u, B), r, r, 6) for u, r in ((92, 3), (96, 3.6), (104, 3.8), (108, 3), (111, 5), (114, 3.5))]
    s.cap(H[0], IRON)
    for i, c in enumerate((IRON, WOOD, WOOD, WOOD2, WOOD2)): s.between(H[i], H[i + 1], c, both=False)
    s.cap(H[-1], WOOD2)
    c = [s.ring((X - 2, u + 3, B), r, r, 6) for u, r in ((71, 1.5), (68, 4.2), (63, 3.4))]
    s.between(c[0], c[1], IRON, both=False); s.between(c[1], c[2], IRON, both=False); s.cap(c[2], IRON)
    m = s.finish({'bell': label}, quiet=True)
    if down:          # her fist is lower and nearer the body than his
        from osrskit.model import Model
        V = np.array(m.V); V[:, 1] += down
        m = Model.new(V.tolist(), m.F, m.C, m.L, priorities=[10] * len(m.F))
    m.save(name); return m

make(50, '../handbell/worn.bin'); make(27, '../founder/bell.bin'); make(50, '../handbell/worn-f.bin', -30, 4)

# the inventory picture: the same bell, stood upright on its own, centred
s = Skin(); s.part('bell', 0)
bell(s, 0, 4, 0, k=1.0)
c = [s.ring((0, u, 0), r, r, 8) for u, r in ((-18, 2.5), (-23, 6), (-29, 5), (-32, 2))]
for i in range(3): s.between(c[i], c[i + 1], IRON, both=False)
s.cap(c[-1], IRON)
H = [s.ring((0, u, 0), r, r, 6) for u, r in ((3, 3.2), (7, 4), (19, 4.4), (23, 3.4), (26, 6), (30, 4))]
s.cap(H[0], IRON)
for i, c in enumerate((IRON, WOOD, WOOD, WOOD2, WOOD2)): s.between(H[i], H[i + 1], c, both=False)
s.cap(H[-1], WOOD2)
m = s.finish({'bell': 0}, quiet=True)
# tipped over as one holds it up to ring it: the handle to the upper right
import numpy as np
V = np.array(m.V, float); a = math.radians(26); c, sn = math.cos(a), math.sin(a)
x, y = V[:, 0].copy(), V[:, 1].copy(); y -= y.mean()
from osrskit.model import Model
m = Model.new(np.round(np.c_[x * c - y * sn, x * sn + y * c, V[:, 2]]).astype(int).tolist(), m.F, m.C, [0] * len(V))
m.save('../handbell/inventory.bin')
