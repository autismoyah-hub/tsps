"""A painting to build from (craft/painting.md). Needs a picture tool; this script knows one, OpenAI's `codex` on the command line, signed in; with another tool paste the text it prints.

    python paint.py thing    WORDS.txt OUT.png -i GUIDE.png          a thing, a weapon, a helm, a house, a person, in one view
    python paint.py creature WORDS.txt OUT.png -i GUIDE.png          a creature from four sides in one row
    python paint.py again    WORDS.txt OUT.png -i GUIDE.png -i VIEW.png       one view of that sheet, cut out and enlarged, painted once more, sharp: this is what a maker builds from
    python paint.py open     WORDS.txt OUT.png -i DESIGN.png         the same creature in an open stance, nothing touching (only for a sculpt)
    --words      print the whole text and make nothing

GUIDE.png: a sheet of four to seven real pieces of the game, plain ones of the kind (`osrs.py sheet make ID OUT.png` draws a creature; `study` anything). It goes to the picture tool's service: ask whoever owns the work first.
Texts: kit/extra/paint/*.txt. Forty seconds to four minutes a picture, one at a time."""
import os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
a = sys.argv[1:]
if len(a) < 2 or a[0] in ('-h', 'help'): raise SystemExit(__doc__)
pics = [str(Path(a[i + 1]).resolve()) for i, x in enumerate(a[:-1]) if x == '-i']; kind, words, *rest = [x for i, x in enumerate(a) if x not in ('-i', '--words') and (i == 0 or a[i - 1] != '-i')]
text = (Path(__file__).parent / 'paint' / f'{kind}.txt').read_text(encoding='utf8').rstrip() + ' ' + Path(words).read_text(encoding='utf8').strip() + '\n'
if '--words' in a: print(text); raise SystemExit
if not rest: raise SystemExit('where to? paint.py KIND WORDS.txt OUT.png')
tool = shutil.which('codex.cmd') or shutil.which('codex')
if not tool: raise SystemExit('no `codex` here. Give this text and the pictures to the picture tool you have:\n\n' + text)
t = time.time(); d = tempfile.mkdtemp(prefix='paint'); r = subprocess.run([tool, 'exec', '--skip-git-repo-check', '-s', 'workspace-write', '-C', d, *[y for p in pics for y in ('-i', p)], '-'], input=text.encode(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=d, timeout=900)
new = [p for p in (Path(os.environ.get('CODEX_HOME', Path.home() / '.codex')) / 'generated_images').rglob('*.png') if p.stat().st_mtime > t]
if not new: raise SystemExit('no picture came. The tool said:\n' + r.stdout.decode('utf8', 'replace')[-1500:])
Path(rest[0]).parent.mkdir(parents=True, exist_ok=True); shutil.copy(max(new, key=lambda p: p.stat().st_mtime), rest[0]); print(f'{rest[0]}  {time.time() - t:.0f} s')
