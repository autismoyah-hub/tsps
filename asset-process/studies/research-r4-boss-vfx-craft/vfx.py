"""vfx.py render|board : Part C, our raid VFX beside real endgame telegraphs / spectacle, on Fortis Colosseum sand.

Every effect is drawn by the client (arena_view.exe) from the boss-eclipse-sanctum-scene private cache (revision 239 plus
our packed FX; read only), one fixed camera (yaw 16080, pitch 128, distance 1400, aim 60, 1024x668, focal 512), the same
tile (1826, 3102), a stock player on (1823, 3102) facing east and Kaelith v2 idle on (1825, 3106) as yardsticks.
For each cycle a BARE frame (same actors, no effect) is drawn too; the effect is what differs.
Per cycle measures (data/vfx.json):
  area        effect pixels (|frame - bare| summed over RGB > 36)
  energy      sum of |luminance change| the effect makes (/1000): a dark scorch counts as much as a flash
  peakL       98th percentile luminance of effect pixels
  hot         share of effect pixels with luminance > 215 (white-hot / near-white core)
  satrim      share of effect pixels saturated (HSV S > 0.55) at luminance 70..215 (saturated colour body / rim)
  height      effect bbox height in px / the player's drawn height in px (vertical scale relative to a player)
  width       effect bbox width / player height
Per effect: first visible cycle, peak-energy cycle, warning lead (peak - first visible), rise (energy at peak / mean energy over
the first quarter of the life before the peak: escalation), flash (energy at peak / mean of the 6 cycles before it).
Model-side alpha use comes from research-effects/data/spots.jsonl (real) and our FX STAGE-4 style notes.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, pathlib, json, subprocess, shutil, colorsys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R
from PIL import Image, ImageDraw

ARENA = _AP.bindir() / 'arena_view.exe'
CACHE = R.B / 'boss-eclipse-sanctum-scene' / 'cache'
OUT = R.WORK / 'vfx'
T = (1826, 3102)
HEAD = ['plane 0', 'pin', 'size 1024 668', 'focal 512',
        'camera 1826.5 3102.0 16080 1293.45 535.76 60']
ACTORS = ['npc 16420 1825 3106 0', 'player 1823 3102 0 1536 - stand=808']
X, Y = T
EFFECTS = [  # key, owner, title, lines (start at 100), life (cycles), step
    ('nova', 'ours', 'Solar Nova 3x3 telegraph (loc 63171)', [f'loc 63171 {X-1} {Y-1} 10 0 100 191 sync'], 96, 2),
    ('cleave', 'ours', 'Eclipse Cleave Wave (spot 4170, projectile)', [f'proj 4170 {X},{Y+3} {X},{Y-1} 5 5 100 147 0 0'], 52, 2),
    ('rift', 'ours', 'Eclipse Rift Pool (loc 63172)', [f'loc 63172 {X} {Y} 10 0 100 - sync'], 76, 2),
    ('doom', 'real', 'Doom of Mokhaiotl burrow telegraph spawn (3416) -> move (3415)', [f'spot 3416 {X} {Y} 0 100', f'spot 3415 {X} {Y} 0 160'], 150, 3),
    ('yamaportal', 'real', 'Yama floor portal (3274)', [f'spot 3274 {X} {Y} 0 100'], 164, 3),
    ('sunfire', 'real', 'Fortis sunfire lightning beam (spot 2698)', [f'spot 2698 {X} {Y} 0 100'], 150, 3),
    ('yama', 'real', 'Yama meteor (3270) -> flaming-rock impact (3255)', [f'spot 3270 {X} {Y} 0 100', f'spot 3255 {X} {Y} 0 200'], 150, 3),
    ('wardens', 'real', 'Wardens P3 tile (2228) + lightning warn (2198) -> strike (2197)',
     [f'spot 2228 {X} {Y} 0 100', f'spot 2198 {X} {Y} 0 100', f'spot 2197 {X} {Y} 0 130'], 62, 2),
    ('duke', 'real', 'Duke Sucellus vent spawn (2431) -> idle (2432)', [f'spot 2431 {X} {Y} 0 100', f'spot 2432 {X} {Y} 0 160'], 120, 3),
    ('vard', 'real', 'Vardorvis spike warning (2510) -> spike (2512)', [f'spot 2510 {X} {Y} 0 100', f'spot 2512 {X} {Y} 0 190'], 150, 3),
    ('levi', 'real', 'Leviathan 360 ground (2503) + lightning (2504)', [f'spot 2503 {X} {Y} 0 100', f'spot 2504 {X} {Y} 0 100'], 62, 2),
    ('dukemelee', 'real', 'Duke melee tile slam (2440)', [f'spot 2440 {X} {Y} 0 100'], 90, 2),
]


def render(key, lines, cycles, bare=False):
    d = OUT / (key + ('-bare' if bare else '')); d.mkdir(parents=True, exist_ok=True)
    need = [c for c in cycles if not (d / f'f-{c:04}.png').exists()]
    if need:
        prefix = (d / 'frame').as_posix()
        script = HEAD + ACTORS + ([] if bare else lines) + ['render ' + ','.join(map(str, need)) + ' ' + prefix]
        (d / 'scene.txt').write_text('\n'.join(script) + '\n')
        r = subprocess.run([str(ARENA), str(CACHE), str(d / 'scene.txt')], capture_output=True, text=True)
        (d / 'renderer.log').write_text(r.stdout + r.stderr)
        if r.returncode: raise SystemExit(f'arena_view failed for {key}:\n{r.stdout[-1500:]}{r.stderr[-1500:]}')
        for c in need:
            b = d / f'frame-{c:04}.bmp'
            Image.open(b).convert('RGB').save(d / f'f-{c:04}.png'); b.unlink()
    return {c: np.asarray(Image.open(d / f'f-{c:04}.png').convert('RGB')) for c in cycles}


def lum(a): return a.astype(float) @ np.array([0.299, 0.587, 0.114])


def hue_dist(px, bg):
    """mean hue difference (degrees) over pixels where the effect pixel is saturated (S > 0.25)"""
    import cv2
    h1 = cv2.cvtColor(px.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(float)
    h2 = cv2.cvtColor(bg.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(float)
    s = h1[:, 1] > 64
    if not s.any(): return 0.0
    d = np.abs(h1[s, 0] - h2[s, 0]) * 2; d = np.minimum(d, 360 - d)
    return float(d.mean())


def player_height():
    a = render('_player', [], [100], bare=True)[100]
    s = OUT / '_noplayer'; s.mkdir(parents=True, exist_ok=True)
    if not (s / 'f-0100.png').exists():
        (s / 'scene.txt').write_text('\n'.join(HEAD + ACTORS[:1] + ['render 100 ' + (s / 'frame').as_posix()]) + '\n')
        subprocess.run([str(ARENA), str(CACHE), str(s / 'scene.txt')], check=True, capture_output=True)
        Image.open(s / 'frame-0100.bmp').convert('RGB').save(s / 'f-0100.png'); (s / 'frame-0100.bmp').unlink()
    b = np.asarray(Image.open(s / 'f-0100.png').convert('RGB'))
    ys, xs = np.nonzero(np.abs(a.astype(int) - b.astype(int)).sum(2) > 36)
    return int(ys.max() - ys.min()), (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def measure(fr, bare, ph):
    out = {}
    for c in fr:
        diff = np.abs(fr[c].astype(int) - bare[c].astype(int)).sum(2)
        m = diff > 36
        n = int(m.sum())
        if n < 30:
            out[c] = dict(area=n, energy=0.0); continue
        L = lum(fr[c]); dL = np.abs(L - lum(bare[c]))
        px = fr[c][m].astype(float) / 255
        mx = px.max(1); mn = px.min(1); sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
        Lm = L[m]
        ys, xs = np.nonzero(m)
        out[c] = dict(area=n, energy=round(float(dL[m].sum()) / 1000, 2), peakL=round(float(np.percentile(Lm, 98)), 1),
                      hot=round(float((Lm > 215).mean()), 3), satrim=round(float(((sat > 0.55) & (Lm > 70) & (Lm <= 215)).mean()), 3),
                      height=round((ys.max() - ys.min()) / ph, 2), width=round((xs.max() - xs.min()) / ph, 2),
                      dL=round(float((L - lum(bare[c]))[m].mean()), 1), dHue=round(hue_dist(fr[c][m], bare[c][m]), 1),
                      box=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
    return out


def summary(ms, life):
    cs = sorted(ms); e = np.array([ms[c].get('energy', 0) for c in cs])
    vis = [c for c in cs if ms[c]['area'] >= 200]
    if not vis: return dict(visible=False)
    pk = cs[int(np.argmax(e))]; i = cs.index(pk)
    first = vis[0]
    q = [ms[c].get('energy', 0) for c in cs[:max(i, 1)] if ms[c]['area'] >= 200][:max(1, i // 4)]
    before = [ms[c].get('energy', 0) for c in cs[max(i - 3, 0):i]]
    vals = lambda k: [ms[c][k] for c in vis if k in ms[c]]
    return dict(visible=True, first=first, peak=pk, lead=pk - first, last=vis[-1],
                rise=round(float(e.max() / max(np.mean(q), 1e-3)), 2), flash=round(float(e.max() / max(np.mean(before) if before else 1e-3, 1e-3)), 2),
                peak_energy=round(float(e.max()), 1), max_area=int(max(vals('area'))), peakL=round(float(max(vals('peakL'))), 1),
                hot_at_peak=ms[pk].get('hot'), satrim_at_peak=ms[pk].get('satrim'), max_hot=round(float(max(vals('hot'))), 3),
                max_height=round(float(max(vals('height'))), 2), max_width=round(float(max(vals('width'))), 2),
                dL_at_peak=ms[pk].get('dL'), dHue_at_peak=ms[pk].get('dHue'),
                dL_warn=round(float(np.median([ms[c]['dL'] for c in vis if c < pk and 'dL' in ms[c]] or [0])), 1),
                dHue_warn=round(float(np.median([ms[c]['dHue'] for c in vis if c < pk and 'dHue' in ms[c]] or [0])), 1))


def run():
    ph, pbox = player_height(); print('player drawn height px', ph, pbox)
    res = {'_player_height_px': ph}
    for key, owner, title, lines, life, step in EFFECTS:
        cyc = list(range(98, 100 + life + 4, step))
        fr = render(key, lines, cyc); bare = render(key, lines, cyc, bare=True)
        ms = measure(fr, bare, ph); sm = summary(ms, life)
        res[key] = dict(owner=owner, title=title, lines=lines, step=step, per_cycle=ms, summary=sm)
        print(f'{key:10s} {owner:4s} ' + json.dumps(sm), flush=True)
    R.jdump(R.DATA / 'vfx.json', res)


def board():
    res = json.loads((R.DATA / 'vfx.json').read_text()); ph = res['_player_height_px']
    spots = {}
    for l in open(R.B / 'research-effects' / 'data' / 'spots.jsonl'):
        r = json.loads(l); spots[r['id']] = r
    TW, TH = 300, 210; rows = []
    W = 7 * (TW + 4) + 520
    for key, owner, title, lines, life, step in EFFECTS:
        e = res[key]; sm = e['summary']; ms = {int(c): v for c, v in e['per_cycle'].items()}
        cs = sorted(ms)
        if not sm.get('visible'): continue
        pk = sm['peak']; first = sm['first']; last = sm['last']
        pick = [first, first + (pk - first) // 3, first + 2 * (pk - first) // 3, pk, min(pk + 3 * step, last), (pk + last) // 2, last]
        pick = [min(cs, key=lambda c: abs(c - p)) for p in pick]
        boxes = [ms[c]['box'] for c in cs if 'box' in ms[c]]
        x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes); x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; w = max(x1 - x0, (y1 - y0) * TW / TH, 300) * 1.15; h = w * TH / TW
        crop = (int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2))
        row = Image.new('RGB', (W, TH + 6), (16, 15, 14))
        labels = ['first', 'charge 1/3', 'charge 2/3', 'PEAK', 'peak+', 'fade', 'last']
        for i, c in enumerate(pick):
            im = Image.open(OUT / key / f'f-{c:04}.png').crop(crop).resize((TW, TH), Image.LANCZOS)
            row.paste(R.label(im, f'{labels[i]} c{c - 100}', 12), (i * (TW + 4), 3))
        d = ImageDraw.Draw(row); x = 7 * (TW + 4) + 6
        d.text((x, 4), title, font=R.font(14, True), fill=(255, 196, 120) if owner == 'ours' else (150, 220, 255))
        ids = [int(t.split()[1]) for t in lines if t.startswith('spot')]
        al = []
        for i in ids:
            m = spots[i]['m']; al.append(f"{i}: alpha share {m['alpha_share']:.2f} values {m['alpha_values'][:6]}")
        txt = [f"lead (first visible -> peak) {sm['lead']} c,  visible {sm['first'] - 100}..{sm['last'] - 100}",
               f"rise x{sm['rise']}   flash x{sm['flash']} (peak / 6 c before)",
               f"peak luminance {sm['peakL']:.0f}   white-hot share {sm['max_hot']:.0%} (at peak {sm['hot_at_peak'] or 0:.0%})",
               f"saturated body/rim at peak {sm['satrim_at_peak'] or 0:.0%}   vs sand: warning dL {sm['dL_warn']:+.0f} dHue {sm['dHue_warn']:.0f} deg, peak dL {sm['dL_at_peak'] or 0:+.0f}",
               f"height {sm['max_height']:.1f}x player, width {sm['max_width']:.1f}x player",
               f"peak energy {sm['peak_energy']:.0f}, max area {sm['max_area']} px"] + al[:2]
        for i, t in enumerate(txt): d.text((x, 26 + 20 * i), t, font=R.font(12), fill=(225, 220, 205))
        rows.append(row)
    head = Image.new('RGB', (W, 56), (16, 15, 14)); dh = ImageDraw.Draw(head)
    dh.text((10, 6), 'R4 board 04 - raid VFX & telegraphs on Fortis sand: our Solar Nova / Eclipse Cleave / Rift Pool vs real Sol, Fortis, Yama, ToA Wardens, DT2 (Duke, Vardorvis, Leviathan)',
            font=R.font(20, True), fill=(240, 232, 214))
    dh.text((10, 32), 'client arena_view, one camera (pitch 128, distance 1400), effect on tile (1826,3102), player 3 tiles west and Kaelith v2 idle north as yardsticks; '
                      'frames at first visible / charge / PEAK (max added light) / fade', font=R.font(13), fill=(200, 195, 180))
    foot = Image.new('RGB', (W, 40), (24, 22, 20)); ImageDraw.Draw(foot).text((10, 10), 'All rules drawn from this board are UNTESTED. Private: cache-derived. Measures in data/vfx.json.', font=R.font(13), fill=(200, 195, 180))
    img = Image.new('RGB', (W, head.height + sum(r.height for r in rows) + foot.height), (16, 15, 14)); y = 0
    for b in [head] + rows + [foot]: img.paste(b, (0, y)); y += b.height
    dst = R.RENDER / 'board-04-raid-vfx-telegraphs.png'; img.save(dst); print('wrote', dst, img.size)


if __name__ == '__main__':
    for a in sys.argv[1:]: {'render': run, 'board': board}[a]()
