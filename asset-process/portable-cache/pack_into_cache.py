#!/usr/bin/env python3
"""pack_into_cache.py - pack the Custom OSRS Cache Asset Pack into a Jagex revision-239 cache, in one command.

Self-contained: needs only Python 3.8+ and _rs2cache.py (next to this file). Run it from anywhere:

    python pack_into_cache.py --cache PATH/TO/rev239/cache --out PATH/TO/new-cache              # every module
    python pack_into_cache.py --cache ... --out ... --modules 01,03                              # some modules
    python pack_into_cache.py --cache ... --dry-run                                              # checks only
    python pack_into_cache.py --list                                                             # what is in the pack

The source cache is NEVER modified: it is copied to --out and the pack is added to the copy.

Checks before a byte is written (any failure stops the run, nothing is written):
  * every id the selected modules add is FREE in the target cache, or already holds byte-identical content
    (then it is skipped, so re-running on an already-packed cache is harmless);
  * every reference inside the selected entries (definition -> model / sequence / object / npc / item,
    sequence -> frame group or archive-22 animation, frame / a22 animation -> base, map -> object / underlay /
    overlay) resolves either to an
    entry being packed or to an entry that exists in the target cache;
  * the target's reference tables re-encode byte-exactly (so they can be safely rewritten).
Archive 22 (skeletal / Maya-weighted animations, index_22_a22/<group>.dat = group file 0) is packed like models.
After writing, every added file is read back from the new cache and compared byte for byte, and every
pre-existing definition in the touched config groups is checked to be unchanged.

Options
  --sprites            also pack index_8_sprites/**/*.sprite into archive 8 as NEW named groups (ids after the
                       target's highest sprite group); the assigned ids are written to <out>/custom-sprites.json.
  --legacy-named-maps  allow packing maps into a cache whose archive 5 uses NAMED groups (pre-2024 layout):
                       writes m<x>_<y> / l<x>_<y> groups. The terrain bytes are in the rev-239 (16-bit opcode)
                       format, so this only works for clients that read that format.
"""
import argparse, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _rs2cache as R

DIRS = dict(underlay='underlays', overlay='overlays', object='objects', npc='npcs', item='items', sequence='sequences', spotanim='spotanims')
CONFIG_KINDS = list(DIRS)


def load_selection(man, mods):
    sel = {k: set() for k in ('model', 'base', 'framegroup', 'a22', 'map', *CONFIG_KINDS)}
    for m in man['modules']:
        if mods is None or m['key'][:2] in mods or m['key'] in mods:
            for k, ids in m['ids'].items(): sel[k] |= set(ids)
    return sel


def read_entries(sel):
    """-> {kind: {id: payload}} from the pack directories (payload: bytes, or {file: bytes} for frame groups / maps)."""
    out = {k: {} for k in sel}
    for i in sel['model']: out['model'][i] = (HERE / 'index_7_models' / f'{i}.dat').read_bytes()
    for i in sel['base']: out['base'][i] = (HERE / 'index_1_bases' / f'{i}.dat').read_bytes()
    for i in sel['a22']: out['a22'][i] = (HERE / 'index_22_a22' / f'{i}.dat').read_bytes()
    groups = {}
    for p in (HERE / 'index_0_frames').glob('*.dat'):
        g, f = p.stem.split('_'); groups.setdefault(int(g), []).append((int(f), p))
    for g in sel['framegroup']: out['framegroup'][g] = {f: p.read_bytes() for f, p in groups[g]}
    for k in CONFIG_KINDS:
        for i in sel[k]: out[k][i] = (HERE / 'index_2_configs' / 'binary' / DIRS[k] / f'{i}.dat').read_bytes()
    for r in sel['map']:
        x, y = r >> 8, r & 255
        out['map'][r] = {0: (HERE / 'index_5_maps' / f'm{x}_{y}.dat').read_bytes(), 1: (HERE / 'index_5_maps' / f'l{x}_{y}.dat').read_bytes()}
    return out


