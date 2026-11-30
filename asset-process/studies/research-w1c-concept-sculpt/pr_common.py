"""shared helpers for the D0.5 rebuild proofs: real worn meshes, re-encoding, client renders, accent picking."""
import sys, math, collections
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'tools')); sys.path.insert(0, str(HERE))
import w1c_render as R, reencode_item as RI, native_codec, osrscache as OC
import pr_forensics as PF
W = R.WORK / 'pr'; W.mkdir(parents=True, exist_ok=True)


def real(iid):
    d, ids, parts, g = RI.worn(iid)
    g = {k: list(v) for k, v in g.items()}
    for k in ('alpha', 'render_types', 'depth_bias'):
        g[k] = [x if x is not None else 0 for x in g[k]] if g[k] else [0] * len(g['faces'])
    return g


def encode(g, path):
    enc = dict(vertices=[list(map(int, v)) for v in g['vertices']], faces=[tuple(map(int, f)) for f in g['faces']], colors=list(g['colors']),
               vertex_skins=list(g['vertex_skins']), face_skins=list(g['face_skins']), priorities=list(g['priorities']))
    if any(g['alpha']): enc['alpha'] = list(g['alpha'])
    if any(g['render_types']): enc['render_types'] = list(g['render_types'])
    if any(g['depth_bias']): enc['face_flags'] = [(b // 2) & 255 for b in g['depth_bias']]
    Path(path).write_bytes(native_codec.model(enc))
    return path


def hsl16(h, s, l):
    return (h << 10) | (s << 7) | l


def pose(entries, yaw, focal, cell, aim, seq=808):
    return [np.asarray(im) for im in R.E.pose(entries, yaw, focal, cell, aim, W, seq=seq)]
