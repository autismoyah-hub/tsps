"""Proof #2 (venv half): verify and render the osrs_mesh composite.

    P proof_mesh_board.py            (after proof_mesh.py in Blender)

Runs tools/gate.py original-object on the ground item, research-clean/cleancheck.py and research-gap/gapcheck.py (via
a def JSON kept in out/mesh/, so nothing is written into the research folders), blender_preflight on the exported
binaries, and renders render/tools-blender-craft-proof/mesh-primitives-proof.png with the client's ground renderer:
real Justiciar chestguard 22327 | ours | real Torva platebody 26384 (ground items), the grey paint control, and the
upright build in four quarter turns. Writes out/mesh/verify.json.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
OUT = HERE / 'out/mesh'
RENDER = TF / 'render/tools-blender-craft-proof'
PY = _AP.fix(r'<PYTHON>')
sys.dont_write_bytecode = True
sys.path[:0] = [str(TF / 'tools')]
sys.path.append(str(TF / 'studies/research-jagex-craft'))
import osrscache as OC
from author import native_codec
import equip_board as E


def run(args):
    r = subprocess.run([PY, '-I', '-B', *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


CACHES = [TF / 'studies/research-gap/data/merged', TF / 'studies/research-paint/data/merged']


def _snapshot():
    return {f for d in CACHES if d.exists() for f in d.rglob('*') if f.is_file()}


def checks(rec):
    # cleancheck / gapcheck cache merged models under research-*/data/merged: remove every file this run adds there,
    # so the research folders are left exactly as found
    before = _snapshot()
    try:
        _checks(rec)
    finally:
        added = sorted(_snapshot() - before)
        for f in added:
            f.unlink()
        rec['research_cache_files_removed'] = [str(f) for f in added]
        print('removed research cache files written by the gates:', len(added))


def _checks(rec):
    code, txt = run([TF / 'tools/gate.py', 'original-object', OUT / 'ground.bin', '--faces', '300,900',
                     '--size', '50,80,15,35,40,70'])
    (OUT / 'gate-ground.txt').write_text(txt, encoding='utf-8')
    rec['gate'] = [l for l in txt.splitlines() if l.startswith('VERDICT')][-1:] or [txt[-300:]]
    for name in ('ground', 'upright'):
        d = OUT / f'def-{name}.json'
        d.write_text(json.dumps({'name': f'Keystone pauldron {name}', 'models': [str(OUT / f'{name}.bin')],
                                 'scale': [128, 128]}))
        code, txt = run([TF / 'studies/research-clean/cleancheck.py', f'def:{d}'])
        (OUT / f'cleancheck-{name}.txt').write_text(txt, encoding='utf-8'); rec[f'cleancheck {name}'] = dict(exit=code)
        code, txt = run([TF / 'studies/research-gap/gapcheck.py', str(d)])
        (OUT / f'gapcheck-{name}.txt').write_text(txt, encoding='utf-8'); rec[f'gapcheck {name}'] = dict(exit=code)
        mode = 'ground' if name == 'ground' else 'scenery'
        code, txt = run([HERE / 'blender_preflight.py', OUT / f'{name}.bin', '--mode', mode,
                         '--json', OUT / f'preflight-{name}.json'])
        (OUT / f'preflight-{name}.txt').write_text(txt, encoding='utf-8'); rec[f'preflight {name}'] = dict(exit=code)
    print(json.dumps(rec, indent=1))


def turned(path, j, tmp):
    m = OC.decode_model(path.read_bytes())
    v = m['vertices']
    for _ in range(j):
        v = [(z, y, -x) for x, y, z in v]
    p = tmp / f'turn{j}-{path.stem}.bin'
    p.write_bytes(native_codec.model(dict(vertices=v, faces=m['faces'], colors=m['colors'], priority=4,
                                          render_types=m['render_types'])))
    return p


def board(rec):
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        tmp = Path(tmp)
        dfile = tmp / 'ours.def'; dfile.write_bytes(E.itemcodec.encode(dict(model=1000100)))
        spec = lambda p: f'def:{dfile}+model:{p.resolve()}'
        cols = [('Justiciar chestguard 22327 (real)', 'item:22327'), ('OURS painted ground drop', spec(OUT / 'ground.bin')),
                ('OURS grey control', spec(OUT / 'grey-ground.bin')), ('Torva platebody 26384 (real)', 'item:26384')]
        hi, nat = [], []
        for _, sp in cols:
            im, _ = E.ground(['item:7535', sp, 'item:22109'], tmp, 990)
            hi.append(im.crop(((im.width - 300) // 2, 0, (im.width + 300) // 2, im.height)))
            im, _ = E.ground(['item:7535', sp, 'item:22109'], tmp, 495)
            c = im.crop(((im.width - 150) // 2, 30, (im.width + 150) // 2, im.height - 30))
            nat.append(c.resize((c.width * 2, c.height * 2), Image.Resampling.NEAREST))
        ups, gtr = [], []
        for j in range(4):
            im, _ = E.ground(['item:7535', spec(turned(OUT / 'upright.bin', j, tmp)), 'item:22109'], tmp, 990)
            ups.append(im.crop(((im.width - 300) // 2, 0, (im.width + 300) // 2, im.height)))
            im, _ = E.ground(['item:7535', spec(turned(OUT / 'ground.bin', j, tmp)), 'item:22109'], tmp, 990)
            gtr.append(im.crop(((im.width - 300) // 2, 0, (im.width + 300) // 2, im.height)))
    W = 1420
    page = Image.new('RGB', (W, 2400), (24, 25, 28))
    d = ImageDraw.Draw(page)
    d.text((20, 12), 'osrs_mesh composite · "[quoted words withheld]" · primitives + osrs_paint (UNTESTED, for the owner to judge)',
           font=E.font(26, True), fill='white')
    d.text((20, 50), 'beveled_plate (curve 9, keel 2.5, taper .22) with an amber recessed_socket cut into it · carved_chitin_segment '
           'lames · faceted_blade fin (edge bevel) · slumped_ground_drop. Client ground renderer (live_ground).',
           font=E.font(15), fill=(200, 205, 210))
    y = 84
    for title, heads, rows in (
            ('D · ground item beside two real chest pieces', [c for c, _ in cols],
             [('high-res 2× lens', hi), ('native 1× ×2 nearest', nat)]),
            ('T · quarter turns (each re-encoded with a quarter turn, same faces)', ['0°', '90°', '180°', '270°'],
             [('ground drop', gtr), ('upright build', ups)])):
        d.text((20, y), title, font=E.font(20, True), fill='white'); y += 32
        _, y, _ = E.grid(page, d, 20, y, rows, heads, label_w=150, gap=16)
        y += 16
    page = page.crop((0, 0, W, y))
    RENDER.mkdir(parents=True, exist_ok=True)
    out = RENDER / 'mesh-primitives-proof.png'
    page.save(out)
    rec['board'] = dict(file=str(out), size=list(page.size))
    print('BOARD', out, page.size)


if __name__ == '__main__':
    rec = {}
    for step in sys.argv[1:] or ['checks', 'board']:
        globals()[step](rec)
    old = json.loads((OUT / 'verify.json').read_text()) if (OUT / 'verify.json').exists() else {}
    old.update(rec)
    (OUT / 'verify.json').write_text(json.dumps(old, indent=1), encoding='utf-8')
