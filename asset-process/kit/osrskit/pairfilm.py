"""A fight against two who know of each other ("pair" in fight.json), as a film or as stills, in the place they fight in: a folder with an ensemble.json, whose room tiles the two files use.
    osrs.py run pairfilm.py A.json B.json MODE right|wrong OUT.mp4 [--place FOLDER] [--figures F] [--effects F] [--stills 100,250] [--from C --to C] [--turn 100] [--dist 1500] [--hits 30] [--bare 1]
A visitor who loses all he has falls, and the film ends there.
MODE: duel, one:KEY, both:KEY. The plugin itself plays it (extra/pair.cjs, needs node); what is wrong in the film is wrong in the data. figures/KEY and effects/NAME (or effects/NAME/PART) hold the pieces by the names the data uses ("made" in the graphics)."""
import json, math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from osrskit import config, scenery, stage, fightfilm as FF
from osrskit.asset import Asset, game
KIT = Path(__file__).resolve().parents[1]; WHO = dict(n='n1', m='n2', p='p1')

def record(a, b, mode, how, hits=0):
    p = subprocess.run(['node', str(KIT / 'extra/pair.cjs'), a, b, 'record', mode, how, str(hits)], capture_output=True, text=True, encoding='utf8')
    if p.returncode or not p.stdout.startswith('{'): raise SystemExit((p.stderr or p.stdout)[-1500:])
    return json.loads(p.stdout)

