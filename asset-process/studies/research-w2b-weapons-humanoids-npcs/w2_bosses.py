"""w2_bosses.py: Part 1 (D3.1-D3.3) humanoid boss craft.  8 real humanoid / demi-humanoid bosses beside Kaelith v2,
v3 and v4 (each from the private cache it was packed and judged in).

usage: P w2_bosses.py render      # stand renders: front/3-4/back at 3x (fitted), shared-camera 1x; group census
       P w2_bosses.py groups      # per bone/label group extents -> data/boss-groups.json (weapon/head candidates)
       P w2_bosses.py highlight   # weapon/head group highlight renders (same cameras) for checking the segmentation
       P w2_bosses.py measure     # face/crown/eye, armour value, cape, weapon contrast -> data/bosses.json
       P w2_bosses.py windup      # first 0-12 cycles of 3 attacks per boss, 1x masks -> data/windup.json

Annotations (data/boss-annotations.json) are by hand from the grid renders (work/img/boss/*_grid.png): chin, eye
and skull-top heights as fractions of the stand height, eye and cape boxes as fractions of the cell.  They are
stated as hand annotations on the board and in the documents.  Every rule drawn from this is UNTESTED.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w2lib as L  # noqa: E402

OUT = L.IMG / 'boss'; OUT.mkdir(parents=True, exist_ok=True)
KB = L.B
CACHES = {
    'kaelith2': str(KB / 'boss-eclipse-archon-b-v2/cache/c78c899ef8a4ab24/463c598575a27727'),
    'kaelith3': str(KB / 'boss-eclipse-archon-v3/work/fig/cache-show'),
    'kaelith4': str(KB / 'val-v7a-kaelith-v4/work/fig/cache-v4'),
}
# key, label, npc id, stand seq, attacks {name: seq}, verdict
SUBJECTS = [
    ('sol', 'Sol Heredit', 12821, 10874, dict(melee=10882, grapple=10884, shieldslam=10885)),
    ('nex', 'Nex', 11278, 9177, dict(melee=9180, smash=9186, cast=9189)),
    ('akkha', 'Akkha', 11790, 9760, dict(melee=9770, ranged=9772, magic=9774)),
    ('vardorvis', 'Vardorvis', 12223, 10337, dict(melee=10340, dash=10341, scream=10348)),
    ('yama', 'Yama', 14176, 12140, dict(melee=12146, magic=12144, stomp=12148)),
    ('branda', 'Branda the Fire Queen', 12596, 11970, dict(melee=11974, summon=11976, aoe=11981)),
    ('eldric', 'Eldric the Ice King', 14147, 11969, dict(melee=11973, summon=11975, summon2=11977)),
    ('vanstrom', 'Vanstrom Klause (SotF 2019)', 9567, 8703, dict(punchkick=8720, dragon=8721, defend=8719)),
    ('kaelith2', 'OURS Kaelith v2', 16420, 28260, dict(cleave=28262, nova=28263)),
    ('kaelith3', 'OURS Kaelith v3 (Usable)', 16450, 21250, dict(cleave=21252, nova=21253)),
    ('kaelith4', 'OURS Kaelith v4 (Clearly below)', 16460, 21260, dict(cleave=21262, nova=21263)),
]
BY = {s[0]: s for s in SUBJECTS}
ZOOM_1X = 2150                  # 0.26 px per unit at the shared NPC camera (K = 560 px*zoom/unit, measured on Sol/Nex)
PITCH = 150                      # W1 convention for bosses
CELL3 = (420, 480)
CELL1 = (200, 220)
VIEWS = dict(front=(0, 0), q34=(1792, PITCH), back=(1024, 0), side=(512, 0))


def cache_of(k):
    return CACHES.get(k)


def entry(k):
    return f'npc:{BY[k][2]}'


def fit_zoom(k, row, yaw, pitch, cell, frac=0.86):
    z = 900
    for _ in range(9):
        im = L.npc_draw([entry(k)], rows=(row,), yaw=yaw, pitch=pitch, zoom=z, cell=cell, cache=cache_of(k))[0][0]
        b = L.bbox(im)
        if b is None:
            return z
        w, h = b[2] - b[0], b[3] - b[1]
        clipped = b[0] <= 0 or b[1] <= 0 or b[2] >= cell[0] or b[3] >= cell[1]
        if clipped:
            z = int(z * 1.5); continue
        r = max(w / cell[0], h / cell[1])
        if abs(r - frac) < 0.03:
            break
        z = max(40, int(z * r / frac))
    return z


def grid(im, color=(90, 200, 255)):
    """horizontal lines every 5 % of the figure's height (bbox), labelled, for hand annotation."""
    b = L.bbox(im)
    g = im.copy(); d = ImageDraw.Draw(g)
    H = b[3] - b[1]
    for k in range(21):
        y = b[3] - H * k / 20
        d.line([(0, y), (12, y)], fill=color); d.line([(g.width - 12, y), (g.width, y)], fill=color)
        if k % 2 == 0:
            L.text(d, (14, y - 7), f'{k * 5}', 10, color)
    for k in range(11):
        x = g.width * k / 10
        d.line([(x, 0), (x, 6)], fill=(255, 160, 90))
        L.text(d, (x + 1, 6), f'{k / 10:.1f}', 9, (255, 160, 90))
    return g


