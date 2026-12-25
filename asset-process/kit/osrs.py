"""The one command. python osrs.py <command> ... ; python osrs.py help
Any Python 3.11+ may start it: if that one lacks NumPy, SciPy or Pillow, the kit runs itself again with one from the config that has them."""
import json
import os
import subprocess
import sys
from pathlib import Path
sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def lacks():
    from importlib.util import find_spec
    return [n for n in ('numpy', 'scipy', 'PIL') if find_spec(n) is None]


if __name__ == '__main__':
    if lacks():
        t = json.loads((HERE / 'osrskit/config.default.json').read_text(encoding='utf8')); f = HERE / 'osrskit/config.local.json'
        local = json.loads(f.read_text(encoding='utf-8-sig')).get('python', []) if f.exists() else []
        for c in [os.environ.get('OSRSKIT_PYTHON', ''), *([local] if isinstance(local, str) else local), *t['python']]:
            p = Path(os.path.expandvars(os.path.expanduser(c)))
            if c and p.is_file() and p.resolve() != Path(sys.executable).resolve() and not os.environ.get('_OSRSKIT_AGAIN'):
                if subprocess.run([str(p), '-c', 'import numpy, scipy, PIL'], capture_output=True).returncode == 0:
                    raise SystemExit(subprocess.run([str(p), str(Path(__file__).resolve()), *sys.argv[1:]], env=dict(os.environ, _OSRSKIT_AGAIN='1')).returncode)
        raise SystemExit(f'This Python ({sys.executable}) lacks {", ".join(lacks())} and no other one in the config has them.\n'
                         f'Install them:  "{sys.executable}" -m pip install -r "{HERE / "requirements.txt"}"\nor name a Python that has them in {f} as {{"python": "path"}}.')
    from osrskit import home
    from osrskit.cli import main
    home.guard()
    try: main(home.away(sys.argv[1:]))
    except home.Shut as e: raise SystemExit(f'NOT WRITTEN  {e}')
