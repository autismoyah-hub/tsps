"""r2_render.py: client renders of one subject in several COLOUR VARIANTS of the same bytes (only the colour stream,
and for the light tests the render-type stream, differ). Venv Python.

Variants (all through examples/asset_npc.exe `draw`, the client's Model::combine / Model::light / actor painter):
  lit     the colours as shipped (item recolours baked into the file so every variant shares one def)
  unlit   same colours, brightness forced to exactly 128 (ambient +64, contrast 400000): L_shown = L_painted
  grey    every untextured face one neutral grey (h0 s0 L64), lit: what the NORMALS alone draw
  dev     unlit paint-deviation map: each face's L minus its material's median L; grey = on the median, orange/light =
          lighter than the median, blue/dark = darker (|dev| 0..32 -> sat and lightness)
  smooth  grey, every face forced smooth (render type 0)  /  flat: grey, every face forced flat (type 1)
  any other name: colours supplied by the caller (repaints)
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2lib as R
import r2_measure as RM

VAR = R.WORK / 'variants'
CAMS = R.DATA / 'cams.json'

# camera per subject: yaw (2048ths), pitch, rows ('bind' or 'stand:0')
VIEW = {'torva': (1700, 128), 'oathplate': (1700, 128), 'justiciar': (1700, 128), 'warhelm': (1700, 128),
        'dizana': (900, 128), 'quiver4': (900, 128), 'infernal': (900, 128),
        'tbow': (512, 100), 'caldera': (512, 100),
        'sol': (1750, 128), 'kaelith': (1750, 128), 'vorkath': (1650, 200), 'vaelgor': (1650, 200),
        'araxxor': (1700, 200), 'pillar': (1750, 110), 'obelisk': (1750, 110)}


# the four helms share one lens (same pixels per game unit), so their sizes compare honestly
FIXED_ZOOM = {'torva': 112, 'oathplate': 112, 'justiciar': 112, 'warhelm': 112}


def material_of(M):
    h, s, L = R.hsl_split(M['colors'])
    V = M['V'].astype(float); F = M['F']
    a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    mat, seeds = RM.materials(h, s, a)
    return mat, seeds, a


def dev_colours(M):
    h, s, L = R.hsl_split(M['colors'])
    mat, seeds, a = material_of(M)
    out = np.zeros(len(L), np.int64)
    for k in range(len(seeds)):
        sel = mat == k
        med = RM.wq(L[sel].astype(float), a[sel] + 1e-9, .5)
        d = np.clip(L[sel] - med, -32, 32)
        hh = np.where(d < 0, 42, 7)
        ss = np.where(np.abs(d) < 3, 0, np.clip(np.round(2 + np.abs(d) / 6), 0, 7))
        ll = np.where(np.abs(d) < 3, 64, np.clip(64 + d * 1.5, 10, 116))
        out[sel] = R.hsl_pack(hh, ss, ll)
    return out


def part_split(subj, colours):
    """split combined per-face colours back into the parts (face order is kept by combine)."""
    out, k = [], 0
    for p in subj['parts']:
        n = len(p['faces']); out.append(list(map(int, colours[k:k + n]))); k += n
    return out


def build(subj, name, colours=None, render_types=None, unlit=False):
    """write patched part files + a def for one variant; returns def path."""
    d = VAR / subj['key'] / name
    d.mkdir(parents=True, exist_ok=True)
    M = R.combined(subj['parts'])
    cols = part_split(subj, colours if colours is not None else M['colors'])
    rts = part_split(subj, render_types) if render_types is not None else [None] * len(subj['parts'])
    files = []
    for k, (data, c, rt) in enumerate(zip(subj['datas'], cols, rts)):
        f = d / f'part-{k}.bin'
        f.write_bytes(R.patch(data, colors=c, render_types=rt))
        files.append(f)
    amb, con = subj['ambient'], subj['contrast']
    if unlit:
        amb, con = amb + 64, R.UNLIT['contrast']
    return R.write_def(d / 'v.def', files, amb, con, extra=subj.get('extra', []), name=f"{subj['key']}-{name}")


def standard(subj):
    """the standard variant defs of a subject."""
    M = R.combined(subj['parts'])
    grey = np.where(M['tex'] >= 0, M['colors'], R.hsl_pack(0, 0, 64))
    defs = dict(lit=build(subj, 'lit'), unlit=build(subj, 'unlit', unlit=True),
                grey=build(subj, 'grey', grey), dev=build(subj, 'dev', dev_colours(M), unlit=True))
    if (R.streams(subj['datas'][0])['render'] is not None) and all(R.streams(x)['render'] is not None for x in subj['datas']):
        defs['smooth'] = build(subj, 'smooth', grey, np.zeros(len(M['F']), int))
        defs['flat'] = build(subj, 'flat', grey, np.ones(len(M['F']), int))
    return defs


def rows_for(subj):
    return ('stand:0',) if any(x.startswith('stand=') for x in subj.get('extra', [])) else ('bind',)


def camera(subj, target_h):
    """zoom so the lit model's drawn height is ~target_h px (two passes); cached per (key, target)."""
    cams = json.loads(CAMS.read_text()) if CAMS.exists() else {}
    ck = f"{subj['key']}@{target_h}"
    if ck in cams:
        return cams[ck]
    yaw, pitch = VIEW[subj['key']]
    d = build(subj, 'lit')
    M = R.combined(subj['parts'])
    sc = [int(x.split('=')[1].split(',')[1]) for x in subj.get('extra', []) if x.startswith('scale=')]
    sc = sc[0] / 128 if sc else 1.0
    y = -M['V'][:, 1] * sc
    aim = int((y.max() + y.min()) / 2)
    z = 600
    cell = (int(target_h * 3.2), int(target_h * 3.2))
    fixed = FIXED_ZOOM.get(subj['key'])
    for _ in range(0 if fixed else 4):
        im = R.render([d], yaw, pitch, z, cell, aim=aim, rows=rows_for(subj))[0][0]
        b = R.bbox([im])
        if b is None:
            z *= 3; continue
        size = max(b[3] - b[1], (b[2] - b[0]) / 1.6)
        z = max(90, int(z * size / target_h))
    if fixed:
        z = int(fixed * 260 / target_h)
    cams[ck] = dict(zoom=z, yaw=yaw, pitch=pitch, cell=cell, aim=aim)
    CAMS.write_text(json.dumps(cams, indent=1))
    return cams[ck]


