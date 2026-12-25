"""The talking head, as the chat box shows it.

    osrs.py head FOLDER [--peers 15802,14891] [--mood neutral,sad,happy] [--text "..."]      FOLDER/head.png: ours and the peers' heads in the game's own
                                                          dialogue box. With --mood also head-MOOD.webp and a strip of its faces, ours over the first peer
    osrs.py head NPC,NPC [--mood sad]                     real ones only, to choose a face from (head.png where you are)

asset.json: "head_models": [55, 80, "hat.bin"]: the game's chat heads by number (which go with its parts: `chat_heads`; `osrs.py head FOLDER` names them when the line is missing) and models of yours among them; the figure's "recolor" goes over them. A head has its own models, about four times the size of the
one on the body, and the labels of the game's heads: start from a real one (`game().npc(ID)['head_models']`), which brings eyes, brows and mouth that talk.
The camera is the dialogue interface's own (231); the client centres a head by its HEIGHT, so a tall hat pushes the chin out of the box: raise the whole head.
A chat clip plays two lists of frames one over the other; each step is made into a still model here and drawn by the client."""
from pathlib import Path
import numpy as np
from PIL import Image
from . import config, home, stage
from .asset import Asset, game
from .model import Model
from .overlay import Overlay
from .codec import animlib as A

LIFT, XAN, YAN, ZOOM, CENTRE = 250, 40, 1882, 796, (62, 69)          # drawn high above the floor, the camera follows; the head's place in the 506 x 129 box
MOODS = dict(neutral=589, sad=611, happy=568)
TEXT = 'Thirty years of tides, and not one of them brought him back.'


def chat_heads(models):
    """The chat heads real people have who wear these heads and beards: [(part, its chat head, share of them)]."""
    from collections import Counter
    out = []
    for m in (m for m in models if isinstance(m, int)):
        W = [d['head_models'] for d in game().npcs().values() if m in (d.get('models') or []) and d.get('head_models')]; n = Counter(h for w in W for h in set(w)).most_common(1)
        if n and len(W) > 4 and n[0][1] >= .6 * len(W): out.append((m, n[0][0], round(n[0][1] / len(W), 2)))
    return out


def head(who):
    """-> (model, name) of an npc id or of a folder of ours."""
    d = game().npc(who) if isinstance(who, int) else Asset(who).d; H = d.get('head_models') or []
    if not H: c = chat_heads(d.get('models') or []); raise SystemExit(f'{who}: no "head_models" in asset.json. ' + (f'Real people with its head and beard have "head_models": {list(dict.fromkeys(h for _, h, _ in c))}' if c else 'Its chat head: the table in craft/figure.md') + '. A hat of yours is a model more in that list, "hat.bin", drawn four times as large on label 15 (examples/widow-hesper/head.py)')
    return Model.combine([game().model(m) if isinstance(m, int) else Model.load(Path(who) / m) for m in H]).recolour(d.get('recolor') or []), d['name']


def steps(seq):
    """A chat clip -> [(cycles, key, [(frame, base), ...])]; the same key is the same face."""
    g = game(); s = g.seq(seq); two = s.get('chat_frames') or []; out = []
    for i, (f, n) in enumerate(zip(s['frames'], s['lengths'])):
        k = tuple(x for x in (f, two[i] if i < len(two) else None) if x not in (None, -1) and x & 0xffff != 0xffff); L = []
        for x in k: b = g.frames(x >> 16)[x & 0xffff]; base = g.base(int.from_bytes(b[:2], 'big')); L.append((A.decode_frame(b, base), base))
        out.append((n, k, L))
    return out


def posed(m, layers):
    q = m.copy()
    for frame, base in layers: q.d['vertices'] = np.rint(q.posed(frame, base)).astype(int).tolist()
    return q


