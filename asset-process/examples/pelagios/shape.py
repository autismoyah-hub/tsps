"""Pelagios, step 1: the sculpt to a low model of about 3,000 faces. Slow (a minute); its result is kept in low.pkl, so build.py is quick.
raw.glb came from concept.jpg by TRELLIS.2."""
import sys, numpy as np
from osrskit.sculptmesh import Sculpt, _geom, lab
from osrskit.colour import hsl as h
S = Sculpt('raw.glb', 560); c, N, _ = _geom(S.V, S.F); r, g, b = S.rgb.T; L = lab(S.rgb)[:, 0]
near = (c[:, 2] < -215) & (abs(c[:, 0]) < 120) & (c[:, 1] < 440)
coral = (r > 1.75 * g) & (r > 1.6 * b) & (r > 45) & ~near
pale = near & (L > 38) & (c[:, 1] < 345) & (abs(c[:, 0]) < 115)                       # teeth and the spikes of the jaw
lure = near & (r > 1.35 * b) & (r > 70) & (abs(c[:, 0]) > 70)
S.drop(coral | pale | lure, 2)
head = lambda c: (c[:, 2] < -235) & (np.abs(c[:, 0]) < 115) & (c[:, 1] < 430)
only = lambda f: (lambda c, N, r: np.where(f(c), 0, 30))
S.materials({
 'hide': dict(seed=[(30,47,47),(25,39,39),(43,50,49)], ramp=[h(35,3,9), h(35,3,13), h(34,3,18), h(34,2,24)]),
 'fin': dict(seed=[(27,51,43),(22,60,45)], ramp=[h(27,5,13), h(26,5,21), h(25,5,31)], where=only(lambda c: (np.abs(c[:, 0]) < 45) & (c[:, 1] > 330))),
 'shell': dict(seed=[(115,110,104),(101,98,93),(128,123,117),(85,83,79)], ramp=[h(7,2,33), h(7,2,44), h(8,2,54), h(8,2,64)], where=only(lambda c: ~head(c) | (np.abs(c[:, 0]) > 80))),
 'mouth': dict(seed=[(69,37,37),(51,42,40),(32,18,16),(86,34,35)], ramp=[h(0,6,7), h(0,6,13)], where=only(lambda c: head(c) & (np.abs(c[:, 0]) < 62) & (c[:, 1] < 318) & (c[:, 1] > 255)))})
S.reduce(4500, weight=lambda c: 1 + 1.9 * head(c) + .3 * ((c[:, 1] < 60) | (np.abs(c[:, 0]) > 150)))
S.cull(); S.save('low.pkl'); S.look('low.png', low=True, px=520)
