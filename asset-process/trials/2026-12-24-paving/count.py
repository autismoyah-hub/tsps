"""How the game paves out of doors: fifteen real yards and squares read from its map, 23 x 23 tiles each, only tiles with no storey over them.  osrs.py run count.py -> count.csv"""
import csv
from collections import Counter
from statistics import median
from osrskit import ground as G, scenery
from osrskit.asset import game
YARDS = {'Varrock square': (3212, 3428, 0), 'Varrock palace court': (3212, 3463, 0), 'Falador square': (2965, 3381, 0), 'Falador castle court': (2972, 3343, 0), 'Lumbridge castle court': (3222, 3218, 0), 'Ardougne market': (2662, 3305, 0), 'Edgeville bank yard': (3087, 3496, 0), 'Kourend castle square': (1640, 3673, 0),
         'Hosidius square': (1762, 3598, 0), 'Yanille': (2606, 3093, 0), 'Camelot courtyard': (2757, 3480, 0), 'Rimmington': (2956, 3215, 0), 'Al Kharid palace yard': (3293, 3180, 0), 'Civitas illa Fortis': (1680, 3106, 0), 'Seers centre': (2725, 3485, 0)}
nm, R, rows = game().names('obj'), 11, []
for n, (x, y, z) in YARDS.items():
    U = {q for q, t in G.real(x, y, z + 1, R).items() if t.get('over', -1) >= 0 or 'under' in t}; T = {q: t for q, t in G.real(x, y, z, R).items() if q not in U}; P = {q for q, t in T.items() if t.get('over', -1) >= 0 and G.paint('over', t['over'])[0] != 'ff00ff'}; near = lambda q: [(q[0] + a, q[1] + b) for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0))]
    edge = {q for q in P if any(w in T and w not in P for w in near(q))}; inner, grass = P - edge, set(T) - P; c = Counter(T[q]['over'] for q in P); main = c.most_common(1)[0]; st = scenery.standing_at(x, y, z, R)
    earth = {(a, b) for i, _, a, b, sh, r in st if sh == 22 and any(w in nm.get(i, '') for w in ('soil', 'gravel', 'footpath', 'floor_'))}; tuft = {(a, b) for i, _, a, b, sh, r in st if sh == 22 and 'grass' in nm.get(i, '')}; share = lambda A, B: round(100 * len(A & B) / len(B)) if B else ''
    rows.append(dict(yard=n, at=f'{x} {y} {z}', paved=len(P), paint=main[0], colour=G.paint('over', main[0])[0], texture='' if G.paint('over', main[0])[1] is None else G.paint('over', main[0])[1], main_paint=round(100 * main[1] / len(P)), edge_cut=share({q for q in P if T[q].get('shape')}, edge), earth_inside=share(earth, inner), earth_at_edge=share(earth, edge),
                     tufts_on_grass=share(tuft, grass), tufts_on_stone=share(tuft, inner), standing_per_10=round(10 * len({(a, b) for i, _, a, b, sh, r in st if sh in (10, 11)} & P) / len(P), 1), grasses=' '.join(str(u) for u, _ in Counter(T[q].get('under') for q in grass).most_common(3))))
with open('count.csv', 'w', newline='') as f: w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
for k in ('main_paint', 'edge_cut', 'earth_inside', 'earth_at_edge', 'tufts_on_grass', 'tufts_on_stone', 'standing_per_10'): v = sorted(r[k] for r in rows if r[k] != ''); print(f'{k:16} {v[0]} to {v[-1]}, middle {median(v)}')
print('with a texture:', [r['yard'] for r in rows if r['texture'] != ''], '; paints', Counter(f"{r['paint']} {r['colour']}" for r in rows).most_common())