def shots(subj, defs, target_h, yaw=None, crop=True, pad=6):
    """render the given defs (list) at one camera; crop all to a shared box. returns list of images."""
    cam = camera(subj, target_h)
    ims = [x[0] for x in R.render(defs, yaw if yaw is not None else cam['yaw'], cam['pitch'], cam['zoom'],
                                   tuple(cam['cell']), aim=cam['aim'], rows=rows_for(subj))]
    if crop:
        b = R.bbox(ims)
        if b:
            W, H = ims[0].size
            box = (max(0, b[0] - pad), max(0, b[1] - pad), min(W, b[2] + pad), min(H, b[3] + pad))
            ims = [im.crop(box) for im in ims]
    return ims


if __name__ == '__main__':
    keys = sys.argv[1:] or list(R.REAL) + list(R.OURS)
    for k in keys:
        s = R.subject(k)
        defs = standard(s)
        ims = shots(s, [defs[v] for v in ('lit', 'unlit', 'dev', 'grey')], 260)
        W = sum(i.width for i in ims) + 30
        page = Image.new('RGB', (W, ims[0].height), R.BG)
        x = 0
        for im in ims:
            page.paste(im, (x, 0)); x += im.width + 10
        page.save(R.WORK / f'preview-{k}.png')
        print(k, page.size, flush=True)
