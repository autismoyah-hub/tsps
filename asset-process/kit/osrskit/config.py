"""One place that knows where things are on this machine. No other file names an absolute path."""
import json, os
from functools import lru_cache
from pathlib import Path
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')      # each extra thread reserves memory this work never uses

HERE = Path(__file__).resolve().parent
MADE = {'scratch'}                      # created when absent; everything else must exist
EXTRA = {'cache242': 'the revision the TSPS server runs. Interfaces are drawn with its sprites and fonts; without it with cache239',
         'ui_states': "real interfaces as they stood after the game's own scripts had run. Without it `ui study` draws them from the cache, with the usual frames added and scripted contents missing",
         'server_items': "a TSPS server's item table: which clips a weapon is held and swung with; without it the plain ones",
         'blender': 'only for the sculpt route (craft/sculpt.md)',
         'ffmpeg': 'writes .mp4; without it the one that came with requirements.txt'}     # better with, works without


@lru_cache(maxsize=1)
def table():
    d = json.loads((HERE / 'config.default.json').read_text(encoding='utf8'))
    local = HERE / 'config.local.json'
    if local.exists():
        try: mine = json.loads(local.read_text(encoding='utf-8-sig'))          # Windows editors may add a byte order mark
        except ValueError as e: raise SystemExit(f'osrskit: {local} cannot be read ({e}). It is JSON in UTF-8; write paths with forward slashes')
        for k, v in mine.items():
            d[k] = ([v] if isinstance(v, str) else v) + d.get(k, [])
    return d


@lru_cache(maxsize=None)
def path(key):
    tried = []
    env = os.environ.get('OSRSKIT_' + key.upper())
    for c in ([env] if env else table()[key]):
        p = Path(os.path.expandvars(os.path.expanduser(c.replace('@kit', str(HERE.parent)))))
        tried.append(str(p))
        if p.exists():
            return p
        if key in MADE and (p.parent.exists() or env):
            p.mkdir(parents=True, exist_ok=True)
            return p
    raise SystemExit(f'osrskit: no {key} on this machine. Tried: {tried}. Put its path in {HERE / "config.local.json"} '
                     f'or set OSRSKIT_{key.upper()}.')


def maybe(key):
    """The path of something the kit can do without, or None."""
    try: return path(key) if key in table() or os.environ.get('OSRSKIT_' + key.upper()) else None
    except SystemExit: return None


OURS = ('looked', 'pair-checks', 'overlays', 'cells', 'moments', 'real', 'ui-views', 'shot_*', 'icon_*', 'room_*.json', 'room_*.png', 'fight_*.json', '_beside.json')          # what the kit draws again by itself when it is gone


def inside():
    """What this machine NEEDS and keeps in the scratch folder all the same: [(key, path)]. Emptying that folder by hand deletes it."""
    s = path('scratch').resolve(); return [(k, p) for k in table() if k not in ('about', 'python', 'scratch') for p in [maybe(k)] if p and p.resolve().is_relative_to(s)]


def tidy(hours=1):
    """Frees the scratch folder: only what the kit itself made there (OURS) and nobody has touched for an hour. Nothing else is ever deleted, not even an unknown file."""
    import shutil, time
    s = path('scratch'); gone, n = [], 0; keep = [p.resolve() for _, p in inside()]
    for q in OURS:
        for p in (x for f in s.glob(q) for x in (f.iterdir() if f.is_dir() and '*' not in q else [f])):
            r = p.resolve()
            if p.is_symlink() or any(k == r or k.is_relative_to(r) or r.is_relative_to(k) for k in keep) or time.time() - max(x.stat().st_mtime for x in [p, *(p.iterdir() if p.is_dir() else [])]) < hours * 3600: continue
            n += sum(x.stat().st_size for x in ([p] if p.is_file() else p.rglob('*')) if x.is_file()); shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True); gone.append(p.name)
    print(f'{s}: {len(gone)} things of the kit deleted, {n / 1e9:.2f} GB; what was used in the last {hours} hour(s) stays'); return gone


def doctor():
    import sys
    ok = True; print(f'python      {sys.executable}')
    for m in ('numpy', 'scipy', 'PIL'):
        try: print(f'{m:11s} {__import__(m).__version__}')
        except ImportError: ok = False; print(f'{m:11s} MISSING: pip install -r requirements.txt')
    for k in table():
        if k in ('about', 'python'):
            continue
        if k in EXTRA:
            print(f'{k:11s} {maybe(k) or "not here, not needed"}   ({EXTRA[k]})'); continue
        try:
            print(f'{k:11s} {path(k)}')
        except SystemExit as e:
            ok = False
            print(f'{k:11s} MISSING  {e}')
    bad = inside() if maybe('scratch') else []
    if bad: print(f'\nDANGER      NEVER empty {path("scratch")} by hand: ' + ' and '.join(f'{k} ({p})' for k, p in bad) + ' lies INSIDE it, and nothing works without it. To free room: osrs.py tidy, which deletes only what the kit made itself')
    return ok
