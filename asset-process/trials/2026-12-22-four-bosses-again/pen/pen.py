"""An open pen of the game's own things for a boss who has no place yet: eighteen by twelve tiles with the corners cut, a low wall round it, a way in from the south. The one the four were played in (E:/osrs-gallery, `::arena`).
python pen.py FOLDER GROUND      writes FOLDER/pen/{ensemble.json, land.py}. FOLDER/dress.json: things of the game along its walls, [object, x, y, shape, rotation]; the ground before them is his.
When he gets a place of his own this goes"""
import json, sys
from pathlib import Path
GROUND = {'mine': ('4a4642', '403c3a', 33217), 'sand': ('b89a5e', 'a88a50', 44884), 'shore': ('7c8450', '8f8860', 41323)}
X0, Y0, W, H = 2, 2, 18, 12          # the floor's south-west tile, and its size
DRESSED = (4, 2, 17, 11)          # what is left of the floor when things stand along the walls
floor = lambda x, y: X0 <= x < X0 + W and Y0 <= y < Y0 + H and min(x - X0, X0 + W - 1 - x) + min(y - Y0, Y0 + H - 1 - y) >= 3
SPAWN, ARRIVE, LEAVE = [8, 6], [10, 3], [10, -1]


def wall(n, cut=3, gap=(9, 12)):
    a, b, c, d = X0 - 1, Y0 - 1, X0 + W, Y0 + H; R = []; put = lambda x, y, sh, r: R.append(dict(use=n, at=[x, y], rot=r, shape=sh))
    for x in range(a + cut, c - cut + 1): put(x, d, 0, 1); gap[0] <= x <= gap[1] or put(x, b, 0, 3)
    for y in range(b + cut, d - cut + 1): put(a, y, 0, 0); put(c, y, 0, 2)
    for i in range(cut): put(a + i, d - cut + 1 + i, 9, 0); put(c - i, d - cut + 1 + i, 9, 1); put(a + i, b + cut - 1 - i, 9, 3); put(c - i, b + cut - 1 - i, 9, 2)
    return R


LAND = '''"""The pen's ground: pen.py wrote it."""
A, B = %r, %r
floor = lambda x, y: %d <= x < %d and %d <= y < %d and min(x - %d, %d - x) + min(y - %d, %d - y) >= 3
walk = lambda x, y: floor(x, y) or 9 <= x <= 12 and -4 <= y < 3
tile = lambda x, y: dict(rgb=B if (x * 7 + y * 3) %% 5 == 0 else A) if -8 <= x < 30 and -8 <= y < 24 else None
'''


def dress(folder): f = Path(folder) / 'dress.json'; return json.loads(f.read_text(encoding='utf8')) if f.exists() else []


def write(folder, ground):
    a, b, n = GROUND[ground]; D = Path(folder) / 'pen'; D.mkdir(exist_ok=True); (D / 'land.py').write_text(LAND % (a, b, X0, X0 + W, Y0, Y0 + H, X0, X0 + W - 1, Y0, Y0 + H - 1), encoding='utf8', newline='\n')
    (D / 'ensemble.json').write_text(json.dumps(dict(name='An open pen', room=[22, 16], land='land.py', look_at=[11, 8], pieces=wall(n) + [dict(use=q[0], at=q[1:3], shape=(q[3:] or [10])[0], rot=(q[4:] or [0])[0]) for q in dress(folder)]), indent=1), encoding='utf8', newline='\n')


def place(size, folder):
    """What fight.json has to say of it. He keeps a tile off the wall."""
    x0, y0, x1, y1 = DRESSED if dress(folder) else (X0, Y0, X0 + W, Y0 + H); F = sorted([x, y] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) if floor(x, y)); G = {tuple(q) for q in F}
    return dict(spawn=SPAWN, arrive=ARRIVE, leave=LEAVE, stands=[q for q in F if all((q[0] + a, q[1] + b) in G for a in range(-1, size + 1) for b in range(-1, size + 1))], floor=F, lift=0, walks=True)


if __name__ == '__main__': write(sys.argv[1], sys.argv[2])
