"""verify.py PACKDIR: check an inscene_compare.py review pack against its manifest.json. Exit 1 if a hard check fails.

 1. WEBP TIMELINE. every animated WebP decodes; loop = 0 (forever); the frame count equals the manifest's; every frame's
    duration is a positive multiple of 20 ms (one client cycle) and equals the planned one; the total equals the plan;
    no two neighbouring frames are identical (holds were merged, nothing dropped or doubled).
 2. FRAME IDENTITY. every decoded frame's RGB hashes to the hash recorded when it was composed (lossless, exact: zero
    corrupted frames).
 3. COMPOSITE = ONE RUN. for every film, at sample cycles where both bosses are on screen, the per-boss composite (left part
    of one run, right part of the other, split where the manifest says) is re-made from fresh renders and compared, pixel
    for pixel, with ONE arena run that has both bosses and the player: must be 0 differing pixels (views at 1x; the 2x
    views use the same code and camera rig).
 4. DETERMINISM. one stage rendered twice: byte-identical RGB.
 5. DETAIL BOARD. every panel of detail-crops-3x.png equals the crop of its saved source render (detail-src/), and the
    boss heights in the front-3/4 sources agree within 6 % (height matching).
"""
import hashlib, json, sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import inscene_compare as C


def sha(im): return hashlib.sha256(im.tobytes()).hexdigest()[:16]


def check_webp(path, rec):
    res = dict(file=path.name); errs = []
    with Image.open(path) as im:
        res['loop'] = im.info.get('loop')
        if im.info.get('loop') != 0: errs.append('loop is not 0')
        n = im.n_frames; res['frames'] = n
        if n != rec['frames']: errs.append(f"frame count {n} != manifest {rec['frames']}")
        durs, hashes = [], []
        for i in range(n):
            im.seek(i)
            rgb = im.convert('RGB')                        # decode first: Pillow fills info['duration'] on load
            hashes.append(sha(rgb)); durs.append(int(im.info['duration']))
    res['duration_ms'] = sum(durs)
    bad20 = [d for d in durs if d <= 0 or d % 20]
    if bad20: errs.append(f'{len(bad20)} frame durations not a positive multiple of 20 ms: {bad20[:5]}')
    if durs != rec['durations_ms']: errs.append('durations differ from the plan')
    if sum(durs) != rec['duration_ms']: errs.append(f"total {sum(durs)} != {rec['duration_ms']}")
    mism = [i for i, (a, b) in enumerate(zip(hashes, rec['frame_sha256_16'])) if a != b]
    if mism: errs.append(f'{len(mism)} decoded frames differ from the composed ones (first {mism[:5]})')
    dup = [i for i in range(1, len(hashes)) if hashes[i] == hashes[i - 1]]
    if dup and 'turntable' not in path.name: errs.append(f'{len(dup)} neighbouring identical frames (holds not merged)')
    res.update(min_hold_ms=min(durs), max_hold_ms=max(durs), corrupted_frames=len(mism), errors=errs, ok=not errs)
    return res


def composite_check(man, name, rec, scratch, samples=3):
    """re-render the film's 1x view at sample cycles: per-boss composite vs one run with both bosses"""
    v = rec['views'][0]
    cam = dict(v['camera']); cam['tile'] = tuple(cam['tile'])
    subs = {s['label']: s for s in man['subjects']}
    sides = []
    for lab in rec['order']:
        s = subs[lab]; sides.append(dict(npc=s['npc']))
    tiles = [tuple(t) for t in rec['tiles']]; ptile = tuple(rec['player'])
    sched = [[tuple(x) for x in s] for s in rec['schedules']]
    ends = rec['ends']
    alive_until = min([e for e in ends if e is not None] + [rec['cycles']])
    cyc = sorted(set(int(c) for c in np.linspace(1, alive_until - 1, samples)))
    cache = man['cache']
    ctx = dict(cache=cache)
    runs, plate, _ = C.render_side_runs(ctx, cam, v['res'], sides, tiles, ptile, cyc, scratch, v['angle'], sched, f'v-{name}')
    pl = f"player {ptile[0]} {ptile[1]} 0 {ptile[2]} -"
    joint = C.run_arena(cache, C.cam_lines(cam, v['res']) + [C.npc_line(b, t, v['angle'], s) for b, t, s in zip(sides, tiles, sched)] + [pl],
                        cyc, scratch, f'v-{name}-joint')
    splits = v['splits']; out = []
    for c in cyc:
        w = plate[c].size[0]
        arr = np.asarray(plate[c]).copy()
        for i in range(len(sides)):
            x0 = 0 if i == 0 else splits[i - 1]; x1 = w if i == len(sides) - 1 else splits[i]
            arr[:, x0:x1] = np.asarray(runs[i][c])[:, x0:x1]
        diff = int((arr != np.asarray(joint[c])).any(2).sum())
        out.append(dict(cycle=c, differing_pixels=diff))
    return out


