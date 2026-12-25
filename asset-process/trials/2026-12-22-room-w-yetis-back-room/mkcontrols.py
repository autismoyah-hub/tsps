"""The control of craft/blind.md: a REAL mountain room in the place of ours. It takes our room's name, so that the seed draws
the same three others and puts it in the same place on the sheet."""
import json
from pathlib import Path
from osrskit import lineup
name = json.loads(Path('ensemble.json').read_text())['name']
for key, at in (('rellekka', (2633, 3659, 0)), ('burthorpe', (2907, 3530, 0)), ('burthorpe2', (2920, 3560, 0))):
    d = lineup.field(lineup.moved(*at)); d['name'] = name
    f = Path('controls') / key; f.mkdir(exist_ok=True); (f / 'ensemble.json').write_text(json.dumps(d))
    print(key, d['room'], len(d['pieces']))