def render(only=None):
    p = L.DATA / 'boss-cams.json'
    cams = L.jload(p) if p.exists() else {}
    for k, lab, nid, stand, atk in SUBJECTS:
        if only and k not in only:
            continue
        row = f'seq:{stand}:0'
        cams[k] = dict(row=row)
        for v, (yaw, pitch) in VIEWS.items():
            z = fit_zoom(k, row, yaw, pitch, CELL3)
            im = L.npc_draw([entry(k)], rows=(row,), yaw=yaw, pitch=pitch, zoom=z, cell=CELL3, cache=cache_of(k))[0][0]
            im.save(OUT / f'{k}_{v}.png'); cams[k][v] = dict(yaw=yaw, pitch=pitch, zoom=z)
            if v in ('front', 'back'):
                grid(im).save(OUT / f'{k}_{v}_grid.png')
        for v, (yaw, pitch) in dict(q34=(1792, PITCH), front=(0, PITCH)).items():
            im = L.npc_draw([entry(k)], rows=(row,), yaw=yaw, pitch=pitch, zoom=ZOOM_1X, cell=CELL1, aim=None,
                            cache=cache_of(k))[0][0]
            im.save(OUT / f'{k}_{v}_1x.png')
        print(k, cams[k], flush=True)
    L.jdump(L.DATA / 'boss-cams.json', cams)


# ------------------------------------------------------------------------------------------------ groups
def model_files(k):
    """decoded model parts as the NPC is built (cache models; ours: the packed model of the private cache)."""
    nid = BY[k][2]
    if k.startswith('kaelith'):
        mid = {'kaelith2': 62900, 'kaelith3': 62650, 'kaelith4': 62660}[k]
        p = L.WORK / 'ours' / k / f'model-{mid}.bin'
        return [(mid, L.OC.decode_model(p.read_bytes()))]
    return [(m, L.OC.decode_model(L.OC.unpack(L.OC.group(7, m)))) for m in L.npcs()[nid]['models']]


def vgroups(m):
    """dominant group per vertex: the heaviest bone for skinned models, else the classic label."""
    n = len(np.array(m['vertices']).reshape(-1, 3))
    bw = m.get('bone_weights')
    if m.get('has_bone_weights') and bw and len(bw) == n:
        return np.array([max(w, key=lambda t: t[1])[0] if w else -1 for w in bw]), 'bone'
    vs = m.get('vertex_skins')
    if vs and len(vs) == n:
        return np.array(vs), 'label'
    return np.zeros(n, int), 'none'


def groups():
    out = {}
    for k, *_ in SUBJECTS:
        rows = []
        for mid, m in model_files(k):
            V = np.array(m['vertices'], float).reshape(-1, 3)
            F = np.array(m['faces']).reshape(-1, 3)
            g, kind = vgroups(m)
            for gid in np.unique(g):
                vi = np.where(g == gid)[0]
                if len(vi) < 4:
                    continue
                P = V[vi]; c = P.mean(0)
                w, vec = np.linalg.eigh(np.cov((P - c).T))
                e = np.ptp((P - c) @ vec[:, ::-1], axis=0)
                nf = int(np.isin(F, vi).all(1).sum())
                rows.append(dict(model=mid, kind=kind, group=int(gid), verts=int(len(vi)), faces=nf,
                                 centre=c.round(1).tolist(), ext=e.round(1).tolist(),
                                 elong=float(e[0] / max(e[1], 1)), top=float(-P[:, 1].min()), bottom=float(-P[:, 1].max())))
        rows.sort(key=lambda r: -r['top'])
        out[k] = rows
        print(k, len(rows), 'groups; most elongated:',
              sorted([(round(r['elong'], 1), r['model'], r['group'], r['verts'], r['ext'][0]) for r in rows], reverse=True)[:4])
    L.jdump(L.DATA / 'boss-groups.json', out)




# ------------------------------------------------------------------------------------------------ segmentation
ANN = L.DATA / 'boss-annotations.json'
UNLIT_AMB, UNLIT_CON = 64, 80000          # brightness ~128 everywhere: shown colour = painted colour


def raw_parts(k):
    nid = BY[k][2]
    if k.startswith('kaelith'):
        mid = {'kaelith2': 62900, 'kaelith3': 62650, 'kaelith4': 62660}[k]
        data = (L.WORK / 'ours' / k / f'model-{mid}.bin').read_bytes()
        return [(mid, data, L.OC.decode_model(data))]
    out = []
    for m in L.npcs()[nid]['models']:
        data = L.OC.unpack(L.OC.group(7, m))
        out.append((m, data, L.OC.decode_model(data)))
    return out


