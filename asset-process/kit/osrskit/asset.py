"""One asset = one folder with asset.json, its build script and its built files. Every command takes that folder.

asset.json (creature):
{ "name": "Fen Boar", "kind": "creature", "size": 2, "scale": [128, 128], "ambient": 0, "contrast": 0,
  "build": "build.py",                 run by `osrs build`; must write the model files named below
  "models": ["model.bin"],             files, or whole numbers for models the game already has; "recolor": [[from, to], ...]
  "peers": [2909, 5816],               real NPCs with the same job, footprint and body plan. At least two, seen in the same camera
  "clips": {"idle": 5225, "walk": 5226, "attack": "clips/attack"} }   a game sequence id, or the folder of a compiled clip
asset.json (object): "kind": "object", "size": [2, 1], "shape": 10, "rotation": 0, "peers": [object ids], models as above.
"""
import json, subprocess, sys
from pathlib import Path
from .codec import animlib as A
from .overlay import Overlay
from .model import Model
from .game import Game

G = None


def game():
    global G
    G = G or Game()
    return G


def defined(shape):
    """The shape a definition must name for a piece placed with this one: the client looks up 4 for everything on a wall (4 to 8) and 10 for a turned
    piece (11), and draws nothing, without a word, when the definition names the placed one instead."""
    return 4 if 4 <= shape <= 8 else 10 if shape == 11 else shape


FAILED = 'BUILD-FAILED.txt'; _told = set()


def stale_build(folder):
    """Why the last build of this folder failed, or None. A failed build leaves what the one before made: for an hour a film and an export went on with that."""
    f = Path(folder) / FAILED; return f.read_text(encoding='utf8').strip() if f.exists() else None


GUARDED = """import runpy, sys, os.path
from osrskit import home
home.guard(); sys.argv = sys.argv[1:]; sys.path[0] = os.path.dirname(sys.argv[0]); runpy.run_path(sys.argv[0], run_name='__main__')"""          # a build script is a process of its own: the same watch over it


