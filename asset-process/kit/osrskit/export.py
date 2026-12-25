"""Everything a server needs to use a finished asset, checked against the limits it has.

    python osrs.py export FOLDER DEST [--npc 50200 --object 63400 --item 50200 --model 1005000 --seq 50200] [--turned mark,cell]     (first ids to use; effects take the numbers of their clips; --turned: these parts of an effect lie before him: each is there four times, for him facing south, west, north and east)

DEST/game/     the game's own file formats, for a server that packs a revision 239 cache: models, npc / object / item definitions, and for each
               clip its sequence, frames or curves, and skeleton
DEST/tsps/     for a TSPS server (main, from 27 November 2026): server/ is copied over the server's own server/ folder, merge/ holds rows for its two
               lists (custom-definitions.json, custom-items.json). `node DEST/tsps/install.cjs PATH/TO/server` does both; then restart it
DEST/README.md what goes where, sizes, and what was not tried

TSPS facts. Seen in a running server and client, 21 December 2026 (branch proof/unified-assets, main f1b03ab29): frame clips go in the game's own form with a skeleton of ours, and play on creatures, objects and effects.
A weighted clip is refused in that form, so it goes as SAMPLED poses, the place of every vertex in every key: creatures only, one model, 13 to 52 times the bytes in our examples.
A model is one packet of at most 65,535 bytes (about 11,000 faces). All of it is sent at every login, and a server with default settings drops a login at 4 MB queued.
The client makes one point of all points of a creature at one place, which moves pivots: `apart` sets them a unit aside. It draws by distance: inside a worn item
face priorities are ignored (`showing` finds what will show, and `sunk` pushes it under), elsewhere one step of priority is worth about 2 units toward the eye.
A creature needs its own attack and death named, or the server plays a person's on it: the plugin does that."""
import base64, hashlib, json, os, re, shutil, zlib
from pathlib import Path
import numpy as np
from .asset import Asset, defined, game, read_clip
from .codec import animlib as A
from .model import Model

ROWS, CHARS, TICKS, FRAMES, PACKET, SAFE, LOGIN = 48, 32000, 400, 240, 65535, 60000, 4194304
SKELETON = 30000                                       # a skeleton of ours gets a number from here up: below it they are the game's, and the server refuses it
CROWN = 73                                             # how far above its own zero a talking head may reach before the chat box cuts it off
HOLD = 120                                             # cycles a sampled death lies still at its end
ASSET, PARTS = 1048576, 64                             # one stored clip, and the packets it may be split into
MOVES = dict(idle='idleSeqId', walk='walkSeqId', run='runSeqId', turn_left='turnLeftSeqId', turn_right='turnRightSeqId', walk_back='walkBackSeqId', walk_left='walkLeftSeqId', walk_right='walkRightSeqId')

ROBES = dict(head='hat', body='robe top', legs='robe bottom', weapon='staff')          # the same for "style": "magic"
WORN = dict(head='helm', body='platebody', legs='platelegs', weapon='')          # what a player reads: 'Gaolkey', not 'Gaolkey weapon'; a piece's own "title" wins

PLUGIN = r'''"use strict";
// Written by osrskit export, the same file for every asset. Registers what data/unified/*.json hold: definitions of creatures and objects
// (here and not in custom-definitions.json, whose rows are checked before the server has loaded custom animations, so that one naming ours is skipped),
// and the sampled clips of weighted skins; and which clips a creature hits, blocks and dies with: a creature the server knows nothing about gets a
// person's punch and a person's death, which fold any other skeleton.
const fs = require("node:fs");
const path = require("node:path");
const DATA = path.join(__dirname, "data", "unified");
const combat = {};

function registerAssets(api) {
  const { CacheDefinitions } = api.core;
  for (const file of fs.existsSync(DATA) ? fs.readdirSync(DATA).sort() : []) {
    if (!file.endsWith(".json")) continue;
    const { definitions = [], sampled = [], ...rest } = JSON.parse(fs.readFileSync(path.join(DATA, file), "utf8"));
    for (const rows of sampled) CacheDefinitions.registerSampledAnimations(rows, `unified:${file}:${rows[0].id}`);
    CacheDefinitions.registerCustomDefinitions(definitions, `unified:${file}`);
    Object.assign(combat, rest.combat);
    api.log(`unified asset ${file}: ${definitions.length} definition(s), ${sampled.length} sampled clip(s)`);
  }
}

function setCombatClips({ NpcDefinition }) {
  for (const [id, clips] of Object.entries(combat)) Object.assign(NpcDefinition.forId(Number(id)), clips);
}

module.exports = {
  name: "UnifiedAssets",
  description: "Creatures, objects and weighted clips exported by osrskit, from data/unified.",
  register(api) {
    registerAssets(api);
    api.onServerStartup(setCombatClips.bind(null, api.core));
  },
};
'''

PETS = r'''"use strict";
// Written by osrskit export. The server has pets of its own (plugins/npcs/Pets.plugin.js): it asks once for more, before anything in plugins/world is there; so this lies in plugins/imported.
// Drop the item and the pet walks after you, "Pick-up" puts it back, it is there again after a login: all of that is the server's. The rows are "pets" of world/data/unified/*.json.
const fs = require("node:fs"), path = require("node:path"), DATA = path.join(__dirname, "../world/data/unified");

module.exports = {
  name: "UnifiedPets",
  description: "Pets exported by osrskit, given to the server's own pets.",
  register(api) {
    api.onCustomEvent("pets:extensions", (request) => {
      for (const file of fs.existsSync(DATA) ? fs.readdirSync(DATA).sort() : []) if (file.endsWith(".json")) request.pets.push(...(JSON.parse(fs.readFileSync(path.join(DATA, file), "utf8")).pets ?? []));
    });
  },
};
'''
PET_ITEM = 11995                                       # Pet chaos elemental: what our pet's item is not told about itself (price, not tradeable, not stackable) it has from this one