def main(pack):
    pack = Path(pack)
    man = json.loads((pack / 'manifest.json').read_text(encoding='utf-8'))
    report = dict(pack=str(pack), webp=[], composite={}, detail=None, determinism=None); hard = []
    for name, rec in sorted(man['files'].items()):
        if name.endswith('.webp'):
            r = check_webp(pack / name, rec); report['webp'].append(r)
            print(f"{'ok  ' if r['ok'] else 'FAIL'} {name}: {r['frames']} frames, {r['duration_ms']} ms, holds {r['min_hold_ms']}-{r['max_hold_ms']} ms, "
                  f"corrupted {r['corrupted_frames']} {'; '.join(r['errors'])}", flush=True)
            if not r['ok']: hard.append(name)
    with TemporaryDirectory(dir=pack) as tmp:
        tmp = Path(tmp)
        for name, rec in sorted(man['files'].items()):
            if name.endswith('.webp') and rec.get('views') and not name.startswith('turntable'):
                r = composite_check(man, name.split('.')[0], rec, tmp)
                report['composite'][name] = r
                bad = [x for x in r if x['differing_pixels']]
                print(f"{'ok  ' if not bad else 'FAIL'} composite = one run, {name}: " + ', '.join(f"c{x['cycle']}: {x['differing_pixels']} px" for x in r), flush=True)
                if bad: hard.append('composite ' + name)
        # determinism
        name, rec = next((n, r) for n, r in man['files'].items() if r.get('views'))
        v = rec['views'][0]; cam = dict(v['camera']); cam['tile'] = tuple(cam['tile'])
        lines = C.cam_lines(cam, 1) + [f"player {rec['player'][0]} {rec['player'][1]} 0 {rec['player'][2]} -"]
        a = C.run_arena(man['cache'], lines, [5], tmp, 'det-a')[5]; b = C.run_arena(man['cache'], lines, [5], tmp, 'det-b')[5]
        report['determinism'] = a.tobytes() == b.tobytes()
        print(f"{'ok  ' if report['determinism'] else 'FAIL'} determinism: repeat render byte-identical", flush=True)
        if not report['determinism']: hard.append('determinism')
    d = man['files'].get('detail-crops-3x.png')
    if d:
        board = Image.open(pack / d['file']).convert('RGB')
        bad = 0
        for p in d['panels']:
            w = p['window']; at = p['at']
            got = board.crop((at[0], at[1], at[0] + w[2] - w[0], at[1] + w[3] - w[1]))
            src = Image.open(pack / d['sources'][p['label']][{'Head': 'front34', 'Torso': 'front34', 'Back': 'rear34', 'Profile': 'side', 'Held': 'front34'}[p['row'].split()[0]]]).convert('RGB')
            if sha(got) != sha(src.crop(w)) or sha(got) != p['sha256_16']: bad += 1
        hs = [s['drawn_height_px'] for s in d['subjects']]
        spread = (max(hs) - min(hs)) / max(hs)
        report['detail'] = dict(panels=len(d['panels']), mismatched=bad, drawn_heights_px=hs, height_spread=round(spread, 3))
        ok = bad == 0 and spread <= 0.06
        print(f"{'ok  ' if ok else 'FAIL'} detail board: {len(d['panels'])} panels, {bad} differ from their source crops; "
              f"front-3/4 drawn heights {hs} px (spread {spread:.1%})", flush=True)
        if not ok: hard.append('detail')
    report['hard_failures'] = hard
    (pack / 'verify.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print('ALL HARD CHECKS PASS' if not hard else f'HARD FAILURES: {hard}')
    return 1 if hard else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
