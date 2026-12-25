"""Pieces of the lair are drawn in the lair's own space: units from the middle of the floor, x east, up, back north. `Big.emit` cuts out the tiles a
piece stands on, moves it to their middle and writes it as an object, and returns its row for ensemble.json. So the parts of a ring always meet."""
import json, math, sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[2] / 'kit'))
from osrskit.scenery import Piece
from osrskit.colour import hsl as h, lighter
from osrskit.effects import Fx
from osrskit.rig import Rig

ROOM = 19; MID = ROOM / 2; T = 128; USED = set()


def at(t, r, up=0):
    """A point at compass angle t (degrees, 0 north, 90 east), r tiles out."""
    a = math.radians(t); return r * T * math.sin(a), up, r * T * math.cos(a)


class Big(Piece):
    def sweep(self, prof, angles, col, close=(True, True)):
        """A section carried round the ring. prof: [(r tiles, up)] a closed outline, or f(angle). col: f(step, side) or a colour."""
        L = [[at(t, r, u) for r, u in (prof(t) if callable(prof) else prof)] for t in angles]; return self.solid(L, col, bottom=close[0], top=close[1])

    def floor(self, a, b, c, d, col):
        """A flat piece of ground, always turned upward."""
        for q in ((a, b, c), (c, d, a)):
            if len(set(q)) < 3: continue
            P = [self.P[i] for i in q]; n = (P[1][2] - P[0][2]) * (P[2][0] - P[0][0]) - (P[1][0] - P[0][0]) * (P[2][2] - P[0][2])
            self._up = getattr(self, '_up', set()) | {len(self.F)}; self.tri(*(q if n > 0 else (q[0], q[2], q[1])), col)

    def box(self):
        X = [p[0] / T + MID for p in self.P]; Y = [p[2] / T + MID for p in self.P]; e = 1e-3
        x0, y0 = math.floor(min(X) + e), math.floor(min(Y) + e); return x0, y0, max(1, math.ceil(max(X) - e) - x0), max(1, math.ceil(max(Y) - e) - y0)

    def emit(self, folder, name, box=None, quiet=False, rots=(0,), rig=None, **d):
        x0, y0, w, k = box or self.box(); turned = lambda X, Y, W, K, r: turned(Y, ROOM - X - W, K, W, r - 1) if r else (X, Y, W, K)
        for i in range(99):                                                         # no two pieces may start on the same tile: the client finds a piece by it
            if not any(turned(x0, y0, w, k, r)[:2] in USED for r in rots): break
            if (i % 2 and w > 1) or k < 2: x0, w = x0 + 1, w - 1
            else: y0, k = y0 + 1, k - 1
        USED.update(turned(x0, y0, w, k, r)[:2] for r in rots); b = x0, y0, w, k; cx, cz = round((x0 + w / 2 - MID) * T), round((y0 + k / 2 - MID) * T)
        import land
        A, B = x0 + w // 2, y0 + k // 2; up = [land.tile(i, j)['high'] for i in (A, x0 + (w + 1) // 2) for j in (B, y0 + (k + 1) // 2)]; up = round(sum(8 * round(q / 8) for q in up) / 4)      # the game stands a piece on the ground under its middle
        self.P = [(p[0] - cx, p[1] - up, p[2] - cz) for p in self.P]
        for j in rig.J.values() if rig else (): q = j['pivot']; j['pivot'] = (q[0] - cx, q[1] - up, q[2] - cz)
        f = Path(folder); f.mkdir(parents=True, exist_ok=True); m = self.done(rig) if rig else self.finish(quiet=quiet); m.save(str(f / 'model.bin'))
        spec = dict(kind='object', name=name, size=[w, k], shape=10, ambient=15, contrast=15, models=['model.bin'], peers=[], solid=True); spec.update(d)
        if rig:
            rig.write(str(f / 'clips')); spec['clips'] = {'idle': 'clips/idle'}
        (f / 'asset.json').write_text(json.dumps(spec))
        print(f'{f.name}: {len(m.F)} faces, tiles {b}')
        out = []
        for r in rots:                                                              # turned about the middle of the floor: 1 = a quarter clockwise from above
            X, Y, W, K = turned(x0, y0, w, k, r)
            out.append({'use': f.as_posix(), 'at': [X, Y], 'rot': r})
        return out


class Flow(Fx, Big):
    """A piece that moves for ever, with parts that fade: Fx (glow, alpha) in the lair's own space. emit(.., rig=Rig)."""
