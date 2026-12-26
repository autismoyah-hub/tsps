"""Gravel, the night guard: one body, one skeleton, two forms: asleep (model.bin: lids down, ears hanging) and awake (low/model.bin: red eyes, ears up). python kit/osrs.py build boss builds both and the clips."""
import sys, pathlib
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE))
import body
from osrskit.rig import Rig


def skeleton():
    R = Rig('gravel'); J = R.joint
    J('hips', None, (0, 148, 30)); J('belly', 'hips', (0, 176, 30)); J('chest', 'belly', (0, 252, 26)); J('neck', 'chest', (0, 318, -34)); J('head', 'neck', (0, 328, -58)); J('jaw', 'head', (0, 316, -58))
    for q, n in ((1, 'L'), (-1, 'R')):
        J('ear' + n, 'head', (q * 40, 350, -68)); J('arm' + n, 'chest', (q * 90, 298, 4)); J('fore' + n, 'arm' + n, (q * 122, 200, 4)); J('hand' + n, 'fore' + n, (q * 126, 116, -24))
        J('thigh' + n, 'hips', (q * 46, 148, 28)); J('shin' + n, 'thigh' + n, (q * 58, 71, -8)); J('foot' + n, 'shin' + n, (q * 58, 18, 22))
    J('club', 'handR', (-126, 72, -36)); J('stone', 'handL', (114, 44, -44))
    for k in range(3): J(f'z{k}', None, (0, 400, -60))
    return R


def make(awake):
    s = body.build(awake=awake)
    for k in range(3): body.zed(s, k)
    R = skeleton(); R.pins(s); m = s.finish(R.numbers()); return R, s, m


if __name__ == '__main__':
    (HERE / 'low').mkdir(exist_ok=True); make(True)[2].save(str(HERE / 'low/model.bin')); R, s, m = make(False); m.save(str(HERE / 'model.bin')); print(len(s.F), 'triangles')
    import clips; clips.make(R, s, sys.argv[1:] or None)
