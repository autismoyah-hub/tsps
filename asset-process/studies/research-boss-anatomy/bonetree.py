"""Bone tree of a weighted boss with the vertices each bone owns (heaviest weight) and its subtree's total.
usage: bonetree.py KEY   -> data/parts/KEY-tree.txt"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import *

def main(key):
    m = load(key); vp = vertex_parts(m); bn = bones(key)
    own = collections.Counter(vp.tolist())
    kids = collections.defaultdict(list)
    for i, p in enumerate(bn['parent']): kids[p].append(i)
    tot = {}
    def t(i):
        tot[i] = own.get(i, 0) + sum(t(k) for k in kids[i]); return tot[i]
    roots = kids[-1] if -1 in kids else [i for i, p in enumerate(bn['parent']) if p < 0]
    for r in roots: t(r)
    lines = []
    def show(i, d):
        if tot[i] == 0: return
        c = m['V'][vp == i].mean(0).astype(int).tolist() if own.get(i) else None
        lines.append('  ' * d + f'{i} own={own.get(i, 0)} sub={tot[i]} pos={bn["pos"][i].astype(int).tolist()} vc={c}')
        for k in sorted(kids[i], key=lambda k: -tot.get(k, 0)): show(k, d + 1)
    for r in roots: show(r, 0)
    (DATA / 'parts' / f'{key}-tree.txt').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))

if __name__ == '__main__':
    main(sys.argv[1])
