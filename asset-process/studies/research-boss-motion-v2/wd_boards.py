"""Diagnosis boards for the walk / death / idle / attack study (private: cache-derived pictures).

usage: wd_boards.py [walk] [death] [idle] [attack]   -> boards/board-*.png (this folder) and a copy in render/research-boss-motion-v2-proof/
Pictures are the client's own (asset_npc.exe draw: the NPC path, pitch 128, close camera; cache or our packed copy).
Curves are this folder's measurements (data/wd-*.json, data/wdcurves-*.json, written by wd_measure.py).
"""
import sys, json, hashlib, shutil, pathlib
import numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wdlib as W
M = W.M
import inscene_boss as I

TILES = W.WORK / 'tiles'; TILES.mkdir(exist_ok=True)
SURF = (24, 25, 28); PANEL = (36, 34, 32); INK = (236, 236, 236); INK2 = (160, 164, 168); GRID = (62, 60, 57)
REAL_C = (90, 160, 240); OURS_C = (240, 150, 60); FOOT2 = (120, 220, 160); WARN = (235, 98, 99)
F = lambda n, b=False: I.font(n, b)


def wd(key): return json.loads((W.DATA / f'wd-{key}.json').read_text())
def wdc(key): return json.loads((W.DATA / f'wdcurves-{key}.json').read_text())
def seqd(key, role, n=0):
    d = wd(key); s = [x for x in d['seqs'].values() if x['role'] == role]
    return s[n] if len(s) > n else None


def render(key, rows, cell=(150, 190), yaw=192, fill=0.80):
    """client pictures (rows = seq:SID:ENTRY), zoom so the stand height fills `fill` of the cell"""
    s = M.SUBJECTS[key]; d = wd(key)
    H = d['H']
    m = M.load(key)
    st = W.seq_of_role(key, 'stand')['sid']; r = M.track(key, st); P0 = r['poses'][r['order'][0]]
    ext = np.ptp(P0, 0); wide = 0.8 * max(ext[0], ext[2])
    zoom = int(512 * max(H / (fill * cell[1]), wide / (0.95 * cell[0])))
    name = hashlib.md5(f"{s['cache']}|{s['npc']}|{rows}|{zoom}|{yaw}|{cell}".encode()).hexdigest()[:16]
    png = TILES / f'{name}.png'
    if not png.exists():
        bmp = TILES / f'{name}.bmp'
        M.run([M.NPC_EXE, s['cache'], 'draw', bmp, 'rows=' + ','.join(rows), f'zoom={zoom}', 'pitch=128', f'yaw={yaw}',
               f'cell={cell[0]}x{cell[1]}', f"aim={int(H / 2)}", f"npc:{s['npc']}"])
        Image.open(bmp).convert('RGB').save(png); bmp.unlink()
    im = Image.open(png).convert('RGB')
    return [im.crop((0, k * cell[1], cell[0], (k + 1) * cell[1])) for k in range(len(rows))]


def entry_at(key, sid, cycle):
    r = M.track(key, sid)
    if r['kind'] == 'weighted': return int(min(cycle, r['total'] - 1))
    for k, (t0, n) in enumerate(zip(r['t0'], r['lengths'])):
        if t0 <= cycle < t0 + n: return k
    return len(r['lengths']) - 1


def frames_at(key, sid, cycles, yaw=192, cell=(150, 190)):
    return render(key, [f'seq:{sid}:{entry_at(key, sid, c)}' for c in cycles], cell=cell, yaw=yaw)


