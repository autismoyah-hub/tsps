"""python many_fights.py : the fight played many times by the plugin itself (kit/extra/record_fight.cjs), awake from the start, the visitor beginning at sixteen places of the floor. right: answers 2 and 3 ticks after the sign and must be hurt by nothing; wrong: stands still and does not pray."""
import json, os, pathlib, subprocess, tempfile, collections, random
top = pathlib.Path(__file__).resolve().parent.parent; kit = pathlib.Path(os.environ.get('KIT', top/'U/kit')); src = (kit/'extra/record_fight.cjs').read_text(encoding='utf8'); f = json.loads((top/'export/fight.json').read_text(encoding='utf8')); f.pop('asleep'); f['when'] = {}
for a in [*f['attacks'].values(), f['half'], f['death']]: a['timeline'] = [r for r in a['timeline'] if r['do'] != 'scene']
sx, sy = f['place']['spawn']; F = [q for q in f['place']['floor'] if not (sx <= q[0] < sx+5 and sy <= q[1] < sy+5)]; pick = random.Random(5).sample(F, 16)
with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t); (t/'Encounter.plugin.js').write_text((kit/'extra/Encounter.plugin.js').read_text(encoding='utf8'), encoding='utf8')
    for how, react in (('right',2),('right',3),('wrong',2)):
        (t/'rec.cjs').write_text(src.replace('REACT = 2', f'REACT = {react}'), encoding='utf8'); hurt, seen = collections.Counter(), collections.Counter()
        for q in pick:
            (t/'x.json').write_text(json.dumps(dict(f, place=dict(f['place'], arrive=q)))); p = subprocess.run(['node', str(t/'rec.cjs'), str(t/'x.json'), how], capture_output=True, text=True, encoding='utf8'); assert not p.returncode, p.stderr[-500:]; now = None
            for r in json.loads(p.stdout)['rows']:
                if r['do'] == 'attack': now = r['name']; seen[now] += 1
                elif r['do'] == 'hit' and r['who'] == 'p' and r['damage'] > 0: hurt[now] += 1
        print(f'{how}, {react} ticks after the sign: {len(pick)} fights, {sum(seen.values())} attacks {dict(seen)}; hurt by {dict(hurt) or "none"}')
