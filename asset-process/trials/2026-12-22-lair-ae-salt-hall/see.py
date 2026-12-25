"""python osrs.py run see.py [OUT.png] [--views a,b,c] [--zoom z] [--cols n] : our hall, the boss and a player in it, from the game's cameras."""
import sys
from osrskit import scenery as S, stage
a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
out = a[0] if a and not a[0].startswith('--') else 'rounds/now.png'
V = opt('--views', 'behind,diagonal,side,high,wide,wide-diagonal').split(','); z = float(opt('--zoom', 1.4)); n = int(opt('--cols', 3))
R = S.Room('.'); s = R.scene()
for v in V: R.aim(s, v, v, [1], z)
r = S.run(s); I = [r[v][1] for v in V]; stage.grid([I[i:i + n] for i in range(0, len(I), n)], out, None, None, gap=3); print(out)
