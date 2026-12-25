"""python osrs.py run film.py wake|right|wrong|stills : the fight as a player meets it, in the place. Scenes are drawn one by one and joined: asleep, getting up, whole, below half."""
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D))
from osrskit import scenery, stage
from osrskit.asset import Asset
from osrskit.effects import curve, place
from world import *
TOP = D.parent; FX = {'rock': ['projectile', 'impact'], 'slap': ['impact'], 'shed': ['warning', 'impact'], 'weight': ['warning', 'impact']}
GEAR = '1127,1079,1333'


def what_gives_way():
    """The grass, a bush, a piece of fence on that ground are the game's own, and the server puts mud or nothing in their place (export/make_fight.py). A film cannot swap a piece of the game, so here each such thing is a copy that can, made in the scratch folder."""
    from osrskit import config
    from osrskit.asset import game
    from osrskit.model import Model
    d = json.loads((D / 'rising.json').read_text()); S = config.path('scratch') / 'crossing-grass'; when = d['when']['wake']; new = []; stand = {(*q['at'], q.get('shape', 10)): q for q in d['pieces'] if isinstance(q['use'], int) and not q.get('plane')}
    for q in d['pieces']:
        if isinstance(q['use'], str): q['use'] = str(D / q['use'])
    for r in when: r[1] = str(D / r[1])
    for x, y, sh, g, rot, n, c in json.loads((D / 'changes.json').read_text()):
        if g is None: f = D / n; new.append(dict(use=str(f), at=[x, y], rot=rot, shape=sh))
        else:
            f = S / f"{g}-{sh}-{(n or 'nothing').split('/')[-1]}"
            if not (f / 'asset.json').exists():
                o = game().obj(g); f.mkdir(parents=True, exist_ok=True); k = o['shapes'].index(sh) if sh in (o['shapes'] or []) else 0; m = Model.combine([game().model(i) for i in (o['models'] if not o['shapes'] else [o['models'][k]])]).recolour(o.get('recolor') or []); sc = o.get('scale') or [128] * 3
                if list(sc) != [128] * 3: m.d['vertices'] = [[int(a * b / 128) for a, b in zip(v, sc)] for v in m.d['vertices']]
                m.save(str(f / 'model.bin')); (f / 'woken.bin').write_bytes((D / (n or 'pieces/nothing') / 'woken.bin').read_bytes()); light = dict(ambient=25, contrast=20) if sh == 22 else dict(ambient=o.get('ambient') or 0, contrast=o.get('contrast') or 0)
                (f / 'asset.json').write_text(json.dumps(dict(kind='object', name='Gives way', size=o['size'], shape=sh, **light, models=['model.bin'], peers=[], solid=False, states={'woken': {'models': ['woken.bin']}})))
            stand[x, y, sh]['use'] = str(f)
        when.append([c, str(f), 'woken'])
    d['when']['wake'] = [list(r) for r in sorted({tuple(r) for r in when})]; d['pieces'] += new; d['land'] = str(D / 'land.py'); (S / 'room').mkdir(parents=True, exist_ok=True); (S / 'room' / 'ensemble.json').write_text(json.dumps(d)); return S / 'room'


