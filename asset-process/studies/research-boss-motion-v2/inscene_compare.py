"""inscene_compare.py: a Human-Judge Boss Review Pack - our boss beside real bosses IN A REAL ARENA (Fortis Colosseum by
default), every picture drawn by the client's own map loader, actor path, sequence clock and software painter
(`arena_view.exe`, classic mode, the renderer of research-jagex-craft/inscene_boss.py, which this imports read-only).
No resampling anywhere: every panel is a window of a native render (1x = 512 x 334 at the default lens; 2x / 3x = the same
camera with 2 or 3 times the samples, as tools-render-quality's hires preset).

usage (run with <PYTHON> -I -B):
  inscene_compare.py OUTDIR --ours submission:PATH.json[=LABEL] --ours-seqs stand=ID,walk=ID,attack1=ID,attack2=ID,death=ID
                     --ref npc:12596[=LABEL] [--ref npc:12821[=LABEL]] [--ref-seqs N:role=ID,..] [--film-refs 0[,1]]
                     [--only turntable,detail,idle,walk,attack,death] [--blind [--seed N]] [--angles 24] [--arena KEY]
  --ours     submission:PATH.json (packed once, by inscene_boss.pack_submission, into THIS folder's caches/) or
             packed:CACHE_DIR:NPC_ID. Real references: npc:ID; their stand / walk / attack / death sequences come from the
             research-boss-motion subject table (the owner's TSPS server roles) unless --ref-seqs gives them.
  --blind    the films and the turntable put the bosses in a seeded random order and label them Boss A / Boss B (/ C);
             the key is written to OUTDIR/blind-key.json (do not open it before judging).

writes OUTDIR/
  turntable-inscene-1x.webp, turntable-inscene-2x.webp   ours + every reference + the player, all turning together
                                                          through --angles NPC facings (24 = every 15 degrees), 120 ms each
  detail-crops-3x.png       height-matched 3x close-ups: head / torso and arms (front 3/4), back and profile, held weapon
  idle-vs-real[-REF].webp   ours | reference, each film = played 1x whole frame on top, close 2x crop below
  walk-vs-real[-REF].webp   the walk played in place (as the client does when the NPC walks), front and profile
  attack-vs-real[-REF].webp attack 1 then attack 2 of each, both started on the same cycles
  death-vs-real[-REF].webp  both deaths started on cycle 10; a boss whose death has ended is removed, as in the game
  manifest.json             cameras, tiles, sequences, every film's frame plan (durations, sha256 of every frame), the
                            composite split lines; verify.py checks every file against it.
Films are composited per boss: each boss is drawn in its OWN run of the same pinned scene (with the player), and the
frame is the left part of one run and the right part of the other, split between the bosses' pixel boxes. Where both
bosses stand, this is pixel-identical to one run with both (verify.py re-renders sample cycles to prove it); it lets a
boss that finished dying disappear as it does in the game instead of popping back to its stand pose.
"""
import argparse, hashlib, io, json, math, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wdlib as W                 # redirects inscene_boss.CACHES and bmlib.WORK into this folder
I = W.inscene()                   # research-jagex-craft/inscene_boss.py, read only
M = W.M
Q = I.Q

CYCLE_MS = 20
CAP = 1.75                         # vanilla zoom-in limit, x the default focal (as inscene_boss)
INK = (236, 236, 236); INK2 = (170, 176, 182); OURS_C = (255, 214, 120); REAL_C = (150, 200, 255); BAR = (22, 23, 26)


def font(n, bold=False):
    return I.font(n, bold)


def sha(im):
    return hashlib.sha256(im.tobytes()).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------ subjects
ROLE_PICK = {'stand': ['stand'], 'walk': ['walk'], 'attack1': ['melee', 'ranged', 'magic', 'special'],
             'attack2': ['special', 'magic', 'ranged', 'melee'], 'death': ['death']}


def known_roles(npc):
    for k, s in M.SUBJECTS.items():
        if s['npc'] == npc and s['group'] != 'ours':
            out = {}
            for role, pref in ROLE_PICK.items():
                for p in pref:
                    q = [x for x in s['seqs'] if x['role'] == p and x['sid'] not in out.values()]
                    if q: out[role] = q[0]['sid']; out[role + '_what'] = q[0]['what']; break
            return out, k
    return {}, None


def parse_seqs(text):
    out = {}
    for kv in filter(None, (text or '').split(',')):
        k, _, v = kv.partition('='); out[k.strip()] = int(v)
    return out


def seq_cycles(cache, sid):
    s = M.seq_def(cache, sid)
    if s['frames']: return int(sum(s['lengths']))
    rg = s['cached_range']
    return int(rg[1] - rg[0])


def resolve(spec, seqs=None, ours=False):
    b = I.resolve(spec)
    b['ours'] = ours
    if b['spec'].startswith('npc:'):
        roles, key = known_roles(b['npc'])
        b['study_key'] = key
    else:
        roles = {}
    roles.update(seqs or {})
    b['roles'] = {k: v for k, v in roles.items() if not k.endswith('_what')}
    b['what'] = {k[:-5]: v for k, v in roles.items() if k.endswith('_what')}
    return b


