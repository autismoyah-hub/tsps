"""Visual boards for the boss-motion study (private: cache-derived pictures).

usage: bm_boards.py [1] [2] [3] [4]   -> <ROOT>/render/research-boss-motion-boards/board-0N-*.png
Pictures of the bosses are the client's own (asset_npc.exe draw, yaw 192, pitch 128, close camera, cache or the
packed copy of our builds). Curves are this folder's measurements (data/measure-*.json, data/curves-*.json).
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, pathlib, hashlib, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bmlib as M

TILES = M.WORK / 'tiles'; TILES.mkdir(exist_ok=True)
SURF = (25, 25, 25); PANEL = (34, 32, 30); INK = (239, 239, 239); INK2 = (156, 156, 156); GRID = (60, 58, 55)
REAL_C = (51, 140, 237); OURS_C = (231, 102, 36)
BEAT_C = dict(anticipation=(51, 140, 237), hold=(210, 142, 5), strike=(235, 98, 99), recovery=(0, 168, 136))


def font(n, bold=False):
    for f in ((_AP.fix(r'<FONT_DIR>\segoeuib.ttf'),) if bold else ()) + (_AP.fix(r'<FONT_DIR>\segoeui.ttf'), _AP.fix(r'<FONT_DIR>\arial.ttf')):
        try: return ImageFont.truetype(f, n)
        except OSError: pass
    return ImageFont.load_default()


F11, F12, F13, F15, F20 = font(11), font(12), font(13), font(15, True), font(20, True)
_meas = {}
def meas(key):
    if key not in _meas:
        _meas[key] = (json.loads((M.DATA / f'measure-{key}.json').read_text()), json.loads((M.DATA / f'curves-{key}.json').read_text()))
    return _meas[key]


def seqm(key, sid):
    d, c = meas(key)
    return [q for q in d['seqs'] if q['sid'] == sid][0], c[str(sid)]


def render(key, rows, cell=(170, 190), yaw=192, fill=0.80):
    """client pictures of rows (seq:ID:FRAME); zoom chosen so the stand height fills `fill` of the cell"""
    s = M.SUBJECTS[key]; d, _ = meas(key)
    span = max(d['top'], d['H'])
    ex = d.get('extent', [0, 0, 0]); wide = 0.8 * max(ex[0], ex[2])        # long or flat creatures fit by width
    zoom = int(512 * max(span / (fill * cell[1]), wide / (0.95 * cell[0])))
    name = hashlib.md5(f"{s['cache']}|{s['npc']}|{rows}|{zoom}|{yaw}|{cell}|aim{int(d['top'])}".encode()).hexdigest()[:16]
    png = TILES / f'{name}.png'
    if not png.exists():
        bmp = TILES / f'{name}.bmp'
        M.run([M.NPC_EXE, s['cache'], 'draw', bmp, 'rows=' + ','.join(rows), f'zoom={zoom}', 'pitch=128', f'yaw={yaw}',
               f'cell={cell[0]}x{cell[1]}', f"aim={int(max(d['top'], 1) / 2)}", f"npc:{s['npc']}"])
        Image.open(bmp).convert('RGB').save(png); bmp.unlink()
    im = Image.open(png).convert('RGB')
    return [im.crop((0, k * cell[1], cell[0], (k + 1) * cell[1])) for k in range(len(rows))]


def entry_at(key, sid, cycle):
    r = M.track(key, sid)
    if r['kind'] == 'weighted': return int(min(cycle, r['total'] - 1))
    for k, (t0, n) in enumerate(zip(r['t0'], r['lengths'])):
        if t0 <= cycle < t0 + n: return k
    return len(r['lengths']) - 1


def stand_sid(key): return [q for q in M.SUBJECTS[key]['seqs'] if q['role'] == 'stand'][0]['sid']


def keycycles(q, curves):
    b = q['beats']; T = q['cycles']; rg = b['ranges']; disp = np.array(curves['disp'])
    a0, a1 = rg['anticipation']
    wind = int(a0 + np.argmax(disp[a0:a1])) if a1 > a0 else 0
    s0, s1 = rg['strike']
    apex = max(s0 - 1, 0)
    strike = min(s1, T - 1)
    rec = min((s1 + T) // 2, T - 1)
    return [('wind-up', wind), ('apex', apex), ('strike', strike), ('recovery', rec)]


def curve_box(draw, box, v, beats=None, marks=(), color=REAL_C, T=None, peak_label=True, scale=None):
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=PANEL)
    T = T or len(v); v = np.asarray(v, float); top = scale or (v.max() if v.max() > 0 else 1)
    X = lambda t: x0 + 4 + (x1 - x0 - 8) * t / max(T, 1)
    Y = lambda val: y1 - 14 - (y1 - y0 - 24) * min(val / top, 1.0)
    if beats:
        for nm, rr in beats['ranges'].items():
            if rr and rr[1] > rr[0]:
                draw.rectangle((X(rr[0]), y0 + 2, X(rr[1]), y1 - 14), fill=tuple(int(c * 0.35 + p * 0.65) for c, p in zip(BEAT_C[nm], PANEL)))
    for t in range(0, T + 1, 30):                                   # server ticks
        draw.line((X(t), y0 + 2, X(t), y1 - 14), fill=GRID)
        draw.text((X(t) + 2, y1 - 13), f'{t // 30}t', fill=INK2, font=F11)
    pts = [(X(t + 0.5), Y(val)) for t, val in enumerate(v)]
    draw.line(pts, fill=color, width=2)
    for lab, c in marks:
        draw.line((X(c + 0.5), y0 + 2, X(c + 0.5), y1 - 14), fill=INK, width=1)
        draw.text((X(c + 0.5) + 2, y0 + 2), lab, fill=INK, font=F11)
    if peak_label: draw.text((x1 - 120, y0 + 2), f'peak {v.max():.1f} %H/cycle', fill=INK2, font=F11)


# ------------------------------------------------------------------------------------------------------ board 1
BOARD1 = [('branda', 11974), ('sol', 10883), ('akkha', 9770), ('nex', 9180), ('tekton', 7484), ('araxxor', 11480),
          ('araxxor', 11487), ('sentinel', 20102), ('unset_b', 29432)]


def board1():
    CW, CH = 170, 190; LW = 250; CHART = 96
    rows = []
    for key, sid in BOARD1:
        q, cv = seqm(key, sid); kc = keycycles(q, cv)
        st = stand_sid(key)
        cells = render(key, [f'seq:{st}:0'] + [f'seq:{sid}:{entry_at(key, sid, c)}' for _, c in kc], (CW, CH))
        rows.append((key, sid, q, cv, kc, cells))
    W = LW + 5 * CW + 20; H = 76 + len(rows) * (CH + CHART + 14) + 40
    im = Image.new('RGB', (W, H), SURF); d = ImageDraw.Draw(im)
    d.text((12, 8), 'Board 1 - attack beats: stand | wind-up | apex (telegraph) | strike | recovery, with the measured speed curve', fill=INK, font=F20)
    d.text((12, 36), 'Client pictures (asset_npc draw, yaw 192). Curve = mean body-vertex speed, 80 ms window, % of boss height per 20 ms cycle.', fill=INK2, font=F12)
    d.text((12, 52), 'Shading = beats (blue anticipation, yellow apex hold, red strike, green recovery); grid = 600 ms server ticks. Last two rows: OUR builds.', fill=INK2, font=F12)
    y = 76
    for key, sid, q, cv, kc, cells in rows:
        ours = M.SUBJECTS[key]['group'] == 'ours'
        b = q['beats']
        d.text((12, y + 4), M.SUBJECTS[key]['name'], fill=OURS_C if ours else INK, font=F15)
        lines = [f"seq {sid}: {q['what']}", f"{q['cycles']} cycles = {q['seconds']:.2f} s = {q['server_ticks']:.1f} ticks",
                 f"holds {q['hold_min']}-{q['hold_max']} cycles ({q['kind']})",
                 f"anticipation {b['anticipation_pct']:.0f}%  hold {b['hold_pct']:.0f}%", f"strike {b['strike_pct']:.0f}%  recovery {b['recovery_pct']:.0f}%",
                 f"snap (peak/median) {q['snap'] or 0:.1f}", f"peak speed {q['v_peak_Hps']:.2f} heights/s",
                 f"silhouette break 1x {q['sil']['1x_192']['break_']:.2f}", f"reach: tip {q['disp_tip_max']:.0f}% H from stand"]
        if ours: lines.append(f"owner: {M.SUBJECTS[key]['verdict']}")
        for i, t in enumerate(lines): d.text((12, y + 26 + 15 * i), t, fill=INK2, font=F12)
        labels = [('stand', 0)] + kc
        for i, c in enumerate(cells):
            x = LW + i * CW; im.paste(c, (x, y))
            lab, cyc = labels[i]
            d.text((x + 4, y + 2), lab if i == 0 else f'{lab}  c{cyc} ({cyc * 20} ms)', fill=INK, font=F11)
        curve_box(d, (LW, y + CH + 2, LW + 5 * CW, y + CH + CHART), cv['v'], b, [(l[0], c) for l, c in zip([x[0] for x in kc], [x[1] for x in kc])],
                  color=OURS_C if ours else REAL_C, T=q['cycles'])
        y += CH + CHART + 14
    out = M.BOARDS / 'board-01-attack-beats.png'; im.save(out); print(out)


# ------------------------------------------------------------------------------------------------------ board 2
def board2():
    CW, CH = 112, 128; LW = 210; SP = 70
    keys = M.REAL + M.OURS
    W = LW + 10 * CW + 3 * 12 + 20; H = 104 + len(keys) * (CH + 30) + 20
    im = Image.new('RGB', (W, H), SURF); d = ImageDraw.Draw(im)
    d.text((12, 8), 'Board 2 - idle (frame 0 | frame of largest outline change), walk (0, 1/4, 1/2, 3/4 of the cycle), death (0, 1/3, 2/3, last)', fill=INK, font=F20)
    d.text((12, 36), 'Client pictures, yaw 192, each boss scaled to its own stand height. Text: measured idle bounce / outline change, walk cycle and bounce,', fill=INK2, font=F12)
    d.text((12, 50), 'death length / final height (ground-clipped). Black figures = faces the death has faded (animated alpha) drawn by the harness on a plain background.', fill=INK2, font=F12)
    xs = dict(idle=LW, walk=LW + 2 * CW + 12, death=LW + 6 * CW + 24)
    for nm, x in xs.items(): d.text((x + 4, 68), {'idle': 'IDLE / STAND', 'walk': 'WALK CYCLE', 'death': 'DEATH'}[nm], fill=INK, font=F13)
    y = 90
    for key in keys:
        s = M.SUBJECTS[key]; dd, cc = meas(key)
        ours = s['group'] == 'ours'
        d.text((12, y + 4), s['name'], fill=OURS_C if ours else INK, font=F13)
        d.text((12, y + 22), f"npc {s['npc']}  {'weighted' if dd['weighted'] else 'classic'}  H {dd['H']:.0f}", fill=INK2, font=F11)
        if ours: d.text((12, y + 37), f"owner: {s['verdict']}"[:34], fill=INK2, font=F11)
        by = {}
        for q in dd['seqs']:
            if 'error' not in q: by.setdefault(q['role'], q)
        st = by['stand']; sid = st['sid']
        brk = int(np.argmin(st['sil']['1x_192']['iou_curve']))
        cells = render(key, [f'seq:{sid}:0', f'seq:{sid}:{entry_at(key, sid, brk)}'], (CW, CH))
        for i, c in enumerate(cells): im.paste(c, (xs['idle'] + i * CW, y))
        d.text((xs['idle'] + 2, y + CH + 2), f"{st['cycles']}c bounce {st['centroid_h_range_pct']:.1f}%H top {st['top_h_range_pct']:.1f}%H", fill=INK2, font=F11)
        d.text((xs['idle'] + 2, y + CH + 15), f"1x change: lag4 {st['sil']['1x_192']['lag4_change']:.2f}, max {st['sil']['1x_192']['break_']:.2f}", fill=INK2, font=F11)
        if 'walk' in by:
            w = by['walk']; T = w['cycles']
            cells = render(key, [f"seq:{w['sid']}:{entry_at(key, w['sid'], int(T * f))}" for f in (0, .25, .5, .75)], (CW, CH))
            for i, c in enumerate(cells): im.paste(c, (xs['walk'] + i * CW, y))
            d.text((xs['walk'] + 2, y + CH + 2), f"cycle {T}c = {T * 20} ms; bounce {w['centroid_h_range_pct']:.1f}%H; outline change lag4 {w['sil']['1x_192']['lag4_change']:.2f}", fill=INK2, font=F11)
            tw = w['regions'].get('torso', {}).get('twist_range_deg')
            d.text((xs['walk'] + 2, y + CH + 15), f"torso twist {tw:.0f} deg; feet drift {w['feet']['median_drift_pct'] or 0:.0f}%H (stepping)" if tw is not None else '', fill=INK2, font=F11)
        else:
            d.text((xs['walk'] + 8, y + CH // 2), 'no walk sequence', fill=INK2, font=F12)
        if 'death' in by:
            de = by['death']; T = de['cycles']
            cells = render(key, [f"seq:{de['sid']}:{entry_at(key, de['sid'], min(int(T * f), T - 1))}" for f in (0, 1 / 3, 2 / 3, 1)], (CW, CH))
            for i, c in enumerate(cells): im.paste(c, (xs['death'] + i * CW, y))
            dt = de['death']
            d.text((xs['death'] + 2, y + CH + 2), f"{T}c = {T * 20 / 1000:.2f} s; 50% drop at {dt.get('t50_pct', 0):.0f}%, 90% at {dt.get('t90_pct', 0):.0f}%", fill=INK2, font=F11)
            d.text((xs['death'] + 2, y + CH + 15), f"final top {dt['final_top_pct']:.0f}% of stand; held {dt['final_hold_cycles']}c; opacity {dt['final_opacity']:.2f}", fill=INK2, font=F11)
            # sparkline of the top height
            tc = np.array(dt['top_curve_pct']); bx = (xs['death'] + 4 * CW + 4, y + 6, xs['death'] + 4 * CW + 4 + SP, y + CH - 6)
            if bx[2] < W:
                d.rectangle(bx, fill=PANEL)
                pts = [(bx[0] + (bx[2] - bx[0]) * t / max(len(tc) - 1, 1), bx[3] - (bx[3] - bx[1]) * max(min(v, 110), 0) / 110) for t, v in enumerate(tc)]
                d.line(pts, fill=OURS_C if ours else REAL_C, width=2)
        else:
            d.text((xs['death'] + 8, y + CH // 2), 'no death sequence', fill=INK2, font=F12)
        y += CH + 30
    out = M.BOARDS / 'board-02-idle-walk-death.png'; im.save(out); print(out)


# ------------------------------------------------------------------------------------------------------ board 3
def attacks():
    out = []
    for key in M.SUBJECTS:
        d, c = meas(key)
        for q in d['seqs']:
            if q.get('role') in M.ATTACK_ROLES and 'error' not in q and q['cycles'] <= 400:
                out.append((key, q, c[str(q['sid'])]))
    return out


def flatfix(key):
    """speeds are % of the boss HEIGHT; for a flat creature (height under 0.3 of its length: the Zodiac ray, 43 units
    thick and 356 long) that inflates them ~8x, so its absolute speeds are drawn per LENGTH instead (marked)."""
    d, _ = meas(key)
    return (d['H'] / d['L'], ' (per length)') if d['H'] / d['L'] < 0.3 else (1.0, '')


def board3():
    A = attacks()
    W, H = 1500, 1500
    im = Image.new('RGB', (W, H), SURF); d = ImageDraw.Draw(im)
    d.text((16, 10), 'Board 3 - speed profiles of attacks: real end-game bosses (blue) against our authored motions (orange)', fill=INK, font=F20)
    d.text((16, 38), 'Speed = mean body-vertex speed over an 80 ms window, in % of the boss height per 20 ms cycle (x50 = heights per second). '
           'Every attack of every subject; attacks longer than 8 s (phase loops) left out.', fill=INK2, font=F12)
    # panel A: normalised speed vs time around the peak
    def panel(box, title):
        d.rectangle(box, fill=PANEL); d.text((box[0] + 8, box[1] + 6), title, fill=INK, font=F15)
    bA = (16, 66, 740, 560); panel(bA, 'A. Speed / its own peak, aligned on the peak (seconds)')
    px0, py0, px1, py1 = bA[0] + 50, bA[1] + 36, bA[2] - 16, bA[3] - 36
    X = lambda s: px0 + (px1 - px0) * (s + 1.6) / 3.2
    Y = lambda v: py1 - (py1 - py0) * v
    for s in np.arange(-1.6, 1.61, 0.4):
        d.line((X(s), py0, X(s), py1), fill=GRID); d.text((X(s) - 10, py1 + 4), f'{s:+.1f}', fill=INK2, font=F11)
    for v in (0, .25, .5, .75, 1):
        d.line((px0, Y(v), px1, Y(v)), fill=GRID); d.text((bA[0] + 8, Y(v) - 7), f'{v:.2f}', fill=INK2, font=F11)
    grid = np.arange(-80, 81); stack = []
    for key, q, c in A:
        v = np.array(c['v']); p = int(v.argmax()); n = v / v.max()
        ours = M.SUBJECTS[key]['group'] == 'ours'
        pts = [(X((t - p) * 0.02), Y(n[t])) for t in range(len(v)) if -80 <= t - p <= 80]
        if not ours:
            stack.append([n[p + g] if 0 <= p + g < len(v) else np.nan for g in grid])
            d.line(pts, fill=(36, 58, 86), width=1)
    med = np.nanmedian(np.array(stack), 0)
    d.line([(X(g * 0.02), Y(m)) for g, m in zip(grid, med) if not np.isnan(m)], fill=REAL_C, width=4)
    for key, q, c in A:
        if M.SUBJECTS[key]['group'] != 'ours': continue
        v = np.array(c['v']); p = int(v.argmax()); n = v / v.max()
        d.line([(X((t - p) * 0.02), Y(n[t])) for t in range(len(v)) if -80 <= t - p <= 80], fill=OURS_C, width=2)
    d.text((px0 + 8, py0 + 4), 'thick blue = median of the real attacks; thin blue = each real attack; orange = ours', fill=INK2, font=F11)
    # panel B: absolute speed vs time from the start
    bB = (760, 66, W - 16, 560); panel(bB, 'B. Absolute speed from the first frame (% H per cycle)')
    qx0, qy0, qx1, qy1 = bB[0] + 50, bB[1] + 36, bB[2] - 16, bB[3] - 36
    vmax = 18.0; tmax = 3.6
    XB = lambda s: qx0 + (qx1 - qx0) * s / tmax; YB = lambda v: qy1 - (qy1 - qy0) * min(v, vmax) / vmax
    for s in np.arange(0, tmax + 0.01, 0.6):
        d.line((XB(s), qy0, XB(s), qy1), fill=GRID); d.text((XB(s) - 8, qy1 + 4), f'{s:.1f}s', fill=INK2, font=F11)
    for v in range(0, 19, 3):
        d.line((qx0, YB(v), qx1, YB(v)), fill=GRID); d.text((bB[0] + 12, YB(v) - 7), str(v), fill=INK2, font=F11)
    for ours in (False, True):
        for key, q, c in A:
            if (M.SUBJECTS[key]['group'] == 'ours') != ours: continue
            v = np.array(c['v']) * flatfix(key)[0]
            d.line([(XB(t * 0.02), YB(v[t])) for t in range(len(v)) if t * 0.02 <= tmax], fill=OURS_C if ours else (36, 58, 86), width=2 if ours else 1)
    d.text((qx0 + 8, qy0 + 4), 'grid: 0.6 s = one server tick; the flat Zodiac ray drawn per length', fill=INK2, font=F11)
    # panels C and D: bars
    rows = sorted(A, key=lambda t: -(t[1]['snap'] or 0))
    def bars(box, title, val, fmt, vmax, scaled=False):
        panel(box, title)
        bx0, by0 = box[0] + 230, box[1] + 34; bw = box[2] - bx0 - 60; rh = (box[3] - by0 - 8) / len(rows)
        for i, (key, q, c) in enumerate(rows):
            ours = M.SUBJECTS[key]['group'] == 'ours'
            yy = by0 + i * rh; v = val(key, q) or 0
            d.text((box[0] + 8, yy - 1), (f"{key} {q['sid']} {q['role']}" + (flatfix(key)[1] if scaled else ''))[:36], fill=INK if ours else INK2, font=F11)
            d.rounded_rectangle((bx0, yy + 1, bx0 + max(bw * min(v, vmax) / vmax, 2), yy + rh - 2), radius=3, fill=OURS_C if ours else REAL_C)
            d.text((bx0 + bw * min(v, vmax) / vmax + 4, yy - 1), fmt(v), fill=INK2, font=F11)
    bars((16, 580, 740, H - 16), 'C. Snap = peak speed / median speed (sorted)', lambda k, q: q['snap'], lambda v: f'{v:.1f}', 30)
    bars((760, 580, W - 16, H - 16), 'D. Peak speed, boss heights per second (same order)', lambda k, q: q['v_peak_Hps'] * flatfix(k)[0], lambda v: f'{v:.2f}', 9, scaled=True)
    out = M.BOARDS / 'board-03-velocity-profiles.png'; im.save(out); print(out)


# ------------------------------------------------------------------------------------------------------ board 4
def board4():
    """planted feet: the real pose against the same frame with the LEG joints' transforms removed (and with the
    whole-body root's removed), own rasteriser, side view (yaw 512) and the 3/4 view (yaw 192)"""
    import cv2, bm_joints as J
    cases = [('branda', 11974), ('tekton', 7484), ('araxxor', 11480), ('nex', 9180)]
    CW, CH = 210, 300
    W = 12 + 2 * (CW * 2 + 12) + 12; H = 90 + len(cases) * (CH + 40)
    im = Image.new('RGB', (W, H), SURF); d = ImageDraw.Draw(im)
    d.text((12, 8), 'Board 4 - planted feet: the stored attack pose vs the same frame with joints removed', fill=INK, font=F20)
    d.text((12, 36), "Grey = the real frame (this folder's port of the client deformer). Orange outline = LEG joints' transforms removed;", fill=INK2, font=F12)
    d.text((12, 52), 'blue outline = whole-body root block removed. White dots = foot vertices. Grey ring = floor. Pose = the frame furthest from stand.', fill=INK2, font=F12)
    for row, (key, sid) in enumerate(cases):
        jd = json.loads((M.DATA / f'joints-{key}.json').read_text())
        m = M.load(key); r = M.track(key, sid); base = r['base_def']
        blocks = J.blocks_of(base)
        body, reg, _ = __import__('bm_measure').body_vertices(key); P0, _ = __import__('bm_measure').stand_ref(key)
        disp = np.linalg.norm(r['poses'][:, body] - P0[body][None], axis=-1).mean(1); k = int(disp.argmax())
        rest = [list(map(int, v)) for v in m['V']]; lab = [int(l) for l in m['L']]
        def pose(drop):
            fr = dict(r['frames'][k]); g2 = dict(fr['groups'])
            for b in drop:
                for g in blocks[b]['groups']: g2.pop(g, None)
            fr['groups'] = g2; v = [list(x) for x in rest]; M.A.apply_frame(v, lab, fr, base)
            P = M._scale(np.array(v)[None], m['scale'])[0]; P[:, 1] *= -1; return P
        Pa, Pl, Pr = r['poses'][k], pose(jd['leg_blocks']), pose(jd['root_blocks'])
        hs = P0[:, 1]; foot = body & (hs < max(hs[body].min(), 0) + 0.04 * float(np.ptp(P0[body, 1])))
        y = 76 + row * (CH + 40)
        pl = jd['planted'].get(str(sid), {})
        d.text((12, y), f"{M.SUBJECTS[key]['name']} seq {sid} frame {r['order'].index(k) if k in r['order'] else k}: foot drift actual {pl.get('actual', {}).get('drift_median_pct', 0):.1f}% H, "
               f"legs removed {pl.get('legs_frozen', {}).get('drift_median_pct', 0):.1f}% H (lift {pl.get('legs_frozen', {}).get('lift_median_pct', 0):.1f}%), "
               f"root removed {pl.get('root_frozen', {}).get('drift_median_pct', 0):.1f}% H", fill=INK, font=F13)
        for c, yaw in enumerate((512, 192)):
            allp = np.array([Pa, Pl, Pr, P0])
            S, _ = M.project(allp, yaw, 512, aim=int(P0[body, 1].max() / 2))
            lo = S.reshape(-1, 2).min(0); hi = S.reshape(-1, 2).max(0)
            sc = min((CW * 2 - 20) / max(hi[0] - lo[0], 1), (CH - 20) / max(hi[1] - lo[1], 1))
            off = np.array([10, 10]) - lo * sc
            canvas = np.zeros((CH, CW * 2, 3), np.uint8); canvas[:] = PANEL
            vis = m['drawn'] & (m['A'] < 254)
            def fill(Sk, color):
                for t in np.round((Sk[m['F'][vis]] * sc + off) * 16).astype(np.int32): cv2.fillConvexPoly(canvas, t, color, lineType=cv2.LINE_AA, shift=4)
            def outline(Sk, color):
                mk = np.zeros((CH, CW * 2), np.uint8)
                for t in np.round((Sk[m['F'][vis]] * sc + off) * 16).astype(np.int32): cv2.fillConvexPoly(mk, t, 255, shift=4)
                cs, _ = cv2.findContours(mk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(canvas, cs, -1, color, 1)
            fill(S[0], (150, 150, 150)); outline(S[1], OURS_C); outline(S[2], REAL_C)
            fl = np.array([[P0[body, 0].min() * 1.6, 0, P0[body, 2].min() * 1.6], [P0[body, 0].max() * 1.6, 0, P0[body, 2].max() * 1.6]])
            for pp, col in ((S[0], (255, 255, 255)),):
                for q in pp[foot]: cv2.circle(canvas, tuple(np.round(q * sc + off).astype(int)), 2, col, -1)
            R_ = 0.55 * float(np.ptp(P0[body][:, [0, 2]], 0).max()); ang = np.linspace(0, 2 * np.pi, 73)
            ring = np.stack([R_ * np.cos(ang), np.zeros_like(ang), R_ * np.sin(ang)], -1)[None]
            Sf, _ = M.project(ring, yaw, 512, aim=int(P0[body, 1].max() / 2))
            cv2.polylines(canvas, [np.round(Sf[0] * sc + off).astype(np.int32)], True, (90, 90, 90), 1)
            im.paste(Image.fromarray(canvas), (12 + c * (CW * 2 + 12), y + 22))
            d.text((16 + c * (CW * 2 + 12), y + 24), f'yaw {yaw}', fill=INK2, font=F11)
    out = M.BOARDS / 'board-04-planted-feet.png'; im.save(out); print(out)


if __name__ == '__main__':
    which = sys.argv[1:] or ['1', '2', '3', '4']
    if '1' in which: board1()
    if '2' in which: board2()
    if '3' in which: board3()
    if '4' in which: board4()
