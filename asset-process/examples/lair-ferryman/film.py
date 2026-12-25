"""python osrs.py run film.py [stills T,T,..] : the fight as a player meets it. He walks up the tail; a blow; the special (lamps sink, he stands up white, the island opens its eyes, he falls);
the tail over the hood; his death; the eyes shut, the lamps go out over the river. Writes fight.mp4 (512 wide) and fight.png, or look/stills.png."""
import sys, json, math
from pathlib import Path
D = Path(__file__).resolve().parent; K = D.parent / 'U/kit'; sys.path.insert(0, str(K if K.exists() else D.parents[1] / 'kit'))
from osrskit import scenery, stage
from osrskit.effects import curve
BOSS = 'ferryman'; SLAP, W0, STING, DIE, END = 130, 240, 480, 590, 1330; HIT = W0 + 120
def scene():
    R = scenery.Room(D); d = R.d; d['players'] = []; d['actors'] = []; T = 10
    d['effects'] = [{'use': BOSS + '/effects', 'part': p, 'at': [13, T], 'start': c, 'height': 17} for p, c in (('shade', W0), ('wash', HIT))]
    room = R.turns({'special': W0, 'death': DIE})                          # what the room does and when: "when" in ensemble.json, the same list a server plays
    cast = R.cast; got = {}
    def with_him():
        cast(); from osrskit.asset import Asset; got['id'], got['c'] = Asset(R.dir / BOSS).place(R.o)
    R.cast = with_him; s = R.scene(); X, Y = R.x, R.y; c = got['c']; q = lambda n, t: f" seq={c[n]}@{t}"
    s.add(f"npc {got['id']} {X + 11} {Y + 11} 0" + q('slap', SLAP) + q('warn', W0) + q('slam', HIT) + q('sting', STING) + q('death', DIE) + q('dead', DIE + 143))
    s.add(f'player {X + 13} {Y + 5} 0 1024 1127,1079,1333 stand=808 walk=819 seq=390@110 seq=390@440 seq=390@520 seq=390@570')
    path = [(13, y, 5 + 18 * i) for i, y in enumerate(range(6, T + 1))] + [(13 + i, T, 262 + 20 * (i - 1)) for i in range(1, 6)] + [(18 - i, T - (i > 1), 400 + 18 * i) for i in range(1, 6)] + [(13, 8, 640), (13, 7, 665), (13, 6, 690)]
    for x, y, t in path: s.add(f'walk p1 {X + x} {Y + y} {t} 1')
    room(s); return R, s
def camera(t):
    y = curve((0, 9.5), (110, 11.6), (W0, 12), (HIT, 12.6), (DIE, 12.4), (760, 13.5), (950, 13.8), (END, 14))(t); x = curve((0, 13.5), (250, 13.5), (360, 14.4), (460, 13.8), (600, 13.5))(t)
    return dict(at=(x, y), view=(curve((0, 1920), (200, 2010), (HIT, 2036), (DIE, 2130), (760, 2060), (END, 2048))(t) % 2048, curve((0, 256), (DIE, 256), (800, 256), (1000, 300), (END, 330))(t), curve((0, 1500), (180, 1850), (HIT, 1950), (DIE, 1800), (720, 1700), (820, 1900), (1050, 2700), (END, 3100))(t)))
def shots(ts, zoom):
    R, s = scene()
    for t in ts: k = camera(t); R.aim(s, t, k['view'], [t], zoom, at=k['at'])
    r = scenery.run(s); return [r[t][t] for t in ts]
if __name__ == '__main__':
    a = [x for x in sys.argv[1:]]
    if a and a[0] == 'stills': F = shots([int(x) for x in a[1].split(',')], 1.25); stage.grid([F[i:i + 3] for i in range(0, len(F), 3)], D / 'look/stills.png', gap=3)
    else:
        step = 3; ts = list(range(0, END, step)); F = shots(ts, 1); stage.film(F, D / 'fight.mp4', step); print(len(F), 'frames')
        k = [90, 160, 225, 318, 357, 381, 516, 612, 720, 900, 1080, 1260]; stage.grid([[F[q // step] for q in k[i:i + 3]] for i in range(0, 12, 3)], D / 'fight.png', gap=3)
