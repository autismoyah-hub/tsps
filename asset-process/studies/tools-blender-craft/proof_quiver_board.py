"""Proof #1 (venv half): verify and render the same-mesh A/B for Quiver v3.

    P proof_quiver_board.py            (after proof_quiver.py in Blender)

1. geometry identity: every exported variant against the frozen Stage 2 grey binaries (vertices, faces and order,
   flat/smooth, priorities, alpha, labels);
2. tools/gate.py original-object on each ground variant with the Stage 3 bands (--faces 300,580 --size 68,76,12,26,30,60);
3. posed crossing audit (worn): 44 frames per outfit (idle 12, walk 8, run 8, slash 10, stab 6) on standard clothes and
   Meridian v5, exactly as the quiver's own audit.py does it, strict crossing pairs counted;
4. the board render/tools-blender-craft-proof/quiver-v3-paint-ab.png, client renderers only (craft_pose, live_ground):
   Dizana's quiver 28951 | Quiver v3 Stage 3 (as judged) | osrs_paint bare HSL | osrs_paint + selective texture 32.
Writes out/quiver/verify.json.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, os, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
Q = TF / 'builds/hd-original-meridian-quiver-v3'
OUT = HERE / 'out/quiver'
RENDER = TF / 'render/tools-blender-craft-proof'
PY = _AP.fix(r'<PYTHON>')
sys.dont_write_bytecode = True
sys.path[:0] = [str(TF / 'tools')]
sys.path.append(str(Q))
import osrscache as OC
import audit as QA                      # the quiver's own audit module: outfit, fit helpers (read-only use)
E = QA.equip_board
from fit import cross_edges, CACHE, EX

VARIANTS = {'Stage 3 as judged': (Q / 'male-worn-labelled.bin', Q / 'ground.bin'),
            'osrs_paint bare HSL': (OUT / 'worn-facet.bin', OUT / 'ground-facet.bin'),
            'osrs_paint + selective tex 32': (OUT / 'worn-facet-tex.bin', OUT / 'ground-facet-tex.bin')}


def identity(rec):
    keys = ('vertices', 'faces', 'render_types', 'priorities', 'alpha', 'vertex_skins', 'face_skins')
    for name, (worn, ground) in VARIANTS.items():
        for form, path, grey in (('worn', worn, Q / 'stage2-male-worn-labelled.bin'), ('ground', ground, Q / 'stage2-ground.bin')):
            a, b = OC.decode_model(path.read_bytes()), OC.decode_model(grey.read_bytes())
            diff = [k for k in keys if a[k] != b[k]]
            rec.setdefault('identity', {})[f'{name} {form}'] = dict(differs=diff, faces=len(a['faces']),
                textured_faces=sum(t >= 0 for t in a['face_textures']), colours=len(set(a['colors'])))
            print('IDENTITY', name, form, 'differs in', diff or 'nothing', flush=True)


def gate(rec):
    for name, (_, ground) in VARIANTS.items():
        if 'Stage 3' in name:
            continue
        r = subprocess.run([PY, '-I', '-B', str(TF / 'tools/gate.py'), 'original-object', str(ground),
                            '--faces', '300,580', '--size', '68,76,12,26,30,60'], capture_output=True, text=True)
        txt = r.stdout + r.stderr
        (OUT / f'gate-{ground.stem}.txt').write_text(txt, encoding='utf-8')
        verdict = [l for l in txt.splitlines() if l.startswith('VERDICT')]
        rec.setdefault('gate', {})[ground.name] = verdict[-1] if verdict else 'NO VERDICT: ' + txt[-400:]
        print('GATE', ground.name, rec['gate'][ground.name], flush=True)


def crossings(rec):
    pieces = QA.pieces
    read = lambda p: OC.decode_model(Path(p).read_bytes())
    for name, (worn, _) in VARIANTS.items():
        if 'Stage 3' in name:
            continue
        spec = 'model:' + worn.as_posix() + '@cape'
        nf = len(read(worn)['faces'])
        offsets = [0, len(read(pieces[0]['path'])['faces'])]
        counts = [0, 0]; frames = [0, 0]
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            tmp = Path(tmp)
            for seq, n in [(808, 12), (819, 8), (824, 8), (390, 10), (386, 6)]:
                args = [EX, CACHE, tmp / 'frame.bmp', f'seq={seq}', 'frames=' + ','.join(map(str, range(n))),
                        'cell=24x24', 'zoom=984', spec, QA.outfit + '+' + spec]
                r = subprocess.run([str(a) for a in args], env={**os.environ, 'PACK_FOCAL': '256', 'PACK_FIT_DIR': str(tmp)},
                                   capture_output=True, text=True, check=True)
                assert 'NOT APPLIED' not in r.stdout
                for k, offset in enumerate(offsets):
                    for f in range(n):
                        verts, faces = json.loads((tmp / f'{k}-{f}.json').read_text())
                        tri = np.array(verts)[faces]
                        a = tri[offset:offset + nf]; b = np.concatenate((tri[:offset], tri[offset + nf:]))
                        i, j = np.where(((a.max(1)[:, None] >= b.min(1)) & (a.min(1)[:, None] <= b.max(1))).all(2))
                        hits = cross_edges(a[i], b[j]) | cross_edges(b[j], a[i])
                        counts[k] += int(hits.sum()); frames[k] += 1
        rec.setdefault('crossings', {})[worn.name] = dict(standard=dict(frames=frames[0], crossing_pairs=counts[0]),
                                                          meridian_v5=dict(frames=frames[1], crossing_pairs=counts[1]))
        print('CROSSINGS', worn.name, rec['crossings'][worn.name], flush=True)


def board(rec):
    labels = ["Dizana's quiver 28951 (real)", 'Quiver v3 Stage 3 (as judged, Rework)', 'Quiver v3 + osrs_paint bare HSL',
              'Quiver v3 + osrs_paint + selective tex 32']
    worn = ['item:28951'] + ['model:' + w.as_posix() + '@cape' for w, _ in VARIANTS.values()]
    grounds = ['item:28951'] + [g for _, g in VARIANTS.values()]
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        tmp = Path(tmp)
        A, _ = E.closeups('cape', worn, 3, 1, tmp)
        Bf, _ = E.closeups('cape', worn, 1, 2, tmp)
        C, _ = E.strip(worn, tmp)
        # hero rear three-quarter, tight on the quiver (the Stage 3 control camera), 3x lens, shown x2 nearest
        hero = []
        for yaw in (896, 1216):
            ims = E.pose(worn, yaw, 1344, (236, 180), 150, tmp)
            hero.append((f'yaw {yaw} ×2', [im.resize((im.width * 2, im.height * 2), Image.Resampling.NEAREST) for im in ims]))
        dfile = tmp / 'ours.def'; dfile.write_bytes(E.itemcodec.encode(dict(model=1000100)))
        spec = lambda g: g if isinstance(g, str) else f'def:{dfile}+model:{g.resolve()}'
        hi, nat = [], []
        for g in grounds:
            im, _ = E.ground(['item:7535', spec(g), 'item:22109'], tmp, 990)
            hi.append(im.crop(((im.width - 300) // 2, 0, (im.width + 300) // 2, im.height)))
            im, _ = E.ground(['item:7535', spec(g), 'item:22109'], tmp, 495)
            c = im.crop(((im.width - 150) // 2, 30, (im.width + 150) // 2, im.height - 30))
            nat.append(c.resize((c.width * 2, c.height * 2), Image.Resampling.NEAREST))
    rows = [('H · worn · hero rear 3/4, 3× lens, tight on the quiver, shown ×2 nearest', hero),
            ('A · worn · CLOSE high-res 3×', A), ('B · worn · CLOSE 1× magnified 2× (nearest)', Bf),
            ('C · worn · GAME zoom 1× (natural size)', C),
            ('D · ground · client ground light', [('high-res 2× lens', hi), ('native 1× ×2 nearest', nat)])]
    W = 2120
    page = Image.new('RGB', (W, 6000), (24, 25, 28))
    d = ImageDraw.Draw(page)
    d.text((20, 12), 'Quiver v3 · same frozen geometry · osrs_paint A/B (UNTESTED, for the owner to judge)',
           font=E.font(28, True), fill='white')
    d.text((20, 52), 'Client renderers only (craft_pose standard male, live_ground). Columns: '
           + ' | '.join(f'{k + 1} = {l}' for k, l in enumerate(labels)), font=E.font(15), fill=(200, 205, 210))
    y = 86
    for title, rr in rows:
        d.text((20, y), title, font=E.font(20, True), fill='white'); y += 32
        _, y, _ = E.grid(page, d, 20, y, rr, labels, label_w=150, gap=16)
        y += 18
    page = page.crop((0, 0, W, y + 10))
    RENDER.mkdir(parents=True, exist_ok=True)
    out = RENDER / 'quiver-v3-paint-ab.png'
    page.save(out)
    rec['board'] = dict(file=str(out), size=list(page.size))
    print('BOARD', out, page.size)


def _lstar(rgb):
    c = rgb.astype(float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = c @ [0.2126, 0.7152, 0.0722]
    return np.where(y > 216 / 24389, 116 * np.cbrt(y) - 16, y * 24389 / 27)


def pixels(rec):
    """Lit item pixels at the hero cameras: mask = pixels that change when the item's colours are swapped between two
    flat probes (only the item's own visible pixels), then L* of the real render on that mask."""
    from author import native_codec
    srcs = {"Dizana's quiver 28951": None, **{k: v[0] for k, v in VARIANTS.items()}}
    out = {}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        tmp = Path(tmp)
        for name, path in srcs.items():
            if path is None:
                m = OC.decode_model(OC.unpack(OC.group(7, 50822)))
                m['colors'] = [37409 if c == 64033 else c for c in m['colors']]
                p = tmp / 'dizana.bin'
                g = {k: m[k] for k in ('vertices', 'faces', 'render_types', 'colors') if m.get(k) is not None}
                g.update(priority=m['uniform_priority'] if m['uniform_priority'] is not None else 0,
                         priorities=None if m['uniform_priority'] is not None else m['priorities'],
                         vertex_skins=m['vertex_skins'], face_skins=m['face_skins'])
                g = {k: v for k, v in g.items() if v is not None}
                p.write_bytes(native_codec.model(g)); path = p; real = 'item:28951'
            else:
                real = 'model:' + path.as_posix() + '@cape'
            m = OC.decode_model(path.read_bytes())
            probes = []
            for tag, col in (('a', 900), ('b', 33000)):
                g = {k: m[k] for k in ('vertices', 'faces', 'render_types', 'vertex_skins', 'face_skins')}
                g.update(priority=3, colors=[col] * len(m['faces']))
                pp = tmp / f'{tag}.bin'; pp.write_bytes(native_codec.model(g))
                probes.append('model:' + pp.as_posix() + '@cape')
            for yaw in (896, 1216):
                im, a, b = (np.asarray(x) for x in E.pose([real, *probes], yaw, 1344, (236, 180), 150, tmp))
                mask = (a != b).any(2)
                L = _lstar(im[mask])
                out[f'{name} yaw {yaw}'] = dict(pixels=int(mask.sum()), Lstar_p10=round(float(np.percentile(L, 10)), 1),
                                                Lstar_p50=round(float(np.median(L)), 1),
                                                Lstar_p90=round(float(np.percentile(L, 90)), 1),
                                                distinct_rgb=int(len(np.unique(im[mask], axis=0))))
                print('PIXELS', name, yaw, out[f'{name} yaw {yaw}'], flush=True)
    rec['pixels'] = out



if __name__ == '__main__':
    rec = {}
    which = sys.argv[1:] or ['identity', 'gate', 'crossings', 'pixels', 'board']
    for step in which:
        globals()[step](rec)
    old = json.loads((OUT / 'verify.json').read_text()) if (OUT / 'verify.json').exists() else {}
    old.update(rec)
    (OUT / 'verify.json').write_text(json.dumps(old, indent=1), encoding='utf-8')
