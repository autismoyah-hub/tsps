"""The small round of light on the ground under whoever carries a flame: `pool`, and `low` when the flame lies flat. 300 cycles, renewed by the plugin."""
import math
from osrskit.effects import Fx
from osrskit.fxstock import soft
from osrskit.rig import Rig
from osrskit.colour import hsl as h
for name, r, al in (('pool', 118, (190, 193, 198, 203, 210, 217, 225, 232, 240, 247)), ('low', 60, (200, 206, 213, 220, 228, 236, 244, 249))):
    f, g = Fx(), Rig(name); g.joint('floor', None, (0, 0, 0)); g.joint('disc', 'floor', (0, 0, 0)); f.part('disc', 'disc', priority=0); soft(f, 'light', r, h(6, 6, 66), y=4, n=14, alphas=al)
    g.sampled(name, lambda t: {'disc.scale': (1 + .035 * math.sin(t * .5) + .02 * math.sin(t * 1.3), 1, 1 + .035 * math.sin(t * .5 + .4))}, 300, 6, loop=False); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name); print(name, len(m.F))
