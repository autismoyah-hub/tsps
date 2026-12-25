"""python osrs.py run film.py right|wrong|stills [A,B] : the fight as a player meets it, in the room with its states. Two scenes (whole, then below half), one film."""
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D = Path(__file__).resolve().parent
from osrskit import scenery, stage
from osrskit.asset import Asset
from osrskit.effects import curve, place

TOP = D.parent
FX = {'spit': ['projectile', 'impact'], 'stake': ['warning', 'impact'], 'gore': ['warning', 'impact'], 'vault': ['warning', 'impact']}


def scene(low, turns):
    R = scenery.Room(D); d = R.d; d['players'] = []; d['actors'] = []; d['effects'] = []
    room = R.turns(turns); cast = R.cast; got = {}

    def with_him():
        cast(); got['npc'], got['c'] = Asset(TOP / 'boss' / ('low' if low else '.')).place(R.o)
        for f, parts in FX.items():
            a = Asset(TOP / 'effects' / f)
            for p in parts: got[f, p] = place(R.o, a, p)
    R.cast = with_him; s = R.scene(); room(s); return R, s, got


class Show:
    def __init__(self, low, turns, start=(12, 12)):
        self.R, self.s, self.g = scene(low, turns); self.c = self.g['c']; self.X, self.Y = self.R.x, self.R.y; self.boss = []; self.start = start
        self.says = []

    def q(self, name, t): return f" seq={self.c[name]}@{t}"

    def go(self, boss_seqs, player_start, player_seqs=()):
        s = self.s; X, Y = self.X, self.Y
        s.add(f"npc {self.g['npc']} {X + self.start[0]} {Y + self.start[1]} 0" + ''.join(self.q(n, t) for n, t in boss_seqs))
        s.add(f'player {X + player_start[0]} {Y + player_start[1]} 0 1024 1127,1079,1333 stand=808 walk=819' + ''.join(f' seq={q}@{t}' for q, t in player_seqs))

    def walk(self, who, path, t, every=30, speed=1):
        for i, (x, y) in enumerate(path): self.s.add(f'walk {who} {self.X + x} {self.Y + y} {t + i * every} {speed}')

    def spot(self, f, p, x, y, t, up=0): self.s.add(f'spot {self.g[f, p][0]} {self.X + x} {self.Y + y} {up} {t}')
    def on_boss(self, f, p, t): self.s.add(f"aspot n1 {self.g[f, p][0]} 0 {t}")
    def on_player(self, f, p, t): self.s.add(f"aspot p1 {self.g[f, p][0]} 0 {t}")

    def spit(self, t):
        self.s.add(f"proj {self.g['spit', 'projectile'][0]} n1 p1 610 80 {t + 95} {t + 123} 8 160")
        self.on_player('spit', 'impact', t + 123)

    def say(self, t, text): self.says.append((t, text))

    def frames(self, T, cam, step=3, ts=None):
        ts = ts or list(range(0, T, step))
        for t in ts: k = cam(t); self.R.aim(self.s, t, k[1], [t], 1.25, at=k[0])
        r = scenery.run(self.s); out = []
        font = ImageFont.truetype('arialbd.ttf', 17)
        for t in ts:
            im = r[t][t].copy(); d = ImageDraw.Draw(im); text = ''
            for a, q in self.says:
                if t >= a: text = q
            if text:
                w = d.textlength(text, font=font); d.rectangle(((im.width - w) / 2 - 8, im.height - 30, (im.width + w) / 2 + 8, im.height - 6), fill=(12, 12, 10)); d.text(((im.width - w) / 2, im.height - 28), text, fill=(255, 208, 40), font=font)
            out.append(im)
        return out


def camera(path):
    """path: [(cycle, x, y, yaw, pitch, dist)]"""
    cols = [curve(*[(r[0], r[i]) for r in path]) for i in range(1, 6)]
    return lambda t: ((cols[0](t), cols[1](t)), (cols[2](t) % 2048, cols[3](t), cols[4](t)))


A, B, C, T1 = 200, 390, 690, 960          # spit, stake, gore
E, F, T2 = 90, 520, 900                    # vault, death