def palette(n):
    """n distinct HSL16 colours (32 hues x 4 lightness)."""
    return [int(L.R.hsl_pack((2 * (i % 32)) % 64, 7, 40 + 20 * (i // 32))) for i in range(n)]


def face_groups(k):
    """per part: per-face dominant group (majority of its 3 vertices' dominant groups)."""
    out = []
    for mid, data, m in raw_parts(k):
        g, kind = vgroups(m)
        F = np.array(m['faces']).reshape(-1, 3)
        fg = []
        for a, b, c in F:
            t = [g[a], g[b], g[c]]
            fg.append(max(set(t), key=t.count))
        out.append((mid, data, m, np.array(fg)))
    return out


def patched_def(k, tag, colour_fn, unlit=True):
    """def file with every part's colours replaced by colour_fn(part_index, mid, face_groups) -> list."""
    d = L.WORK / 'defs' / k / tag; d.mkdir(parents=True, exist_ok=True)
    files = []
    for pi, (mid, data, m, fg) in enumerate(face_groups(k)):
        cols = colour_fn(pi, mid, fg)
        f = d / f'part-{pi}.bin'
        f.write_bytes(L.R.patch(data, colors=[int(c) for c in cols]))
        files.append(f)
    nd = L.npcs().get(BY[k][2]) if not k.startswith('kaelith') else None
    sc = tuple(nd['scale']) if nd else (212, 212) if k != 'kaelith2' else (128, 128)
    amb, con = (UNLIT_AMB, UNLIT_CON) if unlit else ((nd['ambient'], nd['contrast']) if nd else (0, 0))
    return L.write_def(d / 'subject.def', files, ambient=amb, contrast=con,
                       scale=sc if sc != (128, 128) else None, name=f'{k}-{tag}', extra=['zbuffer=1'])


def def_render(k, defp, view='front', cell=CELL3):
    cams = L.jload(L.DATA / 'boss-cams.json')[k]
    c = cams[view]
    return L.npc_draw([defp], rows=(cams['row'],), yaw=c['yaw'], pitch=c['pitch'], zoom=c['zoom'], cell=cell,
                      cache=cache_of(k))[0][0]


def segment():
    """weapon face sets: whole parts (Sol, Akkha) or the bone/label groups under the annotated weapon pixels."""
    ann = L.jload(ANN)
    seg = {}
    for k, *_ in SUBJECTS:
        a = ann[k]
        fgs = face_groups(k)
        if a['weapon_parts']:
            seg[k] = dict(method='parts', parts=a['weapon_parts'], groups=[])
        elif a['weapon_px']:
            allg = sorted(set(int(x) for _, _, _, fg in fgs for x in fg))
            pal = palette(len(allg)); gi = {g: i for i, g in enumerate(allg)}
            defp = patched_def(k, 'idmap', lambda pi, mid, fg: [pal[gi[int(x)]] for x in fg])
            im = np.asarray(def_render(k, defp)).astype(int)
            prgb = np.array([L.hsl_rgb(c) for c in pal])
            picked = set()
            for x, y in a['weapon_px']:
                win = im[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3)
                for px in win:
                    if np.abs(px - np.array(L.BG)).sum() == 0:
                        continue
                    j = int(np.argmin(np.abs(prgb - px).sum(1)))
                    picked.add(allg[j])
            if a.get('weapon_box'):
                x0, y0, x1, y1 = a['weapon_box']
                lab = np.full(im.shape[:2], -1)
                fg_px = np.abs(im - np.array(L.BG)).sum(2) > 0
                d2 = np.abs(im[:, :, None, :] - prgb[None, None, :, :]).sum(3)
                lab[fg_px] = np.argmin(d2, 2)[fg_px]
                inbox = np.zeros_like(fg_px); inbox[y0:y1, x0:x1] = True
                for j in np.unique(lab[fg_px]):
                    sel = lab == j
                    if (sel & inbox).sum() >= 0.8 * sel.sum() and sel.sum() >= 4:
                        picked.add(allg[int(j)])
            seg[k] = dict(method='groups', parts=[], groups=sorted(picked))
        else:
            seg[k] = dict(method='none', parts=[], groups=[])
        print(k, seg[k], flush=True)
    L.jdump(L.DATA / 'boss-weapon-seg.json', seg)


def weapon_mask_def(k, seg, tag='wmask'):
    MAG = int(L.R.hsl_pack(56, 7, 64)); GREY = int(L.R.hsl_pack(0, 0, 40))
    s = seg[k]

    def fn(pi, mid, fg):
        if s['method'] == 'parts':
            return [MAG if mid in s['parts'] else GREY] * len(fg)
        return [MAG if int(x) in s['groups'] else GREY for x in fg]
    return patched_def(k, tag, fn), MAG


def highlight():
    seg = L.jload(L.DATA / 'boss-weapon-seg.json')
    for k, *_ in SUBJECTS:
        if seg[k]['method'] == 'none':
            continue
        defp, MAG = weapon_mask_def(k, seg)
        for v in ('front', 'q34'):
            def_render(k, defp, v).save(OUT / f'{k}_{v}_wmask.png')
    print('ok')


if __name__ == '__main__':
    a = sys.argv[1]
    globals()[a](*([sys.argv[2:]] if len(sys.argv) > 2 else []))
