import math, sys, json
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
def new():
    s = Skin(); return s
def done(s, name):
    m = s.finish(); m.save('model.bin')
    json.dump({"name": name, "kind": "creature", "size": 5, "ambient": 25, "contrast": 25, "build": "build.py", "models": ["model.bin"], "peers": [12077, 14707, 12591], "spot": "dungeon", "clips": {}}, open('asset.json', 'w'))
def body(s, secs, n, col, cap=True, start=None):
    """secs: (x,up,back),rx,ry with axis between neighbours"""
    R = []
    for i, (c, rx, ry) in enumerate(secs):
        a = secs[max(0, i-1)][0]; b = secs[min(len(secs)-1, i+1)][0]
        ax = tuple(q-p for p, q in zip(a, b)); R.append(s.ring(c, rx, ry, n, axis=ax, across=(1, 0, 0), turn=90))
    for i, (a, b) in enumerate(zip(R, R[1:])):
        c = col[i % len(col)] if isinstance(col[0], (list, tuple)) else col
        s.between(a, b, (lambda k, c=c: c[min(k, n-1-k) % len(c)]), both=False)
    if cap: s.cap(R[0], col[0] if not isinstance(col[0], (list, tuple)) else col[0][0]); s.cap(R[-1], col[0] if not isinstance(col[0], (list, tuple)) else col[-1][0])
    return R