def whole(right, ts=None):
    S = Show(False, {})
    S.go([('spit_warn', A), ('spit', A + 90), ('stake_warn', B), ('stake', B + 150), ('gore_warn', C), ('gore', C + 180)], (13, 2),
         [(390, 60), (390, 520), (390, 650)])
    S.walk('p1', [(13, y) for y in range(3, 9)], 0, 18, 1)
    S.walk('n1', [(12, 11), (12, 10)], 110, 34)
    S.say(0, 'The Gnawed Head: the Toothwalker walks on his own teeth')
    S.spit(A)
    S.say(A, 'He swells with seawater  ->  PROTECT FROM MISSILES' if right else 'He swells with seawater  (no prayer)')
    S.say(A + 125, 'Prayed: the water does nothing' if right else 'The brine hits')
    S.spot('stake', 'warning', 13, 8, B); S.spot('stake', 'impact', 13, 8, B + 158)
    S.say(B, 'A tooth goes up, the ground sickens  ->  STEP OFF IT')
    if right: S.walk('p1', [(12, 8), (11, 8)], B + 48, 22)
    S.say(B + 156, 'His tooth comes up where you stood' if right else 'His tooth comes up under you')
    # he walks up to whoever he fights: back in front of him for the gore
    if right: S.walk('p1', [(12, 8), (13, 8)], B + 230, 22)
    S.walk('n1', [(12, 9)], C - 60, 30)
    S.on_boss('gore', 'warning', C); S.spot('gore', 'impact', 14, 11, C + 182)
    S.say(C, 'He swings both teeth aside  ->  GET TO HIS SIDE' if right else 'He swings both teeth aside (stays in front)')
    if right: S.walk('p1', [(14, 8), (15, 9), (16, 9)], C + 45, 24)
    S.say(C + 190, 'The sweep passes you by' if right else 'The sweep takes you')
    cam = camera([(0, 13.5, 7.0, 0, 270, 1500), (110, 13.8, 9.6, 0, 270, 1600), (A, 14, 10.4, 40, 260, 1550), (B - 30, 14, 10.4, 40, 260, 1550), (B + 20, 13.5, 9.6, 90, 290, 1700), (C - 80, 13.5, 9.6, 90, 290, 1700), (C, 13, 9.6, 0, 300, 1800), (T1, 13, 9.6, 0, 300, 1800)])
    return S.frames(T1, cam, ts=ts)


def low(right, ts=None):
    S = Show(True, {'vault': E + 240, 'death': F}, start=(12, 9))
    S.go([('vault_warn', E), ('vault', E + 240), ('death', F), ], (13, 5), [(390, 30), (390, 340), (390, 460)])
    S.say(0, 'Below half health: what he has kept shut hangs open')
    S.on_boss('vault', 'warning', E); S.spot('vault', 'impact', 14, 11, E + 249)
    S.say(E, 'He rears up, throat blown, and the headland floods  ->  GET IN UNDER HIM' if right else 'He rears up and the headland floods (stays out)')
    if right: S.walk('p1', [(13, y) for y in (6, 7, 8, 9)], E + 56, 20)
    S.say(E + 248, 'The sea bursts up everywhere but under him' if right else 'The sea takes you')
    if right: S.walk('p1', [(13, y) for y in (8, 7)], E + 320, 30)
    S.say(F, 'His death: the blowholes throw up all they have, then lie still')
    cam = camera([(0, 13.8, 9.4, 30, 250, 1450), (E - 20, 13.8, 9.4, 30, 250, 1450), (E + 60, 14, 11.0, 350, 300, 2150), (E + 225, 14, 11.0, 350, 300, 2150), (E + 248, 14, 11.0, 200, 340, 2600), (F - 40, 14, 11.0, 200, 340, 2600), (F, 14, 11.2, 0, 300, 2100), (T2, 14, 11.2, 0, 300, 2300)])
    return S.frames(T2, cam, ts=ts)


if __name__ == '__main__':
    how = sys.argv[1] if len(sys.argv) > 1 else 'right'
    if how == 'stills':
        a = [x for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else []
        fa = whole(True, [30, 150, A + 80, A + 110, B + 100, B + 168, C + 150, C + 196]); fb = low(True, [40, E + 130, E + 232, E + 262, F + 100, F + 190])
        F_ = fa + fb; stage.grid([F_[i:i + 4] for i in range(0, len(F_), 4)], D / 'stills.png', gap=3)
    else:
        right = how == 'right'; frames = whole(right) + low(right)
        stage.film(frames, D.parent / 'films' / f'fight-{how}.mp4', 3); print(len(frames), 'frames')