class Show:
    def __init__(self, room, low=False, boss=True, start=SPAWN, turns=None):
        R = self.R = scenery.Room(room if isinstance(room, Path) else D / room); R.d.update(players=[], actors=[], effects=[]); got = self.g = {}; cast = R.cast

        def with_him():
            cast()
            if boss: got['npc'], self.c = Asset(TOP / 'boss' / ('low' if low else '.')).place(R.o)
            for f, parts in FX.items():
                for p in parts: got[f, p] = place(R.o, Asset(TOP / 'effects' / f), p)
        R.cast = with_him; play = R.turns(turns or {}); self.s = R.scene(); play(self.s); self.X, self.Y = R.x, R.y; self.start = start; self.says = []

    def go(self, boss_seqs, player, player_seqs=(), face=1024):
        s = self.s
        if boss_seqs is not None: s.add(f"npc {self.g['npc']} {self.X + self.start[0]} {self.Y + self.start[1]} 0" + ''.join(f' seq={self.c[n]}@{t}' for n, t in boss_seqs))
        s.add(f'player {self.X + player[0]} {self.Y + player[1]} 0 {face} {GEAR} stand=808 walk=819' + ''.join(f' seq={q}@{t}' for q, t in player_seqs))

    def walk(self, who, path, t, every=30, speed=1):
        for i, (x, y) in enumerate(path): self.s.add(f'walk {who} {self.X + x} {self.Y + y} {t + i * every} {speed}')

    def spot(self, f, p, x, y, t, up=0): self.s.add(f'spot {self.g[f, p][0]} {self.X + x} {self.Y + y} {up} {t}')
    def on_boss(self, f, p, t): self.s.add(f"aspot n1 {self.g[f, p][0]} 0 {t}")
    def on_player(self, f, p, t): self.s.add(f"aspot p1 {self.g[f, p][0]} 0 {t}")

    def rock(self, t):
        self.s.add(f"proj {self.g['rock', 'projectile'][0]} n1 p1 500 80 {t + 97} {t + 121} 12 300"); self.on_player('rock', 'impact', t + 121)

    def say(self, t, text): self.says.append((t, text))

    def frames(self, ts, cam):
        for t in ts: k = cam(t); self.R.aim(self.s, t, k[1], [t], 1.25, at=k[0])
        r = scenery.run(self.s); out = []; font = ImageFont.truetype('arialbd.ttf', 17)
        for t in ts:
            im = r[t][t].copy(); d = ImageDraw.Draw(im); text = ''
            for a, q in self.says:
                if t >= a: text = q
            if text: w = d.textlength(text, font=font); d.rectangle(((im.width - w) / 2 - 8, im.height - 30, (im.width + w) / 2 + 8, im.height - 6), fill=(12, 12, 10)); d.text(((im.width - w) / 2, im.height - 28), text, fill=(255, 208, 40), font=font)
            out.append(im)
        return out


def camera(path):
    cols = [curve(*[(r[0], r[i]) for r in path]) for i in range(1, 6)]; return lambda t: ((cols[0](t), cols[1](t)), (cols[2](t) % 2048, cols[3](t), cols[4](t)))


span = lambda a, b, ts, step=3: list(range(a, b, step)) if ts is None else [t for t in ts if a <= t < b]
UP = 520


def wake(ts=None, end=UP + 330):
    """he walks over the bridge and on; it gets up behind him"""
    cam = camera([(0, 13.5, 26, 40, 250, 1500), (240, 13.5, 20, 60, 260, 1500), (UP - 60, 13.5, 14.5, 20, 262, 1550), (UP, 13.4, 15.5, 0, 262, 1650), (UP + 150, 13.4, 15.5, 0, 262, 1700), (end, 13.4, 14.6, 0, 262, 1650)])
    a = Show('ensemble.json', boss=False); a.go(None, (13, 28), face=0); a.walk('p1', [(13, y) for y in range(27, 11, -1)], 6, 30); a.say(0, 'An old road over a nameless river')
    f1 = a.frames(span(0, UP, ts), cam)
    b = Show(what_gives_way(), turns={'wake': UP}); b.go([('wake', UP)], (13, 12), face=0); b.walk('p1', [(13, 11), (13, 12)], UP + 56, 30)
    b.say(0, 'An old road over a nameless river'); b.say(UP + 40, 'The bridge gets up'); return f1 + b.frames(span(UP, end, ts), cam)


A, B_, C_, D_, T1 = 60, 300, 540, 840, 1160


