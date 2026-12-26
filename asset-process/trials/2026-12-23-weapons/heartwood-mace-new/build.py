"""The Heartwood's burning heart as a mace, drawn new by the numbers of 44 real weapons (study/study.md): ONE skin above the fist, nothing under it, a second one below. The head is a flanged mace, so it says
what it does; its section is a star, four ridges of petrified wood and four valleys, and the fire lies in the valleys. Straight haft, one pinched collar, a wrapped grip, a knob: all pinched and painted into the same skin.
(First a leaning hollow burl with a crooked root for a haft: found 3 of 3, "a vague swollen lump, no collar, no made hilt".)
In a warm grey it was found 3 of 3; in neutral stone with a bright orange core, a larger head and three equal collars 3 of 6."""
import math
from osrskit.gear import Held, lay_flat
from osrskit.model import Model
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
# one hue: neutral at haft, knob and the ridges, growing in saturation and light toward the core, so that the fire belongs to the stone
ST, SL, SD, SW, SR = h(0,0,28), h(0,0,32), h(0,0,21), h(4,2,25), h(3,4,25); FI, FI2, EM = h(4,6,35), h(3,5,28), h(3,5,24); GR = h(3,3,17)
s = Skin()
def tube(rows, n, cap, tip, tipc, floor=.31):
    """rows: (along, ridge radius, valley radius, how far the ridge runs ahead, paint of the flanks, paint of the valley's floor). n ridges; between two of them a floor."""
    A = [math.tau * (i + d) / n for i in range(n) for d in ((0, floor, 1 - floor) if n == 4 else (0,))]; ridge = [n != 4 or j % 3 == 0 for j in range(len(A))]
    R = [[s.v((a if g else b) * math.cos(t), u + (ahead if g else 0), (a if g else b) * math.sin(t)) for t, g in zip(A, ridge)] for u, a, b, ahead, *_ in rows]; s.cap(R[0], cap)
    for k, (P, Q) in enumerate(zip(R, R[1:])):
        for i in range(len(A)): j = (i + 1) % len(A); flo = n == 4 and i % 3 == 1; s.quad(P[i], P[j], Q[j], Q[i], rows[k + 1][5] if flo else rows[k + 1][4], turn=i % 3 == 2 if n == 4 else i % 2)
    s.fan(R[-1], tip, tipc); return R
s.part('up', 50)
H = [(4, 3.0, 2.8, 0, 0, 0), (13, 3.0, 2.8, 0, GR, GR), (15, 3.6, 3.4, 0, SD, SD), (40, 3.4, 3.2, 0, SD, SD), (43, 6.8, 5.4, 0, EM, EM), (46, 3.8, 3.6, 0, EM, EM), (52, 6.6, 5.6, 0, SR, SR), (59, 15.5, 6.6, 4, SW, FI2), (71, 18.0, 7.6, 9, ST, FI2), (81, 8.0, 6.6, 3, SL, FI)]
tube(H, 4, GR, (0, 99, 0), lambda i: FI if i % 2 else FI2)
s.part('down', 50)
tube([(-4, 3.0, 0, 0, 0, 0), (-17, 3.0, 0, 0, GR, 0), (-19, 4.4, 0, 0, SD, 0), (-24, 6.2, 0, 0, ST, 0), (-29, 4.0, 0, 0, ST, 0)], 6, GR, (0, -33, 0), SD)
m = s.finish()
w = Held(24417)
for x in 'mf': w.put(m, x).save(f'weapon-{x}.bin')
g = Skin(); g.part('grip', 50); r = [g.ring((0, u, 0), 3.0, 3.0, 6) for u in (-5, 5)]; g.cap(r[0], GR); g.tube(r, GR)          # on the ground and in the inventory no hand hides the cut (none of 31 real ones has it there)
lay_flat(Model.combine([m, g.finish(quiet=True)])).save('weapon-i.bin')
