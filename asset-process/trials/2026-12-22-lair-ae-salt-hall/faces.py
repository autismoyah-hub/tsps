"""python osrs.py run faces.py OUT.png [state] : each of the eight faces from the floor."""
import sys, math
from osrskit import scenery as S, stage
R = S.Room('.'); R.d['actors'] = []; R.d['players'] = []
st = sys.argv[2] if len(sys.argv) > 2 else None
for p in R.d['pieces']:
    if p['use'].split('/')[1].startswith('face') and st: p['state'] = st
s = R.scene(); V = []
for i, t in enumerate((22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5)):
    a = math.radians(t); R.aim(s, f'v{i}', (int((360 - t) % 360 * 2048 / 360), 215), [1], 1, dist=1000, at=(10.5 + 11.6 * math.sin(a), 10.5 + 11.6 * math.cos(a))); V.append(f'v{i}')
r = S.run(s); I = [r[v][1] for v in V]; stage.grid([I[:4], I[4:]], sys.argv[1], None, None, gap=3); print(sys.argv[1])
