"""weapon_orient.py : how a held weapon's broad face turns to the game camera, every cycle of the stand and attacks, 8 yaws.

Part = faces whose three vertices are all dominated by the weapon bone (weighted rigs). The BLADE / HEAD is the part's
outer 35% along its long (PCA) axis at the end with the larger perpendicular spread.
face-on ratio(yaw)  = sum(area * |n . view|) / sum(area)  over the blade faces, view = the client camera's forward axis
                      (pitch 128 = the game's default high camera, yaw relative to the boss's own facing: 0 front,
                      512 / 1536 sides, 1024 rear). 1 = the blade's broad face square to the camera, 0 = edge-on.
edge-on share       = share of (cycle, yaw) samples with ratio < 0.30
apex                = the cycle of peak blade-tip speed in an attack (tip = blade vertex farthest from the grip end).
Also: blade drawn area at 1x (pixels, 512 lens at the client's review distance) so a face-on but tiny head is visible.
Writes data/weapon-orient.json and work/panel-weapon.png; appends that panel under board 02 (from work/board-02-base.png).
"""
import sys, pathlib, math, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R
from PIL import Image, ImageDraw

YAWS = list(range(0, 2048, 256))
PARTS = [  # key, bone, label, sequences (role, sid)
    ('kaelith3', 8, 'Kaelith v3 halberd blade', [('stand', 21250), ('Eclipse Cleave', 21252), ('Solar Nova', 21253)]),
    ('sol', 100, 'Sol spear head', [('stand', 10874), ('spear', 10883), ('triple', 10887)]),
    ('sol', 101, 'Sol shield (face)', [('stand', 10874), ('shield bash', 10885)]),
]


def view_dir(yaw, pitch=128):
    sy, cy = R.M._trig(yaw); sx, cx = R.M._trig(pitch)
    d = np.array([-sy * cx, -sx, cy * cx])          # (x, h, z) model axes -> camera forward
    return d / np.linalg.norm(d)


def blade_faces(key, bone, P):
    m = R.M.load(key)
    dom = np.array([max(w, key=lambda t: t[1])[0] if w else -1 for w in m['W']])
    F = m['F']; inpart = np.all(dom[F] == bone, axis=1) & (m['A'] < 254)
    vs = np.unique(F[inpart])
    Q = P[vs]; c = Q.mean(0); u, s, vt = np.linalg.svd(Q - c, full_matrices=False)
    ax = vt[0]; t = (Q - c) @ ax
    lo, hi = t.min(), t.max(); span = hi - lo
    perp = lambda sel: np.linalg.norm((Q[sel] - c) - np.outer(t[sel], ax), axis=1).mean() if sel.any() else 0
    top = t > hi - 0.35 * span; bot = t < lo + 0.35 * span
    end = top if perp(top) >= perp(bot) else bot
    bverts = set(vs[end].tolist())
    if key == 'sol' and bone == 101: bverts = set(vs.tolist())          # the whole shield
    faces = np.array([i for i in np.nonzero(inpart)[0] if all(int(v) in bverts for v in F[i])])
    return faces, np.array(sorted(bverts))


def ratio(P, F, faces, d):
    T = P[F[faces]]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    a = np.linalg.norm(n, axis=1); n = n / np.maximum(a[:, None], 1e-9)
    return float((a * np.abs(n @ d)).sum() / max(a.sum(), 1e-9))