# ------------------------------------------------------------------------------------------------ rendering
ARENA_CACHE = W.WORK / 'arena-frames'      # rendered cycles, keyed by (cache, script): a re-compose does not re-render


def run_arena(cache, lines, cycles, scratch, tag, use_cache=True):
    """one arena_view run; returns {cycle: RGB image}. cycles: list of ints. Frames already rendered for the same cache
    and script lines are read back from work/arena-frames (lossless PNG) instead of being drawn again."""
    key = hashlib.sha256((str(cache) + '\n' + '\n'.join(lines)).encode()).hexdigest()[:20]
    cdir = ARENA_CACHE / key
    if use_cache:
        have = {c: cdir / f'{c:04}.png' for c in cycles}
        missing = [c for c, f in have.items() if not f.exists()]
        if missing:
            got = run_arena(cache, lines, missing, scratch, tag, use_cache=False)
            cdir.mkdir(parents=True, exist_ok=True)
            (cdir / 'stage.txt').write_text(str(cache) + '\n' + '\n'.join(lines) + '\n', encoding='utf-8')
            for c, im in got.items(): im.save(cdir / f'{c:04}.png')
        out = {}
        for c in cycles:
            with Image.open(have[c]) as im: out[c] = im.convert('RGB')
        return out
    d = Path(scratch) / tag; d.mkdir(parents=True, exist_ok=True)
    prefix = d / 'f'
    spec = ','.join(str(c) for c in cycles)
    script = d / 'stage.txt'
    script.write_text('\n'.join([*lines, f'render {spec} {prefix.as_posix()}']) + '\n', encoding='utf-8')
    r = subprocess.run([I.ARENA_EXE, cache, script], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('arena_view failed:\n' + '\n'.join(lines) + '\n' + r.stdout[-1500:] + r.stderr[-1500:])
    out = {}
    for c in cycles:
        bmp = d / f'f-{c:04}.bmp'
        with Image.open(bmp) as im: out[c] = im.convert('RGB')
        bmp.unlink()
    return out


def cam_lines(cam, res):
    return ['plane 0', *I.camera_lines(cam['tile'], cam['yaw'], cam['pitch'], cam['dist'], cam['up'], res, cam['focal']), 'pin']


def npc_line(b, tile, angle, seqs=()):
    return f"npc {b['npc']} {tile[0]} {tile[1]} {angle}" + ''.join(f' seq={s}@{c}' for s, c in seqs)


def changed_box(im, plate, pad=0):
    a = np.asarray(im); p = np.asarray(plate)
    ys, xs = np.nonzero((a != p).any(2))
    if not len(xs): return None
    return [int(xs.min()) - pad, int(ys.min()) - pad, int(xs.max()) + 1 + pad, int(ys.max()) + 1 + pad]


def union(boxes):
    boxes = [b for b in boxes if b]
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def clamp_box(b, w, h):
    return [max(0, b[0]), max(0, b[1]), min(w, b[2]), min(h, b[3])]


# ------------------------------------------------------------------------------------------------ staging
def row_tiles(arena, sizes, gap=3):
    """south-west tiles of a row of bosses along x, centred on the arena's boss centre, all on its middle row"""
    a = I.ARENAS[arena]
    cx, cy = a['boss'][1] + a['size'] / 2, a['boss'][2] + a['size'] / 2
    width = sum(sizes) + gap * (len(sizes) - 1)
    x = math.floor(cx - width / 2 + 1e-9)
    tiles, centres = [], []
    for s in sizes:
        y = math.floor(cy - s / 2 + 1e-9)
        tiles.append((x, y)); centres.append((x + s / 2, y + s / 2))
        x += s + gap
    return tiles, centres, (cx, cy), width


def player_tile(centres, sizes, which=(0, 1)):
    """the player stands in the gap between bosses `which`, on their middle row (the same depth: a fair yardstick),
    facing the camera (south)"""
    i, j = which
    x = math.floor((centres[i][0] + sizes[i] / 2 + centres[j][0] - sizes[j] / 2) / 2)
    y = math.floor(centres[i][1])
    return (x, y, 0)


def fit_camera(view, centre, width_tiles, H, res_fill=0.86):
    """client rig distance from pitch; the batch is fitted with the LENS (zoom), capped at the vanilla zoom-in limit"""
    if view == 'played':
        pitch, wfill, hfill, upf = 192, 0.62, 0.58, 0.30
    else:
        pitch, wfill, hfill, upf = 128, 0.74, 0.72, 0.46
    dist = I.rig_distance(pitch)
    fw = wfill * 512 * dist / (width_tiles * 128)
    fh = hfill * 334 * dist / max(H, 200)
    focal = round(min(fw, fh, Q.FOCAL * CAP), 1)
    return dict(view=view, tile=(centre[0], centre[1]), yaw=0, pitch=pitch, dist=dist, up=round(upf * H, 1), focal=focal)


# ------------------------------------------------------------------------------------------------ films
def label_bar(width, items, sub=None, h=44):
    """items: [(x_centre, text, colour)]"""
    im = Image.new('RGB', (width, h), BAR); d = ImageDraw.Draw(im)
    def place(entries, f):
        boxes = []
        for x, t in entries:
            tw = d.textlength(t, font=f); x0 = max(4, min(width - tw - 4, x - tw / 2)); boxes.append((x0, x0 + tw))
        return boxes, all(boxes[i][1] + 8 <= boxes[i + 1][0] for i in range(len(boxes) - 1))
    for big, small in ((17, 13), (15, 12), (13, 11), (12, 10)):          # shrink until neighbours do not collide
        fb, fs = font(big, True), font(small)
        bb, ok1 = place([(x, t) for x, t, _ in items], fb)
        sb, ok2 = place(sub or [], fs)
        if ok1 and ok2: break
    for (x0, _), (_, t, c) in zip(bb, items): d.text((x0, 4), t, font=fb, fill=c)
    for (x0, _), (_, t) in zip(sb, sub or []): d.text((x0, 25), t, font=fs, fill=INK2)
    return im


def merge_frames(frames):
    """consecutive identical frames -> (frames, durations in ms, multiples of 20)"""
    out, dur, hs = [], [], []
    for im in frames:
        h = sha(im)
        if hs and hs[-1] == h: dur[-1] += CYCLE_MS
        else: out.append(im); dur.append(CYCLE_MS); hs.append(h)
    return out, dur, hs


def save_webp(path, frames, durations):
    path = Path(path)
    if path.exists(): path.unlink()
    n, total = Q.save_motion(path, frames, durations)          # lossless, loop 0, every hold decoded and compared
    return n, total


class Film:
    """one film: per view, per side, one arena run of every cycle; frames composed per cycle"""

    def __init__(self, ctx, name, cycles, sides, views, notes):
        self.ctx, self.name, self.cycles, self.sides, self.views, self.notes = ctx, name, cycles, sides, views, notes


def render_side_runs(ctx, cam, res, sides, tiles, ptile, cycles, scratch, angle, schedules, tagp):
    """sides: list of boss dicts in screen order (left -> right); returns runs[i] {cycle: img}, plate {cycle: img}"""
    pl = f"player {ptile[0]} {ptile[1]} 0 {ptile[2]} -"
    base = cam_lines(cam, res)
    jobs = [('plate', base + [pl], cycles), ('empty', base, cycles[:1])]
    for i, b in enumerate(sides):
        jobs.append((f'side{i}', base + [npc_line(b, tiles[i], angle, schedules[i]), pl], cycles))
    with ThreadPoolExecutor(max_workers=4) as ex:
        res_ = list(ex.map(lambda j: run_arena(ctx['cache'], j[1], j[2], scratch, f'{tagp}-{j[0]}'), jobs))
    c0 = cycles[0]
    return res_[2:], res_[0], changed_box(res_[0][c0], res_[1][c0])


def compose_film(ctx, kind, sides, tiles, centres, ptile, cycles, schedules, ends, views, scratch, out_name, captions):
    """views: list of dict(cam, res, angle, crop: 'full' | 'union', title). ends[i]: cycle after which side i is removed
    (None = never). Returns record."""
    rec = dict(file=out_name, kind=kind, cycles=len(cycles), views=[], split=[])
    panels_per_view = []
    for vi, v in enumerate(views):
        for attempt in range(5):
            runs, plate, player_box = render_side_runs(ctx, v['cam'], v['res'], sides, tiles, ptile, cycles, scratch, v['angle'], schedules, f'{kind}-{vi}-{attempt}')
            w, h = plate[cycles[0]].size
            boxes = [union([changed_box(runs[i][c], plate[c]) for c in cycles]) for i in range(len(sides))]
            if not touches(union(boxes), w, h): break
            v = dict(v, cam=dict(v['cam'], focal=round(v['cam']['focal'] * 0.88, 1)))
            print(f'  {out_name} view {vi}: a figure touched the frame edge; lens zoomed out to {v["cam"]["focal"]}', flush=True)
        # split lines between neighbours (screen x), checked: no boss crosses its neighbour's half
        splits = []
        for i in range(len(sides) - 1):
            l, r = boxes[i][2], boxes[i + 1][0]
            if l > r:
                raise SystemExit(f'{kind} view {vi}: bosses overlap on screen ({l} > {r}); widen the gap')
            splits.append((l + r) // 2)
        frames = {}
        for c in cycles:
            arr = np.asarray(plate[c]).copy()
            for i in range(len(sides)):
                x0 = 0 if i == 0 else splits[i - 1]; x1 = w if i == len(sides) - 1 else splits[i]
                gone = ends[i] is not None and c >= ends[i]
                src = np.asarray(plate[c] if gone else runs[i][c])
                arr[:, x0:x1] = src[:, x0:x1]
            frames[c] = Image.fromarray(arr)
        crop = [0, 0, w, h] if v['crop'] == 'full' else clamp_box(union(boxes + [player_box]), w, h)
        if v['crop'] != 'full':
            pad = 12 * v['res']
            crop = clamp_box([crop[0] - pad, crop[1] - pad, crop[2] + pad, crop[3] + pad], w, h)
        rec['views'].append(dict(title=v['title'], res=v['res'], angle=v['angle'], camera={k: (list(x) if isinstance(x, tuple) else x) for k, x in v['cam'].items()},
                                  frame_size=[w, h], crop=crop, boss_boxes=boxes, splits=splits))
        rec['split'].append(splits)
        panels_per_view.append((v, crop, splits, frames))
    # compose: caption bar per view with labels centred on each boss, panels stacked
    W_ = max(c[2] - c[0] for _, c, _, _ in panels_per_view)
    full = []
    for c in cycles:
        parts = []
        for (v, crop, splits, frames), rv in zip(panels_per_view, rec['views']):
            pw = crop[2] - crop[0]
            xs = [((b[0] + b[2]) / 2 - crop[0]) for b in rv['boss_boxes']]
            items = [(x, captions['label'][i], captions['colour'][i]) for i, x in enumerate(xs)]
            sub = [(x, captions['sub'](i, c)) for i, x in enumerate(xs)]
            bar = label_bar(W_, items, sub)
            strip = Image.new('RGB', (W_, 18), BAR); ImageDraw.Draw(strip).text((4, 1), v['title'], font=font(12), fill=(120, 190, 180))
            parts.append(strip)
            parts.append(bar)
            panel = Image.new('RGB', (W_, crop[3] - crop[1]), BAR)
            panel.paste(frames[c].crop(crop), (0, 0))
            parts.append(panel)
        foot = Image.new('RGB', (W_, 22), BAR); fd = ImageDraw.Draw(foot)
        fd.text((4, 3), captions['foot'](c), font=font(13), fill=INK2)
        parts.append(foot)
        page = Image.new('RGB', (W_, sum(p.height for p in parts)), BAR)
        y = 0
        for p in parts: page.paste(p, (0, y)); y += p.height
        full.append(page)
    fr, dur, hs = merge_frames(full)
    n, total = save_webp(ctx['out'] / out_name, fr, dur)
    rec.update(frames=n, duration_ms=total, durations_ms=dur, frame_sha256_16=hs, size=list(fr[0].size))
    print(f'{out_name}: {n} frames, {total} ms, {fr[0].size[0]}x{fr[0].size[1]}', flush=True)
    return rec


# ------------------------------------------------------------------------------------------------ detail crops
def weapon_fraction(b, angle, region='props', top=0.30):
    """where the held weapon / prop sits inside the figure's box at this facing, from the model (research-boss-motion
    posing, stand frame 0, faithful review projection at the arena pitch): (x0, y0, x1, y1) as fractions of the box"""
    key = b.get('study_key') or ('archon_b' if b['ours'] else None)
    if key is None: return None
    body, reg, _ = W.body_mask(key)
    st = W.seq_of_role(key, 'stand')['sid']
    r = M.track(key, st); P = r['poses'][r['order'][0]]
    sel = body & (reg == region)
    if sel.sum() < 8: return None
    # the weapon HEAD: the top 30 % (by height) of the prop vertices - halberd blade, staff head, axe head
    hp = P[:, 1]; lo_h, hi_h = hp[sel].min(), hp[sel].max()
    if top < 1: sel = sel & (hp >= hi_h - top * (hi_h - lo_h))
    m = M.load(key); vis = m['drawn'] & (m['A'] < 254)
    drawn = np.zeros(len(P), bool); drawn[m['F'][vis].ravel()] = True
    body = drawn
    # NPC angle a (2048ths, 0 = facing south toward a yaw-0 camera) = the review camera's model yaw -a
    S, _ = M.project(P[body], yaw=(-angle) % 2048, focal=M.FOCAL1)
    Sw, _ = M.project(P[sel], yaw=(-angle) % 2048, focal=M.FOCAL1)
    lo, hi = S.min(0), S.max(0); span = np.maximum(hi - lo, 1)
    a = (Sw.min(0) - lo) / span; z = (Sw.max(0) - lo) / span
    return [float(a[0]), float(a[1]), float(z[0]), float(z[1])]


def detail_board(ctx, subjects, scratch, path):
    """height-matched 3x close-ups. Each boss alone on the arena's boss tile, close camera (pitch 128, rig distance 984);
    the lens is set so every boss is drawn at the same height: the smallest boss at the vanilla zoom-in limit."""
    res = 3
    arena = ctx['arena']
    dist = I.rig_distance(128)
    Hmin = min(b['height'] for b in subjects)
    target_px = Hmin * Q.FOCAL * CAP / dist          # 1x pixels
    angles = dict(front34=256, rear34=1280, side=512)
    rows = []
    rec = dict(file=path.name, res=res, subjects=[], target_height_px_1x=round(target_px, 1))
    renders = {}
    for b in subjects:
        tiles, centres, _, _ = row_tiles(arena, [b['size']])
        focal = round(target_px * dist / b['height'], 1)
        cam = dict(tile=centres[0], yaw=0, pitch=128, dist=dist, up=round(0.5 * b['height'], 1), focal=focal)
        size_lines = [f"size {512 * res} {334 * res}"]
        base = ['plane 0', *size_lines, f"focal {focal * res:g}",
                I.camera_lines(cam['tile'], 0, 128, dist, cam['up'], res, focal)[2], 'pin']
        jobs = [('plate', base)] + [(k, base + [npc_line(b, tiles[0], a)]) for k, a in angles.items()]
        with ThreadPoolExecutor(max_workers=4) as ex:
            got = list(ex.map(lambda j: (j[0], run_arena(ctx['cache'], j[1], [2], scratch, f"detail-{b['npc']}-{j[0]}")[2]), jobs))
        g = dict(got)
        boxes = {k: changed_box(g[k], g['plate']) for k in angles}
        for k, bx in boxes.items():
            if bx[0] <= 0 or bx[1] <= 0 or bx[2] >= 512 * res or bx[3] >= 334 * res:
                print(f"WARNING detail {b['label']} {k}: figure touches the frame edge {bx}", flush=True)
        renders[b['label']] = (g, boxes)
        rec['subjects'].append(dict(label=b['label'], npc=b['npc'], focal_1x=focal, focal_used=focal * res,
                                    zoom_vs_default=round(focal / Q.FOCAL, 3), boxes=boxes, height_model=b['height'],
                                    drawn_height_px=boxes['front34'][3] - boxes['front34'][1]))
    # crop windows per row (same size for every boss in a row: the largest needed, centred on each figure's part)
    def band(box, y0, y1, x_frac=None):
        H = box[3] - box[1]
        if x_frac is None: return [box[0], box[1] + int(y0 * H), box[2], box[1] + int(y1 * H)]
        Wd = box[2] - box[0]
        return [box[0] + int(x_frac[0] * Wd), box[1] + int(x_frac[1] * H), box[0] + int(x_frac[2] * Wd), box[1] + int(x_frac[3] * H)]
    def head_win(b, box):
        hf = weapon_fraction(b, angles['front34'], region='head', top=1.0)
        if hf is None: return band(box, -0.02, 0.30)
        Wd, Hd = box[2] - box[0], box[3] - box[1]; pd = 0.07
        rec.setdefault('head_windows', {})[b['label']] = dict(fraction=hf, source="model: the 'head' region")
        return [box[0] + int((hf[0] - pd) * Wd), box[1] + int((hf[1] - pd) * Hd), box[0] + int((hf[2] + pd) * Wd), box[1] + int((hf[3] + pd) * Hd)]
    spec = [('Head · helm · crown · face (front 3/4)', 'front34', head_win),
            ('Torso · shoulders · arms (front 3/4)', 'front34', lambda b, box: band(box, 0.16, 0.64)),
            ('Back armour · cape (rear 3/4)', 'rear34', lambda b, box: band(box, -0.02, 1.02)),
            ('Profile silhouette (side)', 'side', lambda b, box: band(box, -0.02, 1.02)),
            ('Held weapon / prop (front 3/4)', 'front34', None)]
    cells = []
    for title, view, fn in spec:
        row = []
        for b in subjects:
            g, boxes = renders[b['label']]
            box = boxes[view]
            if fn is None:
                wf = ctx['windows'].get(b['label']) or weapon_fraction(b, angles[view])
                rec.setdefault('weapon_windows', {})[b['label']] = dict(fraction=wf, source='--window (by eye)' if b['label'] in ctx['windows'] else 'model: top 30 % of the prop vertices')
                if wf is None: win = band(box, 0.0, 1.0)
                else:
                    Wd, Hd = box[2] - box[0], box[3] - box[1]
                    pad = 0.06
                    win = [box[0] + int((wf[0] - pad) * Wd), box[1] + int((wf[1] - pad) * Hd), box[0] + int((wf[2] + pad) * Wd), box[1] + int((wf[3] + pad) * Hd)]
            else:
                win = fn(b, box)
            im = g[view]; w, h = im.size
            win = clamp_box([win[0] - 18, win[1] - 18, win[2] + 18, win[3] + 18], w, h)
            row.append((b, win, im.crop(win)))
        cells.append((title, row))
    # page
    GAP, LH, TH = 16, 54, 96
    colw = [max(cells[r][1][j][2].width for r in range(len(cells))) for j in range(len(subjects))]
    rowh = [max(c[2].height for c in row) for _, row in cells]
    Wp = sum(colw) + GAP * (len(subjects) + 1)
    Hp = TH + sum(h + LH + GAP for h in rowh) + 40
    page = Image.new('RGB', (Wp, Hp), BAR); d = ImageDraw.Draw(page)
    d.text((GAP, 10), 'Matched close-ups · height-matched 3× · Fortis Colosseum · client painter', font=font(28, True), fill='white')
    zooms = ' · '.join(f"{s['label']}: lens ×{s['zoom_vs_default']:.2f}" for s in rec['subjects'])
    d.text((GAP, 50), f'Every boss is drawn at the same height ({target_px * res:.0f} px at 3×): the smallest at the vanilla zoom-in limit; '
                      f'the others with the lens zoomed out ({zooms}). Unscaled windows of native 3× renders - open at 100%.',
           font=font(15), fill=INK2)
    y = TH
    panels = []
    for (title, row), rh in zip(cells, rowh):
        d.text((GAP, y + 4), title, font=font(19, True), fill=(169, 214, 210))
        x = GAP
        for (b, win, crop), cw in zip(row, colw):
            d.text((x, y + 30), ('OURS · ' if b['ours'] else 'REAL · ') + b['label'], font=font(15, True), fill=OURS_C if b['ours'] else REAL_C)
            page.paste(crop, (x, y + LH))
            panels.append(dict(row=title, label=b['label'], window=win, at=[x, y + LH], sha256_16=sha(crop)))
            x += cw + GAP
        y += rh + LH + GAP
    page.save(path)
    rec['panels'] = panels
    # keep the source renders for verify.py
    src = ctx['out'] / 'detail-src'; src.mkdir(exist_ok=True)
    for b in subjects:
        g, _ = renders[b['label']]
        for k in angles:
            g[k].save(src / f"{I.slug(b['label'])}-{k}.png")
    rec['sources'] = {b['label']: {k: f"detail-src/{I.slug(b['label'])}-{k}.png" for k in angles} for b in subjects}
    print(path.name, flush=True)
    return rec


# ------------------------------------------------------------------------------------------------ turntable
def turntable(ctx, subjects, order, n_angles, scratch, sfx=''):
    arena = ctx['arena']
    sides = [subjects[i] for i in order]
    sizes = [b['size'] for b in sides]
    tiles, centres, centre, width = row_tiles(arena, sizes, gap=3)
    ptile = player_tile(centres, sizes, (0, 1))
    H = max(b['height'] for b in sides)
    mid = ((centres[0][0] + centres[-1][0]) / 2, centre[1])
    out = {}
    angles = [round(k * 2048 / n_angles) % 2048 for k in range(n_angles)]
    for res, view, name in ((1, 'played', f'turntable-inscene-1x{sfx}.webp'), (2, 'close', f'turntable-inscene-2x{sfx}.webp')):
        cam = fit_camera(view, mid, width + 1, H)
        pl = f"player {ptile[0]} {ptile[1]} 0 {ptile[2]} -"
        for attempt in range(5):
            base = cam_lines(cam, res)
            jobs = [('plate', base + [pl])] + [(f'a{a}', base + [npc_line(b, t, a) for b, t in zip(sides, tiles)] + [pl]) for a in angles]
            with ThreadPoolExecutor(max_workers=4) as ex:
                got = dict(ex.map(lambda j: (j[0], run_arena(ctx['cache'], j[1], [2], scratch, f'tt{res}-{attempt}-{j[0]}')[2]), jobs))
            plate = got['plate']; w, h = plate.size
            boxes = union([changed_box(got[f'a{a}'], plate) for a in angles])
            if not touches(boxes, w, h): break
            cam = dict(cam, focal=round(cam['focal'] * 0.88, 1))
            print(f'  {name}: a figure touched the frame edge {boxes}; lens zoomed out to {cam["focal"]}', flush=True)
        crop = [0, 0, w, h] if res == 1 else clamp_box([boxes[0] - 16 * res, boxes[1] - 16 * res, boxes[2] + 16 * res, boxes[3] + 16 * res], w, h)
        # label positions: each boss's box at angle 0
        frames = []
        for a in angles:
            im = got[f'a{a}'].crop(crop)
            bar = label_bar(im.width, [((centres_px(cam, res, c, w) - crop[0]), lab, col) for c, lab, col in
                                       zip([cc[0] for cc in centres], ctx['labels'](sides), ctx['colours'](sides))],
                            [(im.width / 2, f'NPC facing {a * 360 / 2048:.0f}° (0° = facing the camera) · {view} camera · {res}× · '
                                            f'player = standard yardstick')])
            page = Image.new('RGB', (im.width, im.height + bar.height), BAR)
            page.paste(bar, (0, 0)); page.paste(im, (0, bar.height))
            frames.append(page)
        durs = [120] * len(frames)
        n, total = save_webp(ctx['out'] / name, frames, durs)
        out[name] = dict(file=name, res=res, camera=dict(cam, tile=list(cam['tile'])), angles=angles, crop=crop, frames=n,
                         duration_ms=total, durations_ms=durs, frame_sha256_16=[sha(f) for f in frames], size=list(frames[0].size),
                         order=[b['label'] for b in sides], tiles=[list(t) for t in tiles], player=list(ptile))
        print(f'{name}: {n} frames, {total} ms', flush=True)
    return out


def touches(b, w, h, m=2):
    return b[0] <= m or b[1] <= m or b[2] >= w - m or b[3] >= h - m


def centres_px(cam, res, world_x, w):
    """approximate screen x of a world tile x for a yaw-0 camera (label placement only)"""
    dx = (world_x - cam['tile'][0]) * 128
    zc = cam['dist'] * math.cos(cam['pitch'] * math.tau / 2048)
    return w / 2 + dx * cam['focal'] * res / zc


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('outdir', type=Path)
    ap.add_argument('--ours', required=True)
    ap.add_argument('--ours-seqs', default='')
    ap.add_argument('--ref', action='append', required=True)
    ap.add_argument('--ref-seqs', action='append', default=[])
    ap.add_argument('--film-refs', default='0')
    ap.add_argument('--only', default='turntable,detail,idle,walk,attack,death')
    ap.add_argument('--blind', action='store_true')
    ap.add_argument('--seed', type=int, default=None)
    ap.add_argument('--angles', type=int, default=24)
    ap.add_argument('--arena', default='colosseum')
    ap.add_argument('--window', action='append', default=[], help='LABEL=x0,y0,x1,y1: weapon window as fractions of the '
                    "figure's front-3/4 box, chosen by eye, for a boss whose weapon the model rule misses")
    a = ap.parse_args()
    out = a.outdir.resolve(); out.mkdir(parents=True, exist_ok=True)
    only = set(a.only.split(','))
    ours = resolve(a.ours, parse_seqs(a.ours_seqs), ours=True)
    refs = [resolve(r) for r in a.ref]
    for spec in a.ref_seqs:
        n, _, kv = spec.partition(':'); refs[int(n)]['roles'].update(parse_seqs(kv))
    cache = ours['cache'] if not ours['spec'].startswith('npc:') else I.SOURCE
    for b in [ours] + refs:
        b['cycles'] = {k: seq_cycles(cache, s) for k, s in b['roles'].items()}
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1 << 30)
    rng = random.Random(seed)
    blind = {}
    def labels(sides):
        return [blind.get(id(b), ('OURS · ' if b['ours'] else 'REAL · ') + b['label']) for b in sides]
    def colours(sides):
        return [INK if a.blind else (OURS_C if b['ours'] else REAL_C) for b in sides]
    windows = {}
    for wv in a.window:
        lab, _, fr = wv.rpartition('='); windows[lab] = [float(x) for x in fr.split(',')]
    ctx = dict(cache=cache, out=out, arena=a.arena, labels=labels, colours=colours, windows=windows)
    man = dict(tool='inscene_compare.py', arena=a.arena, arena_name=I.ARENAS[a.arena]['name'], renderer=str(I.ARENA_EXE),
               cache=str(cache), blind=a.blind, subjects=[dict(label=b['label'], spec=b['spec'], npc=b['npc'], ours=b['ours'],
               size=b['size'], height=b['height'], roles=b['roles'], cycles=b['cycles'], what=b.get('what', {})) for b in [ours] + refs],
               files={})
    def blind_order(sides):
        if not a.blind: return sides
        s = list(sides); rng.shuffle(s)
        for i, b in enumerate(s): blind[id(b)] = 'Boss ' + 'ABCDE'[i]
        return s
    key = {}
    with TemporaryDirectory(dir=out) as tmp:
        scratch = Path(tmp)
        if 'turntable' in only:
            # one turntable per film reference (two bosses + the player: larger figures than a three-boss lineup)
            for ri in [int(x) for x in a.film_refs.split(',') if x != '']:
                subs = [ours, refs[ri]]
                order = [0, 1]
                sfx = '' if ri == 0 else '-' + I.slug(refs[ri]['label']).split('-')[0]
                if a.blind:
                    rng.shuffle(order)
                    for i, k in enumerate(order): blind[id(subs[k])] = 'Boss ' + 'ABCDE'[i]
                    key['turntable' + sfx] = {('Boss ' + 'ABCDE'[i]): subs[k]['label'] for i, k in enumerate(order)}
                man['files'].update(turntable(ctx, subs, order, a.angles, scratch, sfx + ('-blind' if a.blind else '')))
                blind.clear()
        if 'detail' in only and not a.blind:
            man['files']['detail-crops-3x.png'] = detail_board(ctx, [ours] + refs, scratch, out / 'detail-crops-3x.png')
        for ri in [int(x) for x in a.film_refs.split(',') if x != '']:
            ref = refs[ri]
            suffix = '' if ri == 0 else '-' + I.slug(ref['label']).split('-')[0]
            pair = [ours, ref]
            sides = blind_order(pair)
            if a.blind:
                key.setdefault('films', {})[ref['label']] = {blind[id(b)]: b['label'] for b in sides}
            sizes = [b['size'] for b in sides]
            tiles, centres, centre, width = row_tiles(a.arena, sizes, gap=3)
            ptile = player_tile(centres, sizes)
            H = max(b['height'] for b in sides)
            mid = ((centres[0][0] + centres[1][0]) / 2, centre[1])
            played = fit_camera('played', mid, width + 2, H)
            close = fit_camera('close', mid, width + 1, H)
            V = lambda ang, title_extra='': [dict(cam=played, res=1, angle=ang, crop='full', title=f'played camera · faithful 1× whole frame{title_extra}'),
                                             dict(cam=close, res=2, angle=ang, crop='union', title=f'close camera · 2× (same lens, twice the samples){title_extra}')]
            def caps(role_names, foot):
                def sub(i, c):
                    t = role_names(i, c)
                    if a.blind:          # no sequence ids or move names: they would tell ours from the real boss
                        t = re.sub(r'\b\d{4,5}\b', '', t)
                        for b in sides:
                            for w in b.get('what', {}).values():
                                if w: t = t.replace(w[:18], '')
                        t = re.sub(r'\s+', ' ', t).strip().lstrip('·').strip()
                    return t
                return dict(label=labels(sides), colour=colours(sides), sub=sub, foot=foot)
            tick = lambda c: f'cycle {c:3d} · server tick {c // 30} · {c * CYCLE_MS / 1000:.2f} s · one frame per 20 ms client cycle (lossless; step through it frame by frame)'
            for kind in ('idle', 'walk', 'attack', 'death'):
                if kind not in only: continue
                name = f'{kind}-vs-real{suffix}.webp' if not a.blind else f'{kind}-blind{suffix}.webp'
                if kind == 'idle':
                    T = math.lcm(*[b['cycles']['stand'] for b in sides])
                    T = T if T <= 360 else 2 * max(b['cycles']['stand'] for b in sides)
                    cycles = list(range(T)); sched = [[] for _ in sides]; ends = [None] * len(sides)
                    names = lambda i, c: f"idle {sides[i]['roles']['stand']} · {sides[i]['cycles']['stand']} c"
                    views = V(0)
                elif kind == 'walk':
                    T = math.lcm(*[b['cycles']['walk'] for b in sides])
                    T = T if T <= 360 else 2 * max(b['cycles']['walk'] for b in sides)
                    cycles = list(range(T)); sched = [[(b['roles']['walk'], 0)] for b in sides]; ends = [None] * len(sides)
                    names = lambda i, c: f"walk {sides[i]['roles']['walk']} in place · {sides[i]['cycles']['walk']} c loop"
                    views = V(0, ' · facing the camera') + [dict(cam=close, res=2, angle=1536, crop='union', title='close camera · 2× · side view (both NPCs at facing 1536 of 2048)')]
                elif kind == 'attack':
                    L1 = max(b['cycles']['attack1'] for b in sides); L2 = max(b['cycles']['attack2'] for b in sides)
                    s2 = 10 + L1 + 30
                    T = s2 + L2 + 30
                    cycles = list(range(T)); ends = [None] * len(sides)
                    sched = [[(b['roles']['attack1'], 10), (b['roles']['attack2'], s2)] for b in sides]
                    def names(i, c, s2=s2):
                        b = sides[i]
                        for role, st in (('attack2', s2), ('attack1', 10)):
                            if c >= st and c < st + b['cycles'][role]:
                                return f"{b['roles'][role]} {b.get('what', {}).get(role, '')[:18]} · {c - st}/{b['cycles'][role]}"
                        return 'idle'
                    views = V(0)
                else:
                    D = max(b['cycles']['death'] for b in sides)
                    T = 10 + D + 40
                    cycles = list(range(T)); sched = [[(b['roles']['death'], 10)] for b in sides]
                    ends = [10 + b['cycles']['death'] for b in sides]
                    def names(i, c):
                        b = sides[i]; L = b['cycles']['death']
                        if c < 10: return 'idle'
                        if c < 10 + L: return f"death {b['roles']['death']} · {c - 10}/{L}"
                        return 'death over · removed (as in game)'
                    views = V(0)
                rec = compose_film(ctx, kind, sides, tiles, centres, ptile, cycles, sched, ends, views, scratch, name,
                                   caps(names, tick))
                rec.update(tiles=[list(t) for t in tiles], player=list(ptile), order=[b['label'] for b in sides],
                           schedules=[[list(x) for x in s] for s in sched], ends=ends, reference=ref['label'])
                man['files'][name] = rec
    if a.blind:
        (out / 'blind-key.json').write_text(json.dumps(dict(seed=seed, key=key), indent=1), encoding='utf-8')
        man['blind_key_file'] = 'blind-key.json'
    mpath = out / 'manifest.json'
    if mpath.exists():                      # keep entries of earlier partial runs (--only)
        old = json.loads(mpath.read_text(encoding='utf-8'))
        old_files = old.get('files', {}); old_files.update(man['files']); man['files'] = old_files
    mpath.write_text(json.dumps(man, indent=1, default=str), encoding='utf-8')
    print(mpath)


if __name__ == '__main__':
    main()
