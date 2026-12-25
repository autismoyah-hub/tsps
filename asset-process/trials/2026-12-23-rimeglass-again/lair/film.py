"""The whole fight in the yard, from the timeline of export/fight.json by hand, once answered right and once wrong. python film.py right|wrong  -> ../films/fight-right.mp4 and .png; the captions are ours, burnt in."""
import sys; from pathlib import Path
from PIL import ImageDraw, ImageFont
D = Path(__file__).resolve().parent
from osrskit import scenery, stage, effects
from osrskit.asset import Asset
from osrskit.effects import curve
BITE, LIGHT, ICE, HALF, LIGHT2, ICE2, DIE, END = 60, 170, 410, 660, 780, 1020, 1300, 1500
HOME = (8, 8); NINE = [(a, b) for b in (-1, 0, 1) for a in (-1, 0, 1)]
RIGHT = [(0, "The yard of the frozen fortress: Rimeglass"), (BITE, 'BITE: he sits back on his haunches and comes down  ->  Protect from Melee'), (LIGHT, 'THE LIGHT: his windows come on, a row a tick  ->  PROTECT FROM MAGIC'), (LIGHT + 150, 'prayed: the light breaks on you'), (LIGHT + 190, ''), (ICE, 'THE ICE: he stands up on his toes, the ground freezes under you  ->  STEP OUT'), (ICE + 154, 'off the ice: it breaks beside you'), (HALF, 'half his health gone: he drops, and the light comes back the colour of fire'), (LIGHT2, 'THE LIGHT again  ->  PROTECT FROM MAGIC'), (LIGHT2 + 190, ''), (ICE2, 'THE ICE again  ->  STEP OUT'), (ICE2 + 154, 'off the ice'), (DIE, 'he goes down; the last row of windows glows once more')]
WRONG = [(LIGHT + 150, LIGHT + 240, 'NOT PRAYED: the light strikes you  (heavy damage)'), (ICE + 60, ICE + 150, 'the player does not move'), (ICE + 154, ICE + 230, 'STAYED: the ice goes up under you  (heavy damage)')]
def scene(wrong, low):
    R = scenery.Room(D); d = R.d; d['players'] = []; d['actors'] = []; d['effects'] = []; got = {}; cast = R.cast; own = D / ('../rl' if low else '../rt')
    def with_all():
        cast(); got['boss'] = Asset(own).place(R.o)
        for e in ('ice', 'light'):
            a = Asset(own / 'effects' / e)
            for k in a.d['parts']: got[k] = effects.place(R.o, a, k)[0]
    R.cast = with_all; s = R.scene(); X, Y = R.x, R.y; nid, c = got['boss']; q = lambda n, t: f' seq={c[n]}@{t}'
    seqs = q('attack', BITE) + ''.join(q('light_warning', t) + q('light', t + 120) for t in (LIGHT, LIGHT2)) + ''.join(q('ice_warning', t) + q('ice', t + 150) for t in (ICE, ICE2)) + q('block', HALF - 60) + (q('half', HALF) if low else '') + q('death', DIE)
    s.add(f'npc {nid} {X + HOME[0]} {Y + HOME[1]} 0' + seqs); hurt = f' seq=424@{BITE + 34}' + (f' seq=424@{LIGHT + 150} seq=424@{ICE + 156}' if wrong else ''); swing = ''.join(f' seq=390@{t}' for t in (LIGHT + 60, HALF - 66, LIGHT2 + 50, DIE - 30))
    s.add(f'player {X + 10} {Y + 7} 0 1024 1127,1079,1333 stand=808 walk=819' + hurt + swing); T = (10, 7); spots = [(ICE, T)]
    if wrong: path = []; T2 = T
    else: path = [(11, 7, ICE + 66, 1), (12, 7, ICE + 96, 1)]; T2 = (12, 7)
    path += [(T2[0] - 1, 7, ICE2 + 66, 1), (T2[0] - 2, 7, ICE2 + 96, 1)]; spots.append((ICE2, T2))
    for x, y, t, sp in path: s.add(f'walk p1 {X + x} {Y + y} {t} {sp}')
    for t0, (x, y) in spots:
        for i, (a, b) in enumerate(NINE):
            if (x + a, y + b)[1] < HOME[1] or not (HOME[0] <= x + a < HOME[0] + 5): s.add(f"spot {got['frost' if i % 2 else 'frost2']} {X + x + a} {Y + y + b} 0 {t0}")
        s.add(f"spot {got['burst']} {X + x} {Y + y} 0 {t0 + 153}")
    for t0 in (LIGHT, LIGHT2): s.add(f"proj {got['projectile']} n1 p1 470 90 {t0 + 126} {t0 + 150} 10 60"); s.add(f"aspot p1 {got['impact']} 0 {t0 + 150}")
    return R, s
def camera(t): return dict(at=(10.5, curve((0, 7.6), (LIGHT, 8.2), (DIE, 8.4), (END, 9))(t)), view=(curve((0, 0), (LIGHT, 60), (LIGHT + 130, 210), (ICE, 210), (ICE + 150, 90), (HALF, 60), (LIGHT2 + 120, 1960 - 2048), (ICE2, -70), (DIE, 40), (END, 120))(t) % 2048, 262, curve((0, 2300), (LIGHT, 1950), (DIE, 1950), (END, 2350))(t)))
def shots(wrong, ts):
    out = {}
    for low in (False, True):
        mine = [t for t in ts if (t >= HALF) == low]
        for i in range(0, len(mine), 120):
            part = mine[i:i + 120]; R, s = scene(wrong, low)
            for t in part: k = camera(t); R.aim(s, t, k['view'], [t], 1, at=k['at'])
            r = scenery.run(s); out.update({t: r[t][t] for t in part}); print('frames', len(out), flush=True)
    return [out[t] for t in ts]
def caption(im, t, wrong):
    line = [c for u, c in RIGHT if u <= t][-1]; bad = False
    if wrong:
        for u, v, c in WRONG:
            if u <= t < v: line, bad = c, True
        if ICE + 154 <= t < HALF and not bad: line = ''
    if not line: return im
    im = im.copy(); d = ImageDraw.Draw(im); f = ImageFont.truetype('arial.ttf', 13); w = d.textlength(line, font=f); x = (im.width - w) / 2; y = im.height - 20; d.rectangle((x - 6, y - 3, x + w + 6, y + 16), fill=(12, 12, 14)); d.text((x, y), line, fill=(255, 90, 70) if bad else (255, 214, 90), font=f); return im
if __name__ == '__main__':
    wrong = sys.argv[1] == 'wrong'; out = D / '../films'; out.mkdir(exist_ok=True); K = [30, BITE + 33, LIGHT + 60, LIGHT + 118, LIGHT + 142, LIGHT + 156, ICE + 80, ICE + 145, ICE + 160, HALF + 60, LIGHT2 + 112, DIE + 30]
    ts = K if 'stills' in sys.argv else sorted(set(range(0, END, 4)) | {k // 4 * 4 for k in K}); F = {t: caption(f, t, wrong) for t, f in zip(ts, shots(wrong, ts))}
    if 'stills' not in sys.argv: stage.film([F[t] for t in ts], out / f'fight-{sys.argv[1]}.mp4', 4)
    G = [F[k if k in F else k // 4 * 4] for k in K]; stage.grid([G[i:i + 4] for i in range(0, 12, 4)], out / f'fight-{sys.argv[1]}.png', gap=3)