def run():
    out = {}; rows = []
    for key, bone, label, seqs in PARTS:
        m = R.M.load(key)
        P0, _ = R.pose(key, seqs[0][1], 0)
        faces, bverts = blade_faces(key, bone, P0)
        res = {}
        for role, sid in seqs:
            r = R.M.track(key, sid)
            percyc = R.M.per_cycle(r)
            grid = np.zeros((len(percyc), len(YAWS)))
            tips = []
            for c, k in enumerate(percyc):
                P = r['poses'][k]
                for j, y in enumerate(YAWS): grid[c, j] = ratio(P, m['F'], faces, view_dir(y))
                tips.append(P[bverts])
            tips = np.array(tips)
            # tip = blade vertex farthest from the part centroid in the rest pose
            far = np.argmax(np.linalg.norm(P0[bverts] - P0[bverts].mean(0), axis=1))
            sp = np.r_[0, np.linalg.norm(np.diff(tips[:, far], axis=0), axis=1)]
            apex = int(np.argmax(sp))
            res[role] = dict(sid=sid, cycles=len(percyc), apex=apex, grid=grid.round(3).tolist(),
                             at_apex={str(y): round(float(grid[apex, j]), 3) for j, y in enumerate(YAWS)},
                             edge_on_share=round(float((grid < 0.30).mean()), 3),
                             edge_on_share_apex_pm3=round(float((grid[max(apex - 3, 0):apex + 4] < 0.30).mean()), 3),
                             mean_ratio=round(float(grid.mean()), 3))
            print(f'{label:26s} {role:15s} cycles {len(percyc):3d} apex c{apex:3d}  edge-on {res[role]["edge_on_share"]:.2f} '
                  f'(apex+-3: {res[role]["edge_on_share_apex_pm3"]:.2f})  at apex ' + ' '.join(f'{y}:{v:.2f}' for y, v in res[role]['at_apex'].items()), flush=True)
            rows.append((label, role, grid, apex))
        out[label] = dict(key=key, bone=bone, blade_faces=int(len(faces)), seqs=res)
    R.jdump(R.DATA / 'weapon-orient.json', out)
    return rows


def panel(rows):
    cw = 4; H = 8 * 18; pad = 10
    W = 1800
    im = Image.new('RGB', (W, 60 + len(rows) * (H + 40)), (16, 15, 14)); d = ImageDraw.Draw(im)
    d.text((10, 8), 'Weapon broad-face visibility by camera yaw (rows) and cycle (columns): bright = face-on to the camera, dark red = EDGE-ON (<0.30). '
                    'Pitch 128; yaw relative to the boss facing (0 front, 512/1536 side, 1024 rear). White tick = apex (peak tip speed).',
           font=R.font(16, True), fill=(240, 232, 214))
    y = 46
    for label, role, g, apex in rows:
        d.text((10, y + 2), f'{label} - {role}', font=R.font(15, True), fill=(255, 196, 120) if 'Kaelith' in label else (150, 220, 255))
        for j, yaw in enumerate(YAWS): d.text((10, y + 22 + j * 18), f'yaw {yaw}', font=R.font(12), fill=(200, 200, 190))
        x0 = 90; cw = max(2, min(8, (W - x0 - 20) // g.shape[0]))
        for c in range(g.shape[0]):
            for j in range(len(YAWS)):
                v = g[c, j]
                col = (int(150 + 60 * v), 30, 30) if v < 0.30 else (int(60 + 195 * v), int(60 + 180 * v), int(50 + 120 * v))
                d.rectangle((x0 + c * cw, y + 22 + j * 18, x0 + (c + 1) * cw - 1, y + 22 + j * 18 + 16), fill=col)
        d.line((x0 + apex * cw + cw // 2, y + 18, x0 + apex * cw + cw // 2, y + 22 + 8 * 18), fill=(255, 255, 255), width=2)
        y += H + 40
    return im


if __name__ == '__main__':
    rows = run()
    pn = panel(rows); pn.save(R.WORK / 'panel-weapon.png')
    base = Image.open(R.WORK / 'board-02-base.png')
    pn = pn.resize((base.width, int(pn.height * base.width / pn.width)), Image.LANCZOS)
    out = Image.new('RGB', (base.width, base.height + pn.height), (16, 15, 14)); out.paste(base, (0, 0)); out.paste(pn, (0, base.height))
    dst = R.RENDER / 'board-02-humanoid-autopsy-kaelith-sol-vardorvis.png'; out.save(dst); print('wrote', dst, out.size)
