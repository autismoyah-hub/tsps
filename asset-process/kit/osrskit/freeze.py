"""A fixed copy of the whole process for one maker or another machine: the method, chapters, examples and kit, and of the trials those the
chapters name (without their films, exports and drawings over 1.5 MB); no archive, no caches. `--light`: the copy to put into a repository others pull (300 MB, 18,000 files; the working repository
is 1.8 GB and 136,000): of the trials that START.md does not name itself also no drawing over 100 KB and no clip, with a README and a .gitignore. `--game`: the game's own files come along in game/ (190 MB), so that nothing is needed from an archive: only where the owner of the repository has said so. The copy carries VERSION (time and a hash of every file), so a result can be tied to the process that made it."""
import hashlib, re, shutil, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def named(root=ROOT):
    """The trials the chapters send a maker to: [folder or file, ...]. What passes stands there more often than in examples/."""
    text = ' '.join(p.read_text(encoding='utf8') for p in [root / 'START.md', root / 'METHOD.md', *sorted((root / 'craft').glob('*.md'))] if p.exists())
    return [q for n in sorted(set(re.findall(r'trials/[\w/.*-]*[\w*]', text))) for q in sorted(root.glob(n))]


def carried(root=ROOT):
    """Their files."""
    for q in named(root):
        for p in [q] if q.is_file() else q.rglob('*'):
            r = p.relative_to(q).parts
            if p.is_file() and not {'export', 'films', 'judge', 'rounds', '__pycache__'} & set(r[:-1]) and p.suffix not in ('.mp4', '.webm', '.pyc', '.npz') and (p == q or p.stat().st_size < 1.5e6): yield p          # a file a chapter names itself comes whatever its size


def files(root=ROOT):
    yield from sorted(set(carried(root)))
    for p in sorted(q for d in root.iterdir() if d.name not in ('archaeology', 'trials', 'material', 'showing', 'game', '.git', '.pytest_cache') for q in (d.rglob('*') if d.is_dir() else [d])):          # not into the trials: 99,000 files
        r = p.relative_to(root).parts
        if p.is_file() and not {'__pycache__', 'rounds'} & set(r) and p.name not in ('VERSION', 'config.local.json') and p.suffix != '.pyc': yield p


def light(root=ROOT):
    """The files a stranger needs who pulls this: all but the heavy evidence of trials that only the chapters name."""
    text = (root / 'START.md').read_text(encoding='utf8'); key = [q for n in set(re.findall(r'trials/[\w/.*-]*[\w*]', text)) for q in root.glob(n)]
    own = {q for k in key for q in ([k] if k.is_file() else k.rglob('*'))} | {q for q in named(root) if q.is_file()}          # a picture a chapter names itself comes too
    for p in files(root):
        r = p.relative_to(root).parts
        if r[0] == 'trials' and p not in own and ('clips' in r or p.suffix in ('.png', '.webp', '.jpg', '.gif') and p.stat().st_size > 1e5): continue
        yield p


README = r"""# Old School RuneScape style assets: how to make them

One method, a chapter for every kind of asset, worked examples, and one tool that draws your work in the game's own light beside Jagex's.
{RIGHTS}

You need 64-bit Windows, Python 3.11 or newer, about 2 GB of disk, and Node.js if you make fights. If you have just installed one of them, open a new PowerShell window: the old one does not find it. In PowerShell, in this folder (the first line says where the kit draws, for this window; without it that is a folder in your home, one for all copies):

    $env:OSRSKIT_SCRATCH = "$PWD/../osrs-scratch"
    python -m venv ../osrs-venv
    ../osrs-venv/Scripts/python.exe -m pip install -r kit/requirements.txt
    ../osrs-venv/Scripts/python.exe kit/osrs.py game C:/osrs/cache239
    ../osrs-venv/Scripts/python.exe kit/osrs.py doctor

{GAME} `doctor` says if anything is missing.

First try, in a folder of your own:

    mkdir C:/osrs/work
    ../osrs-venv/Scripts/python.exe kit/osrs.py study 11,2805 C:/osrs/work/study.png
    Copy-Item -Recurse examples/cairnback C:/osrs/work/cairnback
    ../osrs-venv/Scripts/python.exe kit/osrs.py build C:/osrs/work/cairnback
    ../osrs-venv/Scripts/python.exe kit/osrs.py board C:/osrs/work/cairnback --out C:/osrs/work/board.png

Then read START.md, or give it to an AI agent: "Read START.md here and follow it. Make ..."
"""

PRIVATE = ("**Private: it holds pictures and pieces of Jagex's own models for comparison. Never make this repository public.**", "`game` fetches the game's own files (190 MB) from the public archive.openrs2.org and gets them ready.")
WITH_GAME = ("**Beta.** Work on it goes on. It holds everything needed to run it, the files of Old School RuneScape (cache revision 239, in `game/`) and pictures and pieces of the game's models for comparison among them: those are Jagex's, not ours.", "`game` unpacks the game's own files (220 MB) from `game/` in this folder; nothing is fetched.")


def digest(root=ROOT):
    h = hashlib.sha256()
    for p in files(root):
        if p.suffix in ('.py', '.md', '.json', '.exe', '.txt'): h.update(p.relative_to(root).as_posix().encode()); h.update(p.read_bytes().replace(b'\r\n', b'\n'))
    return h.hexdigest()[:12]


def main(dest, here=False, lighter=False, game=False):
    """here: a copy for a maker on THIS machine: it takes config.local.json (where this machine keeps the cache, Python, ffmpeg) along."""
    dest = Path(dest).resolve()
    if dest.exists() and any(dest.iterdir()): raise SystemExit(f'{dest} is not empty: choose a new folder')
    n = 0
    if game:          # first: once kit/ stands there it is a tree, and home.guard lets nobody write into it
        from . import config, gamefiles; n += gamefiles.carry(config.path('cache239'), dest / 'game')
    for p in light() if lighter else files(): q = dest / p.relative_to(ROOT); q.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, q); n += p.stat().st_size
    c = ROOT / 'kit/osrskit/config.local.json'
    if here and c.exists(): shutil.copy2(c, dest / 'kit/osrskit' / c.name)
    if lighter:
        for name, text in (('README.md', README.replace('{RIGHTS}', (WITH_GAME if game else PRIVATE)[0]).replace('{GAME}', (WITH_GAME if game else PRIVATE)[1])), ('.gitignore', '__pycache__/\n*.pyc\nkit/osrskit/config.local.json\n'), ('.gitattributes', '* -text\n')): (dest / name).write_text(text, encoding='utf8', newline='\n')
    v = f'{time.strftime("%Y-%m-%d %H:%M")} {digest()}'; (dest / 'VERSION').write_text(v + '\n', encoding='utf8')
    print(f'{dest}: version {v}, {n / 1e6:.1f} MB. Start at START.md'); return dest