SPECIAL = r'''"use strict";
// A special attack that plays a clip of our own. Copy to server/plugins/combat/specials/ under a name of its own, add its line to plugins/combat/SpecialAttacks.plugin.js, set SPOT to the
// number the effect got (`osrs.py export EFFECTFOLDER DEST --spot N --model N --seq N`; -1: none), HIT to the cycle of the clip at which it starts, and the rolls and the cost to the design.
module.exports = function register(api) {
  const { Animation, CombatSpecial, Graphic, MeleeCombatMethod, PendingHit } = api.core;
  const CLIP = @CLIP@, SPOT = -1, HIT = 36, DRAIN = 50;                 // the clip lasts @CYCLES@ cycles of 20 ms; 30 cycles are a tick, so the weapon should not strike again before it ends

  class Method extends MeleeCombatMethod {
    start(character, target) {
      CombatSpecial.drain(character, DRAIN);
      character.performAnimation(new Animation(CLIP));
      if (SPOT >= 0) target.performGraphic(Graphic.delayed(SPOT, HIT));
    }
    hits(character, target) { return [new PendingHit(character, target, this, Math.round(HIT / 30))]; }          // the damage with the blow
  }

  api.registerCombatSpecial({ id: "@ID@", itemIds: [@ITEM@], drainAmount: DRAIN, strengthMultiplier: 1.25, accuracyMultiplier: 1.25, combatMethod: new Method() });
};
'''

INSTALL = r'''"use strict";
// node install.cjs PATH/TO/server     copies server/ over it and adds merge/ to its two lists (a row with the same kind and id is replaced). Restart after.
const fs = require("node:fs"), path = require("node:path");
const to = path.resolve(process.argv[2] ?? "");
if (!process.argv[2] || !fs.existsSync(path.join(to, "data", "definitions"))) throw new Error("usage: node install.cjs PATH/TO/server (the folder that holds data/definitions)");
const own = path.join(__dirname, "server"), merge = path.join(__dirname, "merge"), at = (name) => path.join(to, "data", "definitions", name);
const read = (file, none) => (fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, "utf8")) : none);
const join = (old, add) => [...old.filter((a) => !add.some((b) => a.kind === b.kind && a.id === b.id)), ...add];
fs.cpSync(own, to, { recursive: true });
const items = read(path.join(merge, "custom-items.json")), defs = read(path.join(merge, "custom-definitions.json"));
if (items) fs.writeFileSync(at("custom-items.json"), JSON.stringify(join(read(at("custom-items.json"), []), items), null, 2) + "\n");
if (defs) { const old = read(at("custom-definitions.json"), { version: 1, rows: [] }); fs.writeFileSync(at("custom-definitions.json"), JSON.stringify({ ...old, assets: join(old.assets ?? [], defs.assets) }, null, 2) + "\n"); }
console.log(`installed into ${to}: ${items?.length ?? 0} item(s), ${defs?.assets.length ?? 0} model, clip and effect file(s). Restart the server.`);
'''


def _hash(b):
    n = 2166136261
    for x in b: n = ((n ^ x) * 16777619) & 0xffffffff
    return f'{n:x}'


def _wire(key, rows): return len(zlib.compress(json.dumps(dict(gamemodeId='server', datasets=[dict(key=key, rows=rows)]), separators=(',', ':')).encode())) + 8


def packet(mid, data):
    """What the server measures: the compressed row, plus 8."""
    return _wire('customModels', [dict(id=mid, data=base64.b64encode(data).decode())])


def slug(s): return re.sub('[^a-z0-9]+', '_', s.lower()).strip('_')


def skeleton(data):
    """The number a skeleton of ours goes by on the server. Made from its bytes, so two of a hundred may meet: whoever puts many assets into one server sets a function here that keeps a list."""
    return SKELETON + zlib.crc32(data) % (65535 - SKELETON)


def classic(folder):
    """A frame clip as TSPS stores it: seq.dat, frames/GROUP-FILE.dat, framemap-ID.dat. -> (files, frames, skeletons, seq), or None for a weighted clip.
    A skeleton of ours gets a number made from its bytes, so clips that share one agree on it and two assets do not clash."""
    s = A.decode_sequence((folder / 'seq.dat').read_bytes())
    if s.get('cached_animation') is not None: return None
    out, new = {'seq.dat': (folder / 'seq.dat').read_bytes()}, {}
    for f in dict.fromkeys(s['frames']):
        b = (folder / f'frame_{f >> 16}_{f & 65535}.dat').read_bytes(); old = int.from_bytes(b[:2], 'big')
        if old not in new:
            p = folder / f'base_{old}.dat'; data = p.read_bytes() if p.exists() else None; c = game().c
            if data is None or (old in c.reference(1)['groups'] and A.unpack(c.raw(1, old)) == data): new[old] = old
            else: new[old] = skeleton(data); out[f'framemap-{new[old]}.dat'] = data
        out[f'frames/{f >> 16}-{f & 65535}.dat'] = new[old].to_bytes(2, 'big') + b[2:]
    return out, len(s['frames']), sorted(set(new.values())), s


