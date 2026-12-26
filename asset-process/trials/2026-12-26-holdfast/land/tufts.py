"""Turf combed flat by one wind: blades that all lie toward plus x (east). Three pieces, so that no two stand side by side alike."""
import random, sys, json, os, math
from osrskit.scenery import Piece
from osrskit.colour import hsl
C = [hsl(8, 4, 28), hsl(7, 4, 20), hsl(8, 3, 36)]
for name, seed, n, big in (('tuft-a', 1, 8, 1.55), ('tuft-b', 4, 5, 1.2), ('tuft-c', 9, 11, 1.3)):
    r = random.Random(seed); p = Piece(); p.part('grass')
    for i in range(n):
        x, z = r.gauss(-14, 17), r.gauss((seed % 5 - 2) * 11, 15); l = r.uniform(26, 44) * big; h = r.uniform(9, 17) * big; w = r.uniform(4, 7); y = r.uniform(-4, 4); c = r.choice(C)
        a = p.v(x, 0, z - w, new=True); b = p.v(x, 0, z + w, new=True); m = p.v(x + l * .45, h, z + y * .5, new=True); t = p.v(x + l, h * .55, z + y, new=True)
        p.tri(a, b, m, c); p.tri(m, b, t, C[1]); p.tri(a, m, t, c); p.tri(a, t, b, C[1])
    os.makedirs(name, exist_ok=True); m = p.finish(); m.save(f'{name}/model.bin'); print(name, len(p.F))
    json.dump(dict(name='Combed turf', kind='object', size=[1, 1], shape=10, rotation=0, ambient=20, contrast=10, models=['model.bin'], peers=[1257, 1259]), open(f'{name}/asset.json', 'w'))
