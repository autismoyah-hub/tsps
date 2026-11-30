"""choreo.py : Part B, multi-attack choreography forensics (measures + board 03).

For every attack, every 20 ms cycle, posed exactly as the client poses it (bmlib), silhouettes from the own id-raster at
the review lens (cell 160, figure fitted on the idle pose so every frame of a boss shares one scale):
  D_idle(c, yaw)    1 - IoU(silhouette at cycle c, idle frame 0)            how far the pose has left the idle outline
  read_cycle        first cycle where D_idle >= 0.25 at the 3/4 yaw (256): when a watcher can SEE an attack has begun
  read_yaws_apex    D_idle at the apex at yaws 0 / 256 / 512 / 1024 (front, 3/4, side, rear): readable from every side?
  D_AB_first10      max over cycles 0..9 of 1 - IoU(attack A at c, attack B at c), yaws 256 and 512 (pairs of one boss)
  D_AB_windup       1 - IoU(A at its wind-up, B at its wind-up)
  windup            cycle (before the apex) where the silhouette is farthest from idle  (the anticipation pose)
  apex              cycle of peak TIP speed (tip = vertex with the longest path over the attack)
  open_ratio        hull area at wind-up / idle hull area (yaw 256)  -  body OPENING on anticipation
  close_ratio       hull area at apex+2 / hull area at wind-up       -  CLOSING on the strike
  top_range         (max - min) of the pose top over the attack / idle top (elevation change)
  dip               idle centroid height - lowest centroid height in [apex-2, apex+6]   (% of idle top) : weight drop
  lunge             centroid travel toward the target (-z) from idle to apex+2 (% of idle top)          : weight transfer
  hold_after        cycles in [apex+1, apex+12] with body speed < 15% of the attack's peak body speed  : impact freeze
  snap              body speed 2 cycles after the apex / at the apex (low = a hard stop)
  reach_fwd/side    how far the extreme vertex gets beyond the idle pose's forward-most (-z, toward the target) /
                    side-most (|x|) vertex, % of idle top
Writes data/choreo.json and board-03-attack-choreography.png.
"""
import sys, pathlib, json, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, cv2, r4lib as R
from PIL import Image, ImageDraw

ATTACKS = {
    'kaelith3': [('Eclipse Cleave', 21252), ('Solar Nova', 21253)],
    'vaelgor': [('Wing-Slam & Jaw Rend', 28282), ('Caldera Roar & Ash-Wing Sweep', 28283)],
    'kragox': [('Dual Crusher Cleave', 28272), ('Caldera Tail Volley', 28273)],
    'sol': [('spear', 10883), ('shield bash', 10885), ('triple', 10887), ('grapple', 10884)],
    'vardorvis': [('axe slash', 10340), ('head dash', 10341)],
    'vorkath': [('claw swipe', 7951), ('breath', 7952), ('fireball', 7960)],
    'araxxor': [('melee jab', 11480), ('enraged cleave', 11487), ('acid special', 11476)],
}
NAME = dict(kaelith3='Kaelith v3 [ours, Usable]', vaelgor='Vaelgor [ours, Clearly below]', kragox='Kragox [ours, Strong/Yes]',
            sol='Sol Heredit', vardorvis='Vardorvis', vorkath='Vorkath', araxxor='Araxxor')
SCELL = (160, 160); YAWS = [0, 256, 512, 1024]


def hull_area(mask):
    ys, xs = np.nonzero(mask)
    if len(xs) < 3: return 0.0
    return float(cv2.contourArea(cv2.convexHull(np.stack([xs, ys], 1).astype(np.int32))))


def iou(a, b):
    u = (a | b).sum(); return float((a & b).sum() / u) if u else 1.0


class Sub:
    def __init__(self, key):
        self.key = key; self.m = R.M.load(key)
        self.idle_sid = R.stand_sid(key)
        self.P0, self.al0 = R.pose(key, self.idle_sid, 0)
        self.zoom, self.aim = R.fit(key, self.P0, SCELL, 0.55)
        self.top0 = self.P0[:, 1].max(); self.h0 = self.P0[:, 1].max() - self.P0[:, 1].min()
        self._mk = {}

    def mask(self, P, al, yaw):
        return R.raster(self.key, P, al, yaw, self.zoom, self.aim, SCELL, 'id') >= 0

    def idle_mask(self, yaw):
        if yaw not in self._mk: self._mk[yaw] = self.mask(self.P0, self.al0, yaw)
        return self._mk[yaw]