class Film:
    def __init__(s, a, b, mode, how, place, figures, effects, hits=0, wears='1127,1079,1333,11920'):
        s.F = [json.loads(Path(q).read_text()) for q in (a, b)]; s.rec = record(a, b, mode, how, hits); s.R = s.rec['rows']; s.mode, s.how = mode, how
        lost = 0          # a visitor who has lost all of it falls, and the film ends soon after
        for r in s.R:
            if r['do'] == 'hit' and r['who'] == 'p':
                lost += r['damage']
                if lost >= 99: r['left'] = 0; c = r['c']; s.R = [q for q in s.R if q['c'] <= c + 190 and (q['c'] <= c or q.get('who') != 'p' and q.get('to') != 'p')] + [dict(c=c + 6, do='anim', who='p', seq='falls'), dict(c=c + 190, do='end')]; break
        R = scenery.Room(Path(place).resolve()); R.d['players'], R.d['actors'], R.d['effects'] = [], [], []; o = R.o; plane = s.F[0]['place'].get('plane', 0)          # upstairs the graphics need a renderer that puts them on the scene's own storey (stage.rs, 'proj' and 'spot': see OSRSKIT_CLIENT)
        seq, spot, npc = {}, {}, []; s.high = []
        for f in s.F:
            A = Asset(Path(figures) / f['key']); nid, clips = A.place(o); npc.append(nid); s.high.append(float(np.ptp(A.body().V[:, 1])) * A.d['scale'][1] / 128 * .8)
            for n, c in f['boss']['clips'].items(): seq[c['seq']] = clips.get(n, -1)
            for n, g in f['graphics'].items():
                if g['id'] in spot: continue
                part = Path(effects) / g['made']; d = json.loads((part.parent / 'asset.json').read_text())['parts'][part.name]; o._n['seq'] += 1; q = o.sequence(o._n['seq'] - 1, part.parent / d['clip']); spot[g['id']] = o.spot(dict(sequence=q, ambient=d['ambient'], contrast=d['contrast'], scale=[128, 128], rotation=0), (part.parent / d['model']).read_bytes())
        sc = R.scene(); sc.at = sc.home = (sc.at[0], sc.at[1], plane); s.s = sc; X, Y = R.x, R.y; add = sc.add; T = lambda q: f'{X + q[0]} {Y + q[1]}'
        first = {k: next((r['angle'] for r in s.R if r['do'] == 'face' and r['who'] == k), 0) for k in 'nmp'}; act = lambda k: ''.join(f" seq={FF.SWING if r['seq'] == 'strike' else 836 if r['seq'] == 'falls' else seq[r['seq']]}@{r['c']}" for r in s.R if r['do'] == 'anim' and r['who'] == k and r['seq'] != -1 and (r['seq'] in ('strike', 'falls') or seq.get(r['seq'], -1) >= 0))
        add(f"npc {npc[0]} {T(s.rec['start']['boss'])} {first['n']}" + act('n')); add(f"npc {npc[1]} {T(s.rec['start']['friend'])} {first['m']}" + act('m')); add(f"player {T(s.rec['start']['player'])} 0 {first['p']} {wears} stand=808 walk=819 run=824" + act('p'))
        end = s.R[-1]['c']
        for k in 'nmp':
            mine = [r for r in s.R if r.get('who') == k and r['do'] in ('step', 'face')]
            for r, z in zip(mine, [*mine[1:], dict(c=end)]): r['do'] == 'face' and [add(f"face {WHO[k]} {r['angle']} {c}") for c in range(r['c'], max(z['c'], r['c'] + 1), 6)]
        slot = {}
        for r in s.R:
            if r['do'] == 'step': add(f"walk {WHO[r['who']]} {T(r['at'])} {r['c']} {r['speed']}")
            elif r['do'] == 'spot': add(f"spot {spot[r['spot']]} {T(r['at'])} {r['height']} {r['c']}")
            elif r['do'] == 'on': k = slot[r['who']] = slot.get(r['who'], -1) + 1; add(f"aspot {WHO[r['who']]} {spot[r['spot']]} {r['height']} {r['c']} {k}")
            elif r['do'] == 'throw': add(f"proj {spot[r['spot']]} {X + r['from'][0]},{Y + r['from'][1]} {WHO[r['to']]} {r['up']} {r['to_up']} {r['c']} {r['c'] + r['flight']} {r.get('slope', 8)} 0")
        s.end = end; s.track = {k: s._track(k) for k in 'nmp'}; s.X, s.Y = X, Y
    def _track(s, k):
        n = 1 if k == 'p' else 2; q = [(0, s.rec['start'][dict(n='boss', m='friend', p='player')[k]])] + [(r['c'], r['at']) for r in s.R if r['do'] == 'step' and r['who'] == k]; K = [(0, *q[0][1])]
        for (_, a), (c, b) in zip(q, q[1:]): t = max(c, K[-1][0]); K += [(t, *a), (t + 30, *b)]
        T, X, Y = (np.array(v, float) for v in zip(*K)); return lambda c: (np.interp(c, T, X) + n / 2, np.interp(c, T, Y) + n / 2)
    def draw(s, im, eye, c, z):
        if getattr(s, 'bare', False): return im          # --bare 1: nothing written over it
        d = ImageDraw.Draw(im); k = max(1, z); big, small = FF._font(round(13 * k)), FF._font(round(11 * k)); pic = {a: b.resize((round(b.width * k),) * 2, 0) for a, b in s.icons.items()}
        def bar(x, y, w, h, q, col=(0, 190, 20)): d.rectangle((x - w / 2 - 1, y - 1, x + w / 2 + 1, y + h + 1), fill=(0, 0, 0)); d.rectangle((x - w / 2, y, x + w / 2, y + h), fill=(150, 0, 0)); q > 0 and d.rectangle((x - w / 2, y, x - w / 2 + w * min(1, q), y + h), fill=col)
        def text(x, y, t, f, col, a): d.text((x, y), t, font=f, fill=col, anchor=a, stroke_width=max(1, round(k)), stroke_fill=(0, 0, 0))
        left = {}
        for i, w in enumerate('nmp'):
            full = s.F[i]['boss']['hitpoints'] if w != 'p' else 99; H = [r for r in s.R if r['do'] == 'hit' and r['who'] == w and r['c'] <= c]; left[w] = H[-1]['left'] if H else full; x, y = s.track[w](c); up = s.high[i] if w != 'p' else 200; near = [r for r in H if c - r['c'] < 180]
            if near: px, py = eye.at(s.X + x, s.Y + y, up + 30); bar(px, max(py, 34 * k), (60 if w != 'p' else 30) * k, 5 * k, left[w] / full)
            for j, r in enumerate([r for r in near if c - r['c'] < 50][-3:]): px, py = eye.at(s.X + x, s.Y + y, up / 2); q = pic['hurt' if r['damage'] else 'none']; px += (0, -26, 26)[j] * k; im.paste(q, (round(px - q.width / 2), round(py - q.height / 2)), q); d.text((px - k, py - k), str(r['damage']), font=small, fill=(255, 255, 255), anchor='mm', stroke_width=1, stroke_fill=(0, 0, 0))
        on = next((r['name'] for r in reversed(s.R) if r['do'] == 'pray' and r['c'] <= c), None)
        if on: x, y = s.track['p'](c); px, py = eye.at(s.X + x, s.Y + y, 255); q = pic[on]; im.paste(q, (round(px - q.width / 2), round(py - q.height)), q)
        for i, w in enumerate('nm'):
            r = next((r for r in reversed(s.R) if r['do'] == 'over' and r['who'] == w and 0 <= c - r['c'] < 150), None)
            if r: x, y = s.track[w](c); px, py = eye.at(s.X + x, s.Y + y, s.high[i] + 50); h = d.textlength(r['text'], font=big) / 2; text(min(max(px, h + 4), im.width - h - 4), max(py, 36 * k) - (16 * k if i else 0), r['text'], big, (255, 255, 0), 'mm')
            full = s.F[i]['boss']['hitpoints']; X = im.width * (.27, .73)[i]; bar(X, 8 * k, 150 * k, 13 * k, left[w] / full, ((40, 140, 40), (130, 60, 170))[i]); text(X, 14.5 * k, f"{s.F[i]['name']}  {left[w]} / {full}", small, (255, 255, 255), 'mm')
        for i, r in enumerate([r for r in s.R if r['do'] == 'say' and r['tell'] and 0 <= c - r['c'] < 150][-2:][::-1]): text(8 * k, im.height - (10 + 15 * i) * k, r['text'], big, (255, 90, 60), 'lm')
        if s.how in ('right', 'wrong') and s.mode != 'duel': text(im.width - 6 * k, 30 * k, f'answered {s.how}', small, (255, 255, 255), 'rm')
        return im
    def film(s, out, stills=None, zoom=1.5, step=2, turn=60, pitch=262, dist=1500, span=None, chunk=150, canvas=(512, 334)):
        s.icons = FF._icons(); L = np.arange(0, s.end + 60, 6); raw = np.array([[.34 * a + .22 * b + .44 * p for a, b, p in zip(s.track['n'](c), s.track['m'](c), s.track['p'](c))] if s.mode != 'duel' else [(a + b) / 2 for a, b in zip(s.track['n'](c), s.track['m'](c))] for c in L]); pad = np.pad(raw, ((14, 14), (0, 0)), 'edge'); soft = np.stack([np.convolve(pad[:, i], np.ones(29) / 29, 'valid') for i in (0, 1)], 1)
        eye = lambda c: FF.Eye(s.X + np.interp(c, L, soft[:, 0]), s.Y + np.interp(c, L, soft[:, 1]), turn, pitch, dist, zoom, canvas=canvas); ts = stills or list(range(*(span or (0, s.end)), step)); out = Path(out)
        def pictures(T): s.s.shots = [(c, [c], eye(c).line()) for c in T]; r = scenery.run(s.s); return [s.draw(r[c][c], eye(c), c, zoom) for c in T]
        if stills: I = pictures(ts); stage.grid([I[i:i + 3] for i in range(0, len(I), 3)], out, gap=3); print('picture:', out); return
        w, h = (round(v * zoom) - round(v * zoom) % 2 for v in canvas); p = subprocess.Popen([str(config.maybe('ffmpeg')), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', f'{50 / step:g}', '-i', '-', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)], stdin=subprocess.PIPE)
        for i in range(0, len(ts), chunk): [p.stdin.write(q.crop((0, 0, w, h)).tobytes()) for q in pictures(ts[i:i + chunk])]; print(i, 'of', len(ts), flush=True)
        p.stdin.close(); p.wait(); print('film:', out, s.end / 50, 's', s.rec.get('stat', {}).get('came'), 'hurt by', s.rec['stat']['hurt'])

if __name__ == '__main__':
    a = sys.argv[1:]; opt = {}; pos = []
    while a:
        q = a.pop(0)
        if q.startswith('--'): opt[q[2:]] = a.pop(0)
        else: pos.append(q)
    n = lambda k, d: type(d)(opt[k]) if k in opt else d; F = Film(*pos[:4], opt['place'], opt['figures'], opt['effects'], n('hits', 0)); F.bare = 'bare' in opt; span = (int(opt['from']), int(opt['to'])) if 'from' in opt else None
    F.film(pos[4], [int(v) for v in opt['stills'].split(',')] if 'stills' in opt else None, turn=n('turn', 60), dist=n('dist', 1500), pitch=n('pitch', 262), span=span, zoom=n('zoom', 1.5), step=n('step', 2)); print({k: v for k, v in F.rec['stat'].items() if k in ('came', 'hurt', 'lost', 'fell', 'ticks', 'ends')}, 'cycles', F.end)
