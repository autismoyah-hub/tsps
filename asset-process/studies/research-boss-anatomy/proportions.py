"""Question 2: proportion and silhouette grammar, measured in the boss's OWN STAND POSE as the client poses it.

The assembled mesh is re-encoded (research-bosses/bonecodec.py, `skinned` layout, labels or bone weights kept, faces in
order) with every face painted the code colour of its anatomical region (segment.py), opaque, no alpha animation; it is
drawn by asset_bone at frame 0 of the boss's stand sequence, so every pixel of the picture says which region it is.
Our own builds are drawn in their rest pose (their sequences live in private packed caches).

  front (yaw 0) and side (yaw 512) at pitch 0, 640 px cells           -> proportions
  eight yaws at pitch 192 (the game's camera looks down), 1x game size -> readability per yaw
usage: proportions.py [KEY..]   -> data/proportions.json, render/.../work/coded-KEY.png
"""
import sys, os, json, tempfile, pathlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import cv2
from common import *
from segment import segment
import bonelib

CODE_REG = ['head', 'torso', 'arms', 'legs', 'props', 'vfx', 'ground']
HUES = dict(head=0, torso=43, arms=22, legs=11, props=53, vfx=33, ground=6)
def code(r): return (HUES[r] << 10) | (7 << 7) | 64
_INV = None
def decode(img):
    global _INV
    if _INV is None:
        _INV = {}
        for i, r in enumerate(CODE_REG):
            c = code(r) & ~127
            for l in range(2, 127):
                rr, g, b = (int(x) for x in TABLE[c | l]); _INV[(rr << 16) | (g << 8) | b] = i
    flat = (img[..., 0].astype(np.int64) << 16) | (img[..., 1].astype(np.int64) << 8) | img[..., 2]
    u, inv = np.unique(flat, return_inverse=True)
    vals = np.array([_INV.get(int(x), -1) for x in u])
    out = vals[inv].reshape(flat.shape)
    bg = (img == BG).all(2); out[bg] = -1
    return out

def coded_def(key, skip_vfx=True, hide=()):
    s = segment(key); m = s['m']
    nf = len(m['F'])
    # ordinary translucent faces of the body are drawn as their anatomical home; alpha-254 refraction volumes and
    # translucent faces lying on the floor (shadow discs, pools) are not drawn
    lowest = -m['V'][m['F']][:, :, 1].max(1)            # height of the face's highest... lowest point above the tile
    top = -m['V'][m['F']][:, :, 1].min(1)
    flat_floor = top < 12
    show = [h if (h in ('head', 'torso', 'arms', 'legs', 'props') and not sp and not (tr and ff)) else ('vfx' if r == h else r)
            for r, h, sp, tr, ff in zip(s['region'], s['home'], s['special'], s['trans'], flat_floor)]
    show = [('vfx' if sp else x) for x, sp in zip(show, s['special'])]
    colors = [code(r) for r in show]
    alpha = [255 if (not d) else 0 for d in s['drawn']]
    if skip_vfx:   # the body silhouette: vfx and ground faces not drawn
        alpha = [255 if (r in ('vfx', 'ground') + tuple(hide) or a == 255) else 0 for r, a in zip(show, alpha)]
    mm = dict(vertices=[tuple(int(v) for v in p) for p in m['V']], faces=[tuple(int(v) for v in f) for f in m['F']], colors=colors,
              render_types=[min(int(t), 1) if t < 2 else int(t) for t in m['T']], priorities=[int(p) for p in m['P']], priority=0,
              alpha=alpha, face_skins=None, texture_types=[], texture_triangles=[], complex_raw=b'', depth=None, metadata=None,
              face_textures=None, texture_coords=None)
    if m['weighted']: mm['bone_weights'] = [list(w) for w in m['W']]; mm['vertex_skins'] = None
    else: mm['vertex_skins'] = [int(l) & 255 for l in m['L']]; mm['bone_weights'] = None
    d = DATA / 'coded'; d.mkdir(exist_ok=True)
    tag = key + ''.join('-no' + h for h in hide)
    (d / f'{tag}.bin').write_bytes(bonecodec.encode_model(mm, hints=False))
    sc = scale_of(key)
    lines = [f'name=coded {tag}', f'models={(d / (tag + ".bin")).resolve()}', f'scale={sc[0]},{sc[1]}', 'ambient=50', 'contrast=127', 'size=5', 'zbuffer=1']
    (d / f'{key}.npcdef').write_text('\n'.join(lines) + '\n')
    return 'def:' + str((d / f'{key}.npcdef').resolve()), s

def scale_of(key):
    if key in BOSSES: return boss_def(key)['scale']
    return json.loads(pathlib.Path(OURS[key]['path']).read_text()).get('scale', [128, 128])

def stand_seq(key):
    if key in BOSSES: return boss_def(key)['stand']
    st = json.loads(pathlib.Path(OURS[key]['path']).read_text()).get('stand')
    return st if st and st < 20000 else None          # a sequence in the real cache (borrowed skeletons); privately packed ones are not drawn

