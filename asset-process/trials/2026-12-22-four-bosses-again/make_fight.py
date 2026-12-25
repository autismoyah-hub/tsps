"""BOSS/export/fight.json from BOSS/fight.json (the fight in names, as it was played since 22 December 2026) with the numbers of the exported pieces and the ground of the pen.  python make_fight.py BOSSFOLDER [turns], after the exports"""
import json, sys
from pathlib import Path
from osrskit import encounter as E
here = Path(__file__).resolve().parent; sys.path.insert(0, str(here / 'pen')); import pen
D = Path(sys.argv[1]).resolve(); P = {f.parent.name: json.loads(f.read_text(encoding='utf8')) for f in (D / 'export').glob('*/made_from.json')}; b = P['boss']; fx = P.get('effects', {})
f = json.loads((D / 'fight.json').read_text(encoding='utf8')); used = {r.get('clip') for a in f['attacks'].values() for r in a['timeline']} | {'idle', 'walk', 'death', f['boss'].get('block')}
f = E.here(f, b['npc'], b['size'], {n: [c['seq'], c['cycles']] for n, c in b['clips'].items() if n in used}, {n: fx.get('turned', {}).get(n, i) for n, i in fx.get('graphics', {}).items()}, {**pen.place(b['size'], D), **({'turns': True} if 'turns' in sys.argv else {})})
(D / 'export/fight.json').write_text(json.dumps(f, indent=1), encoding='utf8', newline='\n'); print(f['name'], len(f['place']['stands']), 'places,', len(f['place']['floor']), 'tiles of floor')
