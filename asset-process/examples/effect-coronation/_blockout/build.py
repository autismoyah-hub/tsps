"""Three impacts for one brief, 200 to 350 faces: a = the splash IS the crown; b = a solid crown drops and bursts; c = a ring of gold flames."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
HOT, GOLD, DEEP, DARK = h(8,7,92), h(7,7,66), h(5,7,44), h(4,7,26); T = 56
def ring(r, y, n=20, z=None): return [((r if z is None or k % 2 else z[0]) * math.sin(math.tau * k / n), y if z is None or k % 2 else z[1], (r if z is None or k % 2 else z[0]) * math.cos(math.tau * k / n)) for k in range(n)]
def save(f, g, name, pose):
    g.sampled('hit', pose, T, 2, loop=False); m = f.done(g); m.save(name + '.bin'); g.write('clips_' + name)
f = Fx(); f.part('wall', 'wall').glow('all'); f.solid([ring(46, 0), ring(54, 34), ring(64, 62, z=(80, 116)), ring(58, 60, z=(74, 112)), ring(47, 34), ring(38, 0)], [DEEP, GOLD, HOT, DEEP, DARK], bottom=False, top=False)
g = Rig('a'); g.joint('wall', None, (0, 0, 0)); u = curve((0, .05), (10, 1), (20, 1.05), (44, .08)); r = curve((0, .45), (12, 1), (44, 1.4)); a = curve((34, 0), (54, 1))
save(f, g, 'a', lambda t: {'wall.scale': (r(t), u(t), r(t)), 'all.fade': a(t)})
f = Fx(); f.part('crown', 'crown').glow('all'); f.solid([ring(50, 0), ring(50, 26), ring(54, 40, z=(62, 78)), ring(47, 38, z=(55, 76)), ring(43, 26), ring(43, 0)], [GOLD, HOT, GOLD, DEEP, DARK], bottom=False, top=False)
f.part('flash', 'flash').glow('flash', 90); f.disc(20, 90, HOT, 16)
g = Rig('b'); g.joint('root', None, (0, 0, 0)); g.joint('crown', 'root', (0, 0, 0)); g.joint('flash', 'root', (0, 0, 0)); y = curve((0, 190), (12, 0), (56, 0), ease='in'); s = curve((12, .1), (26, 1.2)); a = curve((30, 0), (54, 1)); w = curve((12, 1), (16, .7), (24, 1))
save(f, g, 'b', lambda t: {'crown.move': (0, y(t), 0), 'crown.scale': (1, w(t), 1), 'flash.scale': (s(t), 1, s(t)), 'all.fade': a(t), 'flash.fade': curve((14, 0), (30, .65))(t)})
f = Fx(); g = Rig('c'); g.joint('root', None, (0, 0, 0)); f.part('t', 'root')
for k in range(10):
    q = math.tau * k / 10; f.part('t', f't{k}').glow('all'); f.tongue((52 * math.sin(q), 0, 52 * math.cos(q)), (70 * math.sin(q), 120 + 20 * (k % 3), 70 * math.cos(q)), 13, [DEEP, GOLD, HOT]); g.joint(f't{k}', 'root', (52 * math.sin(q), 0, 52 * math.cos(q)))
save(f, g, 'c', lambda t: {**{f't{k}.scale': (1, max(.05, curve((0, .05), (8 + k % 4 * 2, 1), (40, .3))(t)), 1) for k in range(10)}, 'all.fade': curve((32, 0), (54, 1))(t)})