def analyse(sub, name, sid):
    r = R.M.track(sub.key, sid); pc = R.M.per_cycle(r); T = len(pc)
    poses = r['poses']; al = r['alphas']
    Ps = np.array([poses[k] for k in pc])                               # (T, nv, 3) per cycle
    disp = np.linalg.norm(Ps - sub.P0[None], axis=2)
    tip = int(np.argmax(np.linalg.norm(np.diff(Ps, axis=0), axis=2).sum(0)))
    tsp = np.r_[0, np.linalg.norm(np.diff(Ps[:, tip], axis=0), axis=1)]
    bsp = np.r_[0, np.linalg.norm(np.diff(Ps, axis=0), axis=2).mean(1)]
    apex = int(np.argmax(tsp))
    D = {y: [] for y in YAWS}; area = []
    masks256 = []; masks512 = []
    for c in range(T):
        k = pc[c]
        for y in YAWS:
            mk = sub.mask(poses[k], al[k], y)
            D[y].append(1 - iou(mk, sub.idle_mask(y)))
            if y == 256: area.append(hull_area(mk)); masks256.append(mk)
            if y == 512: masks512.append(mk)
    D = {y: np.array(v) for y, v in D.items()}
    # wind-up = the cocked pose: before the apex, the cycle where the tip is farthest from where it is at the apex
    pre = np.linalg.norm(Ps[:max(apex - 1, 1), tip] - Ps[apex, tip], axis=1)
    windup = int(np.argmax(pre)) if len(pre) else 0
    read = next((c for c in range(T) if D[256][c] >= 0.25), None)
    a0 = hull_area(sub.idle_mask(256))
    cen = Ps.mean(1)
    lo, hi = max(apex - 2, 0), min(apex + 7, T)
    a2 = min(apex + 2, T - 1)
    fwd0 = (-sub.P0[:, 2]).max(); side0 = np.abs(sub.P0[:, 0]).max()
    reach_f = float(((-Ps[:, :, 2]).max(1).max() - fwd0) / sub.top0 * 100)
    reach_s = float((np.abs(Ps[:, :, 0]).max(1).max() - side0) / sub.top0 * 100)
    hold = int((bsp[apex + 1:apex + 13] < 0.15 * bsp.max()).sum())
    res = dict(sid=sid, cycles=T, apex=apex, windup=windup, read_cycle=read,
               read_yaws_apex={str(y): round(float(D[y][apex]), 3) for y in YAWS},
               read_yaws_max={str(y): round(float(D[y].max()), 3) for y in YAWS},
               open_ratio=round(area[windup] / max(a0, 1), 3), close_ratio=round(area[a2] / max(area[windup], 1), 3),
               top_range=round(float((Ps[:, :, 1].max(1).max() - Ps[:, :, 1].max(1).min()) / sub.top0), 3),
               dip=round(float((cen[0, 1] - cen[lo:hi, 1].min()) / sub.top0 * 100), 2),
               lunge=round(float((cen[0, 2] - cen[a2, 2]) / sub.top0 * 100), 2),
               hold_after=hold, snap=round(float(bsp[a2] / max(bsp[apex], 1e-9)), 3), reach_fwd=round(reach_f, 1), reach_side=round(reach_s, 1),
               D256=D[256].round(3).tolist(), D512=D[512].round(3).tolist(), tsp=(tsp / max(tsp.max(), 1e-9)).round(3).tolist(),
               bsp=(bsp / max(bsp.max(), 1e-9)).round(3).tolist(), top=(Ps[:, :, 1].max(1) / sub.top0).round(3).tolist())
    return res, masks256, masks512, pc, r


def entry_at(r, c):
    if r['kind'] == 'weighted': return int(min(c, r['total'] - 1))
    for k, (t0, n) in enumerate(zip(r['t0'], r['lengths'])):
        if t0 <= c < t0 + n: return k
    return len(r['lengths']) - 1


