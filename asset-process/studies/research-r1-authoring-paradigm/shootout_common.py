"""Shared finish for the Part B shootout (inside Blender 5.2). Every paradigm hands over ONE object in game units
(Blender X = x, Y = game z (front -Y), Z = height) whose material slots are named tag_<tag>. finish() then does
exactly the same thing for every paradigm, so only the geometry differs:
  paint   tools-blender-craft/osrs_paint.paint_faces with the Warhelm Stage 3 recipes (same keys, same numbers;
          the Stage 3 hand tweaks by coordinate - horn tips, cheek bevel, diamond 2-tone - are NOT applied:
          they were tuned to that mesh; the baseline keeps them, an advantage to the baseline)
  prio    frame/diamond 7, void/eye 5, everything else 6 (as the Warhelm Stage 2 build)
  export  tools/blender_export.py --priority 6, then tools/label_armour.py head --template 26382 (as Stage 3)
STATUS: UNTESTED."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, runpy, subprocess, pathlib
import bpy, bmesh
import numpy as np
TF = pathlib.Path(_AP.fix(r'<ROOT>'))
HERE = TF / 'studies/research-r1-authoring-paradigm'
sys.path[:0] = [str(HERE), str(TF / 'studies/tools-blender-craft'), str(TF / 'studies/research-armour-craft'), str(TF / 'tools')]
sys.dont_write_bytecode = True
import osrs_paint as paint
from armour_recipes import ARMOUR_RECIPES as AR
import blender_kit as kit
PY = _AP.fix('<PYTHON>')

RECIPES = {
    "steel": dict(AR["helm_dark_steel"], base=(0, 0, 37), spread=27, tones=5, smooth=3, w_open=0.27),
    "rim": dict(AR["gold_trim"], base=(8, 5, 51), spread=26),
    "frame": dict(AR["visor_frame"], base=(7, 5, 64), spread=23, tones=4),
    "diamond": dict(AR["gold_trim"], base=(7, 6, 68), spread=16, hue_shadow=0),
    "void": AR["void"], "eye": dict(AR["eye_glow"], base=(5, 7, 74)),
}
KEY = {'shell': 'steel', 'horn': 'steel', 'cheek': 'steel', 'brow': 'steel', 'neck': 'steel', 'steel': 'steel',
       'rim': 'rim', 'frame': 'frame', 'flange': 'frame', 'diamond': 'diamond', 'void': 'void', 'eye': 'eye'}
PRIO = {'frame': 7, 'flange': 7, 'diamond': 7, 'void': 5, 'eye': 5}
GREY = {'void': (0.03, 0.03, 0.03), 'eye': (1.0, 0.55, 0.1), 'frame': (0.85, 0.65, 0.25), 'flange': (0.85, 0.65, 0.25),
        'diamond': (0.95, 0.75, 0.3), 'rim': (0.7, 0.5, 0.2)}


def tag_material(tag):
    m = bpy.data.materials.get('tag_' + tag) or bpy.data.materials.new('tag_' + tag)
    m.diffuse_color = (*GREY.get(tag, (0.55, 0.56, 0.58)), 1)
    return m


def poly_tags(ob):
    return [ob.material_slots[p.material_index].material.name[4:] for p in ob.data.polygons]


def triangulate(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(ob.data); bm.free()


def finish(ob, stem, outdir):
    """Paint + export + label. Returns path of the labelled worn .bin."""
    outdir = pathlib.Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    triangulate(ob)
    tags = poly_tags(ob)
    coll = bpy.data.collections.new('Export_' + stem); bpy.context.scene.collection.children.link(coll)
    ex = ob.copy(); ex.data = ob.data.copy(); ex.name = stem
    ex.data.transform(__import__('mathutils').Matrix.Scale(1 / 128, 4)); ex.matrix_world.identity()
    for c in list(ex.users_collection): c.objects.unlink(ex)
    coll.objects.link(ex)
    ex.data.materials.clear()
    V, F, src = paint.mesh_arrays([ex])
    keys = [KEY[tags[pi]] for _, pi in src]
    res = paint.paint_faces(V, F, keys, RECIPES, parts=[tags[pi] for _, pi in src])
    slots = {}
    me = ex.data
    for i, (_, pi) in enumerate(src):
        h, s, l = (int(res[k][i]) for k in ('h', 's', 'l'))
        m = kit.mat(h, s, l, prio=PRIO.get(tags[pi], 6))
        if m.name not in slots:
            slots[m.name] = len(me.materials); me.materials.append(m)
        me.polygons[pi].material_index = slots[m.name]
        me.polygons[pi].use_smooth = True
    me.update()
    for o in bpy.context.scene.objects:
        o.hide_render = o.users_collection[0] is not coll if o.users_collection else True
    out = outdir / f'{stem}-worn.bin'
    argv = sys.argv
    sys.argv = ['blender', '--', str(out), '--collection', coll.name, '--priority', '6']
    try:
        runpy.run_path(str(TF / 'tools/blender_export.py'), run_name='__main__')
    finally:
        sys.argv = argv
    lab = outdir / f'{stem}-worn-labelled.bin'
    subprocess.run([PY, '-I', '-B', str(TF / 'tools/label_armour.py'), str(out), 'head', str(lab), '--template', '26382', '--quiet'], check=True)
    for o in bpy.context.scene.objects: o.hide_render = False
    (outdir / f'{stem}-tags.json').write_text(json.dumps(tags))
    return lab
