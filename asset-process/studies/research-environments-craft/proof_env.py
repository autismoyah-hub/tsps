"""proof_env.py (Blender half): two 2x2 proof pieces built ONLY from osrs_arch / osrs_organic + osrs_paint.  UNTESTED.

    blender -b --factory-startup --python-exit-code 1 --python proof_env.py              build, paint, preflight, save, export
    blender -b --factory-startup --python-exit-code 1 --python proof_env.py -- reopen    open the saved .blend in a fresh
                                                                                         process and re-export to out/reopen/

(1) Obsidian Crystal Monolith (2x2): stepped_masonry_plinth (three running-bond courses) + faceted_rock_cluster
    (shard style, obsidian basalt) sunk into its top + crystal_outcrop (purple, flat-shaded, two translucent shell
    bands at alpha 150) growing out of the rock.
(2) Varlamore Gnarled Basalt Tree (2x2): gnarled_trunk (twisted lobed trunk, four roots, three branches) +
    faceted_canopy_cluster (three stepped tiers of jagged umbrella tufts) + faceted_rock_cluster (boulder style) at
    its foot.
Writes out/: env-proof.blend, monolith.bin, tree.bin, build.json (paint reports, preflight rows, primitive stats).
Blender 5.2.2 LTS.
"""
import json
import runpy
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
OUT = HERE / 'out'
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(TF / 'studies/tools-blender-craft'), str(TF / 'tools')]
import envprims as EP
import osrs_mesh as om
import osrs_paint as op
import blender_preflight as bp
import osrs_arch as A
import osrs_organic as O
import env_recipes as ER

CRYSTAL_TAGS = ('crystal', 'crystal_root', 'crystal_shell')


def monolith():
    plinth = A.stepped_masonry_plinth(width=232, depth=232, courses=((26, 0), (22, 14), (18, 14)), chamfer=3,
                                      blocks=3, mortar=2, protrude=2, seed=7)
    top = max(v[1] for v in plinth.v)
    rock = O.faceted_rock_cluster(footprint=(170, 170), height=165, rocks=4, points=9, style='shard', seed=4,
                                  main_share=0.70).moved(0, top - 6, 0)
    crystals = O.crystal_outcrop(base=(0.0, top + 104, 0.0), count=6, height=200, radius=13, spread=0.6, sides=6,
                                 seed=21, shell=True, shell_gap=3, sink=26)
    return [('plinth', plinth), ('rock', rock), ('crystals', crystals)]


def tree():
    trunk = O.gnarled_trunk(height=364, base_radius=22, top_radius=11, ring=8, stations=8, twist=1.8, lobes=3,
                            lobe_depth=0.18, lean=(18, -10), wiggle=8, flare=0.75, roots=4, root_len=74, root_radius=9,
                            branches=3, branch_len=72, branch_radius=7, seed=31)
    cx, cy, cz = trunk.tips[-1]
    canopy = O.faceted_canopy_cluster(centre=(cx, cy - 24, cz), radius=108, height=180, tiers=3, tufts=2, lobes=5,
                                      droop=0.38, seed=51)
    rocks = O.faceted_rock_cluster(footprint=(236, 236), height=48, rocks=4, points=9, style='boulder', seed=12,
                                   main_share=0.34, centre=(58, -46))
    return [('trunk', trunk), ('canopy', canopy), ('rocks', rocks)]


KEYMAP = {
    'plinth': lambda t: 'mortar' if t == 'mortar' else 'stone',
    'rock': lambda t: 'basalt',
    'crystals': lambda t: 'crystal_shell' if t == 'crystal_shell' else 'crystal',
    'trunk': lambda t: 'bark',
    'canopy': lambda t: 'foliage' if t == 'leaf' else 'foliage_under',
    'rocks': lambda t: 'basalt',
}
RECIPES = dict(ER.recipes('stone', 'mortar', 'basalt', 'crystal', 'crystal_shell', 'bark', 'foliage', 'foliage_under'))
RECIPES['basalt_dark'] = ER.recipe('basalt', base=(44, 2, 14))      # obsidian: darker, bluer than the tree's basalt
LOC = {'monolith': ER.LOC['arch'], 'tree': ER.LOC['organic']}


def build_asset(name, parts, coll, record):
    objs = []
    stats = {}
    for pname, shape in parts:
        stats[pname] = EP.validate(shape)
        tags = sorted(set(shape.tag))
        smooth = tuple(t for t in tags if t not in CRYSTAL_TAGS)       # welded Gouraud except crystals (study 3.1)
        ob = om.to_blender(shape, f'{name} {pname}', coll, smooth_tags=smooth, tag_list=tags)
        if pname == 'crystals':
            A.set_tag_alpha(ob, {'crystal_shell': 150})
        objs.append(ob)
    keymap = dict(KEYMAP)
    if name == 'monolith':
        keymap['rock'] = lambda t: 'basalt_dark'

    def tagger(ob, pi):
        pname = ob.name.split(' ', 1)[1]
        t = om.part_tag(ob, pi)
        return (keymap[pname](t), f'{pname}:{t}')
    rep = op.paint_objects(objs, tagger, RECIPES)
    print(f'== paint {name}\n' + op.format_report(rep), flush=True)
    rows = bp.preflight(objs, mode='scenery', title=name)
    record[name] = dict(primitives=stats, paint=rep, preflight=rows, loc=LOC[name],
                        faces=sum(len(o.data.polygons) for o in objs))
    return objs


def export(coll, path):
    sys.argv = ['blender', '--', str(path), '--collection', coll]
    runpy.run_path(str(TF / 'tools/blender_export.py'), run_name='__main__')


def write_loc(name):
    l = LOC[name]
    (OUT / f'{name}.loc').write_text('\n'.join(['#shape=10', f'# {name}: proof_env.py (research-environments-craft), UNTESTED',
                                                f'name={name}', f'model={name}.bin', 'size=2,2',
                                                f"ambient={l['ambient']}", f"contrast={l['contrast']}"]) + '\n',
                                     encoding='utf-8')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    record = dict(blender=bpy.app.version_string)
    for name, parts in (('monolith', monolith()), ('tree', tree())):
        coll = bpy.data.collections.new(name.capitalize())
        bpy.context.scene.collection.children.link(coll)
        build_asset(name, parts, coll, record)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'env-proof.blend'))
    for name in ('monolith', 'tree'):
        export(name.capitalize(), OUT / f'{name}.bin')
        write_loc(name)
    (OUT / 'build.json').write_text(json.dumps(record, indent=1, default=float), encoding='utf-8')


def reopen():
    """In a FRESH Blender process: open the saved .blend and export both collections again (no rebuild)."""
    bpy.ops.wm.open_mainfile(filepath=str(OUT / 'env-proof.blend'))
    (OUT / 'reopen').mkdir(exist_ok=True)
    for name in ('monolith', 'tree'):
        export(name.capitalize(), OUT / 'reopen' / f'{name}.bin')


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    reopen() if 'reopen' in args else main()
