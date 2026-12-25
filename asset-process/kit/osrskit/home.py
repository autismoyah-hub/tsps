"""Whose folder is this? The folder the kit lies in is read and never written into, and neither is a piece in somebody else's tree: a script that built its place with relative names once put 200 files into a frozen copy that others were
working from, and a command that only LOOKED at a filed piece left its pictures beside it.

A TREE is any folder with START.md and kit/osrs.py. Of a frozen copy (it has a file VERSION) all is shut. Of a living one trial/, examples/ and what else one works in are open to whoever STANDS in that tree when he calls
(cd there first), and shut to everybody else; its kit, chapters and the rest are shut to all. A folder that lies in no tree is its maker's own. `osrs.py` stands guard over every command and every script it runs:
    a write where it is shut stops with one line that says where to work instead
    a picture that belongs beside the piece it shows (`beside`) goes to scratch/looked/PIECE when that is shut, and says so
    a command started FROM a shut folder ("run from this folder", START.md) keeps its arguments, puts what was given no whole path into scratch/out, and says so at the end
    `run SCRIPT` runs in the script's own folder, wherever it was started from"""
import atexit, functools, os, re, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
WORKED_IN = ('trials', 'examples', 'showing', 'archaeology', 'material')
ASKS_ONLY = ('help', '-h', 'doctor', 'calls', 'find', 'freeze', 'game', 'tidy', 'run')
STOOD = Path.cwd()          # where the caller stood, before anybody goes elsewhere


class Shut(PermissionError): pass


def _plain(p): return os.path.normcase(os.path.abspath(os.fspath(p)))


@functools.lru_cache(maxsize=None)
def _tree(d):
    while True:
        if os.path.isfile(os.path.join(d, 'START.md')) and os.path.isfile(os.path.join(d, 'kit', 'osrs.py')): return d
        up = os.path.dirname(d)
        if up == d: return None
        d = up


def tree(p):
    """The tree of the process this lies in, or None."""
    p = _plain(p); return _tree(os.path.dirname(p)) or (p if _tree(p) == p else None)


def shut(p, stood=None):
    """May nothing be written there by somebody who stands here?"""
    try: t = tree(p)
    except (TypeError, ValueError): return False          # a file's number
    if t is None: return False
    r = os.path.relpath(_plain(p), t).replace(os.sep, '/').split('/')
    if r == ['kit', 'osrskit', 'config.local.json']: return False          # this machine's own page, not in git: `osrs.py game` writes it
    if os.path.exists(os.path.join(t, 'VERSION')) or r[0] not in WORKED_IN: return True
    s = _plain(stood or STOOD); return not (s == t or s.startswith(t + os.sep))


def beside(folder, name):
    """Where a picture of a piece goes: beside the piece, or, when it is somebody else's, into scratch/looked."""
    d = Path(folder)
    if not shut(d / name): return d / name
    from . import config
    d = d.resolve(); to = config.path('scratch') / 'looked' / f'{d.parent.name}-{d.name}'; to.mkdir(parents=True, exist_ok=True); print(f'{d} is not yours to write in: {(to / name).as_posix()}', file=sys.stderr); return to / name


def guard():
    """From now on this process writes nothing where it is shut."""
    def watch(event, args):
        if event == 'open': p, mode, flags = args; to = p if (any(c in mode for c in 'wax+') if isinstance(mode, str) else bool((flags or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT))) else None
        elif event in ('os.mkdir', 'os.remove', 'os.rmdir', 'shutil.rmtree'): to = args[0]
        elif event == 'os.rename': to = args[1]
        else: return
        if isinstance(to, (str, bytes, os.PathLike)) and shut(os.fsdecode(to)):
            f = os.fsdecode(to); yours = not shut(f, tree(f)); raise Shut(f'{f}: ' + ('you do not stand in the tree this piece lies in. If it is yours, cd into that tree and call again; if not, copy it into a folder of your own' if yours else 'nothing is written into the folder the kit lies in, nor into a frozen copy. Work in a folder of your own: copy what you want to change there, or name a whole path of yours for what is drawn'))
    sys.addaudithook(watch)


def whole(args, here):
    """Arguments that name something that is there, made whole, so that they hold from another folder too; also in a list with commas, after --name=, before *4."""
    def one(s):
        m = re.fullmatch(r'(.+?)(\*\d+)?', s); p = Path(here) / m[1] if m else None
        try: return p.resolve().as_posix() + (m[2] or '') if m and not re.fullmatch(r'[-\d.]+', m[1]) and p.exists() else s
        except OSError: return s
    def arg(a):
        k, eq, v = a.partition('=') if a.startswith('--') else ('', '', a)
        return a if a.startswith('--') and not eq else k + eq + ','.join(map(one, v.split(',')))
    return [arg(a) for a in args]


def away(args):
    """Started from a shut folder: on in scratch/out, and what comes to lie there is named at the end."""
    if not args or args[0] in ASKS_ONLY or not shut(STOOD / 'x'): return args
    from . import config
    out = config.path('scratch') / 'out'; out.mkdir(exist_ok=True); args = whole(args, STOOD); began = time.time() - 1; os.chdir(out)
    for a in args[1:]:
        if re.search(r'[/\\]', a) and not Path(a).is_absolute() and not a.startswith('-') and Path(a).suffix: Path(a).parent.mkdir(parents=True, exist_ok=True)
    atexit.register(lambda: [print('written:', p.as_posix()) for p in sorted(out.rglob('*')) if p.is_file() and p.stat().st_mtime > began]); return args


def run(args):
    """A script of yours, in its own folder."""
    import runpy
    if not args or not Path(args[0]).is_file(): raise SystemExit(f'no script {args[0] if args else "named"}: osrs.py run SCRIPT.py [ARGS]')
    f = Path(args[0]).resolve(); more = args[1:] if f.parent == Path.cwd().resolve() else whole(args[1:], Path.cwd())
    sys.argv = [str(f), *more]; sys.path.insert(0, str(f.parent)); os.chdir(f.parent); runpy.run_path(str(f), run_name='__main__')