def merged(m):
    """What the TSPS client makes of a creature: rebuilt from its faces, points at one place become one with the first one's label. -> (kept points, {point: kept})"""
    at, to, keep = {}, {}, []
    for v in m.F.ravel().tolist():
        if v in to: continue
        p = tuple(m.d['vertices'][v])
        if p not in at: at[p] = len(keep); keep.append(v)
        to[v] = at[p]
    return keep, to


def apart(m, clips):
    """The model with no two points at one place where that would matter: of two parts, or of a part a pivot is the middle of. One goes a unit aside. -> (model, points moved, worst error left, units)"""
    L = m.L; count = {l: int((L == l).sum()) for l in set(L.tolist())}; pivot = {l for q in clips for _, b in q['frames'] for k, ls in zip(b['types'], b['labels']) if k == 0 for l in ls}; V = [tuple(v) for v in m.d['vertices']]; here = {}
    for i, v in enumerate(V): here.setdefault(v, []).append(i)
    used = set(V); moved = 0; side = sorted(((x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z), key=lambda d: sum(map(abs, d)))
    for v, ids in here.items():
        if len(ids) == 1 or (len({int(L[i]) for i in ids}) == 1 and int(L[ids[0]]) not in pivot): continue
        for i in sorted(ids, key=lambda i: (int(L[i]) not in pivot, count[int(L[i])]))[1:]:                    # the point a pivot hangs on most stays where it is
            d = next(((v[0] + a * x, v[1] + a * y, v[2] + a * z) for a in range(1, 9) for x, y, z in side if (v[0] + a * x, v[1] + a * y, v[2] + a * z) not in used), v); used.add(d); V[i] = d; moved += 1
    out = m.copy(); out.d['vertices'] = [type(o)(v) for o, v in zip(m.d['vertices'], V)]; keep, to = merged(out); t = out.copy(); t.d.update(vertices=[out.d['vertices'][v] for v in keep], vertex_skins=[int(L[v]) for v in keep]); a = list(to); b = [to[v] for v in a]
    return out, moved, max([0] + [int(np.abs(m.posed(f, g)[a] - t.posed(f, g)[b]).max()) for q in clips for f, g in q['frames']])


def showing(parts, seqs=(808, 819), deep=14):
    """Worn parts [(name, model)] in the standing and walking poses: faces that lie in FRONT of a face with a higher priority. The real client paints the higher one over
    them; the TSPS client goes by distance alone inside a worn item, and they show. The game's own sets have them too (Bandos body 84, Justiciar legs 20 and 40).
    -> ({name: (faces, furthest in front, units)}, {name: {face: how far to sink it}} for those with a fifth or more under cover: set back a little, the rest of such a face looks the same)"""
    P = np.concatenate([np.array(m.d['priorities'] or [m.d['priority'] or 0] * len(m.F)) for _, m in parts]); own = np.concatenate([np.full(len(m.F), i) for i, (_, m) in enumerate(parts)]); first = np.cumsum([0] + [len(m.V) for _, m in parts]); F = np.vstack([m.F + first[i] for i, (_, m) in enumerate(parts)]); worst = {}; W = np.array([(1, 1, 1), (4, 1, 1), (1, 4, 1), (1, 1, 4)]) / [[3], [6], [6], [6]]; cover = np.zeros(len(F)); poses = 0
    for q in map(read_clip, seqs):
        for f, b in q['frames'][::2]:
            T = np.vstack([np.array(m.posed(f, b), float) for _, m in parts])[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1); ok = a > 0; n[ok] /= a[ok, None]
            poses += 1
            C = T.mean(1); R = np.linalg.norm(T - C[:, None], axis=2).max(1)
            for i in np.flatnonzero(ok & (P < P.max())):
                g = np.flatnonzero(ok & (P > P[i]) & (((C - C[i]) ** 2).sum(1) < (R + R[i] + deep) ** 2)); g = g[n[g] @ n[i] > .3]
                if not len(g): continue
                e = T[g]; S = W @ T[i]; d = n[g] @ n[i]; t = (S @ n[g].T - np.einsum('ij,ij->i', e[:, 0], n[g])) / d; h = S[:, None] - t[..., None] * n[i]           # from the face straight in: what is under it?
                hit = (t > .25) & (t < deep)
                for k in range(3): hit &= np.einsum('kj,skj->sk', np.cross(n[g], e[:, (k + 1) % 3] - e[:, k]), h - e[:, k]) >= 0
                if hit.any(): worst[i] = max(worst.get(i, 0), float(np.where(hit, t, 1e9).min(1)[hit.any(1)].max())); cover[i] += hit.any(1).mean()
    return {n: (sum(1 for i, u in worst.items() if own[i] == k and u > 2), max([u for i, u in worst.items() if own[i] == k] or [0])) for k, (n, _) in enumerate(parts)}, {n: {int(i - np.flatnonzero(own == k)[0]): worst[i] for i in worst if own[i] == k and cover[i] >= .2 * poses} for k, (n, _) in enumerate(parts)}


def sunk(m, faces):
    """The model with these faces {face: units} on points of their own, pushed that far in (and one more). Patches stay whole; what lies round them does not move."""
    V, F = m.V, m.F; n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]; way, far, o = {}, {}, m.copy()
    for i, u in faces.items():
        for v in F[i]: way[v] = way.get(v, 0) + n[i]; far[v] = max(far.get(v, 0), u + 1)
    new = {}
    for v, d in way.items():
        new[v] = len(o.d['vertices']); d = d / max(1e-9, np.linalg.norm(d)) * far[v]; o.d['vertices'].append(type(m.d['vertices'][v])(int(round(a - b)) for a, b in zip(V[v], d)))
        for k in ('vertex_skins', 'bone_weights'):
            if o.d.get(k) is not None: o.d[k].append(o.d[k][v])
    for i in faces: o.d['faces'][i] = type(o.d['faces'][i])(new[v] for v in F[i])
    return o


