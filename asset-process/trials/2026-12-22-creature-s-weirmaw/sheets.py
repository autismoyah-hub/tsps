"""Bare line-ups. `run sheets.py draw [black]` draws every creature once; `run sheets.py deal PLAN` deals sheets from the drawn cells."""
import sys, pickle
from bare import *
PEERS = [16233,13029,8614,7799,2946,3600,2908,4797,1834,2498,1042,1734,1067,4821,143,1024,406,12490,10435,9294,8709,10397,140,4708,6604,11724,7389,1097,1362,1072]
MINE = ['b-gripe','b-pike','b-backbent','b-kelpie','b-gullet','b-stooper']
EX = 'E:/unified-scratch/frozen/v10/examples/'
OLD = [EX + n for n in ('cairnback','wickstalker','sedgeback')]
V3 = ('front34','side','rear34')

def draw(names, black=False):
    d = HERE / ('cells-black' if black else 'cells'); d.mkdir(exist_ok=True); todo = [n for n in names if not (d / f'{Path(str(n)).name}-0.png').exists()]
    for k in range(0, len(todo), 12):
        part = todo[k:k + 12]; R = shots([real(n) if isinstance(n, int) else ours(n) for n in part], V3, (330, 260), black)
        for n, r in zip(part, R):
            for j, im in enumerate(r): im.save(d / f'{Path(str(n)).name}-{j}.png')

def sheet(cast, out, d='cells'):
    cols = [[Image.open(HERE / d / f'{c}-{j}.png') for j in range(3)] for c in cast]; lineup.sheet(cols, str(HERE / out))

def deal(names, per, seed, first, d='cells', peers=PEERS, only_real=0, folder='q'):
    """per sheets each; every real one is dealt about equally often; ours sits in each place equally often."""
    R = random.Random(seed); keyf = HERE / 'keys.json'; K = json.loads(keyf.read_text()) if keyf.exists() else {}; deck = []; n = first; (HERE / folder).mkdir(exist_ok=True); jobs = [x for x in names for _ in range(per)]
    place = {x: R.sample([0, 1, 2, 3], 4) * 9 for x in names}; jobs += [None] * only_real; R.shuffle(jobs); cnt = {x: 0 for x in names}
    for x in jobs:
        need = 4 if x is None else 3; pick = []
        while len(pick) < need:
            if not deck: deck = R.sample(peers, len(peers))
            c = next((q for q in deck if q not in pick), None)
            if c is None: deck = []; continue
            deck.remove(c); pick.append(c)
        cast = [str(p) for p in pick]
        if x is not None: cast.insert(place[x][cnt[x]], Path(x).name); cnt[x] += 1
        f = f'{folder}/q{n:03d}.png'; sheet(cast, f, d); K[f'q{n:03d}'] = dict(cast=cast, ours=None if x is None else cast.index(Path(x).name) + 1, name=x and Path(x).name, cells=d); n += 1
    keyf.write_text(json.dumps(K, indent=0)); print('sheets', first, 'to', n - 1)

if __name__ == '__main__':
    if sys.argv[1] == 'draw': draw(PEERS + MINE + OLD, 'black' in sys.argv)
    if sys.argv[1] == 'strict': deal(['b2-gullet'], 10, 'six', 401, peers=[p for p in PEERS if p not in (1072, 1734, 12490, 4708, 406, 6604)])
    if sys.argv[1] == 'three': N = ['b3-pike', 'b3-kelpie', 'b3-backbent']; draw(N); deal(N, 8, 'five', 151, peers=[p for p in PEERS if p not in (1072, 1734)])
    if sys.argv[1] == 'draw2': draw([p for p in PEERS if p not in (1072, 1734)] + ['b2-gullet', 'b2-stooper'])
    if sys.argv[1] == 'deal3': deal(['b2-gullet', 'b2-stooper'], 8, 'four', 79, peers=[p for p in PEERS if p not in (1072, 1734)])
    if sys.argv[1] == 'deal2': P = [p for p in PEERS if p not in (1072, 1734)]; deal(OLD, 6, 'two', 43, peers=P); deal(['b-gullet','b-gripe','b-stooper'], 6, 'three', 61, peers=P)
    if sys.argv[1] == 'deal1': deal(MINE, 6, 'one', 1, only_real=6)
