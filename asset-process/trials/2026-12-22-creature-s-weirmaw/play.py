"""Creatures at play size (the client's own view, shown at twice its size), each in a box of its own, numbered: which ones stay in the mind?"""
import sys, random
from bare import *
def cells(cast, scale={}):
    M = []
    for c in cast:
        m = real(c) if isinstance(c, int) else ours(c)
        if True: V = np.round(m.V * 330 / np.linalg.norm(np.ptp(m.V, 0) * [.8, 1, .8])); m = Model.new(V.astype(int).tolist(), m.F.tolist(), m.C.tolist(), [1] * len(V))
        M.append(m)
    o = Overlay(); ids = [place(o, m) for m in M]; s = stage.Scene(o.build(), 'arena'); H = [s.npc(i, 3) for i in ids]; s.shoot('b', 'play', [0], 3, 1, only=[])
    for i, h in enumerate(H): s.shoot(i, 'play', [0], 3, 1, only=[h])
    r = s.run(); out = []; blank = r['b'][0]
    for i in range(len(H)):
        im = r[i][0]; b = stage.subject_box(im, blank); x, y = (b[0] + b[2]) // 2 - 70, (b[1] + b[3]) // 2 - 62; x, y = max(0, min(372, x)), max(0, min(210, y)); out.append(im.crop((x, y, x + 140, y + 124)).resize((280, 248), 0))
    return out
def memory(mine, first, seeds, n=12, tag='m', view='play'):
    peers = [16233,13029,7799,2946,2908,4797,2498,1042,1067,143,1024,406,12490,10435,9294,8709,10397,140,6604,11724]
    C = dict(zip(mine + peers, cells(mine + peers))); f = HERE / 'keys-memory.json'; K = json.loads(f.read_text())
    for k in range(seeds):
        R = random.Random(k + 177 + first); c = mine + R.sample(peers, n - len(mine)); R.shuffle(c); rows = [[C[x] for x in c[j:j + 4]] for j in range(0, n, 4)]; q = f'{tag}{first + k:02d}'; stage.grid(rows, f'q/{q}.png'); im = Image.open(f'q/{q}.png'); d = ImageDraw.Draw(im)
        for i in range(n): lineup.number(d, i % 4 * 286 + 6, i // 4 * 254 + 4, i + 1)
        im.save(f'q/{q}.png'); K[q] = {i + 1: str(x) for i, x in enumerate(c)}
    f.write_text(json.dumps(K, indent=0))
if __name__ == '__main__': memory(sys.argv[1].split(','), int(sys.argv[2]), int(sys.argv[3]))
