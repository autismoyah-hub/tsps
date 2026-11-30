"""Proof #1 (Blender half): repaint the FROZEN Quiver v3 Stage 2 geometry with osrs_paint, zero geometry edits.

    blender -b --factory-startup --python-exit-code 1 --python proof_quiver.py

Opens builds/hd-original-meridian-quiver-v3/meridian-quiver-stage2.blend READ-ONLY (never saved back), and writes
into studies/tools-blender-craft/out/quiver/:
    quiver-facet.blend                      bare facet-painted HSL (both collections)
    worn-facet.bin, ground-facet.bin        variant (a) bare HSL
    worn-facet-tex.bin, ground-facet-tex.bin  variant (b) + selective texture 32 on exposed flat leather panels only
    paint-report.json                       osrs_paint diagnostics per variant and form
Worn exports use the Stage 3 settings exactly (--priority 3 --labels 8,4); ground --priority 3.

Material TAGS (which part is leather / steel / brass) are the Stage 3 author's part map (paint_stage3.surface), so
the design is unchanged; what changes is every face's tone, hue/sat step and where texture is allowed.
"""
import json
import runpy
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
Q = TF / 'builds/hd-original-meridian-quiver-v3'
OUT = HERE / 'out/quiver'
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(TF / 'tools')]
import osrs_paint as op

# ---- the Stage 3 part map, as material keys (values of paint_stage3.surface in comments)
def tag(ob, index):
    form, part = ob.name.split(' ', 1)
    dropped = form == 'Dropped'
    if part.startswith('housing'):
        start = [0, 1, 5, 6.5, 22, 36, 37.5, 43, 44.5, 60, 73, 74.5, 80, 81, 82]
        if dropped:
            start = [t for t in start if t not in (22, 60)]
        station, face = divmod(index, 16)
        side = face // 2
        if station >= len(start):
            return ('steel_dark', 'cap') if face < 8 else ('leather', 'cap')      # steel 32 / leather 10
        t = start[station]
        band = 'collar%d' % (0 if t < 20 else 1 if t < 60 else 2)
        if t in (1, 37.5, 74.5):
            return ('steel', band)                      # steel 37 + tile 11
        if t in (0, 36, 73, 80):
            return ('steel_lip', band)                  # polished steel 77
        if t in (5, 43, 81):
            return ('steel', band)                      # steel 53
        if t == 82:
            return ('leather', 'cap')
        if side in (2, 6):
            return ('steel_dark', 'rail')               # steel 32 + tile 11 reinforcement rails
        return ('leather', 'case')                      # leather 13-20 + tile 95
    if part.startswith('lozenge'):
        tier, face = divmod(index, 8)
        return [('steel_dark', 'bezel'), ('steel_lip', 'bezel'), ('steel_dark', 'bezel')][tier] if tier < 3 \
            else ('gold', 'lozenge')
    if part.startswith('chevron'):
        return 'gold'
    if part.startswith('swept'):
        return 'steel' if dropped and index < 8 else 'gold'
    if part.startswith('bolt'):
        return 'shaft'
    if 'cushion' in part or 'saddle' in part:
        return 'steel_dark'
    if 'backing' in part:
        return 'leather'
    if 'leather' in part or 'strap' in part or 'loop' in part:
        return 'leather'
    raise ValueError(ob.name)


def recipes(texture=None):
    """Hue families kept from Stage 3 (leather 4, steel 40, brass 6). Values from PAINT-STUDY.md: main material
    mid-value with a wide ramp (Dizana's leather 2.3.29, p10..p90 20-47), metals neutral s0 (every real metal measured:
    Torva, Justiciar, Ava's, Sol; s1 hue 40 rendered lavender on the first proof), accent saturated but not near-white
    (Dizana's gold 6.7.48, p10..p90 33-74), and the dark shafts the only sub-15 mass."""
    return {
        'leather':    op.recipe('leather', base=(4, 2, 24), spread=20, texture=texture),
        'shaft':      op.recipe('leather', base=(4, 1, 13), spread=6, tones=3),
        'steel':      op.recipe('metal', base=(40, 0, 42), spread=26),
        'steel_lip':  op.recipe('metal', base=(40, 0, 58), spread=20, tones=6),
        'steel_dark': op.recipe('metal', base=(40, 0, 30), spread=16, tones=6),
        'gold':       op.recipe('accent', base=(6, 6, 52), spread=30),
    }


def export(collection, target, worn):
    sys.argv = ['blender', '--', str(target), '--collection', collection, '--priority', '3']
    if worn:
        sys.argv += ['--labels', '8,4']
    runpy.run_path(str(TF / 'tools/blender_export.py'), run_name='__main__')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {}
    for variant, texture in (('facet', None), ('facet-tex', 32)):
        bpy.ops.wm.open_mainfile(filepath=str(Q / 'meridian-quiver-stage2.blend'))
        for coll, form in (('Worn', 'worn'), ('Dropped', 'ground')):
            objs = list(bpy.data.collections[coll].objects)
            d = op.paint_objects(objs, tag, recipes(texture))
            report[f'{form} {variant}'] = d
            print(f'== {form} {variant}\n' + op.format_report(d), flush=True)
        for coll, form in (('Worn', 'worn'), ('Dropped', 'ground')):
            export(coll, OUT / f'{form}-{variant}.bin', coll == 'Worn')
        if variant == 'facet':
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'quiver-facet.blend'))
    (OUT / 'paint-report.json').write_text(json.dumps(report, indent=1, default=float), encoding='utf-8')


main()