def draw(cast, k=3):
    """cast: [(model, [layers, ...])] -> [[picture with a clear ground, ...]] at k times play size."""
    o = Overlay(); rows = []
    for m, faces in cast:
        h = max(0, -m.V[np.unique(m.F), 1].min()); row = []
        for L in faces:
            q = posed(m, L); q.d['vertices'] = [[x, y - LIFT, z] for x, y, z in q.d['vertices']]
            row.append(o.npc(dict(name='head', size=1, models=[None], animations=[-1] * 15, ambient=0, contrast=0, scale=[128, 128]), {0: q.encode()}))
        rows.append((row, h))
    s = stage.Scene(o.build()); kw = dict(canvas=(110, 100), dist=ZOOM + 5, near=8)
    for c, (row, h) in enumerate(rows):
        at = (0, LIFT + h / 2, 0); s.shoot((c, 'b'), (0, XAN), [1], 1, 2 * k, only=[], at=at, **kw)
        for j, i in enumerate(row): s.shoot((c, j), (0, XAN), [1], 1, 2 * k, only=[s.npc(i, angle=YAN)], at=at, **kw)
    p = s.run(); return [[Image.fromarray(np.dstack([np.asarray(p[c, j][1])[..., :3], (stage.mask(p[c, j][1], p[c, 'b'][1]) * 255).astype(np.uint8)]), 'RGBA') for j in range(len(row))] for c, (row, _) in enumerate(rows)]


def box(im, name, text=TEXT, k=3):
    """The game's own parchment and lettering with this head in it."""
    from . import ui
    px = ui.cache().sprite(1017).rgb(0); back = np.dstack([px >> 16 & 255, px >> 8 & 255, px & 255]).astype(np.uint8)[7:136, 7:513].copy(); W = [dict(w) for w in ui.cache().interface(231)]
    for w in W: w['text'] = {4: name, 5: 'Click here to continue', 6: text}.get(w['file'], w.get('text'))
    o = Image.fromarray(np.asarray(ui.Scene(W, size=(506, 129)).draw(back)).astype(np.uint8)).convert('RGB').resize((506 * k, 129 * k), 0); o.paste(im, (CENTRE[0] * k - im.width // 2, CENTRE[1] * k - im.height // 2), im); return o


def main(who, peers=None, moods=(), text=TEXT):
    real = all(x.isdigit() for x in who.split(',')); out = Path('.') if real else home.beside(who, 'head.png').parent
    if real: cast = [int(x) for x in who.split(',')]
    else: cast = [who] + [p for p in (Asset(who).d.get('peers', []) if peers is None else peers) if game().npc(p).get('head_models')]
    H = [head(c) for c in cast]; B = [box(r[0], n, text) for r, (_, n) in zip(draw([(m, [[]]) for m, _ in H]), H)]; stage.grid([B[i:i + 2] for i in range(0, len(B), 2)], out / 'head.png'); print('picture:', out / 'head.png')
    for mood in moods:
        S = steps(MOODS.get(mood) or int(mood)); keys = list({k: 0 for _, k, _ in S}); L = {k: l for _, k, l in S}; two = H[:2]; D = draw([(m, [L[k] for k in keys]) for m, _ in two], 2); P = []
        for j in range(len(keys)): c = [box(r[j], n, text, 2) for r, (_, n) in zip(D, two)]; im = Image.new('RGB', (c[0].width, sum(x.height + 4 for x in c)), (24, 25, 29)); [im.paste(x, (0, i * (x.height + 4))) for i, x in enumerate(c)]; P.append(im)
        stage.film([P[keys.index(k)] for n, k, _ in S for _ in range(max(1, round(n / 2)))], out / f'head-{mood}.webp', step=2); C = [p.crop((0, 0, 300, p.height)) for p in P[::max(1, -(-len(P) // 16))]]; stage.grid([C[i:i + 8] for i in range(0, len(C), 8)], out / f'head-{mood}.png'); print('film:', out / f'head-{mood}.webp', 'faces:', out / f'head-{mood}.png')
