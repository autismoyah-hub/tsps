"""python export_src/many_fights.py: the fight from sixteen places of arrival, right and wrong, by the plugin (kit/extra/record_fight.cjs): which attacks hurt, and when the oven is opened"""
import json, re, sys, tempfile, pathlib, subprocess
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
        a = [r['c'] for r in R if r['do'] == 'say' and r.get('text') == re.sub('<[^>]*>', '', f['half']['hand']['tell'])]; b = [r['c'] for r in R if r['do'] == 'form' and r['npc'] == f['boss']['forms'][1]['npc']]; opened.append((b[0] - a[0]) / 50 if a and b else None)
    print(f"{how}: {n} fights, {sum(seen.values())} attacks {dict(seen)}; hurt by {dict(hurt) or 'none'}; from 'the dough closes' to baked {min(opened):.0f} to {max(opened):.0f} s")
