"""proof_helm.py: Eclipse Warhelm - LAYERED RESEARCH PROOF v2.  UNTESTED research proof, never an accepted asset.

Blender 5.2, headless:  blender -b --factory-startup --python-exit-code 1 -P proof_helm.py -- OUTDIR
Writes OUTDIR/proof-helm-v2.blend, proof-worn.bin (labelled, head+hair+jaw), proof-ground.bin, proof-checks.json.

Built ONLY from armour_kit.py builders, on the structural findings of ARMOUR-ANATOMY-V2.md:
  A1 bucket, not egg: near-vertical chamfered-box wall 171..195 at full width (26 u) and full depth, a chamfered lid
     (real Torva/Justiciar/Masori keep 86-100 % of their depth at y 194; the Warhelm kept 63 %);
  A2 jaw line straight / flared, never pinched (width y170 / y182: Torva 1.13, Masori 1.07, Warhelm 0.75);
  A3 face design = separate raised plates: light-steel cheek frame (3 u proud), gold brow plate (3.5 u proud) whose
     lower wall overhangs the eye slit, flush-ish black T (1 u proud: 2-2.5 u below the frame tops);
  A4 crest & horns planted: central profile fin buried in the brow/lid, hexagon-section horns rooted in a gold boss
     plate on the temple wall (root 7 x 4.5 u broadside/deep), 4 u buried;
  A5 few flat tones per part (Torva 10 colours, Justiciar 9; the Warhelm had 25): one tone per plate top, one darker
     tone for its walls.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, math, pathlib, runpy, subprocess
import bpy

HERE = pathlib.Path(_AP.fix('<ROOT>/studies/research-r3-armour-anatomy'))
sys.path[:0] = [str(HERE), _AP.fix(r'<ROOT>\tools')]
import armour_kit as K
import blender_kit as kit

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = pathlib.Path(argv[0])
OUT.mkdir(parents=True, exist_ok=True)
PY = _AP.fix(r'<PYTHON>')

P = 6
SHELL = (0, 0, 20, False, P)
SHELL_LID = (0, 0, 27, False, P)
SHELL_UNDER = (0, 0, 12, False, P)
GUARD = (0, 0, 30, False, P)
GUARD_W = (0, 0, 20, False, P)
FRAME = (0, 0, 66, False, P)
FRAME_W = (0, 0, 44, False, P)
GOLD = (6, 3, 64, False, P)
GOLD_W = (6, 4, 42, False, P)
VOID = (0, 0, 0, False, P)
GLOW = (5, 7, 66, False, P)
HORN = (0, 0, 36, False, P)
HORN_E = (0, 0, 52, False, P)

kit.reset()
parts = {}

# ---------------------------------------------------------------- A1/A2: prismatic shell (bucket) + lid
rings = [   # v3: the shell sits AT or inside the (hidden) bare head; the plates make the outer surface (fit envelope)
    K.octa_ring(165.0, 8.0, -15.5, 5.5, 3.0, 3.5),
    K.octa_ring(171.0, 8.5, -18.0, 6.0, 3.0, 3.5, keel_f=0.5),
    K.octa_ring(180.0, 10.5, -18.5, 6.5, 3.0, 3.5, keel_f=0.5),
    K.octa_ring(189.0, 10.0, -17.5, 6.5, 3.0, 3.5, keel_f=0.5),
    K.octa_ring(195.0, 9.5, -16.5, 6.0, 3.0, 3.5, keel_f=0.5),
    K.octa_ring(197.5, 7.0, -12.0, 4.0, 2.5, 3.0),
]
shell = K.Part('shell', SHELL)
ids = K.loft(shell, rings, cols=[SHELL, SHELL, SHELL, SHELL, SHELL_LID])
K.cap(shell, ids[-1], (0, 199.5, -4.5), SHELL_LID)       # low pyramid lid, not a flat can top
shell.orient_from((0, 182, -6))
parts['shell'] = shell

# collar lip (A2): flared, bevelled, gold
collar = K.Part('collar', GOLD)
K.flange(collar, rings[0], out=2.5, drop=1.0, thick=2.0, col=GOLD, col_under=GOLD_W)
parts['collar'] = collar

bvh = K.bvh_of([shell])

# ---------------------------------------------------------------- A3: layered face plates
# layer 1 (lowest): the black T, an inlay 1 u off the shell
void = K.Part('void', VOID)
T = [(-3.1, 165.5), (3.1, 165.5), (3.1, 179.3), (8.6, 179.3), (9.4, 184.8), (-9.4, 184.8), (-8.6, 179.3), (-3.1, 179.3)]
K.conform_plate(void, bvh, T, 'front', thick=0.5, bevel=0.0, lift=0.5, col_top=VOID, step=40, walls=False)
parts['void'] = void

eyes = K.Part('eyes', GLOW)
EYE = [(4.2, 181.0), (7.4, 181.0), (8.0, 183.0), (4.6, 183.0)]
K.conform_plate(eyes, bvh, EYE, 'front', thick=1.0, bevel=0.0, lift=0.5, col_top=GLOW, step=40, walls=False)
K.mirror(eyes)
parts['eyes'] = eyes

# layer 2: ONE continuous light-steel frame round the T (a psi/U polygon, the stem open at the chin) - Torva's rule
frame = K.Part('frame', FRAME)
# built from convex bars of ONE tone that overlap, so it reads as one ring (a single concave polygon mis-tessellated)
FRAME_BARS = [
    [(-10.2, 184.5), (10.2, 184.5), (10.2, 188.5), (5.0, 190.5), (0.0, 192.0), (-5.0, 190.5), (-10.2, 188.5)],   # brow bar
    [(2.9, 165.5), (9.0, 165.0), (10.2, 170.0), (10.2, 179.5), (2.9, 179.5)],                                    # cheek bar
    [(8.4, 179.0), (10.2, 179.0), (10.3, 184.9), (8.6, 184.9)],                                                  # slot post
]
for k, bar in enumerate(FRAME_BARS):
    sub = K.Part('bar')
    K.conform_plate(sub, bvh, bar, 'front', thick=2.0, bevel=1.0 if k < 2 else 0.0, lift=0.0, col_top=FRAME,
                    col_wall=FRAME_W, step=40)
    if k:
        K.mirror(sub)
    frame.extend(sub)
parts['frame'] = frame

# layer 3: gold brow chevron ON the frame, its lower edge 0.5 u below the slot top -> a wall overhanging the slot
bvh2 = bvh   # v3: brow on the shell (no stacking), 3 u thick vs the frame's 2 u
brow = K.Part('brow', GOLD)
BROW = [(-8.8, 184.0), (8.8, 184.0), (9.6, 187.0), (4.0, 188.3), (0.0, 191.0), (-4.0, 188.3), (-9.6, 187.0)]
K.conform_plate(brow, bvh2, BROW, 'front', thick=2.5, bevel=1.0, lift=0.0, col_top=GOLD, col_wall=GOLD_W, step=40)
parts['brow'] = brow

# cheek guards: separate overlapping plates on the side walls
guard = K.Part('guard', GUARD)
GUARDO = [(-13.0, 166.0), (-3.0, 166.0), (-0.5, 168.0), (-1.0, 173.5), (-7.5, 177.5), (-12.5, 176.5)]
K.conform_plate(guard, bvh, GUARDO, 'left', thick=1.5, bevel=1.0, lift=0.0, col_top=GUARD, col_wall=GUARD_W, step=40)
K.mirror(guard)
parts['guard'] = guard

# ---------------------------------------------------------------- A4: crest fin + rooted horns
crest = K.Part('crest', FRAME)
# broadside to the SIDE, thick (5 u) at the root so the front view shows a tapering wedge, not a stick
K.blade(crest, [(0.0, 189.5, -18.0), (0.0, 196.5, -17.5), (0.0, 202.0, -15.5), (0.0, 206.5, -13.0)],
        widths=[10.0, 7.5, 4.0, 0.0], thicks=[5.0, 4.0, 2.4, 0.0], broad=(1, 0, 0), col=FRAME, col_edge=HORN_E)
parts['crest'] = crest

boss = K.Part('boss', GOLD)
BOSS = [(-10.5, 188.0), (-5.0, 185.5), (-1.0, 189.0), (-2.0, 194.5), (-9.0, 195.0)]
K.conform_plate(boss, bvh, BOSS, 'left', thick=2.0, bevel=1.0, lift=0.0, col_top=GOLD, col_wall=GOLD_W, step=40)
K.mirror(boss)
parts['boss'] = boss

horn = K.Part('horn', HORN)
K.blade(horn, [(9.5, 189.0, -5.0), (12.0, 194.0, -5.0), (13.6, 200.0, -4.0), (13.6, 205.5, -3.0), (12.4, 210.0, -2.0)],
        widths=[6.5, 5.5, 3.8, 2.2, 0.0], thicks=[4.2, 3.8, 2.8, 1.7, 0.0], broad=(0, 0, -1), col=HORN, col_edge=HORN_E)
K.mirror(horn)
parts['horn'] = horn

# ---------------------------------------------------------------- checks, Blender objects, exports
checks = [K.check(p, closed=(k in ('crest', 'horn'))) for k, p in parts.items()]
tris = sum(c['tris'] for c in checks)
print('TRIS', tris)
for c in checks:
    print(c)


def build(coll_name, shift=(0, 0, 0)):
    coll = bpy.data.collections.new(coll_name)
    bpy.context.scene.collection.children.link(coll)
    for k, p in parts.items():
        q = K.Part(k)
        q.verts = [(x + shift[0], y + shift[1], z + shift[2]) for x, y, z in p.verts]
        q.faces, q.cols = p.faces, p.cols
        K.to_blender(q, f'{coll_name}_{k}', coll)
    return coll


build('Worn')
g = build('Dropped', (0, -164, 8))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'proof-helm-v2.blend'))
for coll, stem in (('Worn', 'proof-worn'), ('Dropped', 'proof-ground')):
    out = OUT / f'{stem}.bin'
    sys.argv = ['blender', '--', str(out), '--collection', coll, '--priority', '6']
    runpy.run_path(_AP.fix(r'<ROOT>\tools\blender_export.py'), run_name='__main__')
    if coll == 'Worn':
        subprocess.run([PY, '-I', '-B', _AP.fix(r'<ROOT>\tools\label_armour.py'), str(out), 'head', str(out),
                        '--template', '26382', '--quiet'], check=True)
(OUT / 'proof-checks.json').write_text(json.dumps(dict(tris=tris, parts=checks, blender=bpy.app.version_string), indent=1))
