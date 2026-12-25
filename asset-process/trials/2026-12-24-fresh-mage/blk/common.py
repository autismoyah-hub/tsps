import numpy as np
from osrskit.gear import Donor, ladder
from osrskit.sculpt import Skin
from osrskit.colour import hsl

def lathe(s, profile, n, cols, turn=0.0):
    """profile: [(up, rx, ry, back), ...]; cols: one colour (or f(k)) per band."""
    R = [s.ring((0, u, b), rx, ry, n, axis='up', turn=turn) for u, rx, ry, b in profile]
    for a, b, c in zip(R, R[1:], cols): s.between(a, b, c, both=False)
    return R

def fem_head(h):
    h.scale(h.verts(label=1), (0, 178, -5), (.93, .93, .86)).move(h.verts(label=1), back=.6)