def grid(entry, key, yaw, pitch, cell, zoom, aim):
    o = dict(cols=1, yaw=yaw, pitch=pitch, cell=f'{cell}x{cell}', zoom=zoom, aim=aim)
    st = stand_seq(key)
    if st and st > 0: o.update(seq=st, frames='0', count=1)
    a, h, t = bonelib.grid(entry, **o)
    return a

def framing(key, s, cell):
    m = s['m']; body = s['drawn'] & np.isin(s['region'], ['head', 'torso', 'arms', 'legs', 'props'])
    V = m['V'][np.unique(m['F'][body])]; sc = scale_of(key)
    ext = (V.max(0) - V.min(0)) * np.array([sc[0], sc[1], sc[0]]) / 128
    D = float(max(ext)); return int(512 * D * 1.6 / cell), int(ext[1] * 0.45)

def profile_measures(lab):
    """lab: region index per pixel (-1 none). Proportions of one view."""
    body = lab >= 0
    if not body.any(): return None
    ys, xs = np.nonzero(body); top, bot = ys.min(), ys.max(); H = bot - top + 1
    left, right = xs.min(), xs.max(); W = right - left + 1
    res = dict(height_px=int(H), width_px=int(W), h_over_w=float(H / W))
    no_prop = body & (lab != CODE_REG.index('props'))
    rows = np.array([no_prop[y].sum() for y in range(top, bot + 1)], float)
    def band(a, b): return rows[int(a * H):max(int(b * H), int(a * H) + 1)]
    # heights measured from the TOP: 0 = crown, 1 = feet
    upper = band(0.15, 0.45).max() if H > 10 else 0      # shoulder band (crown at 0)
    waist = band(0.40, 0.65).min() if H > 10 else 1
    res['shoulder_over_waist'] = float(upper / max(waist, 1))
    res['max_width_height'] = float((np.argmax(rows) + 0.5) / H)       # where the widest row sits (0 top, 1 bottom)
    lower = band(0.92, 1.0)
    res['base_over_max_width'] = float(lower.max() / max(rows.max(), 1))   # how wide the figure stands on the ground
    for i, r in enumerate(CODE_REG):
        sel = lab == i
        if sel.any():
            yy, xx = np.nonzero(sel)
            res[f'{r}_px_share'] = float(sel.sum() / body.sum())
            res[f'{r}_height_share'] = float((yy.max() - yy.min() + 1) / H)
            res[f'{r}_width_share'] = float((xx.max() - xx.min() + 1) / W)
            res[f'{r}_top'] = float((yy.min() - top) / H); res[f'{r}_bottom'] = float((yy.max() - top) / H)
    # taper by region: shoulders (torso+arms in the top fifth of the torso's height) over the narrowest torso-only row
    # in the lower half of the torso
    ti = CODE_REG.index('torso'); ai = CODE_REG.index('arms')
    if (lab == ti).any():
        n_, cc = cv2.connectedComponents((lab == ti).astype(np.uint8))
        big_ = np.argmax(np.bincount(cc[lab == ti]))
        lab = lab.copy(); lab[(lab == ti) & (cc != big_)] = -2       # only the largest torso piece counts
        ty = np.nonzero((lab == ti).any(1))[0]; t0, t1 = ty.min(), ty.max(); th = t1 - t0 + 1
        def span(mask_row):
            xs_ = np.nonzero(mask_row)[0]; return (xs_.max() - xs_.min() + 1) if len(xs_) else 0
        sh = max(span(((lab[y] == ti) | (lab[y] == ai))) for y in range(t0, t0 + max(1, th // 5)))
        wa = [span(lab[y] == ti) for y in range(t0 + int(th * .3), t0 + int(th * .7) + 1)]; wa = [w for w in wa if w > 0]
        res['taper_shoulder_over_waist'] = float(sh / max(min(wa), 1)) if wa else None
        res['shoulder_px_over_height'] = float(sh / H)
        li = CODE_REG.index('legs')
        if (lab == li).any():
            ly = np.nonzero((lab == li).any(1))[0]; l0 = ly.min(); lh = ly.max() - l0 + 1
            hip = max(span(lab[y] == li) for y in range(l0, l0 + max(1, lh // 6)))
            res['shoulder_over_hip'] = float(sh / max(hip, 1))
        res['torso_height_share'] = float(th / H)
    # outline ownership: which region forms the silhouette edge
    edge = body & ~cv2.erode(body.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    tot = edge.sum()
    res['outline_owner'] = {r: float((edge & (lab == i)).sum() / tot) for i, r in enumerate(CODE_REG) if (edge & (lab == i)).any()}
    # convexity: solidity and notches
    cs, _ = cv2.findContours(body.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea); hull = cv2.convexHull(c)
    res['solidity'] = float(body.sum() / max(cv2.contourArea(hull), 1))
    hidx = cv2.convexHull(c, returnPoints=False)
    notches = 0
    try:
        defects = cv2.convexityDefects(c, hidx)
        if defects is not None: notches = int((np.asarray(defects).reshape(-1, 4)[:, 3] / 256.0 > 0.04 * H).sum())
    except cv2.error: pass
    res['notches_over_4pct'] = notches
    per = sum(cv2.arcLength(x, True) for x in cs); res['ragged'] = float(per / max(cv2.arcLength(hull, True), 1))
    return res

def run(key):
    entry, s = coded_def(key)
    cell = 640; zoom, aim = framing(key, s, cell)
    out = dict(key=key, posed=(f'stand {stand_seq(key)} frame 0') if stand_seq(key) else 'rest (own sequences not in the cache)')
    pics = []
    for name, yaw in (('front', 0), ('side', 512)):
        for _ in range(4):
            a = grid(entry, key, yaw, 0, cell, zoom, aim); lab = decode(a)
            ys, xs = np.nonzero(lab >= 0)
            if ys.min() > 2 and ys.max() < cell - 3 and xs.min() > 2 and xs.max() < cell - 3: break
            zoom = int(zoom * 1.4)
        out[name] = profile_measures(lab); pics.append(a)
    # the body without its props (shields and weapons hide the waist): taper and body width
    e2, _ = coded_def(key, hide=('props',))
    a = grid(e2, key, 0, 0, cell, zoom, aim); pm = profile_measures(decode(a))
    out['front_noprops'] = pm
    # game camera, eight yaws, scaled to 1x game size
    sc = scale_of(key); m = s['m']; body = s['drawn'] & np.isin(s['region'], ['head', 'torso', 'arms', 'legs', 'props'])
    V = m['V'][np.unique(m['F'][body])]; Hu = float(V[:, 1].max() - V[:, 1].min()) * sc[1] / 128
    yaws = []
    row = []
    for yaw in range(0, 2048, 256):
        a = grid(entry, key, yaw, 192, cell, zoom, aim); lab = decode(a); bodyp = lab >= 0
        ys, xs = np.nonzero(bodyp); hp = ys.max() - ys.min() + 1
        f = 0.445 * Hu / hp            # pixels at game size per pixel here (approx; pitch 192 foreshortens)
        g = cv2.resize(bodyp.astype(np.uint8), (max(1, int(a.shape[1] * f)), max(1, int(a.shape[0] * f))), interpolation=cv2.INTER_AREA) > 0
        rec = dict(yaw=yaw, game_px=int(g.sum()), width_over_height=float((xs.max() - xs.min() + 1) / hp))
        for i, r in enumerate(CODE_REG):
            if r in ('vfx', 'ground'): continue
            rec[f'{r}_visible_share'] = float((lab == i).sum() / bodyp.sum())
        cs, _ = cv2.findContours(bodyp.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c = max(cs, key=cv2.contourArea); rec['solidity'] = float(bodyp.sum() / max(cv2.contourArea(cv2.convexHull(c)), 1))
        yaws.append(rec); row.append(a)
    out['yaws'] = yaws
    out['game_px_min_over_max'] = float(min(y['game_px'] for y in yaws) / max(y['game_px'] for y in yaws))
    out['head_visible_min'] = float(min(y['head_visible_share'] for y in yaws))
    out['solidity_yaw_range'] = [float(min(y['solidity'] for y in yaws)), float(max(y['solidity'] for y in yaws))]
    # ground clearance and anchoring, from the rest/bind mesh (lowest opaque body point; y = 0 is the tile)
    out['rest_lowest_height_over_body'] = float(-V[:, 1].max() / max(V[:, 1].max() - V[:, 1].min(), 1))
    big = np.concatenate([np.concatenate(pics, 1), np.concatenate([np.concatenate(row[:4], 1)[::2, ::2], np.concatenate(row[4:], 1)[::2, ::2]], 0)[:, :1280]], 0) if False else np.concatenate(pics, 1)
    Image.fromarray(big).save(RENDER / 'work' / f'coded-{key}.png')
    Image.fromarray(np.concatenate([np.concatenate(row[:4], 1), np.concatenate(row[4:], 1)], 0)).resize((1280, 640)).save(RENDER / 'work' / f'coded-yaws-{key}.png')
    return out

if __name__ == '__main__':
    keys = sys.argv[1:] or list(BOSSES) + list(OURS)
    path = DATA / 'proportions.json'
    allr = json.loads(path.read_text()) if path.exists() else {}
    for k in keys:
        allr[k] = run(k)
        f = allr[k]['front']; sd = allr[k]['side']
        print(k, 'H/W %.2f' % f['h_over_w'], 'sh/waist %.2f' % f['shoulder_over_waist'], 'head h %.2f' % f.get('head_height_share', 0), 'solid %.2f' % f['solidity'], 'notches', f['notches_over_4pct'], sd['notches_over_4pct'])
        jdump(path, allr)