def plot(draw, box, series, ylim=None, xlab=None, marks=(), hline=None, title=None, T=None, vlines=()):
    """series: [(values, colour, width)]"""
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=PANEL)
    allv = np.concatenate([np.asarray(v, float) for v, _, _ in series if len(v)])
    lo, hi = (float(allv.min()), float(allv.max())) if ylim is None else ylim
    if hi - lo < 1e-9: hi = lo + 1
    n = T or max(len(v) for v, _, _ in series)
    X = lambda i: x0 + 4 + (x1 - x0 - 8) * i / max(n - 1, 1)
    Y = lambda v: y1 - 4 - (y1 - y0 - 8) * (v - lo) / (hi - lo)
    if hline is not None and lo <= hline <= hi: draw.line([(x0, Y(hline)), (x1, Y(hline))], fill=GRID, width=1)
    for c, col in vlines: draw.line([(X(c), y0), (X(c), y1)], fill=col, width=1)
    for v, col, w in series:
        pts = [(X(i), Y(float(a))) for i, a in enumerate(v)]
        if len(pts) > 1: draw.line(pts, fill=col, width=w)
    for i, txt, col in marks:
        draw.ellipse([X(i) - 3, y0 + 3, X(i) + 3, y0 + 9], fill=col)
    if title: draw.text((x0 + 6, y0 + 3), title, font=F(12), fill=INK2)
    draw.text((x1 - 60, y0 + 3), f'{hi:.1f}', font=F(11), fill=INK2); draw.text((x1 - 60, y1 - 16), f'{lo:.1f}', font=F(11), fill=INK2)


def save(page, name):
    out = W.BOARDS / name; page.save(out)
    W.PROOF.mkdir(parents=True, exist_ok=True); shutil.copy(out, W.PROOF / name)
    print(out)


NAMES = {'archon_b': 'OURS · Kaelith Arm B', 'branda': 'Branda 12596', 'tekton': 'Tekton 7541', 'sol': 'Sol Heredit 12821',
         'akkha': 'Akkha 11789', 'vardorvis': 'Vardorvis 12223', 'nex': 'Nex 11278', 'araxxor': 'Araxxor 13668'}