def run():
    out = {}; films = {}
    for key, atks in ATTACKS.items():
        sub = Sub(key); out[key] = {}; mm = {}
        for name, sid in atks:
            res, m256, m512, pc, r = analyse(sub, name, sid)
            out[key][name] = res; mm[name] = (m256, m512); films[(key, name)] = (sub, sid, r, res)
            print(f"{key:9s} {name:30s} T{res['cycles']:4d} read c{res['read_cycle']} windup c{res['windup']} apex c{res['apex']} "
                  f"open {res['open_ratio']:.2f} close {res['close_ratio']:.2f} top {res['top_range']:.2f} dip {res['dip']:.1f} lunge {res['lunge']:.1f} "
                  f"hold {res['hold_after']} snap {res['snap']:.2f} reach f{res['reach_fwd']:.0f} s{res['reach_side']:.0f} | apex D " + '/'.join(f"{v:.2f}" for v in res['read_yaws_apex'].values()), flush=True)
        names = list(mm); pairs = {}
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                A, Bm = mm[names[i]], mm[names[j]]
                n10 = min(10, len(A[0]), len(Bm[0]))
                f10 = max(max(1 - iou(A[0][c], Bm[0][c]), 1 - iou(A[1][c], Bm[1][c])) for c in range(n10))
                wa, wb = out[key][names[i]]['windup'], out[key][names[j]]['windup']
                wd = 1 - iou(A[0][wa], Bm[0][wb])
                ap = 1 - iou(A[0][out[key][names[i]]['apex']], Bm[0][out[key][names[j]]['apex']])
                pairs[f'{names[i]} | {names[j]}'] = dict(D_AB_first10=round(f10, 3), D_AB_windup=round(wd, 3), D_AB_apex=round(ap, 3))
                print(f'   pair {names[i]} | {names[j]}: first10 {f10:.2f} windup {wd:.2f} apex {ap:.2f}')
        out[key]['_pairs'] = pairs
    R.jdump(R.DATA / 'choreo.json', out)
    return out, films


