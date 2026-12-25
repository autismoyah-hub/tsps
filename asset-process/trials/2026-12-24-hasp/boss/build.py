"""Hasp, who holds the doors shut: one body, one skeleton, two forms: one hand on the doors (model.bin) and his back against them, the fold drawn up (low/model.bin). python kit/osrs.py build boss"""
import sys, pathlib
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE))
import body
from osrskit.rig import Rig


LOOK = dict(skin='lichen', dome=True); TALL = 74          # legs so much longer than the first drawing's


def skeleton():
    R = Rig('hasp'); J = R.joint
    J('hips', None, (0, 122 + TALL, 20)); J('belly', 'hips', (0, 138 + TALL, 21)); J('chest', 'belly', (0, 186 + TALL, 20)); J('head', 'chest', (0, (300 if LOOK.get('dome') else 246) + TALL, 0 if LOOK.get('dome') else 40))
    for q, n in ((1, 'L'), (-1, 'R')):
        J('arm' + n, 'chest', (q * 112, 244 + TALL, 8)); J('fore' + n, 'arm' + n, (q * 153, 174 + TALL, 2)); J('hand' + n, 'fore' + n, (q * 154, 104 + TALL, -18))
        J('thigh' + n, 'hips', (q * 54, 116 + TALL, 20)); J('shin' + n, 'thigh' + n, (q * 66, 58 * (1 + TALL / 116), -2)); J('foot' + n, 'shin' + n, (q * 66, 17, 14))
    J('stone', 'handR', (-138, 36 + TALL, -36)); return R


def draw(awake):
    s = body.door(2, awake, held=True, **LOOK); s.P = [(x, round(u * (1 + TALL / 116)), z) if l[:5] in ('thigh', 'shinL', 'shinR') else (x, u, z) if l[:4] == 'foot' else (x, u + TALL, z) for (x, u, z), l in zip(s.P, s.L)]; return s


def make(awake):
    s = draw(awake); R = skeleton(); R.pins(s); return R, s, s.finish(R.numbers())


def lying(only=None):
    """The first form is lit as he lies. The game lights a creature once, in the shape it rests in: a back drawn upright is black when he lies on his front (till 24 December his hind part was, and was taken for a hole in the doors). So the model rests in his own first stance, and his clips are written anew upon it."""
    import clips, numpy as np
    FIRST = ('idle', 'walk', 'swat_warn', 'swat', 'attack', 'scoop_warn', 'scoop', 'beat_warn', 'beat', 'gap_warn', 'gap', 'rise', 'block'); kept = []
    R, s, m = make(False); say = R.clip; R.clip = lambda n, L, out, **k: kept.append((n, L, out, k)) if n in FIRST else say(n, L, out, **k); clips.make(R, s, only)
    if not kept: return
    rest = next(o for n, _, o, _ in kept if n == 'idle')[0]; Z = {j: R.frame(rest, j)[0] for j in R.J}; N = skeleton(); t = draw(False); N.bake(t, {k: v for k, v in rest.items() if '.scale' not in k and '.fade' not in k}); N.pins(t); t.finish(N.numbers()).save(str(HERE / 'model.bin')); N.fade('stone', [t.glows['stone']])
    for n, L, out, k in kept:
        new = {}
        for c, p in out.items():
            q = {a: b for a, b in p.items() if '.scale' in a or '.fade' in a}
            for j in R.J: N.put(q, j, R.world(p, j), R.frame(p, j)[0] @ Z[j].T)
            new[c] = q
        N.clip(n, L, new, **k)
    N.write('clips')


if __name__ == '__main__':
    (HERE / 'low').mkdir(exist_ok=True); make(True)[2].save(str(HERE / 'low/model.bin')); lying(); print(len(make(False)[1].F), 'triangles')
