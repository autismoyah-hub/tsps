"""python osrs.py run film.py [OUT.webp] [step] [zoom] : the fight in the lair as a player meets it: he walks, the warning, the fall, the print that stays, his death in the mould, her eyes."""
import sys, json, math
from pathlib import Path
D = Path(__file__).resolve().parent; K = D.parent / 'U/kit'; sys.path.insert(0, str(K if K.exists() else D.parents[1] / 'kit'))
from osrskit import scenery, stage
from osrskit.effects import curve
SUN = json.loads((D / 'ensemble.json').read_text())['actors'][0]['use']
W0, HIT, DIE = 200, 320, 640                                                      # the warning goes up; he lands; he dies. What the room does then: "when" in ensemble.json
def scene():
    R = scenery.Room(D); d = R.d; d['players'] = []; T = 7                 # T: the row of the tile he falls on, three from his middle
    d['actors'] = []; d['effects'] = [{'use': SUN + '/effects', 'part': p, 'at': [10, T], 'start': W0 + c, 'height': 6} for p, c in (('noon', 0), ('sunset', 119), ('print', 121))]
    room = R.turns({'special': W0, 'death': DIE}, mark=(10, T)); cast = R.cast; got = {}
    def with_him():                                                     # his id and clips, before the cache is written
        cast(); from osrskit.asset import Asset; got['id'], got['c'] = Asset(R.dir / SUN).place(R.o)
    R.cast = with_him; s = R.scene(); X, Y = R.x, R.y; c = got['c']; q = lambda n, t: f" seq={c[n]}@{t}"
    s.add(f"npc {got['id']} {X + 8} {Y + 11} 0" + q('warn', W0) + q('slam', HIT) + q('attack', 470) + q('death', DIE))
    for i in range(3): s.add(f'walk n1 {X + 8} {Y + 10 - i} {60 + 30 * i} 1')
    s.add(f'player {X + 10} {Y + 0} 0 1024 1127,1079,1333 stand=808 walk=819 seq=390@480 seq=390@560 seq=390@610')
    path = [(10, y, 10 + 25 * i) for i, y in enumerate(range(1, T + 1))] + [(11, T, 236), (12, T - 1, 266), (13, T - 1, 296), (12, T, 430)]
    for x, y, t in path: s.add(f'walk p1 {X + x} {Y + y} {t} 1')
    room(s); return R, s                                                    # the print glows where he fell; she takes hold again, and wakes
END = 1080
def camera(t):
    """What a player does with it: a little turn while walking up, still while the mark is read, and up to her face at the end."""
    y = curve((0, 1.5), (190, 7), (330, 7.4), (640, 8), (770, 11.4), (900, 13.4), (END, 14))(t); x = curve((0, 10.5), (230, 10.5), (330, 11.3), (640, 11), (770, 10.5), (END, 10.5))(t)
    return dict(at=(x, y), view=(curve((0, 1900), (200, 2010), (330, 2040), (640, 2140), (780, 2048), (END, 2048))(t) % 2048, 256, curve((0, 1500), (200, 1650), (640, 1650), (780, 1560), (920, 1240), (END, 1130))(t)))
if __name__ == '__main__':
    out = Path(sys.argv[1] if len(sys.argv) > 1 else D / 'fight.webp'); step = int(sys.argv[2]) if len(sys.argv) > 2 else 3; zoom = float(sys.argv[3]) if len(sys.argv) > 3 else 2; R, s = scene(); ts = list(range(0, END, step))
    for t in ts: k = camera(t); R.aim(s, t, k['view'], [t], zoom, at=k['at'])
    r = scenery.run(s); F = [r[t][t] for t in ts]
    if step > 9: stage.grid([F[i:i + 5] for i in range(0, len(F), 5)], out.with_suffix('.png'), gap=3); print(out.with_suffix('.png'))
    else:
        stage.film(F, out.with_suffix('.mp4'), step); stage.film([f.resize((f.width // 2, f.height // 2), 1) for f in F], out.with_suffix('.webp'), step); print(out, len(F))
        k = [180, 246, 318, 336, 480, 720, 816, 1050]; stage.grid([[F[q // step].resize((640, 418), 1) for q in k[i:i + 2]] for i in range(0, 8, 2)], out.with_suffix('.png'), gap=3)
