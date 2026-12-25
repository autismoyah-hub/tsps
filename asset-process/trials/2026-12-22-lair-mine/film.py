"""python osrs.py run film.py [OUT.webp] [--step 3] [--zoom 2] [--ticks a,b,c]   the fight in the hall as a player meets it:
he walks in over the gangway, the warning (the lamps go out), the flood, the salt it leaves, a sweep, flung tears, his death, the lamps going out."""
import sys, json, math
from pathlib import Path
from osrskit import scenery, stage, effects as E
from osrskit.asset import Asset
from osrskit.effects import curve

D = Path('.').resolve()
a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
OUT = Path(a[0] if a and not a[0].startswith('--') else 'fight.webp')
W0 = 310; HIT = W0 + 150; SWEEP = 640; FLING = 750; DEATH = 870; GONE = DEATH + 182; END = 1320
MARK = (10, 5)                                         # the tile the flood is laid on: five from his middle, in front of him


def scene():
    R = scenery.Room(D); d = R.d; d['players'] = []; d['actors'] = []
    d['effects'] = [{'use': 'boss/effects/flood', 'part': 'seep', 'at': list(MARK), 'start': W0, 'height': 6}, {'use': 'boss/effects/flood', 'part': 'crust', 'at': list(MARK), 'start': HIT, 'height': 6}]
    dark = {k: R.id(f'pieces/{k}', 'dark')[0] for k in ('greatlamp', 'lamp', 'motherlamp')}; lit = {k: R.id(f'pieces/{k}')[0] for k in ('greatlamp', 'lamp', 'motherlamp')}
    B = Asset(D / 'boss'); T = Asset(D / 'boss/effects/tears'); got = {}
    left = {k: R.id(f'pieces/{k}')[0] for k in ('scar', 'remains')}
    faces = {(n, st): R.id(f'pieces/{n}', st)[0] for n in ('seam0', 'seam1') for st in ('open', None, 'rest')}
    cast = R.cast
    def with_him():
        cast(); got['boss'] = B.place(R.o); got['clot'] = E.place(R.o, T, 'projectile'); got['burst'] = E.place(R.o, T, 'impact')
    R.cast = with_him; s = R.scene(); X, Y = R.x, R.y; nid, c = got['boss']; q = lambda n, t: f' seq={c[n]}@{t}'
    # he: idles, then the warning, the fall, a sweep, the fling, death
    s.add(f'npc {nid} {X + 8} {Y + 11} 0' + q('warn', W0) + q('slam', HIT) + q('attack', SWEEP) + q('tears', FLING) + q('death', DEATH))
    for i in range(3): s.add(f'walk n1 {X + 8} {Y + 10 - i} {165 + 30 * i} 1')      # he crawls out to meet them
    s.add(f'player {X + 10} {Y - 3} 0 0 1127,1079,1333 stand=808 walk=819 run=824 seq=390@{SWEEP + 60} seq=390@{FLING + 130} seq=390@{DEATH - 40}')
    path = [(10, y, 24 + 28 * i, 1) for i, y in enumerate(range(-2, 6))]           # in over the gangway to the marked tile
    path += [(11, 5, W0 + 62, 2), (12, 5, W0 + 70, 2), (13, 6, W0 + 78, 2), (14, 6, W0 + 86, 2)]                      # out of the line of it
    path += [(13, 6, SWEEP + 8, 1), (12, 7, SWEEP + 34, 1), (12, 6, FLING - 30, 1), (13, 5, FLING + 90, 2)]
    for x, y, t, sp in path: s.add(f'walk p1 {X + x} {Y + y} {t} {sp}')
    gid, life = got['clot']; s.add(f'proj {gid} n1 p1 420 0 {FLING + 37} {FLING + 72} 10 340')
    bid, _ = got['burst']; s.add(f'aspot p1 {bid} 0 {FLING + 72}')
    # the lamps of the hall go out one after another as he rears, come back after he has wept, and go out for good when he lies dead
    lamps = [p for p in R.d['pieces'] if p['use'] in ('pieces/greatlamp', 'pieces/lamp', 'pieces/motherlamp')]
    def turns(p):
        cx, cz = p['at'][0] + .5 - 10.5, p['at'][1] + .5 - 10.5; return math.degrees(math.atan2(cx, cz)) % 360
    for p in sorted(lamps, key=turns):
        k = p['use'].split('/')[1]; t = turns(p); x, y = X + p['at'][0], Y + p['at'][1]; rot = p.get('rot', 0); far = abs((t - 180 + 180) % 360 - 180)      # 0 at the way in
        out = W0 + 34 + int(86 * (1 - far / 180)); back = HIT + 112 + int(56 * far / 180); end = GONE + 16 + int(130 * (1 - far / 180))
        if k == 'motherlamp': out, back, end = W0 + 128, HIT + 182, GONE + 168                  # the last to go, the last to come back
        for lid, at in ((dark[k], out), (lit[k], back), (dark[k], end)): s.add(f'loc {lid} {x} {y} 10 {rot} {at} - sync')
    for p in R.d['pieces']:                                                        # he is dead: the seams of the wall run dry
        if p['use'].split('/')[1].startswith(('weep', 'drip')):
            lid = R.id(p['use'])[0]; far = abs((turns(p) - 180 + 180) % 360 - 180); s.add(f"loc {lid} {X + p['at'][0]} {Y + p['at'][1]} 10 {p.get('rot', 0)} 99999999 {GONE + 30 + int(150 * far / 180)}")
    for p in R.d['pieces']:                                                        # the light on the salt goes and comes with its lamp
        if p['use'] not in ('pieces/glow', 'pieces/motherglow'): continue
        lid = R.id(p['use'])[0]; x, y = X + p['at'][0], Y + p['at'][1]; rot = p.get('rot', 0); t = turns(p); far = abs((t - 180 + 180) % 360 - 180)
        out, back, end = W0 + 34 + int(86 * (1 - far / 180)), HIT + 112 + int(56 * far / 180), GONE + 16 + int(130 * (1 - far / 180))
        if p['use'] == 'pieces/motherglow': out, back, end = W0 + 128, HIT + 182, GONE + 168
        s.add(f"loc {lid} {x} {y} 10 {rot} 99999999 {out}"); s.add(f"loc {lid} {x} {y} 10 {rot} {back}"); s.add(f"loc {lid} {x} {y} 10 {rot} 99999999 {end}")
    for p in R.d['pieces']:                                                        # the faces on the wall do as he does: they open with him and rest when he is dead
        name = p['use'].split('/')[1]
        if not name.startswith('seam'): continue
        x, y = X + p['at'][0], Y + p['at'][1]; rot = p.get('rot', 0); far = abs((turns(p) - 180 + 180) % 360 - 180)
        for state, at_ in (('open', W0 + 76 + int(40 * (1 - far / 180))), (None, HIT + 100 + int(50 * far / 180)), ('rest', GONE + 24 + int(140 * (1 - far / 180)))):
            s.add(f"loc {faces[name, state]} {x} {y} 10 {rot} {at_}")
    spawn = R.d['spawn']
    for k, t in (('scar', HIT + 108), ('remains', GONE - 34)):
        q_ = spawn[k]; s.add(f"loc {left[k]} {X + q_['at'][0]} {Y + q_['at'][1]} 10 {q_['rot']} {t} - sync")
    return R, s


