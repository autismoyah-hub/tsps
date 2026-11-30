"""Proof #2 (Blender half): a small composite asset built only from osrs_mesh primitives, painted by osrs_paint.

    blender -b --factory-startup --python-exit-code 1 --python proof_mesh.py

"Keystone pauldron": a curved keeled plate with an amber keystone cut into it (beveled_plate + socket), three
overlapping lames across its crown (carved_chitin_segment), a bevelled blade fin (faceted_blade), and the dropped
version made by slumped_ground_drop. Writes out/mesh/: pauldron.blend, upright.bin (standing, for construction
review), ground.bin (the ground item), grey-ground.bin (paint control), preflight.json, paint-report.json.
"""
import json
import runpy
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
OUT = HERE / 'out/mesh'
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(TF / 'tools')]
import osrs_mesh as om
import osrs_paint as op
import blender_preflight as bp


def parts():
    plate = om.beveled_plate(46, 40, 5, sides=16, rings=2, taper=0.22, curve=9, keel=2.5, bevel=2.0, corner=3.2,
                             socket=dict(radius=5.5, depth=2.5, collar=2.5, collar_height=1.6, gem=True, brow=1.2))
    lames = om.carved_chitin_segment(42, 15, 7, plates=3, crest=1.8, seam_depth=0.18).moved(-21, 15, 1.5, rot_y_deg=90)
    fin = om.faceted_blade(24, 10, 4, bevel=1.1, base=0.6).moved(0, 19, 3.5, rot_x_deg=-14)
    return [('plate', plate), ('lames', lames), ('fin', fin)]


ORIGINS = ['plate', 'lames', 'fin']
SMOOTH = ('gem',)          # the cabochon reads round; every other part is a crisp facet


RECIPES = {
    'steel':  op.recipe('metal', base=(0, 0, 38), spread=28),
    'blade':  op.recipe('metal', base=(0, 0, 50), spread=26, tones=7),
    'edge':   op.recipe('metal', base=(0, 0, 70), spread=14, tones=4),
    'lame':   op.recipe('metal', base=(0, 0, 28), spread=18, tones=6),
    'seam':   op.recipe('metal', base=(0, 0, 13), spread=6, tones=3),
    'collar': op.recipe('accent', base=(6, 6, 46), spread=26),
    'socket': op.recipe('metal', base=(0, 0, 14), spread=6, tones=3),
    'gem':    op.recipe('accent', base=(5, 7, 60), spread=30, w_up=0.2, w_ridge=0.3),   # amber
}
MAP = {'plate': 'steel', 'bevel': 'steel', 'edge': 'steel', 'back': 'steel', 'collar': 'collar', 'socket': 'socket',
       'gem': 'gem', 'crest': 'lame', 'seam': 'seam', 'cap': 'lame', 'blade': 'blade', 'base': 'blade'}


def tagger(ob, pi):
    t = om.part_tag(ob, pi)
    origin = ORIGINS[ob.data.attributes['origin'].data[pi].value]
    return (MAP[t] if not (t == 'edge' and origin == 'fin') else 'edge', origin)


def origin_of(ob, pi):
    return ORIGINS[ob.data.attributes['origin'].data[pi].value] + ':' + om.part_tag(ob, pi)


def assemble(shapes, name, coll, tags):
    obs = [om.to_blender(sh, f'{name} {o}', coll, smooth_tags=SMOOTH, tag_list=tags, origin=ORIGINS.index(o))
           for o, sh in shapes]
    return om.fuse(obs, name)


def main():
    import numpy as np
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    shapes = parts()
    tags = sorted({t for _, sh in shapes for t in sh.tag})
    report = {}
    cols = {}
    for c in ('Upright', 'Ground', 'GroundGrey'):
        cols[c] = bpy.data.collections.new(c); bpy.context.scene.collection.children.link(cols[c])
    # upright: stand the assembly on the floor
    floor = min(min(v[1] for v in sh.v) for _, sh in shapes)
    up = [(o, sh.moved(0, -floor, 0)) for o, sh in shapes]
    # ground: ONE slumped-drop transform computed on the whole assembly, applied to every part
    whole = om.Shape()
    for _, sh in up:
        whole.merge(sh)
    Vt, Ft, _, _ = whole.arrays()
    # a chest-like plate lies FACE UP and level (Justiciar 22327 / Torva 26384 ground: tilt 0, flat-top 0.15-0.22,
    # JAGEX-CRAFT.md 2.2), so small rolls only and the chest-armour up_share band instead of the back-piece one
    Vg, info = om.slumped_ground_drop(Vt, Ft, rolls=(3, 6, 9, 12), up_max=0.22)
    report['ground_drop'] = info
    print('GROUND DROP', info, flush=True)
    lookup = {tuple(round(x, 2) for x in p): tuple(map(float, q)) for p, q in zip(whole.v, Vg)}
    ground = []
    for o, sh in up:
        g = om.Shape(); g.v = [lookup[tuple(round(x, 2) for x in p)] for p in sh.v]; g.f = list(sh.f); g.tag = list(sh.tag)
        ground.append((o, g))
    ob_up = assemble(up, 'Pauldron upright', cols['Upright'], tags)
    ob_gr = assemble(ground, 'Pauldron ground', cols['Ground'], tags)
    ob_gg = assemble(ground, 'Pauldron ground grey', cols['GroundGrey'], tags)
    for ob in (ob_gr, ob_gg):            # the boolean can leave the floor a hair off 0: re-seat on the floor
        zmin = min((ob.matrix_world @ v.co).z for v in ob.data.vertices)
        ob.location.z -= zmin
    for ob, key in ((ob_up, 'upright'), (ob_gr, 'ground')):
        d = op.paint_objects([ob], tagger, RECIPES)
        report['paint ' + key] = d
        print('== paint', key, '\n' + op.format_report(d), flush=True)
    report['preflight'] = {}
    for ob, mode in ((ob_up, 'scenery'), (ob_gr, 'ground'), (ob_gg, 'ground')):
        report['preflight'][ob.name] = bp.preflight(ob, mode=mode, tag=origin_of)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'pauldron.blend'))
    for coll, name in (('Upright', 'upright'), ('Ground', 'ground'), ('GroundGrey', 'grey-ground')):
        sys.argv = ['blender', '--', str(OUT / f'{name}.bin'), '--collection', coll]
        runpy.run_path(str(TF / 'tools/blender_export.py'), run_name='__main__')
    (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=float), encoding='utf-8')


main()
