"""The smoke stump. A hollow stump with a hole at the foot and a fire in it. The fish is too long for it: his tail stands out of the top, and he still wags.
Three states: cold (model.bin: ashes), smoking (smoking.bin, moves), done (done.bin: gold, his face in the hole)."""
import math
from osrskit.mass import Mass
from osrskit.rig import Rig
from osrskit.colour import hsl as h
B = [h(5, 2, 22), h(5, 2, 28), h(5, 2, 32)]; CUT, CUT2, IN, SOOT = h(6, 3, 50), h(6, 3, 43), h(5, 2, 11), h(5, 1, 7)
SAWN = h(6, 3, 32); GLOW = h(2, 5, 20); EMB, EMB2 = h(3, 7, 50), h(5, 7, 62); COAL, ASH, ASH2 = h(5, 1, 14), h(6, 1, 34), h(5, 1, 20); WOOD, WOOD2 = h(5, 3, 24), h(5, 3, 31)
FISH = dict(raw=(h(35, 1, 44), h(34, 1, 56), h(36, 2, 31), h(30, 1, 76)), gold=(h(6, 6, 42), h(7, 6, 54), h(5, 6, 31), h(7, 5, 66)))
N = 18; DOOR = (16, 17, 0, 1, 2)


def stump(p, embers):
    p.part('stump', 'stump')
    rows = [(0, 82), (10, 76), (28, 66), (50, 59), (78, 56), (106, 55), (134, 57), (160, 60), (184, 62), (186, 50), (162, 44), (130, 38)]
    roots = {3: .32, 4: .14, 7: .26, 8: .18, 10: .08, 11: .28, 12: .14, 14: .12, 15: .30}
    def out(j, k):
        f = 1 + (roots.get(k, -.06) * (1, .8, .42, .14, .03, 0, 0, .02, .04)[j] if j < 9 else 0) + .07 * math.sin(k * 2.4 + j * .35) * (j < 9)
        return f * ((.40, .36, .36, .46)[j - 1] if k in DOOR and 1 <= j <= 4 else 1)          # a real hole, two thirds of the way in
    RIM = (0, -3, -8, -5, 6, 12, 9, 22, 34, 40, 26, 14, 16, 8, 3, 9, 5, 2)                 # broken off, not sawn: high at the back, low in front
    def up(j, k): return RIM[k] * (0, .3, .75, 1, .95, .2)[min(max(j - 6, 0), 5)] if j < 11 else 0
    def bark(j, k):
        if j >= 9: return IN
        if j == 8: return CUT
        if k in (15, 2) and 1 <= j <= 4 or k in DOOR and j == 4: return SAWN                              # sawn: one sees how thick the wood is
        if k in DOOR and 1 <= j <= 4: return GLOW if embers and j == 1 else SOOT
        return B[0] if k in (4, 6, 9, 12, 14) else B[1] if j < 2 else B[2]
    p.body((0, 0, 0), rows, N, bark, 1.8, out, rise=up, top=SOOT)
    p.part('embers', 'stump'); p.body((2, 3, -44), [(0, 40, 24), (9, 34, 19), (17, 22, 12), (22, 8, 6)], 10, (COAL, EMB, EMB, EMB2) if embers else (COAL, ASH, ASH, ASH), 3, bottom=False)
    for a, b, r in (((-30, 11, -58), (14, 24, -34), 11), ((30, 10, -54), (-6, 27, -38), 9)): p.beam(a, b, r, r, COAL if embers else ASH2, chamfer=2, ends=COAL)          # two billets


def fish(p, paint, face):
    a, b, c, pale = FISH[paint]; p.part('tail', 'tail')
    p.body((2, 0, 0), [(150, 33, 26), (176, 29, 23), (200, 22, 17), (222, 14, 12), (238, 12, 9)], 10, lambda j, k: pale if k in (4, 5, 6) else b if k in (3, 7) else a, 1, lean=(34, 0), top=c)
    for L in ([(20, 218), (10, 240), (-2, 262), (-6, 278), (6, 290), (24, 282), (38, 262), (40, 236)], [(28, 220), (30, 244), (52, 276), (78, 292), (88, 282), (78, 258), (56, 238), (44, 222)]):          # the two lobes of his tail, rooted in it
        p.solid([[(x + s2, u, s) for x, u in L] for s, s2 in ((-4, 0), (4, 0))], c, bottom=a, top=a)
    if face:
        p.part('head', 'stump'); p.body((0, 74, 0), [(-14, 29, 34), (-40, 28, 32), (-62, 21, 23), (-78, 12, 13), (-87, 14, 14), (-86, 8, 8)], 10, lambda j, k: pale if j >= 3 else c if k in (4, 5, 6) else b if j else a, 1, top=h(4, 4, 12), axis='back')
        for s in (-1, 1): p.lump((s * 22, 82, -56), (6, 10, 6), 6, SOOT)


def make(state):
    p = Mass(11); stump(p, state != 'cold')
    if state != 'cold': fish(p, 'raw' if state == 'smoking' else 'gold', state == 'done')
    g = Rig('smoker'); g.joint('stump', None, (0, 0, 0)); g.joint('tail', 'stump', (4, 176, 0))
    if state != 'smoking': m = p.finish(g.numbers()); m.save('model.bin' if state == 'cold' else 'done.bin'); return print(state, len(m.F))
    g.pins(p); m = p.finish(g.numbers()); m.save('smoking.bin'); print(state, len(m.F)); C = 120                    # he gives three flaps and rests
    def go(t):
        s = t / C; f = math.sin(math.pi * s / .6) * math.sin(math.tau * 3 * s / .6) if s < .6 else 0
        return {'tail': (0, 0, 15 * f)}
    g.sampled('idle', go, C, 3); g.write('clips')


for s in ('cold', 'smoking', 'done'): make(s)
