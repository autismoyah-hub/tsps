"""python osrs.py run wallsee.py OUT.png X,Y,YAW,DIST ... : close looks from chosen places."""
import sys
from osrskit import scenery as S, stage
R = S.Room('.'); s = R.scene(); V = []
for i, a in enumerate(sys.argv[2:]):
    x, y, yaw, dist, pitch = [float(v) for v in a.split(',')]
    R.aim(s, f'v{i}', (int(yaw), int(pitch)), [1], 2, dist=int(dist), at=(x, y)); V.append(f'v{i}')
r = S.run(s); I = [r[v][1] for v in V]; stage.grid([I[i:i + 2] for i in range(0, len(I), 2)], sys.argv[1], None, None, gap=3); print(sys.argv[1])
