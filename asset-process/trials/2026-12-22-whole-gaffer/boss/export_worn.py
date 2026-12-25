"""The boss below half health for the server: its own model and npc row (50201), under file names of its own, and NO clips of its own:
it plays the ones boss/ installs.  python osrs.py run export_worn.py DEST"""
import json, shutil, sys
from pathlib import Path
from osrskit import export

here = Path(__file__).resolve().parent; dest = Path(sys.argv[1])
export.main(str(here / 'low'), str(dest), dict(npc=50201, model=1005001, seq=50200), name='the_gaffer_worn')
p = dest / 'tsps/merge/custom-definitions.json'; d = json.loads(p.read_text(encoding='utf8'))
for a in d['assets']:
    if a['kind'] == 'animation': shutil.rmtree(dest / 'tsps/server/data/assets' / a['file'], ignore_errors=True)
d['assets'] = [a for a in d['assets'] if a['kind'] != 'animation']
p.write_text(json.dumps(d, indent=1), encoding='utf8')
print('worn form: assets', [(a['kind'], a['id'], a['name']) for a in d['assets']])