class Asset:
    def __init__(self, folder):
        self.dir = Path(folder).resolve()
        if self.dir.is_file(): self.dir = self.dir.parent
        self.d = json.loads((self.dir / 'asset.json').read_text(encoding='utf8'))
        self.d.setdefault('kind', 'creature'); self.d.setdefault('scale', [128, 128]); self.d.setdefault('clips', {}); self.d['scale'] = [self.d['scale']] * 2 if isinstance(self.d['scale'], (int, float)) else self.d['scale']
        if self.d['kind'] == 'creature': self.d.setdefault('peers', [self.d['skeleton_of']] if 'skeleton_of' in self.d else [])
        self.name = self.d.get('name', self.dir.name); why = stale_build(self.dir)
        if why and str(self.dir) not in _told: _told.add(str(self.dir)); print(f'\nOLD: the last build of {self.dir.name} FAILED ({why}). What you see is what an earlier build left. Read the whole of what `osrs.py build` prints\n')

    def build(self):
        """Run the build script(s) in the asset's folder with this kit importable."""
        import os, time
        from . import home
        if home.shut(self.dir / FAILED): raise home.Shut(f'{self.dir} is not yours to build in: copy it into a folder of your own (your own piece in that tree? cd into the tree and call again)')
        begun = time.time(); mark = self.dir / FAILED; env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]), PYTHONDONTWRITEBYTECODE='1')
        for s in ([self.d['build']] if isinstance(self.d.get('build'), str) else self.d.get('build', [])):
            p = subprocess.run([sys.executable, '-c', GUARDED, str((self.dir / s).resolve())], cwd=self.dir, env=env, capture_output=True, text=True)
            print(p.stdout, end='')
            if p.returncode:
                last = (p.stderr.strip().splitlines() or ['no reason given'])[-1][:300]; mark.write_text(f'{s}: {last}', encoding='utf8'); raise SystemExit(f'{p.stderr[-3000:]}\nBUILD FAILED: {s}: {last}\nWhat an earlier build made may still be in {self.dir}: check, the films and the boards say so, and export refuses, until a build goes through')
        mark.unlink(missing_ok=True); made = [self.dir / c for c in [*self.d['clips'].values(), *(p.get('clip') for p in self.d.get('parts', {}).values())] if isinstance(c, str)]; old = [q.name for q in made if (q / 'seq.dat').exists() and (q / 'seq.dat').stat().st_mtime < begun - 2]
        if self.d.get('build') and 0 < len(old) < len(made): print(f'NOT MADE by this build, older files: {", ".join(old)}')
        if self.d['kind'] == 'creature' and self.d.get('models') and all(isinstance(m, int) or (self.dir / m).exists() for m in self.d['models']):
            from .check import inside_out
            for l, (k, of) in inside_out(self.body()).items(): print(f'FAULT {k} of {of} faces on label {l} show their INSIDE: turn that piece round (its rings run the wrong way), or its first ring stands edge-on to its hole')

    def parts(self):
        return [game().model(m) if isinstance(m, int) else Model.load(self.dir / m) for m in self.d['models']]

    def body(self):
        return Model.combine(self.parts()).recolour(self.d.get('recolor'))

    # ---- into the game
    def place(self, o):
        """Add this asset to an overlay. -> (id, {clip name: sequence id})"""
        clips = {}
        for i, (k, c) in enumerate(self.d['clips'].items()):
            if isinstance(c, int): clips[k] = c
            else:
                o._n['seq'] += 1; sid = o._n['seq'] - 1
                clips[k] = o.sequence(sid, self.dir / c)
        files = {i: (self.dir / m).read_bytes() for i, m in enumerate(self.d['models']) if not isinstance(m, int)}
        if self.d['kind'] == 'object':
            ids = [m if isinstance(m, int) else o.model(files[i]) for i, m in enumerate(self.d['models'])]
            size = self.d.get('size', [1, 1])
            spec = dict(name=self.name, models=ids, shapes=[defined(self.d.get('shape', 10))] * len(ids) if defined(self.d.get('shape', 10)) != 10 else None, size=size,
                        ambient=self.d.get('ambient', 0), contrast=self.d.get('contrast', 0), solid=True, merge_normals=self.d.get('merge_normals', False), interactive=0)
            if self.d.get('shape') == 0: spec['models'], spec['shapes'] = ids * 2, [0] * len(ids) + [2] * len(ids)          # a wall model also makes the corner
            spec.update({k: self.d[k] for k in ('solid', 'recolor', 'random_start', 'decor', 'contour', 'offset') if k in self.d})
            if 'idle' in clips: spec['anim'] = clips['idle']
            return o.object(spec), clips
        slot = dict(idle=0, turn_left=1, turn_right=2, walk=3, walk_back=4, walk_left=5, walk_right=6, run=7)
        an = [-1] * 15
        for k, v in clips.items():
            if k in slot: an[slot[k]] = v
        if an[4] == -1 and an[3] != -1 and self.d.get('one_walk', True): an[4] = an[5] = an[6] = an[3]
        rec = dict(name=self.name, size=self.d.get('size', 1), scale=self.d['scale'], ambient=self.d.get('ambient', 0), contrast=self.d.get('contrast', 0),
                   recolor=self.d.get('recolor', []), animations=an, models=[m if isinstance(m, int) else None for m in self.d['models']])
        for k in ('turn_speed', 'z_buffer', 'low_priority', 'restart_idle'):
            if k in self.d: rec[k] = self.d[k]
        return o.npc(rec, files), clips

    # ---- clips, ours or the game's
    def clip(self, name):
        """-> dict(lengths, frames [(frame, base)], loop, seq) for one clip. `warn+hit`: clips played one after the other, as ONE movement (`joints`: the cycles where they meet); `warn:90+hit`: the first is broken off after 90 cycles, as a fight does."""
        if '+' in name:
            P = [(n, self.clip(n), int(c or 0)) for n, _, c in (x.partition(':') for x in name.split('+'))]; L, F, at = [], [], [0]
            for n, c, cut in P:
                l = list(c['lengths']); f = list(c['frames'])
                if cut: s = [sum(l[:i]) for i in range(len(l))]; f = [x for x, t in zip(f, s) if t < cut]; l = [min(x, cut - t) for x, t in zip(l, s) if t < cut]; l[-1] += cut - sum(l)          # shorter than its time: he would stand idle; measured as if he waited in his last pose
                L += l; F += f; at.append(at[-1] + sum(l))
            return {**P[0][1], 'lengths': L, 'frames': F, 'loop': 0, 'joints': at[1:-1], 'parts': [n for n, *_ in P]}
        if name not in self.d['clips']: raise SystemExit(f'{self.dir}: no clip called {name} in "clips" of asset.json; it names {", ".join(self.d["clips"]) or "none"}' + (lambda L: f'. Compiled in clips/: {", ".join(L)}: "clips": {{"{L[0]}": "clips/{L[0]}", ..}}' if L else '')(sorted(q.parent.name for q in (self.dir / 'clips').glob('*/seq.dat'))))
        c = self.d['clips'][name]
        if not isinstance(c, int) and not (self.dir / c / 'seq.dat').exists(): raise SystemExit(f'{self.dir}: no clip at {c}. Build it, or take it out of asset.json')
        return read_clip(c if isinstance(c, int) else self.dir / c)


