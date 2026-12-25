"""The special as a player meets it: the boss three tiles off, the player where it looks. `effect film` only lets the player
step sideways, and here the way out is toward the camera, so this is the kit's film with that one thing changed.
python <kit>/osrs.py run film_split.py [behind|diagonal|front] [dark]"""
import os, sys
from pathlib import Path
from osrskit import stage
from osrskit.effects import Ground, Overlay, Asset, place, run, PLAY
HERE = Path(os.path.dirname(os.path.abspath(__file__)))
view = sys.argv[1] if len(sys.argv) > 1 else 'diagonal'; dark = 'dark' in sys.argv; stay = 'stay' in sys.argv
a = Asset(HERE / 'effects'); o = Overlay(); ids = {k: place(o, a, k) for k in ('lane', 'shut')}
b = Asset(HERE); caster, clips = b.place(o)
G = Ground(o); s = G.scene(); G.aim(s, (48, 26) if dark else (15, 26)); x, y = s.at[:2]
s.npc(caster, 5, [(clips['warn'], 0), (clips['clap'], 150), (clips['idle'], 210)], off=(0, 3)); p1 = s.player(off=(0, 0), angle=1024)
if not stay: s.walk(p1, [(0, -1)] * 3, start=56, every=26)
s.add(f'spot {ids["lane"][0]} {x} {y} 0 0'); s.add(f'spot {ids["shut"][0]} {x} {y} 0 150')
ts = list(range(0, 262, 2)); s.at = (x, y + 1, 0); s.shoot('f', PLAY[view], ts, 1, 2, up=150, dist=1100 if view != 'behind' else None); r = run(s)['f']; F = [r[c] for c in ts]
out = HERE / f'split-{view}{"-dark" if dark else ""}{"-stay" if stay else ""}.webp'; stage.film(F, out, 2)
k = [0, 20, 44, 60, 90, 120, 140, 148, 154, 164, 196, 222]
im = [r[c].resize((r[c].width // 2, r[c].height // 2), 1) for c in k]; stage.grid([im[i:i + 4] for i in range(0, 12, 4)], out.with_suffix('.png'), None)
print('cycles', k, out)
