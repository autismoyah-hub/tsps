"""python osrs.py run hid.py OUT.png : the player on the last tile in front of a face, the camera straight outside it: is the player hidden?"""
import sys, math
from osrskit import scenery as S, stage
out = []
for t in (22.5, 67.5, 157.5, 292.5):
    a = math.radians(t); x, y = math.floor(10.5 + 8.4 * math.sin(a)), math.floor(10.5 + 8.4 * math.cos(a))
    R = S.Room('.'); R.d['actors'] = []; R.d['players'] = [{'at': [x, y], 'angle': 1024}]; s = R.scene()
    yaw = (int((360 - t) % 360 * 2048 / 360) + 1024) % 2048; R.aim(s, 'v', (yaw, 256), [1], 1, at=(x + .5, y + .5)); out.append(S.run(s)['v'][1])
stage.grid([out], sys.argv[1], None, None, gap=3); print(sys.argv[1])