# ------------------------------------------------------------------------------------------------ board
FW = 190
def strip(sub, sid, r, res):
    T = res['cycles']; a = res['apex']; w = res['windup']
    cyc = [('idle', None), ('c4', min(4, T - 1)), ('wind-up', w), ('apex', a), ('impact+3', min(a + 3, T - 1)), ('recovery', min((a + T) // 2, T - 1))]
    cell = (FW, FW)
    P, _ = R.pose(sub.key, sub.idle_sid, 0)
    zoom, aim = R.fit(sub.key, P, cell, 0.80)
    rows = [f'seq:{sub.idle_sid}:0' if c is None else f'seq:{sid}:{entry_at(r, c)}' for _, c in cyc]
    ims = R.client_draw(sub.key, rows, yaw=256, zoom=zoom, cell=cell, aim=aim)
    out = []
    for (lab, c), im in zip(cyc, ims):
        out.append(R.label(im, f'{lab}' + ('' if c is None else f' c{c}'), 12))
    return out


def curves(res, W=430, H=FW):
    im = Image.new('RGB', (W, H), (26, 24, 22)); d = ImageDraw.Draw(im)
    T = res['cycles']; X = lambda c: 8 + (W - 16) * c / max(T - 1, 1); Y = lambda v: H - 14 - (H - 30) * min(max(v, 0), 1)
    d.line((8, Y(0.25), W - 8, Y(0.25)), fill=(70, 70, 60))
    for key, col in (('bsp', (120, 170, 255)), ('tsp', (255, 170, 90)), ('D256', (120, 230, 140)), ('D512', (60, 140, 80))):
        v = res[key]; d.line([(X(c), Y(x)) for c, x in enumerate(v)], fill=col, width=2)
    for c, col in ((res['windup'], (255, 255, 120)), (res['apex'], (255, 90, 90))):
        d.line((X(c), 12, X(c), H - 12), fill=col, width=1)
    if res['read_cycle'] is not None: d.line((X(res['read_cycle']), H - 20, X(res['read_cycle']), H - 4), fill=(255, 255, 255), width=3)
    d.text((8, 2), 'tip spd  body spd  D_idle 3/4  D_idle side   | wind-up  | apex  ', font=R.font(11), fill=(210, 205, 190))
    d.text((8, 2), 'tip spd', font=R.font(11), fill=(255, 170, 90))
    return im


def board(out, films):
    rows = []
    W = 6 * (FW + 4) + 440 + 470
    for (key, name), (sub, sid, r, res) in films.items():
        st = strip(sub, sid, r, res); cv = curves(res)
        row = Image.new('RGB', (W, FW + 6), (16, 15, 14))
        for i, t in enumerate(st): row.paste(t, (i * (FW + 4), 3))
        row.paste(cv, (6 * (FW + 4) + 4, 3))
        d = ImageDraw.Draw(row); x = 6 * (FW + 4) + 444
        ours = key in ('kaelith3', 'vaelgor', 'kragox')
        d.text((x, 6), f'{NAME[key]}', font=R.font(15, True), fill=(255, 196, 120) if ours else (150, 220, 255))
        d.text((x, 26), f'{name}  (seq {sid}, {res["cycles"]} c)', font=R.font(14, True), fill=(240, 232, 214))
        ry = res['read_yaws_apex']
        lines = [f"reads at c{res['read_cycle']}   wind-up c{res['windup']}   apex c{res['apex']}",
                 f"open x{res['open_ratio']:.2f} -> close x{res['close_ratio']:.2f}   top range {res['top_range']:.2f}",
                 f"weight: dip {res['dip']:.1f}% lunge {res['lunge']:.1f}%   hold {res['hold_after']}c  snap {res['snap']:.2f}",
                 f"apex vs idle: front {ry['0']:.2f}  3/4 {ry['256']:.2f}  side {ry['512']:.2f}  rear {ry['1024']:.2f}",
                 f"reach beyond idle: toward target {res['reach_fwd']:.0f}%  sideways {res['reach_side']:.0f}%"]
        for i, t in enumerate(lines): d.text((x, 50 + 22 * i), t, font=R.font(13), fill=(225, 220, 205))
        rows.append(row)
    pair_lines = []
    for key in ATTACKS:
        for p, v in out[key]['_pairs'].items():
            pair_lines.append(f"{NAME[key]:30s} {p:62s} first-10c {v['D_AB_first10']:.2f}  wind-up {v['D_AB_windup']:.2f}  apex {v['D_AB_apex']:.2f}")
    head = Image.new('RGB', (W, 50), (16, 15, 14)); dh = ImageDraw.Draw(head)
    dh.text((10, 8), 'R4 board 03 - attack choreography: every attack of Kaelith v3 / Vaelgor / Kragox beside Sol, Vardorvis, Vorkath, Araxxor (client pictures, front 3/4 yaw 256, one scale per boss)',
            font=R.font(22, True), fill=(240, 232, 214))
    foot = Image.new('RGB', (W, 30 + 19 * len(pair_lines) + 70), (24, 22, 20)); df = ImageDraw.Draw(foot)
    df.text((10, 6), 'Distinctness between one boss\'s attacks (1 - IoU of silhouettes; >= 0.30 reads as a different move):', font=R.font(15, True), fill=(240, 232, 214))
    for i, t in enumerate(pair_lines): df.text((10, 30 + 19 * i), t, font=R.font(13), fill=(225, 220, 205))
    df.text((10, 36 + 19 * len(pair_lines)), 'D_idle = 1 - IoU(pose silhouette, idle silhouette). dip / lunge in % of idle top. hold = cycles in the 12 after the apex with body speed < 15% of peak. '
             'snap = body speed 2 cycles after apex / at apex. All rules drawn from this board are UNTESTED. Private: cache-derived.', font=R.font(13), fill=(200, 195, 180))
    img = Image.new('RGB', (W, head.height + sum(r.height for r in rows) + foot.height), (16, 15, 14))
    y = 0
    for b in [head] + rows + [foot]: img.paste(b, (0, y)); y += b.height
    dst = R.RENDER / 'board-03-attack-choreography.png'; img.save(dst); print('wrote', dst, img.size)


if __name__ == '__main__':
    out, films = run()
    board(out, films)
