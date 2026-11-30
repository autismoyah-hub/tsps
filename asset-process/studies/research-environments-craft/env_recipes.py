"""env_recipes.py: osrs_paint recipes for environment materials, calibrated on the 20 study models.  UNTESTED.

    import env_recipes as ER
    recipes = ER.recipes('stone', 'mortar', 'basalt', 'crystal', 'bark', 'foliage', 'foliage_under')
    ER.LOC['arch']        -> dict(ambient=10, contrast=20): the definition's two light bytes for the kind
    P env_recipes.py      -> self-test: paints each primitive (pure-array osrs_paint.paint_faces) and prints its
                             painted and lit numbers beside the real band of its kind (data/env_recipes_test.json)

WHY THE RAMPS ARE NARROW (ENV-CRAFT.md 4). Scenery is lit by the client per vertex with the definition's ambient and
contrast (64 + ambient, 768 + 5 x contrast, light -50,-10,-50): a smooth face turned to the light is drawn at ~1.1-1.5x
its painted L, one turned away at ~0.1-0.4x. On the 20 study models the engine light explains a median 0.51 of the
lit-value variance on architecture, 0.78 on organic pieces (0.88-0.98 on the desert rocks, cypress and roots, which
are painted almost one colour). So the painted ramp is NARROW: architecture's main material spans a median 15.5 L in
4 tones (gear spans 21-62), organic 3 L in 2-3 tones; paint changes inside flat areas on 0.04-0.07 of edge length
(gear 0.10-0.25). The recipes below keep that: small spread, few tones, a weak plane term, no up-facing lift (the
engine already does it: r(L, up) median 0.01 on architecture). No texture: 0 of 20 study models uses one.

Bases are the material's MID tone in the game's 6-3-7 HSL. Sources per recipe in its comment.
"""
import json
import math
import pathlib
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'tools-blender-craft')]
import osrs_paint as op

# definition light bytes per kind (stored values; median of the study, ENV-CRAFT.md table 4)
LOC = {'arch': dict(ambient=10, contrast=20),          # 6 models: ambient -20..30, contrast 20..30
       'organic': dict(ambient=15, contrast=15),       # 8 models: ambient -10..25, contrast 0..20
       'animated': dict(ambient=30, contrast=20)}      # 6 models: ambient 15..50, contrast 10..60

# recipe key -> (preset, base HSL, overrides). Weights: osrs_paint's standardised terms (shares of the ramp).
# tuned once after the self-test: plane 0.12 -> 0.03, open 0.30 -> 0.15, smooth 2 -> 6 took the plinth's paint change
# inside flat areas from 0.18 (gear-like) toward the real masonry 0.003-0.086 (a second pass toning by course height
# made it worse and was reverted; the rest of the excess was the builder: stones are now single planar quads)
_STONE = dict(spread=15, tones=4, w_up=0.05, w_height=0.25, w_open=0.15, w_crease=0.30, w_ridge=0.0, w_plane=0.03,
              hue_shadow=0, sat_shadow=0, smooth=6)
TABLE = {
    # weathered stone masonry: warm grey (h 4-8, s 1); real arch main family p50 L 24-41, span 13-19, 4 tones
    'stone':        ('chitin', (6, 1, 36), _STONE),
    # mortar reveals / joints: the same stone two tones darker, flat (one colour); real seams 8-15 L below the face
    'mortar':       ('flat', (6, 1, 24), {}),
    # carved emblem / panel face: slightly cooler and lighter than the stone (Wardens pillar gold band is the
    # saturated case: h 8 s 5 L 40-66)
    'emblem':       ('chitin', (8, 2, 42), dict(_STONE, spread=10, tones=3)),
    # volcanic basalt / obsidian rock: dark cool grey; Cam Torum broken pillar 51404 L 8/16/28, crystal support
    # 36370 rock L 10-35; low saturation, a little hue drift into blue
    'basalt':       ('chitin', (42, 1, 20), dict(_STONE, spread=12, tones=4, w_open=0.25, w_crease=0.30)),
    # glowing crystal: FLAT faces (36217 is 100% flat), high L; ore crystal L 99 s 0 alpha 75; Akkha crystal h 0 s 7
    # L 14-47 (a red one). Purple default; set the hue for your piece.
    'crystal':      ('accent', (50, 5, 70), dict(spread=20, tones=4, w_up=0.25, w_ridge=0.15, w_open=0.10,
                                                 w_crease=0.10, w_plane=0.30, hue_shadow=0, sat_shadow=0)),
    'crystal_shell': ('flat', (50, 4, 90), {}),            # translucent outer band: one light colour, alpha 120-170
    # aged timber bark: brown h 6-8 s 2-3; Custodia roots 57221 L 22-30 (2 tones), Prifddinas trunk paler
    'bark':         ('leather', (7, 2, 26), dict(spread=8, tones=3, w_up=0.0, w_height=0.10, w_open=0.20, w_crease=0.40,
                                                 w_ridge=0.0, w_plane=0.15, hue_shadow=0, sat_shadow=0)),
    # layered foliage: green h 12-18; cypress 52449 h 12 s 2 L 18-20, Prifddinas 36672 h 12 sat L 10-28, pine
    # 55122 h 8 L 14-24. Upper tufts and their undersides are separate keys: the underside one step darker.
    'foliage':      ('cloth', (16, 4, 26), dict(spread=8, tones=3, w_up=0.0, w_height=0.20, w_open=0.30, w_crease=0.30,
                                                w_plane=0.15, hue_shadow=0, sat_shadow=0)),
    'foliage_under': ('flat', (16, 4, 16), {}),
}


