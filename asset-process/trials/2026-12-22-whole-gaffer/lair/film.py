"""The whole fight in the lair, twice: once answered right, once with one wrong answer.
  python osrs.py run film.py right|wrong [stills T,T,..]      -> ../films/fight-right.mp4 (512 wide) and .png; captions are ours, burnt in, to say what the player does."""
import sys, math, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D = Path(__file__).resolve().parent
from osrskit import scenery, stage, effects
from osrskit.asset import Asset
from osrskit.effects import curve

GATHER, SLAM, BREATH, SWING, DIE, END = 130, 318, 528, 798, 928, 1290
HALF = 282                                       # his health falls to a half: the server swaps him for the worn one
HOME = (13, 13)                                   # his south-west tile
CAPTIONS = [(0, 'The Mother Furnace: the Gaffer pumps the bellows on his back'),
            (GATHER, 'GATHER: a gob grows before the bulb  ->  PROTECT FROM MISSILES'),
            (GATHER + 95, 'prayed: the glass splashes and does nothing'),
            (HALF, 'half his health gone: the fire wears thin and somebody is in it'),
            (SLAM, 'CULLET: both fists up, a square at your feet  ->  STEP OUT'),
            (SLAM + 96, 'out of the square: the shards miss'),
            (BREATH, 'FULL BREATH: the bulb swells, the old man shows in it  ->  GET IN UNDER HIM'),
            (BREATH + 153, 'under him: the glass goes over you'),
            (BREATH + 180, 'headless: the old man blows a new one'),
            (SWING, 'strike him'),
            (DIE, 'the last breath: the bulb breaks, the fire sinks, the furnace goes out')]
WRONG = [(GATHER + 95, 'prayed: the glass splashes and does nothing'), (BREATH + 153, 'STAYED AWAY: the shards come down on you  (heavy damage)')]


def scene(wrong, worn=False):
    R = scenery.Room(D); d = R.d; d['players'] = []; d['actors'] = []; d['effects'] = []
    got = {}
    cast = R.cast

    def with_all():
        cast()
        got['boss'] = Asset(D / ('../boss/low' if worn else '../boss')).place(R.o)
        for e in ('gather', 'slam', 'breath'):
            a = Asset(D / '../effects' / e)
            for k in a.d['parts']: got[e, k] = effects.place(R.o, a, k)
    R.cast = with_all
    swaps = []
    for q in d['pieces']:
        if isinstance(q['use'], int): continue
        n = q['use'].split('/')[-1]
        T = []
        if n == 'fire': T = [('roar', BREATH), (None, BREATH + 170), ('dying', DIE + 50), ('out', DIE + 228)]
        if n.startswith('bellows_'): T = [('roar', BREATH), (None, BREATH + 170), ('dying', DIE + 50)]
        if n.startswith('lava'): T = [('cold', DIE + 130 + 14 * int(n[4:]))]
        swaps += [(R.id(q['use'], st)[0], q, t) for st, t in T]
    s = R.scene(); X, Y = R.x, R.y
    nid, c = got['boss']; q = lambda n, t: f' seq={c[n]}@{t}'
    seqs = (q('gather_warn', GATHER) + q('gather', GATHER + 60) + q('slam_warn', SLAM) + q('slam', SLAM + 90) + q('slam_up', SLAM + 120)
            + q('breath_warn', BREATH) + q('breath', BREATH + 150) + q('reblow', BREATH + 180) + q('block', SWING + 20) + q('death', DIE))
    s.add(f'npc {nid} {X + HOME[0]} {Y + HOME[1] + 2} 0' + seqs)
    for i, y in enumerate((1, 0)): s.add(f'walk n1 {X + HOME[0]} {Y + HOME[1] + y} {i * 30} 1')
    # the player
    swing = ''.join(f' seq=390@{t}' for t in (SWING, SWING + 36, SWING + 72))
    hurt = f' seq=424@{BREATH + 180}' if wrong else ''
    s.add(f'player {X + 15} {Y + 4} 0 1024 1127,1079,1333 stand=808 walk=819' + hurt + swing)
    path = [(15, 5, 0, 1), (15, 6, 30, 1), (15, 7, 60, 1), (15, 8, 90, 1),
            (16, 8, SLAM + 30, 1), (17, 8, SLAM + 60, 1)]
    if not wrong: path += [(17, 10, BREATH + 62, 2), (16, 12, BREATH + 92, 2), (16, 12, SWING - 30, 1)]
    else: path += [(17, 10, BREATH + 300, 2), (16, 12, BREATH + 330, 2)] if False else [(17, 10, SWING - 60, 2), (16, 12, SWING - 30, 2)]
    for x, y, t, sp in path: s.add(f'walk p1 {X + x} {Y + y} {t} {sp}')
    g = lambda e, k: got[e, k][0]
    spot = lambda gid, x, y, t, up=0: s.add(f'spot {gid} {X + x} {Y + y} {up} {t}')
    if wrong: s.add(f"spot {g('breath', 'struck')} {X + 17} {Y + 8} 0 {BREATH + 170}")
    # gather: the gob leaves him, flies, splashes on the player
    s.add(f"proj {g('gather', 'projectile')} n1 p1 515 100 {GATHER + 64} {GATHER + 96} 6 390")
    s.add(f"aspot p1 {g('gather', 'impact')} 0 {GATHER + 96}")
    spot(g('gather', 'spill'), 15, 8, GATHER + 98)
    spot(g('slam', 'warning'), 15, 8, SLAM); spot(g('slam', 'impact'), 15, 8, SLAM + 93)
    spot(g('breath', 'warning'), HOME[0] + 2, HOME[1] + 2, BREATH); spot(g('breath', 'burst'), HOME[0] + 2, HOME[1] + 2, BREATH + 153)
    for i, qq, t in swaps: s.add(f"loc {i} {X + qq['at'][0]} {Y + qq['at'][1]} 10 {qq['rot']} {t} - sync")
    return R, s


