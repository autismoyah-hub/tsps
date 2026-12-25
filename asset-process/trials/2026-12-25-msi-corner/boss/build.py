"""Snig, the weir giant: one body, one skeleton, two forms: with his trap (model.bin) and without it (low/model.bin, at half health).
python kit/osrs.py build boss builds both and the clips."""
import sys, pathlib
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE))
import body
from osrskit.rig import Rig


def skeleton():
    R = Rig('snig'); J = R.joint
    J('hips', None, (0, 150, 26)); J('belly', 'hips', (0, 178, 22)); J('chest', 'belly', (0, 224, 10)); J('neck', 'chest', (0, 284, -44)); J('head', 'neck', (0, 308, -64)); J('jaw', 'head', (0, 300, -82))
    for q, n in ((1, 'L'), (-1, 'R')):
        sh, el, wr = body.POSE[n]
        J('arm' + n, 'chest', sh); J('fore' + n, 'arm' + n, el); J('hand' + n, 'fore' + n, wr)
        J('thigh' + n, 'hips', (q * 34, 154, 26)); J('shin' + n, 'thigh' + n, (q * 68, 92, -34)); J('foot' + n, 'shin' + n, (q * 66, 24, 14))
    J('pole', 'handR', (-134, 182, -68)); J('lead', 'pole', (-129, 474, -112)); J('trap', 'handL', body.POSE['trap'][0]); J('net', 'handL', tuple(body.POSE['L'][2]))
    return R


def make(broken):
    s = body.build(broken=broken); R = skeleton(); R.pins(s); m = s.finish(R.numbers()); return R, s, m


if __name__ == '__main__':
    (HERE / 'low').mkdir(exist_ok=True); make(True)[2].save(str(HERE / 'low/model.bin')); R, s, m = make(False); m.save(str(HERE / 'model.bin')); print(len(s.F), 'triangles')
    import clips; clips.make(R, s, sys.argv[1:] or None)
