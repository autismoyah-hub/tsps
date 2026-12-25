"""python osrs.py run sortsee.py OUT.png : the boss and the player up against the great wheels and lamps, from eight yaws: does anything draw through them?"""
import sys
from osrskit import scenery as S, stage
R = S.Room('.'); R.d['actors'] = [{'use': 'boss', 'at': [4, 4], 'angle': 1280}]; R.d['players'] = [{'at': [16, 16], 'angle': 1280}]
s = R.scene(); V = []
for i in range(8):
    R.aim(s, f'v{i}', (256 * i, 256), [1], 1, at=(16.5, 16.5)); V.append(f'v{i}')
r = S.run(s); I = [r[v][1] for v in V]; stage.grid([I[:4], I[4:]], sys.argv[1], None, None, gap=3); print(sys.argv[1])