def plays(clips, name, a=None):
    """The sequence of a clip for stage.npc: its number, or for `warn+hit` [(number, cycle it starts at)]. clips: what Asset.place gave."""
    if '+' not in name: return clips[name]
    return [(clips[n], t) for n, t in zip(a.clip(name)['parts'], [0, *a.clip(name)['joints']])]


def chains(a):
    """The warnings of a piece with their blows, `X_warn+X`; or as asset.json says, "chains": ["warn+slam", "swing_warn+swung"]."""
    c = a.d['clips']; return list(a.d.get('chains') or [f'{n}+{b}' for n in c for b in [n.removesuffix('_warning').removesuffix('_warn')] if b != n and b in c])


def bone_clip(anim, base, s, holds, start=0):
    """A weighted clip in the shape of a classic one: a 'frame' is the matrix of every bone in the middle of a hold, and its base is None."""
    from .codec.weighted import Clip
    k = Clip(anim, base); T = [start + sum(holds[:i]) for i in range(len(holds))]; return dict(lengths=list(holds), frames=[(k.at(t), None) for t in T], seq=s, loop=s['loop_frames'], weighted=False, bones=k)


HELD = 150                                            # many real deaths hold their last key for 20,000 cycles: enough of it to see, not enough to fill the memory


def read_clip(c):
    if isinstance(c, int):
        g = game(); s = g.seq(c)
        if s.get('cached_animation') is not None:
            q = s['cached_animation']; w = g.c.file(22, q >> 16, q & 65535); a, b = s['cached_range'] or (0, 0); return bone_clip(w, g.c.file(1, int.from_bytes(w[1:3], 'big'), 0), s, [2] * ((b - a) // 2) + [1] * ((b - a) % 2), a)
        if not s['frames']: return dict(lengths=[], frames=[], seq=s, loop=0, weighted=True)
        fr = []
        for f in s['frames']:
            b = g.frames(f >> 16)[f & 65535]; base = g.base(int.from_bytes(b[:2], 'big')); fr.append((A.decode_frame(b, base), base))
    else:
        s = A.decode_sequence((c / 'seq.dat').read_bytes()); fr = []
        if s.get('cached_animation') is not None: return bone_clip((c / 'anim.dat').read_bytes(), next(c.glob('base_*.dat')).read_bytes(), s, json.loads((c / 'holds.json').read_text()))
        for f in s['frames']:
            p = c / f'frame_{f >> 16}_{f & 65535}.dat'; b = p.read_bytes(); bid = int.from_bytes(b[:2], 'big'); q = c / f'base_{bid}.dat'
            base = A.decode_base(q.read_bytes()) if q.exists() else game().base(bid); fr.append((A.decode_frame(b, base), base))
    L = [min(int(l), HELD) if isinstance(c, int) else int(l) for l in s['lengths']]; return dict(lengths=L, frames=fr, seq=s, loop=s['loop_frames'], weighted=False)