def tucked(m, yaw=1882, pitch=40, far=796):
    """A talking head as the TSPS chat box draws it: by priority alone, no depth. Faces turned to the viewer that lie behind the middle of the head (the inside of a hat's
    back, a tail of hair) are seen through a gap or not at all, so they go to priority 0, under everything. Changes m. -> how many"""
    y, p = yaw * np.pi / 1024, pitch * np.pi / 1024; V = np.array(m.d['vertices'], float); x = V[:, 2] * np.sin(y) + V[:, 0] * np.cos(y); z = V[:, 2] * np.cos(y) - V[:, 0] * np.sin(y); v = V[:, 1] * np.cos(p) - z * np.sin(p); z = V[:, 1] * np.sin(p) + z * np.cos(p)
    T = np.stack([x / (z + far), v / (z + far)], 1)[m.F]; e, g = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; turn = e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]; Z = z[m.F].mean(1); P = np.array(m.d['priorities'] or [m.d['priority'] or 0] * len(m.F)); own = P <= np.bincount(P).argmax()
    front = np.sign(turn[np.argsort(Z)[:12]].sum()); behind = (np.sign(turn) == front) & (Z > np.median(z[m.F[own]])) & ~own
    P[behind] = 0; m.d['priorities'] = P.tolist(); return int(behind.sum())


def sampled(m, clip, sid, mid, loop):
    """The rows of one clip: x, y, z of every vertex in every key, 16 bits each, in the model's own order."""
    P = [m.posed(f, b) for f, b in clip['frames']]; L = [int(x) for x in clip['lengths']]; keep = []
    for p, l in zip(P, L):                                                            # equal neighbours become one longer key
        if keep and np.array_equal(keep[-1][0], p): keep[-1][1] += l
        else: keep.append([p, l])
    raw = b''.join(np.asarray(p).astype('<i2').tobytes() for p, _ in keep); z = zlib.compress(raw, 9); s = base64.b64encode(z).decode(); part = [s[i:i + CHARS] for i in range(0, len(s), CHARS)]; L = [l for _, l in keep]; bad = []
    if len(part) > ROWS: bad.append(f'{len(part)} rows, the server takes {ROWS}: fewer or longer keys, or a smaller model')
    if sum(L) > TICKS: bad.append(f'{sum(L)} cycles, the server takes {TICKS}')
    if len(L) > FRAMES: bad.append(f'{len(L)} keys, the server takes {FRAMES}')
    return [dict(id=sid, modelId=mid, vertexCount=len(m.V), frameLengths=L, loop=loop, part=i, total=len(part), hash=_hash(z), data=d) for i, d in enumerate(part)], len(z), bad


def ending(b, effect=False, death=False):
    """seq.dat as this client needs it at a clip's end. An effect that has played shows its FIRST key for one more picture before it is taken away: so a copy of its last one, where all has faded, goes before it for one
    cycle. A dead body stands up again when its clip is over: so its last key lies HOLD cycles longer (the server takes it away before). A clip that has this already, or loops, stays as it is."""
    s = A.decode_sequence(b)
    if s.get('cached_animation') is not None or s.get('loop_frames', -1) != -1 or len(s['frames']) < 2: return b
    if effect and s['frames'][0] != s['frames'][-1]: s['frames'].insert(0, s['frames'][-1]); s['lengths'].insert(0, 1); s['sounds'] = [(q[0] + 1, *q[1:]) for q in s['sounds']] if s.get('sounds') else s.get('sounds')
    if death and s['lengths'][-1] < HOLD: s['lengths'][-1] += HOLD
    return A.encode_sequence(s)


def _dump(p, x): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(x), encoding='utf8')


def _from(folder, dest):
    try: return Path(os.path.relpath(Path(folder).resolve(), Path(dest).resolve())).as_posix()
    except ValueError: return Path(folder).resolve().as_posix()          # another drive


def source(folder):
    """One hash of every model and clip a piece is made of, by its asset.json."""
    folder = Path(folder); d = json.loads((folder / 'asset.json').read_text(encoding='utf8')); h = hashlib.sha1()
    def walk(x):
        if isinstance(x, dict): [walk(v) for v in x.values()]
        elif isinstance(x, list): [walk(v) for v in x]
        elif isinstance(x, str) and len(x) < 200:
            q = folder / x
            for f in ([q] if q.is_file() else sorted(q.glob('*.dat')) if '/' in x and q.is_dir() else []):
                if f.suffix in ('.bin', '.dat'): h.update(f.name.encode()); h.update(f.read_bytes())
    walk({k: d.get(k) for k in ('models', 'clips', 'parts', 'pieces', 'head_models', 'states')}); (folder / 'interface.json').exists() and h.update((folder / 'interface.json').read_bytes()); return h.hexdigest()[:12]