def recipe(key, base=None, **over):
    preset, b, o = TABLE[key]
    o = dict(o); o.update(over)
    return op.recipe(preset, base=base or b, **o)


def recipes(*keys):
    return {k: recipe(k) for k in keys}


# ------------------------------------------------------------------ self-test (venv, no Blender)
def _selftest():
    import envprims as EP
    import osrs_arch as A
    import osrs_organic as O
    import env_study as S
    bands = json.loads((HERE / 'data/bands.json').read_text())
    cases = [
        ('masonry plinth', 'arch', A.stepped_masonry_plinth(),
         lambda t: 'mortar' if t == 'mortar' else 'stone'),
        ('basalt rocks', 'organic', O.faceted_rock_cluster(style='shard', seed=4), lambda t: 'basalt'),
        ('crystal outcrop', 'organic', O.crystal_outcrop(base=(0, 20, 0)), lambda t: 'crystal'),
        ('gnarled trunk', 'organic', O.gnarled_trunk(), lambda t: 'bark'),
        ('canopy', 'organic', O.faceted_canopy_cluster(), lambda t: 'foliage' if t == 'leaf' else 'foliage_under'),
    ]
    out = []
    for name, kind, shape, keyf in cases:
        V, F, T, P = shape.arrays()
        keys = [keyf(t) for t in T]
        rec = {k: recipe(k) for k in set(keys)}
        res = op.paint_faces(V, F, keys, rec, parts=T, groups=P, rays=8)
        col = (res['h'] << 10) | (res['s'] << 7) | res['l']
        # paint_objects (Blender) gives a polygon the colour of its FIRST triangle; paint_faces' seam break darkens
        # single triangles, so resolve per polygon exactly as the Blender path does
        first = {}
        for i, g in enumerate(P):
            first.setdefault(g, i)
        col = col[[first[g] for g in P]]
        p = S.paint(V, F, col, np.full(len(F), -1), np.zeros(len(F), int))
        # lit with the kind's definition light; crystals flat (render type 1), everything else smooth
        Vc = V.copy(); Vc[:, 1] *= -1; Fc = F[:, ::-1]
        rt = np.array([1 if k == 'crystal' else 0 for k in keys])
        _, _, area = __import__('craftgeo').face_frame(V, F)
        li = S.lit(Vc, Fc, rt, col, area, LOC[kind]['ambient'], LOC[kind]['contrast'])
        b = bands[kind]
        row = dict(name=name, kind=kind, faces=len(F), span=p['main_family']['span'], tones=p['main_family']['tones'],
                   flat_change=p['flat_change_share'], lit_p50=li['lit_L_p50'], lit_span=li['lit_span'],
                   r2_light=li['r2_light'],
                   band=dict(span=[b['paint.main_family.span']['min'], b['paint.main_family.span']['max']],
                             tones=[b['paint.main_family.tones']['min'], b['paint.main_family.tones']['max']],
                             flat_change=[b['paint.flat_change_share']['min'], b['paint.flat_change_share']['max']],
                             lit_p50=[b['light.lit_L_p50']['min'], b['light.lit_L_p50']['max']],
                             lit_span=[b['light.lit_span']['min'], b['light.lit_span']['max']]))
        inside = {k: row['band'][k][0] <= row[{'flat_change': 'flat_change', 'lit_p50': 'lit_p50'}.get(k, k)] <= row['band'][k][1]
                  for k in row['band']}
        row['inside'] = inside
        out.append(row)
        print(f"{name:16s} {kind:8s} faces {len(F):4d} ramp {row['span']:5.1f}/{row['tones']} flat-change {row['flat_change']:.3f} "
              f"lit p50 {row['lit_p50']:5.1f} span {row['lit_span']:5.1f} light r2 {row['r2_light']:.2f}  "
              f"outside band: {[k for k, v in inside.items() if not v] or 'none'}")
    (HERE / 'data/env_recipes_test.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    _selftest()