def references(kind, v):
    if kind in ('model', 'base', 'underlay', 'overlay'): return []
    if kind == 'framegroup': return sorted({('base', R.frame_base_id(f)) for f in v.values()})
    if kind == 'a22': return [('base', R.a22_base_id(v))]
    if kind == 'map':
        return sorted(R.terrain_refs(v[0])) + sorted({('object', r[0]) for r in R.decode_locations(v[1])})
    return [('sequence' if k == 'seq' else k, i) for k, i in R.config_refs(kind, R.decode_config(kind, v))]


class Target:
    def __init__(self, root):
        self.c = R.DiskCache(root)
        self.cfg = {}

    def config_files(self, kind):
        if kind not in self.cfg:
            g = R.KINDS[kind]['group']
            self.cfg[kind] = self.c.files(2, g) if self.c.has_group(2, g) else {}
        return self.cfg[kind]

    def get(self, kind, i):
        """target content for (kind, id), or None if absent"""
        if kind in CONFIG_KINDS: return self.config_files(kind).get(i)
        a = {'model': 7, 'base': 1, 'framegroup': 0, 'map': 5, 'a22': 22}[kind]
        if not self.c.has_group(a, i): return None
        fs = self.c.files(a, i)
        return fs if kind in ('framegroup', 'map') else fs.get(0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--cache', help='target rev-239 cache directory (read only)')
    ap.add_argument('--out', help='new output cache directory (must not exist)')
    ap.add_argument('--modules', default='all', help="comma list of module keys or 2-digit prefixes, or 'all'")
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--sprites', action='store_true')
    ap.add_argument('--legacy-named-maps', action='store_true')
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args()
    man = json.loads((HERE / 'manifest.json').read_text(encoding='utf-8'))
    if a.list:
        for m in man['modules']:
            print(f"{m['key']}: {m['title']}")
            print('   ' + ', '.join(f'{k} {n}' for k, n in m['counts'].items()))
            for s in m['assets']: print(f"   - {s['name']}")
        return 0
    if not a.cache: ap.error('--cache is required')
    if not a.dry_run and not a.out: ap.error('--out is required (or use --dry-run)')
    mods = None if a.modules == 'all' else {x.strip() for x in a.modules.split(',') if x.strip()}
    if mods:
        known = {m['key'] for m in man['modules']} | {m['key'][:2] for m in man['modules']}
        bad = mods - known
        if bad: ap.error(f'unknown modules {sorted(bad)}; known: {sorted(m["key"] for m in man["modules"])}')
        for m in man['modules']:                       # pull in modules this one shares entries with
            if m['key'] in mods or m['key'][:2] in mods:
                for dep in m.get('depends_on_modules', []):
                    if dep not in mods and dep[:2] not in mods:
                        print(f"note: {m['key']} shares entries first packed by {dep}; those shared entries are included automatically")
    sel = load_selection(man, mods)
    data = read_entries(sel)
    tgt = Target(a.cache)
    print(f"target cache: {a.cache}")
    print('selected: ' + ', '.join(f'{k} {len(v)}' for k, v in data.items() if v))

    # ---- 1. collisions
    add = {k: {} for k in data}; same = 0; clashes = []
    for k, items in data.items():
        for i, v in items.items():
            t = tgt.get(k, i)
            if t is None: add[k][i] = v
            elif (t == v) or (k in ('framegroup', 'map') and {f: t.get(f) for f in v} == v and set(t) == set(v)): same += 1
            else: clashes.append(f'{k} {i}')
    if clashes:
        print(f'COLLISION: {len(clashes)} ids already hold DIFFERENT content in the target cache; nothing written:')
        for c in clashes[:60]: print('   ', c)
        return 2
    print(f'collision check: 0 collisions; {sum(len(v) for v in add.values())} entries to add, {same} already present byte-identical (skipped)')

    # ---- 2. references
    dangling = []
    nrefs = 0
    for k, items in data.items():
        for i, v in items.items():
            for rk, ri in references(k, v):
                nrefs += 1
                if ri in data.get(rk, {}): continue
                if tgt.get(rk, ri) is None: dangling.append(f'{k} {i} -> {rk} {ri}')
    if dangling:
        print(f'UNRESOLVED REFERENCES ({len(dangling)}); nothing written:')
        for d in dangling[:60]: print('   ', d)
        return 3
    print(f'reference check: {nrefs} references, all resolve (pack or target cache)')

    named_maps = tgt.c.reference(5)['flags'] & 1 if add['map'] else 0
    if named_maps and not a.legacy_named_maps:
        print('the target cache stores maps in NAMED groups (pre-2024 layout); rerun with --legacy-named-maps to write m/l groups')
        return 4
    sprites = []
    if a.sprites:
        sprites = sorted({HERE / sp['sprite'] for m in man['modules'] if mods is None or m['key'] in mods or m['key'][:2] in mods
                          for sp in m.get('sprites', []) if sp.get('sprite')})
        print(f'sprites: {len(sprites)} raw sprites to add to archive 8')
    if a.dry_run:
        print('dry run: checks passed, nothing written'); return 0

    # ---- 3. write
    w = R.CacheWriter(a.cache, a.out)
    for k in ('framegroup', 'base', 'a22', 'model', 'map'):
        for i, v in sorted(add[k].items()):
            if k == 'map' and named_maps:
                x, y = i >> 8, i & 255
                ref = w.ref(5)
                nxt = max(ref['groups']) + 1
                w.put_group(5, nxt, {0: v[0]}, name=f'm{x}_{y}'); w.put_group(5, nxt + 1, {0: v[1]}, name=f'l{x}_{y}')
                continue
            a_ = {'framegroup': 0, 'base': 1, 'model': 7, 'map': 5, 'a22': 22}[k]
            w.put_group(a_, i, v if k in ('framegroup', 'map') else {0: v})
    for k in CONFIG_KINDS:
        if add[k]: w.put_group(2, R.KINDS[k]['group'], dict(add[k]), merge=True)
    sprite_ids = {}
    if sprites:
        ref = w.ref(8); nxt = max(ref['groups']) + 1
        for p in sprites:
            name = p.relative_to(HERE / 'index_8_sprites').with_suffix('').as_posix().replace('/', '_')
            w.put_group(8, nxt, {0: p.read_bytes()}, name=name); sprite_ids[name] = (nxt, p); nxt += 1
    w.commit()
    if sprite_ids: (Path(a.out) / 'custom-sprites.json').write_text(json.dumps({k: v[0] for k, v in sprite_ids.items()}, indent=1))

    # ---- 4. read back
    chk = R.DiskCache(a.out); n = 0
    for k in ('framegroup', 'base', 'a22', 'model'):
        arch = {'framegroup': 0, 'base': 1, 'model': 7, 'a22': 22}[k]
        for i, v in add[k].items():
            got = chk.files(arch, i)
            assert (got == v) if k == 'framegroup' else (got[0] == v), f'readback {k} {i}'
            n += len(v) if k == 'framegroup' else 1
    if not named_maps:
        for i, v in add['map'].items():
            assert chk.files(5, i) == v, f'readback map {i}'; n += 2
    src = R.DiskCache(a.cache)
    for k in CONFIG_KINDS:
        if not add[k]: continue
        g = R.KINDS[k]['group']; back = chk.files(2, g); orig = src.files(2, g)
        for i, v in add[k].items():
            assert back[i] == v, f'readback {k} {i}'; n += 1
        assert all(back[i] == v for i, v in orig.items()), f'pre-existing {k} definitions changed'
        assert len(back) == len(orig) + len(add[k])
    for nm, (gid, sp) in sprite_ids.items():
        assert chk.files(8, gid)[0] == sp.read_bytes(), f'readback sprite {nm}'; n += 1
    print(f'read back {n} added files byte for byte: OK')
    print(f'packed cache written to {a.out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