def camera(t):
    """What a player does with it: follows himself in, settles back to read the floor, turns a little, ends on the dead hill."""
    x = curve((0, 10.5), (300, 10.6), (W0 + 90, 11.2), (SWEEP, 11.0), (DEATH, 11.0), (DEATH + 120, 10.5))(t)
    y = curve((0, 1.0), (120, 2.6), (260, 6.2), (W0, 6.6), (HIT + 80, 6.6), (SWEEP, 7.4), (DEATH, 7.6), (DEATH + 120, 9.0), (END, 9.6))(t)
    yaw = curve((0, 0), (260, 0), (W0 + 40, 40), (HIT, 150), (SWEEP, 160), (FLING, 90), (DEATH, 30), (END, -110))(t) % 2048
    dist = curve((0, 1750), (260, 1600), (W0, 1650), (HIT + 60, 1650), (DEATH, 1600), (END, 1900))(t)
    pitch = curve((0, 256), (W0, 290), (HIT + 60, 290), (DEATH, 270), (END, 290))(t)
    return dict(at=(x, y), view=(int(yaw), int(pitch), int(dist)))


def main():
    step = int(opt('--step', 3)); zoom = float(opt('--zoom', 2)); R, s = scene()
    ts = [int(v) for v in opt('--ticks', '').split(',') if v] or list(range(0, END, step))
    for t in ts:
        k = camera(t); R.aim(s, f'f{t}', k['view'], [t], zoom, dist=k['view'][2], at=k['at'])
        if t >= GONE: s.shots[-1][2].append('only=p1')
    r = scenery.run(s); F = [r[f'f{t}'][t] for t in ts]
    if '--ticks' in a:
        n = int(opt('--cols', 3)); stage.grid([F[i:i + n] for i in range(0, len(F), n)], OUT.with_suffix('.png'), None, None, gap=3); print(OUT.with_suffix('.png'))
    else:
        stage.film(F, OUT.with_suffix('.mp4'), step); stage.film([f.resize((f.width // 2, f.height // 2), 1) for f in F], OUT.with_suffix('.webp'), step); print(OUT, len(F))


main()