def stale(export):
    """The pieces of an export folder whose source was changed after they were exported: [name, ...]. A source that is not on this machine says nothing."""
    out = []
    for f in sorted(Path(export).glob('*/made_from.json')):
        m = json.loads(f.read_text(encoding='utf8')); s = f.parent / m['folder']
        if (s / 'asset.json').exists() and source(s) != m['hash']: out.append(f.parent.name)
    return out


def _over(dest, folder):
    """An export of the same folder that lies there already is taken away; anything else is left and `main` refuses."""
    f = dest / 'made_from.json'
    if not f.exists() or {p.name for p in dest.iterdir()} - {'README.md', 'game', 'tsps', 'made_from.json', 'pieces', 'room.json'}: return
    if (dest / json.loads(f.read_text(encoding='utf8')).get('folder', '?')).resolve() == folder.resolve(): shutil.rmtree(dest); print(f'{dest}: the export of the same folder that lay there was replaced')


def main(folder, dest, ids=None, state=None, name=None, ops=None, npc=False, states=False, turned=()):
    """state: a form of an object named in its "states". name: what its files are called (two pieces may share the name a player reads). ops: up to five words a player can choose on an object.
    turned: parts of an effect that lie before him and must point his way.
    npc: an object with a weighted clip as a creature that stands still, the only way this client plays such a clip; its tiles do not block by themselves."""
    from .overlay import Overlay
    _over(Path(dest), Path(folder))
    if (Path(folder) / 'ensemble.json').exists():
        from . import mapout
        bad = mapout.main(folder, dest, ids, states=states); _dump(Path(dest) / 'made_from.json', dict(folder=_from(folder, dest), hash='')); return bad
    ids = dict(dict(npc=50200, object=63400, item=50200, model=1005000, seq=50200), **(ids or {})); ids.setdefault('spot', ids['seq']); d = json.loads((Path(folder) / 'asset.json').read_text(encoding='utf8')); d.update(d.get('states', {}).get(state, {}) if state else {}); d['scale'] = [d['scale']] * 2 if isinstance(d.get('scale'), (int, float)) else d.get('scale', [128, 128]); dest = Path(dest); d.update(dict(kind='figure', size=max(d.get('size', [1, 1])), scale=[128, 128]) if npc else {}); kind = d.get('kind', 'creature'); me = slug(name or d.get('name', Path(folder).name))
    from .asset import stale_build
    if stale_build(folder): raise SystemExit(f'the last build of {folder} FAILED ({stale_build(folder)}): this would export what an earlier one left. Build it first')
    if dest.exists() and any(dest.iterdir()): raise SystemExit(f'{dest} is not empty: choose a new folder')
    if kind == 'interface':
        from . import ui
        ui.export(folder, dest); return 0
    G, T = dest / 'game', dest / 'tsps'; S = T / 'server'; G.mkdir(parents=True); S.mkdir(parents=True); bad, note, login, assets, mid, sid, worn, got = [], [], 0, [], ids['model'], ids['seq'], {}, {}
    def store(k, i, name, files, **more):
        """One row and its files in the server's own asset store: named by what they hold."""
        if k == 'model': h = hashlib.sha256(files).hexdigest()[:32]; p = S / 'data/assets/model' / f'{h}.dat'; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(files); n = len(files)
        else:
            q = hashlib.sha256(); n = sum(map(len, files.values()))
            for f in sorted(files): q.update(f'{f}\0{len(files[f])}\0'.encode() + files[f])
            h = q.hexdigest()[:32]
            for f, b in files.items(): p = S / 'data/assets' / k / h / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
        assets.append(dict(kind=k, id=i, name=name, file=f'{k}/{h}' + ('.dat' if k == 'model' else ''), hash=h, size=n, **more))
    def model(data, name, own=True, clips=(), tsps=None):
        nonlocal mid, login
        (G / f'{name}.bin').write_bytes(data); data = tsps or data; worn[name] = data
        if clips and not any(q.get('bones') for q in clips):                          # a sampled model is left alone by the client, point for point
            m, moved, off = apart(Model.decode(data), clips)
            if moved: data = m.encode(); note.append(f'{name}: {moved} points that shared a place with another were moved a unit aside, because this client makes one of them and that moves pivots; the worst point of the worst key is {off} units from ours')
            if off > 6: bad.append(f'{name}: a point is {off} units out of place in some key once this client has merged points at one place')
        n = packet(mid, data); login += n; note.append(f'model {mid} `{name}.bin`: {len(data):,} bytes, {len(Model.decode(data).F):,} faces, packet {n:,} of {PACKET:,}')
        if own: store('model', mid, f'{me}_{slug(name)}', data)
        if n > PACKET: bad.append(f'{name}: packet {n:,}, over the {PACKET:,} the server takes')
        elif n > SAFE: note.append(f'  close to the limit: keep it under {SAFE:,}')
        mid += 1; return mid - 1
    def clip(path, name):
        """A frame clip into the asset store. -> its number, or None when the clip is weighted."""
        nonlocal sid, login
        out = G / 'clips' / name; out.mkdir(parents=True); [(out / f.name).write_bytes(f.read_bytes()) for f in sorted(path.iterdir()) if f.suffix == '.dat']; c = classic(path)
        if c is None: return None
        files, n, bases, s = c; files['seq.dat'] = ending(files['seq.dat'], kind == 'effect', name == 'death'); size = sum(map(len, files.values())); w = _wire('customAnimations', [dict(kind='seq', id=sid, name=f'{me}_{name}', data=base64.b64encode(files['seq.dat']).decode(), group=30000, frames={str(i): base64.b64encode(b).decode() for i, (f, b) in enumerate(files.items()) if f.startswith('frames/')}, framemaps={f[9:-4]: base64.b64encode(b).decode() for f, b in files.items() if f.startswith('framemap')})])
        store('animation', sid, f'{me}_{name}', files, frames=n, framemaps=bases); login += w; note.append(f'clip {name}: animation {sid} `{me}_{name}`, {size:,} bytes, {w:,} sent; {n} keys, {sum(s["lengths"])} cycles, skeleton {", ".join(map(str, bases))}')
        if size > ASSET: bad.append(f'clip {name}: {size:,} bytes, the server takes {ASSET:,}')
        if w > PARTS * PACKET * .9: bad.append(f'clip {name}: {w:,} bytes sent, the server takes {PARTS} packets of {PACKET:,}')
        sid += 1; return sid - 1
    if kind == 'gear':
        from .gear import Gear, SLOTS, item
        g = Gear(folder); rows, o, bare = [], Overlay(), {}
        for sex in ('male', 'female'):
            on = [(s, Model.load(g.dir / p[sex])) for s, p in g.pieces.items() if p.get(sex) and s != 'weapon']
            if not on: continue
            now, seen = on, showing(on)[0]
            for _ in range(3):                                                         # what is sunk may still lie before something deeper
                now = [(s, sunk(m, q) if q else m) for (s, m), q in zip(now, showing(now)[1].values())]
            left = showing(now)[0]
            for s, m in now:
                bare[s, sex] = m.encode()
                if seen[s][0]: note.append(f'{sex} {s}: {seen[s][0]} faces lie in front of faces meant to cover them. The real client hides them by priority (the sets of the game have such layers too); this one ignores priorities inside a worn item, so in the TSPS model they were pushed under. {left[s][0]} are left, up to {left[s][1]:.0f} units in front')
        for i, (s, p) in enumerate(g.pieces.items()):
            q = g.spec(s, o); (G / f'{s}.item').write_bytes(o.items[o.item(q)]); male = model((g.dir / p['male']).read_bytes(), f'{s}-male', 0, tsps=bare.get((s, 'male'))); fem = model((g.dir / p['female']).read_bytes(), f'{s}-female', 0, tsps=bare.get((s, 'female'))) if p.get('female') else male; inv = model((g.dir / p['inventory']).read_bytes(), f'{s}-inventory', 0) if p.get('inventory') else male
            w = q['wear_positions']; row = dict(id=ids['item'] + i, objType=dict(name=p.get('title') or f"{d['name']} {(ROBES if d.get('style') == 'magic' else WORN).get(s, s)}".strip(), model=inv, maleModel=male, maleModel1=-1, maleModel2=-1, femaleModel=fem, femaleModel1=-1, femaleModel2=-1, maleOffset=q['wear_offset'][0], femaleOffset=q['wear_offset'][1], wearPos=w[0], wearPos2=w[1], wearPos3=w[2],
                zoom2d=q['zoom'], xan2d=q['angles'][0], yan2d=q['angles'][1], zan2d=q['angles'][2], offsetX2d=q['offset'][0], offsetY2d=q['offset'][1], ambient=q['ambient'], contrast=q['contrast'] * 5, recolorFrom=[], recolorTo=[], retextureFrom=[], retextureTo=[], inventoryActions=[None, 'Wield' if s == 'weapon' else 'Wear', None, None, 'Drop']))
            if p.get('donor'): row['baseItemId'] = p['donor']
            row['models'] = {str(k): f'{me}/{s}-{n}.dat' for k, n in {male: 'male', fem: 'female', inv: 'inventory'}.items()}; rows.append(row)
            for f in row['models'].values(): b = S / 'data/models' / f; b.parent.mkdir(parents=True, exist_ok=True); b.write_bytes(worn[Path(f).stem])      # .dat: one row with another ending stops the server's whole item list
        own = {k: v for k, v in g.d.get('anims', {}).items() if k in g.anims}; made = {k: clip(g.anims[k], k) if isinstance(v, str) else v for k, v in own.items()}; w = next((r for r in rows if r['objType']['wearPos'] == SLOTS['weapon']), None)
        bad += [f'clip {k}: weighted, and a player plays frame clips only' for k, v in made.items() if v is None]
        if w and own:                                                                  # the row's own stance; the fields a server item has (ItemDefinition), the rest comes from baseItemId
            w['itemDef'] = {f'{f}Anim': made[k] for f, k in dict(stand='stand', walk='walk', run='run', attack='attack', block='block', turn180='walk', turn90CW='walk', turn90CCW='walk', standTurn='walk').items() if made.get(k) is not None and (k == f or isinstance(own[k], str))}
            note.append(f'stance written into the item row: {w["itemDef"]}')
        if w and isinstance(own.get('special'), str):
            w['specialAttack'] = dict(energy=50)                                       # without it the client draws no special bar and the server does not arm it, whatever a plugin registers
            (T / 'SpecialAttack.example.js').write_text(SPECIAL.replace('@ID@', slug(g.name)).replace('@ITEM@', str(w['id'])).replace('@CLIP@', str(made['special'])).replace('@CYCLES@', str(sum(read_clip(g.anims['special'])['lengths']))), encoding='utf8', newline='\n')
            note.append(f'special: animation {made["special"]}. A special needs a plugin: `tsps/SpecialAttack.example.js` is one to start from (install.cjs does not copy it); it plays the clip on the player and an effect on the target')
        _dump(T / 'merge/custom-items.json', rows); note.append(f'items {[r["id"] for r in rows]}: rows for custom-items.json. Stats, requirements and prices are those of the item it was fitted from (baseItemId) until the row gets an "itemDef" of its own')
    elif kind == 'effect':
        for i, (n, p) in enumerate(d['parts'].items()):
            from .codec.fxpack import encode_spot
            m = model((Path(folder) / p['model']).read_bytes(), n, clips=[read_clip(Path(folder) / p['clip'])]); s = clip(Path(folder) / p['clip'], n); g = ids['spot'] + i
            if s is None: bad.append(f'{n}: a weighted clip, and the server plays those on creatures only: compile it on a frame skeleton'); continue
            b = encode_spot(dict(model=0, sequence=0, ambient=p.get('ambient', 0), contrast=p.get('contrast', 0), scale=p.get('scale', [128, 128]))); (G / f'{n}.spot').write_bytes(b)
            store('graphic', g, f'{me}_{n}', {'spotanim.dat': b}, model=m, animation=s); got.setdefault('graphics', {})[n] = g; note.append(f'effect {n}: graphic {g} `{me}_{n}`')
            if n in turned:                                                        # drawn once, for him facing south; the server cannot turn a graphic on the ground, so it is there four times
                more = [ids['spot'] + len(d['parts']) + 3 * [k for k in d['parts'] if k in turned].index(n) + q for q in range(3)]; got.setdefault('turned', {})[n] = [g, *more]; note.append(f'effect {n}, the same facing west, north, east: graphics {more}')
                for q, j in enumerate(more): store('graphic', j, f'{me}_{n}_{90 * (q + 1)}', {'spotanim.dat': encode_spot(dict(model=0, sequence=0, ambient=p.get('ambient', 0), contrast=p.get('contrast', 0), scale=p.get('scale', [128, 128]), rotation=90 * (q + 1)))}, model=m, animation=s)
    elif kind in ('creature', 'figure', 'object'):
        a = Asset(folder); a.d.update(a.d.get('states', {})[state] if state else {}); a.d.update(d if npc else {}); body = a.body(); o = Overlay(); nid, _ = a.place(o); ours = {n: read_clip(a.dir / c) for n, c in a.d['clips'].items() if not isinstance(c, int)}; m = model(body.encode(), 'model', clips=list(ours.values())); seqs, rows, pets = {}, [], {}
        if len(d['models']) > 1: note.append(f'{len(d["models"])} models were joined into one')
        for n, c in a.d['clips'].items():
            if isinstance(c, int): seqs[n] = c; note.append(f'clip {n}: the game\'s own sequence {c}'); continue
            s = clip(a.dir / c, n)
            if s is None and kind == 'object': bad.append(f'clip {n}: weighted, and the server plays those on creatures only: compile it on a frame skeleton'); continue
            if s is None:
                q = ours[n]
                if n == 'death': q = {**q, 'lengths': [*q['lengths'][:-1], q['lengths'][-1] + HOLD]}                        # a sampled clip does not hold its last key: the body would stand up again
                r, size, b = sampled(body, q, sid, m, q['loop'] > 0 and n in MOVES); bad += [f'clip {n}: {x}' for x in b]; login += size; rows.append(r); s = sid; sid += 1; note.append(f'clip {n}: weighted, so animation {s} goes as sampled poses, {len(r)} rows, {size:,} bytes; {len(q["lengths"])} keys, {sum(q["lengths"])} cycles')
            seqs[n] = s
        if kind == 'object':
            (G / 'object.def').write_bytes(o.objects[nid]); w, h = d.get('size', [1, 1]); shape = d.get('shape', 10); f = dict(name=a.name, models=[[m], [m]] if shape == 0 else [[m]], types=[0, 2] if shape == 0 else [defined(shape)], sizeX=w, sizeY=h, ambient=d.get('ambient', 0), contrast=d.get('contrast', 0) * 25, clipType=2 if d.get('solid', True) else 0)
            if 'idle' in seqs: f['seqId'] = seqs['idle']
            if 'random_start' in d: f['seqRandomStart'] = bool(d['random_start'])
            if d.get('merge_normals'): f['mergeNormals'] = True
            for k, n in dict(decor='decorDisplacement', contour='contouredGround').items():
                if k in d: f[n] = d[k]
            if 'offset' in d: f.update(zip(('offsetX', 'offsetHeight', 'offsetY'), d['offset']))
            if ops: f.update(actions=(list(ops) + [None] * 5)[:5], isInteractive=1)
            row = dict(kind='loc', id=ids['object'], baseId=None, fields=f)
            if d.get('states') and not state: note.append(f'states {list(d["states"])} are separate models and are not in this export: the export of a room that uses them has them')
        else:
            (G / 'npc.def').write_bytes(o.npcs[nid]); f = dict(name=a.name, modelIds=[m], size=d.get('size', 1), widthScale=d['scale'][0] if 'scale' in d else 128, heightScale=d['scale'][1] if 'scale' in d else 128, ambient=d.get('ambient', 0), contrast=d.get('contrast', 0), recolorFrom=[], recolorTo=[])
            if kind == 'creature' and not d.get('item') and d.get('fights', 'attack' in a.d['clips'] or not d.get('head_models')): f['actions'] = [None, 'Attack', None, None, None]
            if d.get('head_models'):
                from .talk import head; h = head(folder)[0]; down = max(0, int(-min(v[1] for v in h.d['vertices'])) - CROWN)
                if down: h.d['vertices'] = [type(v)((v[0], v[1] + down, v[2])) for v in h.d['vertices']]; note.append(f'talking head set {down} units lower: this client puts a head by its own zero, not by its height, and cuts off what is more than {CROWN} above it')
                under = tucked(h)
                if under: note.append(f'talking head: {under} faces seen from inside, behind the face, painted first: the chat box goes by priority alone, and a hat would lie over the eyes')
                f['chatheadModelIds'] = [model(h.encode(), 'head')]; note.append('talking head: chatheadModelIds; a dialogue of the server shows it by the npc\'s id')
            for n, key in MOVES.items():
                if n in seqs: f[key] = seqs[n]
            if 'walk' in seqs and d.get('one_walk', True):
                for key in ('walkBackSeqId', 'walkLeftSeqId', 'walkRightSeqId'): f.setdefault(key, seqs['walk'])
            if 'turn_speed' in d: f['rotationSpeed'] = d['turn_speed']
            got = dict(npc=ids['npc'], size=d.get('size', 1), clips={n: dict(seq=s, cycles=sum((ours[n] if n in ours else read_clip(s))['lengths'])) for n, s in seqs.items()}); row = dict(kind='npc', id=ids['npc'], baseId=None, fields=f); rest = {n: s for n, s in seqs.items() if n not in MOVES}
            if d.get('item'):                                                              # a pet: the thing in the pack that one drops, and a creature one picks up again (pets.py)
                i = d['item']; f['actions'] = [None, None, 'Pick-up', None, None]; n = model((Path(folder) / i['model']).read_bytes(), 'item', 0); b = S / 'data/models' / me / 'item.dat'; b.parent.mkdir(parents=True, exist_ok=True); b.write_bytes(worn['item'])
                none = {q: -1 for q in ('maleModel', 'maleModel1', 'maleModel2', 'femaleModel', 'femaleModel1', 'femaleModel2', 'wearPos', 'wearPos2', 'wearPos3')}
                _dump(T / 'merge/custom-items.json', [dict(id=ids['item'], baseItemId=PET_ITEM, models={str(n): f'{me}/item.dat'}, objType=dict(name=i.get('name', a.name), model=n, **none, maleOffset=0, femaleOffset=0, zoom2d=i['zoom'], xan2d=i['angles'][0], yan2d=i['angles'][1], zan2d=i['angles'][2], offsetX2d=i['offset'][0], offsetY2d=i['offset'][1],
                    ambient=i.get('ambient', 0), contrast=i.get('contrast', 0) * 5, recolorFrom=[], recolorTo=[], retextureFrom=[], retextureTo=[], inventoryActions=[None, None, None, None, 'Drop'], examine=i.get('examine', '')))])          # the server's "itemDef" takes numbers only; one word there and it loads no item at all
                pets = dict(pets=[dict(petId=ids['npc'], itemId=ids['item'], enumName=me.upper())]); q = S / 'plugins/imported/UnifiedPets.plugin.js'; q.parent.mkdir(parents=True, exist_ok=True); q.write_text(PETS, encoding='utf8', newline='\n'); note.append(f'pet: item {ids["item"]}, a row for custom-items.json; dropped it walks after its owner, by the pets the server has (plugins/imported/UnifiedPets.plugin.js)')
            if kind == 'creature':
                fight = {ids['npc']: dict(attackAnim=seqs.get('attack', -1), defenceAnim=seqs.get('block', -1), deathAnim=seqs.get('death', -1), **(dict(deathTicks=-(-sum(ours['death']['lengths']) // 30)) if 'death' in ours else {}))}
                if 'attack' not in seqs and rest: note.append('NO CLIP CALLED attack: on the server it strikes with the punch of a person. Name one of its blows attack, or let the plugin play every blow itself')
                if 'death' not in seqs: note.append('no death clip: it stands still until it is gone')
            more = {n: s for n, s in rest.items() if n not in ('attack', 'block', 'death')}
            if more: note.append(f'clips only the fight can play: {more}')
        _dump(S / 'plugins/world/data/unified' / f'{me}.json', dict(definitions=[row], sampled=rows, **(dict(combat=fight) if kind == 'creature' else {}), **pets)); (S / 'plugins/world/UnifiedAssets.plugin.js').write_text(PLUGIN, encoding='utf8', newline='\n')
    else: raise SystemExit(f'export knows creature, figure, object, effect and gear, not {kind}. An interface has its own command')
    if assets: _dump(T / 'merge/custom-definitions.json', dict(assets=assets))
    (T / 'install.cjs').write_text(INSTALL, encoding='utf8', newline='\n'); note.append(f'sent at every login: {login:,} bytes, {login / LOGIN:.0%} of what a default server allows for everything together')
    (dest / 'README.md').write_text(f'# {d.get("name")}: export\n\n' + '\n'.join('- ' + n for n in note) + ('\n\n## Will be refused\n\n' + '\n'.join('- ' + b for b in bad) if bad else '') + '\n\nTSPS: `node tsps/install.cjs PATH/TO/server`, then restart the server. Ids and names are above; a plugin plays a clip with `new Animation(id)` and an effect with `new Graphic(id)`.\n\n`game/` holds the same asset in the game\'s own formats, for a server that packs its own cache. That half has not been tried in a server.\n', encoding='utf8')
    print('\n'.join(note)); [print('BAD', b) for b in bad]; _dump(dest / 'made_from.json', dict(folder=_from(folder, dest), hash=source(folder), **got)); print('written to', dest); return int(bool(bad))