def camera(t):
    y = curve((0, 11.9), (120, 13.6), (SLAM, 13.4), (BREATH, 13.8), (BREATH + 100, 14.3), (SWING, 14.6), (DIE, 15.0), (END, 16))(t)
    dist = curve((0, 2350), (GATHER, 2150), (SLAM, 2200), (BREATH, 2350), (BREATH + 150, 2500), (BREATH + 260, 2100), (DIE, 2000), (DIE + 120, 2400), (END, 3000))(t)
    yaw = curve((0, 0), (SWING - 100, 0), (SWING + 60, 150), (DIE, 150), (DIE + 200, 0), (END, 0))(t)
    return dict(at=(15.2, y), view=(yaw % 2048, curve((0, 270), (DIE, 270), (END, 320))(t), dist))


def shots(wrong, ts, zoom):
    out = {}
    for worn in (False, True):                    # one scene for each form of him; a frame is taken from the one that is him at that moment
        mine = [t for t in ts if (t >= HALF) == worn]
        if not mine: continue
        R, s = scene(wrong, worn)
        for t in mine:
            k = camera(t); R.aim(s, t, k['view'], [t], zoom, at=k['at'])
        r = scenery.run(s); out.update({t: r[t][t] for t in mine})
    return [out[t] for t in ts]


def caption(im, t, wrong):
    line = [c for u, c in CAPTIONS if u <= t][-1]
    if wrong:
        for u, c in WRONG:
            if u <= t < u + (85 if u < BREATH else 120): line = c
        if BREATH + 62 <= t < BREATH + 153: line = 'FULL BREATH: the player does not move'
    im = im.copy(); d = ImageDraw.Draw(im)
    try: f = ImageFont.truetype('arial.ttf', 13)
    except OSError: f = ImageFont.load_default()
    w = d.textlength(line, font=f); x = (im.width - w) / 2; y = im.height - 20
    d.rectangle((x - 6, y - 3, x + w + 6, y + 16), fill=(12, 12, 14))
    d.text((x, y), line, fill=(255, 214, 90) if not (wrong and 'STAYED' in line) else (255, 90, 70), font=f)
    return im


if __name__ == '__main__':
    a = sys.argv[1:]; wrong = a[0] == 'wrong'
    out = D / '../films'; out.mkdir(exist_ok=True)
    if len(a) > 2 and a[1] == 'stills':
        ts = [int(x) for x in a[2].split(',')]; F = [caption(f, t, wrong) for f, t in zip(shots(wrong, ts, 1), ts)]
        stage.grid([F[i:i + 3] for i in range(0, len(F), 3)], out / f'stills-{a[0]}.png', gap=3)
    else:
        step = 3; ts = list(range(0, END, step)); F = [caption(f, t, wrong) for f, t in zip(shots(wrong, ts, 1), ts)]
        stage.film(F, out / f'fight-{a[0]}.mp4', step); print(len(F), 'frames')
        k = [20, 185, 236, HALF + 24, SLAM + 70, SLAM + 100, BREATH + 40, BREATH + 147, BREATH + 162, BREATH + 225, DIE + 45, DIE + 300]
        stage.grid([[F[q // step] for q in k[i:i + 3]] for i in range(0, 12, 3)], out / f'fight-{a[0]}.png', gap=3)
