"""The two things of hers the game does not have: the sou'wester and the boathook. Author space (x, up, back), head to -back."""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit.model import Model
from osrskit.asset import game, read_clip


def hsl(h, s, l): return h << 10 | s << 7 | l


OCHRE, OCHRE_DK, OCHRE_LT = hsl(8, 4, 38), hsl(7, 4, 24), hsl(8, 4, 46)
BAND = hsl(5, 3, 18)
WOOD, WOOD_DK = hsl(5, 3, 30), hsl(5, 3, 20)
ROPE = hsl(7, 2, 48)
IRON, IRON_LT = hsl(0, 0, 38), hsl(0, 0, 62)


def around(n, rx, front, rear, up_front, up_side, up_rear, centre_back=0):
    """n points round the head, from the front (angle 0) toward +x."""
    out = []
    for k in range(n):
        a = math.tau * k / n; c, s = math.cos(a), math.sin(a)
        back = centre_back - front * c if c > 0 else centre_back - rear * c
        up = up_side + (up_front - up_side) * max(c, 0) ** 2 + (up_rear - up_side) * max(-c, 0) ** 2
        out.append((rx * s, up, back))
    return out


def sowester(skin, label=1, colour=OCHRE, under=OCHRE_DK, band=BAND, brim=1.0, size=(1, 1, 1), at=(0, 0, 0), priority=0, n=12, crown=206, part='hat', peak=0.0):
    """A sou'wester: round crown, a short lip in front, the brim falling steeply to a long tail behind. size scales it about (0, 188, 0) and
    at moves it: that places it on another head (the chat box's)."""
    skin.part(part, label=label, priority=priority)
    def pt(x, u, b, new=False): return skin.v(x * size[0] + at[0], 188 + (u - 188) * size[1] + at[1], b * size[2] + at[2], label, new=new)
    def ring(spec): return [pt(*r) for r in spec]
    low = ring(around(n, 11.2, 16, 13.5, 188.5 + peak, 185.5, 182))
    top_of_band = ring(around(n, 11.2, 15.5, 13.5, 192 + peak * .7, 190, 187))
    mid = ring(around(n, 9.4, 12, 11.5, 201, 200.5, 198))
    B = around(n, 11.2 + 7.8 * brim, 16 + 4 * brim, 13.5 + 14 * brim, 187.5 + peak * 1.3, 185.5 - 9.5 * brim, 182 - 26 * brim)
    lip = ring(B)
    edge = [pt(x, u - 2.2, b, new=True) for x, u, b in B]
    skin.between(low, top_of_band, band, both=False)
    skin.between(top_of_band, mid, colour, both=False)
    skin.fan(mid, pt(0, crown, 1), OCHRE_LT if colour == OCHRE else colour)
    skin.between(lip, low, colour, both=False)                 # the brim from above
    skin.between(edge, lip, band if band != BAND else under, both=False)     # its edge
    skin.between(low, edge, under, both=False)                 # from below


HAIR, HAIR_DK = 80, 66                     # grey: the hsl of a colour with no hue is its lightness


def locks(skin, label, x, top, bottom, back, wide, part='locks', priority=0):
    """Two grey strands that have slipped from under the hat, one each side of the face."""
    skin.part(part, label=label, priority=priority)
    for sd in (1, -1):
        skin.blade((sd * x, top, back), (sd * (x - wide * .35), bottom, back - wide * .5), wide, (sd, 0, -.8), HAIR, edge=HAIR_DK, thick=max(1, wide * .35), bend=wide * .3)


def transform(body, frame, label=50):
    """The rigid motion a label makes in one frame on this body: -> (M, t) with posed = M @ rest + t, in game axes."""
    probe = Model.new([(0, 0, 0), (40, 0, 0), (0, 40, 0), (0, 0, 40)], [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)], [100] * 4, [label] * 4)
    both = Model.combine([body, probe]); V = both.posed(*frame); R = both.V
    rows = []
    for p in probe.V:
        i = int(np.argmin(np.linalg.norm(R - p, axis=1))); rows.append(i)
    X = np.c_[R[rows], np.ones(4)]; Y = V[rows]
    S = np.linalg.lstsq(X, Y, rcond=None)[0]
    return S[:3].T, S[3]


def hand(body, frame, label=27):
    V = body.posed(*frame); return (V[body.L == label] * [1, -1, 1]).mean(0)


def boathook(skin, foot, top, label=50, w=2.0, priority=10, grip=None, size=1.0):
    """From the foot on the ground to the head of the hook. The hook curls toward the front; the spike goes on up."""
    skin.part('pole', label=label, priority=priority)
    a, b = np.array(foot, float), np.array(top, float); d = (b - a) / np.linalg.norm(b - a)
    path = [tuple(a), tuple(a + (b - a) * .35), tuple(a + (b - a) * .7), tuple(b)]
    skin.bar(path, w, [WOOD_DK, WOOD, WOOD_DK], n=4)
    if grip is not None:                                              # a wrap of old rope where her hand goes
        g = a + d * (grip - a[1]) / d[1]
        skin.bar([tuple(g - d * 8), tuple(g + d * 8)], w + .9, ROPE, n=4)
    side = np.cross(d, [1, 0, 0]); side /= np.linalg.norm(side)          # toward the front or back
    if side[2] > 0: side = -side
    p = lambda u, s: tuple(b + d * u * size + side * s * size)
    skin.bar([p(-7, 0), p(3, 0)], 3.2, IRON, n=4)                        # socket
    skin.bar([p(2, 0), p(12, 0), p(24, 0)], 2.4, [IRON, IRON_LT], n=4, w2=1.6)                     # spike
    skin.bar([p(2, 0), p(9, 8), p(6, 14), p(-3, 14), p(-6, 10)], 2.3, [IRON, IRON_LT, IRON_LT, IRON], n=4, w2=1.7)     # hook


def held_pole(body, frame, out, foot_dx=-2., height=250., lean=(0, 0), size=1.0, w=2.0):
    """Author the pole upright in the POSED figure, then carry it back to the rest pose the game stores. -> Model."""
    h = hand(body, frame)                                     # (x, up, back) of the right hand in the pose
    s = Skin()
    x, u, z = h
    foot = np.array([x + foot_dx, 0.0, z + (0 - u) * lean[1]]); top = np.array([x + (height - u) * lean[0], height, z + (height - u) * lean[1]])
    boathook(s, foot, top, size=size, w=w, grip=h[1])
    m = s.finish({'pole': 50}, quiet=True)
    M, t = transform(body, frame)
    V = (m.V - t) @ np.linalg.inv(M).T
    m.d['vertices'] = [[int(round(float(c))) for c in v] for v in V]
    m.save(out); return m
