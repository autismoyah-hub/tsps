"""moves.json, the real attacks that `strike`, `blow` and `onto` lay on our bodies: is what stands there a reading of a whole body? (26 December: five of them had the left fore leg copied from the right, one a dead arm, three a trunk or head that turned over in one key; nobody had looked.)"""
import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from osrskit.follow import MOVES, Follow, _vec
from osrskit.rig import Rig, rot

A = lambda x, n=None: np.array([r[:n] for r in x], float)
moves = lambda x: float(np.abs(A(x, 3) - A(x, 3)[0]).max())
TOGETHER = {'stamp', 'drake', 'breathe', 'chop4'}          # both fore feet go up and down as one, the real ones too


class Moves(unittest.TestCase):
    def test_no_leg_is_a_copy_of_another(self):
        for k, S in MOVES.items():
            F = S['feet']
            for a, b in (('FL', 'FR'),):
                if a in F and b in F and moves(F[a]) > .3 and k not in TOGETHER: self.assertGreater(np.abs(A(F[a], 3) - A(F[b], 3)).max(), .2 * moves(F[a]), k)

    def test_no_arm_is_dead(self):
        for k, S in MOVES.items():
            for n, a in S.get('arms', {}).items():
                if k != 'stomp': self.assertGreater(moves(a['v']), .02, f'{k} {n}')          # he strikes with a foot and holds his arms

    def test_nothing_turns_over_in_one_key(self):
        for k, S in MOVES.items():
            for p in ('pelvis', 'chest', 'head'):
                if p in S: M = [rot(*r[-3:]) for r in S[p]]; self.assertLess(max(np.linalg.norm(_vec(b @ a.T)) for a, b in zip(M, M[1:])), 150, f'{k} {p}')

    def rig(self):
        r = Rig('b'); r.joint('hip', None, (0, 100, 0)); r.joint('chest', 'hip', (0, 140, 0)); r.joint('t1', 'hip', (0, 100, 20)); r.joint('t2', 't1', (0, 100, 50)); r.joint('t3', 't2', (0, 100, 80)); return r

    def test_the_tail_goes_his_way(self):
        """Where the real one's tail was read, ours turns as his does at the same share of its length, whatever the number of links; and it is still again at the end."""
        r = self.rig(); f = Follow(r, [], [], 150, 'toss', pelvis='hip', chest='chest', tail=['t1', 't2', 't3']); S = MOVES['toss']; i = int(np.argmax([np.linalg.norm(x) for x in S['tails'][-1]])); t = sum(S['hold'][:i])
        self.assertLess(np.linalg.norm(_vec(r.frame(f(t), 't3')[0] @ rot(*S['tails'][-1][i]).T)), 3); self.assertLess(np.linalg.norm(_vec(r.frame(f(f.length), 't3')[0])), 3)
        g = Follow(r, [], [], 150, 'toss', pelvis='hip', chest='chest', tail=['t1', 't2', 't3'], tails=0); self.assertGreater(np.linalg.norm(_vec(r.frame(f(t), 't3')[0] @ r.frame(g(t), 't3')[0].T)), 5)

    def test_turns_are_mixed_as_turns(self):
        r = self.rig(); S = dict(MOVES['toss'], hold=[4, 4], pelvis=[[0] * 6, [0, 0, 0, 0, 170, 0]], chest=[[0] * 6, [0, 0, 0, 180, -10, 180]], at=[1, 2, 4, 6]); S.pop('head', None); S.pop('tails', None); f = Follow(r, [], [], 150, S, pelvis='hip', chest='chest')          # the same turn said in two ways
        self.assertLess(np.linalg.norm(_vec(f._turn('pelvis', 2, 1) @ f._turn('chest', 2, 1).T)), 1)


if __name__ == '__main__': unittest.main()