# ------------------------------------------------------------------------------------------------ walk
def board_walk():
    keys = ['archon_b', 'branda', 'tekton', 'sol', 'nex', 'vardorvis']
    NPH = 8; cell = (130, 170)
    rowh = cell[1] + 150
    Wd = 230 + NPH * cell[0] + 20
    page = Image.new('RGB', (Wd, 90 + rowh * len(keys)), SURF); d = ImageDraw.Draw(page)
    d.text((14, 10), 'WALK · profile, 8 evenly spaced moments of one loop (client pictures) · feet and hips measured on every 20 ms cycle', font=F(22, True), fill='white')
    d.text((14, 44), 'Lower plots: each foot\'s sole height (% H, 0 = its lowest) - a planted foot is a FLAT line at 0 for about half the loop; '
                     'hip-band height (% H, white). Ticks under the pictures = frame changes.', font=F(14), fill=INK2)
    y = 90
    for key in keys:
        q = seqd(key, 'walk'); c = wdc(key)[str(q['sid'])]; T = q['cycles']
        cyc = [round(i * T / NPH) for i in range(NPH)]
        ims = frames_at(key, q['sid'], cyc, yaw=512, cell=cell)
        col = OURS_C if key == 'archon_b' else REAL_C
        d.text((14, y + 4), NAMES[key], font=F(16, True), fill=col)
        holds = q.get('holds')
        info = [f"{T} cycles · holds {sorted(set(holds)) if holds else 'every cycle (weighted)'}",
                f"foot on floor {q.get('ground_frac', 0):.0%} of loop",
                f"stance wobble {q.get('stance_flat_pct', 0):.1f}% H",
                f"stride/travel {q.get('stride_over_travel', 0):.2f}",
                f"slide x{q.get('slide_ratio', 0):.2f} travel",
                f"bounce {q['hip_bounce_pct']:.1f}% H"]
        for i, t in enumerate(info): d.text((14, y + 28 + 18 * i), t, font=F(13), fill=WARN if key == 'archon_b' and i in (1, 2, 3, 4) else INK2)
        for i, im in enumerate(ims):
            page.paste(im, (230 + i * cell[0], y))
            d.text((230 + i * cell[0] + 4, y + 2), f'c{cyc[i]}', font=F(11), fill=INK2)
        # frame-change ticks
        if holds:
            t = 0
            for h in holds:
                X = 230 + (NPH * cell[0]) * t / T; d.line([(X, y + cell[1]), (X, y + cell[1] + 6)], fill=INK2); t += h
        feet = c.get('feet', [])
        ser = [(f['sole'], col if i == 0 else FOOT2, 2) for i, f in enumerate(feet[:2])]
        plot(d, (230, y + cell[1] + 10, 230 + NPH * cell[0] // 2 - 6, y + rowh - 8), ser, title='sole height, % H (both feet)', T=T, hline=0)
        plot(d, (230 + NPH * cell[0] // 2 + 6, y + cell[1] + 10, 230 + NPH * cell[0], y + rowh - 8),
             [(c['curves']['hip_h'], INK, 2)] + [(f['z'], col if i == 0 else FOOT2, 1) for i, f in enumerate(feet[:2])],
             title='hip height (white) and foot fore-aft (% H)', T=T, hline=0)
        y += rowh
    save(page, 'board-v2-walk.png')


# ------------------------------------------------------------------------------------------------ death
def board_death():
    keys = ['archon_b', 'tekton', 'sol', 'vardorvis', 'nex', 'branda']
    NPH = 9; cell = (130, 170)
    rowh = cell[1] + 120
    Wd = 230 + NPH * cell[0] + 20
    page = Image.new('RGB', (Wd, 90 + rowh * len(keys)), SURF); d = ImageDraw.Draw(page)
    d.text((14, 10), 'DEATH · 9 moments (start, 10/25/50/75/90 % of the top\'s drop, the end) · front 3/4 · client pictures', font=F(22, True), fill='white')
    d.text((14, 44), 'Curve: top height (% of standing top) over the whole death; red line = 25 % H; dotted = opacity (classic alpha); '
                     'ticks = frame changes (their spacing = the hold).', font=F(14), fill=INK2)
    y = 90
    for key in keys:
        q = seqd(key, 'death'); c = wdc(key)[str(q['sid'])]; T = q['cycles']
        top = np.array(c['top_curve']); drop = top[0] - top; tot = max(drop.max(), 1e-6)
        pick = lambda f: int(np.argmax(drop >= f * tot))
        cyc = sorted(set([0] + [pick(f) for f in (0.1, 0.25, 0.5, 0.75, 0.9)] + [min(T - 1, int(q['t90']) + (T - int(q['t90'])) // 2), T - 1]))
        for extra in np.linspace(0, T - 1, 4 * NPH).astype(int):       # pad to NPH moments, evenly, without repeats
            if len(cyc) >= NPH: break
            if all(abs(int(extra) - c) > T / (2 * NPH) for c in cyc): cyc = sorted(set(cyc + [int(extra)]))
        cyc = sorted(cyc)[:NPH]
        ims = frames_at(key, q['sid'], cyc, yaw=256, cell=cell)
        col = OURS_C if key == 'archon_b' else REAL_C
        d.text((14, y + 4), NAMES[key], font=F(16, True), fill=col)
        info = [f"{T} cycles ({T * 0.02:.1f} s)", f"final top {q['final_top_pct']:.0f}% · opacity {q['opacity_final']:.2f}",
                f"stagger speed {q['stagger_activity']:.2f}% H/c", f"holds pre/fall/post {fmt(q.get('hold_pre'))}/{fmt(q.get('hold_fall'))}/{fmt(q.get('hold_post'))}",
                f"bend at tip-over {q['nonrigid_at_theta_pct']:.0f}% H", f"drops: {q['n_drop_stages']}"]
        for i, t in enumerate(info): d.text((14, y + 28 + 18 * i), t, font=F(13), fill=INK2)
        for i, im in enumerate(ims):
            page.paste(im, (230 + i * cell[0], y)); d.text((230 + i * cell[0] + 4, y + 2), f'c{cyc[i]}', font=F(11), fill=INK2)
        vl = []
        if q.get('holds'):
            t = 0
            for h in q['holds']: vl.append((t, GRID)); t += h
        box = (230, y + cell[1] + 8, 230 + NPH * cell[0], y + rowh - 8)
        plot(d, box, [(top, col, 2)], ylim=(0, 125), T=T, vlines=vl, hline=25, title='top height % / opacity x100 (dotted)')
        x0, y0, x1, y1 = box
        Y = lambda v: y1 - 4 - (y1 - y0 - 8) * v / 125
        d.line([(x0, Y(25)), (x1, Y(25))], fill=WARN)
        op = np.array(c['opacity_curve']) * 100
        for i in range(0, T, 3): d.point((x0 + 4 + (x1 - x0 - 8) * i / max(T - 1, 1), Y(op[i])), fill=INK)
        y += rowh
    save(page, 'board-v2-death.png')


def fmt(v): return '-' if v is None else f'{v:.1f}'


# ------------------------------------------------------------------------------------------------ idle
def board_idle():
    keys = ['archon_b', 'branda', 'nex', 'tekton']
    cell = (150, 190); NPH = 6
    rowh = cell[1] + 130
    Wd = 230 + NPH * cell[0] + 20
    page = Image.new('RGB', (Wd, 110 + rowh * len(keys)), SURF); d = ImageDraw.Draw(page)
    d.text((14, 10), 'IDLE · weapon tip and body: how far they jump on each SHOWN frame (one bar per frame, in order)', font=F(22, True), fill='white')
    d.text((14, 44), 'Even bars = smooth breathing. Alternating tall / zero bars = the joints tick one integer unit on some frames and none on '
                     'others: the tip twitches.\nPictures: 6 moments, profile (the Stage-4 "profile break"). '
                     "Each row's bars use that row's own scale (max printed).", font=F(14), fill=INK2)
    y = 110
    for key in keys:
        q = seqd(key, 'stand'); T = q['cycles']
        cyc = [round(i * T / NPH) for i in range(NPH)]
        ims = frames_at(key, q['sid'], cyc, yaw=512, cell=cell)
        col = OURS_C if key == 'archon_b' else REAL_C
        d.text((14, y + 4), NAMES[key], font=F(16, True), fill=col)
        tip = q.get('tip', {})
        info = [f"{T} cycles · holds {sorted(set(q['holds'])) if q.get('holds') else 'w'}", f"profile break {q['break_512']:.2f}",
                f"speed unevenness {q['rate_stutter']:.2f}", f"tip still on {tip.get('still_frames')}/{tip.get('frames')} frames",
                f"tip jump CV {tip.get('step_cv', 0):.2f}", f"loop seam {q['seam_ratio']:.2f}"]
        for i, t in enumerate(info): d.text((14, y + 28 + 18 * i), t, font=F(13), fill=INK2)
        for i, im in enumerate(ims): page.paste(im, (230 + i * cell[0], y))
        # bars of the tip jump per shown frame and the body step
        body, reg, src, P0, H = __import__('wd_measure').common(key)
        r = M.track(key, q['sid']); P = r['poses']; pc = M.per_cycle(r)
        seq = [pc[0]] + [pc[t] for t in range(1, len(pc)) if pc[t] != pc[t - 1]]
        if len(seq) > 1 and seq[-1] == seq[0]: seq = seq[:-1]
        import wd_measure as D
        tv, _ = D.tip_vertex(P0, body, reg, H)
        js = [np.linalg.norm(P[seq[(k + 1) % len(seq)], tv] - P[seq[k], tv]) / H * 100 for k in range(len(seq))]
        bs = [np.linalg.norm(P[seq[(k + 1) % len(seq)], body] - P[seq[k], body], axis=-1).mean() / H * 100 for k in range(len(seq))]
        bx = (230, y + cell[1] + 8, 230 + NPH * cell[0], y + rowh - 8)
        d.rectangle(bx, fill=PANEL)
        mx = max(max(js), 0.5)
        n = len(js); bw = (bx[2] - bx[0] - 8) / n
        for k, (a, b2) in enumerate(zip(js, bs)):
            xa = bx[0] + 4 + k * bw
            d.rectangle([xa, bx[3] - 4 - (bx[3] - bx[1] - 24) * a / mx, xa + bw * 0.45, bx[3] - 4], fill=col)
            d.rectangle([xa + bw * 0.5, bx[3] - 4 - (bx[3] - bx[1] - 24) * b2 / mx, xa + bw * 0.9, bx[3] - 4], fill=INK2)
        d.text((bx[0] + 6, bx[1] + 3), f'per shown frame: weapon tip jump (colour) and mean body step (grey), % H · max {mx:.2f}', font=F(12), fill=INK2)
        y += rowh
    save(page, 'board-v2-idle.png')


# ------------------------------------------------------------------------------------------------ attack
def board_attack():
    rows = [('archon_b', 28252), ('archon_b', 28253), ('branda', 11974), ('branda', 11982), ('sol', 10883), ('nex', 9180), ('tekton', 7484)]
    cell = (130, 170); NPH = 7
    rowh = cell[1] + 100
    Wd = 230 + NPH * cell[0] + 20
    page = Image.new('RGB', (Wd, 90 + rowh * len(rows)), SURF); d = ImageDraw.Draw(page)
    d.text((14, 10), 'ATTACKS · when does the WEAPON move fastest compared with the body? (client pictures, front 3/4)', font=F(22, True), fill='white')
    d.text((14, 44), 'Curves over the attack: body speed (white) and weapon-tip speed (colour), each scaled to its own peak; the dots mark the peaks. '
                     'Real hits: tip peak on or just before the body\'s peak.', font=F(14), fill=INK2)
    import wd_measure as D
    y = 90
    for key, sid in rows:
        q = next(x for x in wd(key)['seqs'].values() if x['sid'] == sid); c = wdc(key)[str(sid)]; T = q['cycles']
        cyc = [round(i * (T - 1) / (NPH - 1)) for i in range(NPH)]
        ims = frames_at(key, sid, cyc, yaw=256, cell=cell)
        col = OURS_C if key == 'archon_b' else REAL_C
        d.text((14, y + 4), NAMES[key], font=F(16, True), fill=col)
        tip = q.get('tip', {})
        info = [f"{sid} {q['what']}", f"{T} cycles", f"body peak at {q['peak_pct']:.0f}%",
                f"tip peak at {tip.get('v_peak_cycle_pct', 0):.0f}% ({tip.get('peak_minus_body_peak_pct', 0):+.0f})", f"tip path {tip.get('path_H', 0):.1f} H"]
        for i, t in enumerate(info): d.text((14, y + 28 + 18 * i), t, font=F(13), fill=WARN if key == 'archon_b' and i == 3 and tip.get('peak_minus_body_peak_pct', 0) > 12 else INK2)
        for i, im in enumerate(ims):
            page.paste(im, (230 + i * cell[0], y)); d.text((230 + i * cell[0] + 4, y + 2), f'c{cyc[i]}', font=F(11), fill=INK2)
        tc = np.asarray(c['tip_curve'])
        tv = W.box(np.linalg.norm(np.diff(tc, axis=0, prepend=tc[:1]), axis=1))
        bv = np.asarray(c['speed_curve'])
        sv = lambda v: v / max(v.max(), 1e-9)
        bx = (230, y + cell[1] + 8, 230 + NPH * cell[0], y + rowh - 8)
        plot(d, bx, [(sv(bv), INK, 2), (sv(tv), col, 2)], ylim=(0, 1.05), T=T,
             vlines=[(int(np.argmax(bv)), INK), (int(np.argmax(tv)), col)], title='speed (each / own peak)')
        y += rowh
    save(page, 'board-v2-attack.png')


if __name__ == '__main__':
    which = sys.argv[1:] or ['walk', 'death', 'idle', 'attack']
    for w in which: globals()['board_' + w]()
