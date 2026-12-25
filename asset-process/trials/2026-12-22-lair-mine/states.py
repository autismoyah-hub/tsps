"""python osrs.py run states.py OUT.png : one face in its three moods, close."""
import sys
from osrskit import scenery as S, stage
out = []
for st in (None, 'open', 'rest'):
    R = S.Room('.'); R.d['actors'] = []; R.d['players'] = []
    for p in R.d['pieces']:
        if p['use'].split('/')[1].startswith('seam') and st: p['state'] = st
    s = R.scene(); R.aim(s, 'v', (1920, 215), [1], 2, dist=850, at=(15.8, 23.0)); out.append(S.run(s)['v'][1])
stage.grid([out], sys.argv[1], None, None, gap=3); print(sys.argv[1])
