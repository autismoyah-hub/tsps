"""Which real attacks draw the picks whoever stands beside them, and what is left of ours on sheets without them."""
import csv, re, sys
from collections import defaultdict
from pathlib import Path
T = Path('D:/work/asset-unified/projects/osrs-assets/unified/trials')
S = []                                                                  # (source, ours?, piece, [four], picked index, place, model)
def rows(p): return list(csv.DictReader(open(p, encoding='utf8')))
for n in ('2026-12-22-blow/round2', '2026-12-22-blow/round3', '2026-12-22-moves3'):
    for r in rows(T / n / 'answers.csv'):
        try: S.append((n[11:], r['piece'], [r[f'c{i}'] for i in range(1, 5)], int(r['pick']) - 1, int(r['place']) - 1, r['model'], r['round']))
        except (ValueError, KeyError): pass
for p, tag in ((T / '2026-12-22-ideas-built/answers.csv', 'ideas'), (T / '2026-12-22-ideas-built/plain/answers.csv', 'plain'), (Path('E:/unified-scratch/night/ideas/three/answers.csv'), 'three')):
    for r in rows(p):
        if r['kind'] == 'still': continue
        c = [(re.match(r'\s*(\d+)', x) or re.match(r'(.*)', x.strip())).group(1) for x in r['cast'].split(' | ')]
        try: S.append((tag, r['piece'], c, int(r['pick']) - 1, int(r['place']) - 1, r['model'], r['kind']))
        except ValueError: pass
S = [s for s in S if len(s[2]) == 4 and 0 <= s[3] < 4]
print(len(S), 'sheets'); print({(s[0], s[6]) for s in S if s[0] in ('ideas', 'plain', 'three')})
stood, drew = defaultdict(int), defaultdict(int)
for s in S:
    for i, c in enumerate(s[2]):
        if c.isdigit() and i != s[4]: stood[c] += 1; drew[c] += i == s[3]
top = sorted((c for c in stood if stood[c] >= 5), key=lambda c: -drew[c] / stood[c])
print('drawn most:', [(c, f'{drew[c]}/{stood[c]}') for c in top[:22]])
print('least:', [(c, f'{drew[c]}/{stood[c]}') for c in top[-12:]])
W = {c for c in top if drew[c] / stood[c] >= .5}
print('weak:', sorted(W))
by = defaultdict(lambda: [0, 0, 0, 0])
for s in S:
    real = s[1].startswith('real') or s[1] == 'only real' or s[2][s[4]].isdigit() or 'CONTROL' in s[2][s[4]]
    k = (s[0], 'real' if real else 'ours', s[6] if s[0] in ('2-blow/round3', 'blow/round3', 'moves3') and not real else ''); b = by[k]; h = s[3] == s[4]; b[0] += h; b[1] += 1
    if not W & {c for i, c in enumerate(s[2]) if i != s[4]}: b[2] += h; b[3] += 1
for k, b in sorted(by.items()): print(k, f'all {b[0]}/{b[1]}   without the weak {b[2]}/{b[3]}')
sys.path.insert(0,'D:/work/asset-unified/projects/osrs-assets/unified/kit')
from osrskit import moments as M; from osrskit.asset import game
A = {i for v in M.REAL.values() for i in v}; B = {i for v in M.SPECIAL.values() for i in v}
for c in top[:16]: print(c, game().npc(int(c)).get('name'), f'{drew[c]}/{stood[c]}', 'attack pool' if int(c) in A else '', 'special' if int(c) in B else '', 'already out' if int(c) in M.NOT.get('attack', ()) else '')
for n in ('Camel', 'Alpaca'):
    print(n, [c for c in stood if (game().npc(int(c)).get('name') or '').lower().find(n.lower()) >= 0 for _ in [0]], [f'{drew[c]}/{stood[c]}' for c in stood if (game().npc(int(c)).get('name') or '').lower().find(n.lower()) >= 0])
