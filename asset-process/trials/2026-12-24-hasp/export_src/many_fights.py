"""python export_src/many_fights.py: the fight from sixteen places of arrival, right and wrong, by the plugin (kit/extra/record_fight.cjs): which attacks hurt, and when the doors throw him off"""
import json, sys, tempfile, pathlib, subprocess
from collections import Counter
top = pathlib.Path(__file__).resolve().parent.parent; sys.path.append(str(top.parents[1] / 'kit')); import osrskit
f = json.loads((top / 'export/fight.json').read_text(encoding='utf8')); F = f['place']['floor']; js = pathlib.Path(osrskit.__file__).resolve().parents[1] / 'extra/record_fight.cjs'
for how in ('right', 'wrong'):
    seen, hurt, opened, n = Counter(), Counter(), [], 0
    for k in range(16):
        g = json.loads(json.dumps(f)); g['place']['arrive'] = F[(k * 37 + 5) % len(F)]
        with tempfile.TemporaryDirectory() as t: p = pathlib.Path(t) / 'f.json'; p.write_text(json.dumps(g)); R = json.loads(subprocess.run(['node', str(js), str(p), how], capture_output=True, text=True, encoding='utf8').stdout)['rows']
        now = None; n += 1
        for r in R:
            if r['do'] == 'attack': now = r['name']; seen[now] += 1; got = False
            if r['do'] == 'hit' and r['who'] == 'p' and r['damage'] and now and not got: hurt[now] += 1; got = True
        b = [r['c'] for r in R if r['do'] == 'form' and r['npc'] == f['boss']['forms'][1]['npc']]; opened.append(b[0] / 50 if b else None)
    print(f"{how}: {n} fights, {sum(seen.values())} attacks {dict(seen)}; hurt by {dict(hurt) or 'none'}; through after {min(q for q in opened if q):.0f} to {max(q for q in opened if q):.0f} s")