def whole(right, ts=None):
    S = Show('awake.json'); hits = [(390, 24), (390, B_ - 60), (390, B_ + 190), (390, C_ + 230)]
    S.go([('rock_warn', A), ('rock', A + 90), ('slap_warn', B_), ('slap', B_ + 120), ('shed_warn', C_), ('shed', C_ + 150), ('weight_warn', D_), ('weight', D_ + 210)], (13, 10), hits)
    S.say(0, 'The Old Crossing'); S.rock(A); S.say(A, 'He tears up the bank  ->  PROTECT FROM MISSILES' if right else 'He tears up the bank  (no prayer)'); S.say(A + 122, 'Prayed: it breaks and does nothing' if right else 'It breaks on you')
    S.walk('p1', [(13, y) for y in (11, 12, 13, 14)], A + 170, 15, 2)
    S.say(B_, 'One hand goes up  ->  PROTECT FROM MELEE' if right else 'One hand goes up  (no prayer)'); S.spot('slap', 'impact', 13, 14, B_ + 127); S.say(B_ + 126, 'Prayed: the slap does nothing' if right else 'The slap lands on you')
    S.say(C_, 'He shakes the road off his back  ->  STAND WHERE NO STONE WILL FALL' if right else 'He shakes the road off his back  (stands still)'); S.spot('shed', 'warning', 13, 14, C_); S.spot('shed', 'impact', 13, 14, C_ + 148)
    if right: S.walk('p1', [(12, 14)], C_ + 66)
    S.say(C_ + 152, 'The slabs come down beside you' if right else 'A slab comes down on you')
    x = 12 if right else 13; S.say(D_, 'He stands the road on end, the river comes up  ->  GET BACK' if right else 'He stands the road on end, the river comes up  (stands still)'); S.on_boss('weight', 'warning', D_); S.spot('weight', 'impact', SPAWN[0] + 2, SPAWN[1] + 2, D_ + 217)
    if right: S.walk('p1', [(x, 13), (x, 12), (x, 11), (x, 10)], D_ + 52, 30)
    S.say(D_ + 216, 'His whole weight, on nobody' if right else 'His whole weight, on you')
    cam = camera([(0, 13.5, 13.4, 0, 262, 1650), (B_ - 40, 13.6, 14.6, 30, 262, 1600), (C_ - 30, 13.6, 14.6, 60, 270, 1650), (C_ + 200, 13.4, 14.4, 60, 275, 1700), (D_, 13.4, 14.2, 0, 280, 1900), (T1, 13.4, 14.2, 0, 280, 1950)])
    return S.frames(span(0, T1, ts), cam)


E_, F_, T2 = 190, 520, 720


def low(right, ts=None):
    S = Show('awake.json', low=True); S.go([('shed_warn', E_), ('shed', E_ + 150), ('death', F_)], (12, 10), [(390, 130), (390, E_ + 230), (390, F_ - 50)]); S.walk('n1', [(11, 14), (11, 13), (11, 12), (11, 11)], 20, 32)
    S.say(0, 'Below half health the road is gone, and the back it kept flat stands up'); S.say(E_, 'He bucks  ->  STAND WHERE NO STONE WILL FALL' if right else 'He bucks  (stands still)'); S.spot('shed', 'warning', 12, 10, E_); S.spot('shed', 'impact', 12, 10, E_ + 148)
    if right: S.walk('p1', [(13, 10)], E_ + 66)
    S.say(F_, 'He sinks on his belly and lies still')
    cam = camera([(0, 13.2, 13.0, 1990, 262, 1700), (E_, 13.2, 12.0, 60, 272, 1650), (F_ - 60, 13.2, 12.0, 60, 272, 1650), (F_ + 40, 13.4, 12.6, 20, 262, 1700), (T2, 13.4, 12.6, 0, 262, 1700)])
    return S.frames(span(0, T2, ts), cam)


if __name__ == '__main__':
    how = sys.argv[1] if len(sys.argv) > 1 else 'right'; (TOP / 'films').mkdir(exist_ok=True)
    if how == 'stills':
        which = sys.argv[2] if len(sys.argv) > 2 else 'wake,whole,low'; F = []
        if 'wake' in which: F += wake([30, 180, 300, 480, UP + 4, UP + 60, UP + 90, UP + 120, UP + 150, UP + 180, UP + 220, UP + 300])
        if 'whole' in which: F += whole(True, [30, A + 60, A + 88, A + 108, A + 126, B_ + 100, B_ + 124, B_ + 136, C_ + 40, C_ + 110, C_ + 140, C_ + 154, D_ + 40, D_ + 120, D_ + 206, D_ + 220])
        if 'low' in which: F += low(True, [60, 170, E_ + 80, E_ + 120, F_ + 30, F_ + 60, F_ + 90, F_ + 110])
        stage.grid([F[i:i + 4] for i in range(0, len(F), 4)], D / 'stills.png', gap=3)
    elif how == 'wake': F = wake(); stage.film(F, TOP / 'films' / 'getting-up.mp4', 3); print(len(F), 'frames')
    else: right = how == 'right'; F = wake() + whole(right) + low(right); stage.film(F, TOP / 'films' / f'fight-{how}.mp4', 3); print(len(F), 'frames')
