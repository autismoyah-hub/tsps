"""what every world of Holdfast needs: finished pieces (with clips, effects, items) through the kit's export into one Out"""
import sys, json, shutil, contextlib, io
from pathlib import Path
sys.path[:0] = ['E:/unified-scratch/area/shared']
from bigserver import Out
from osrskit import export as X
TH = Path('D:/work/_area/holdfast/things')
class World(Out):
    """Out, and finished pieces: s.piece(folder, name, object=|npc=|item=|spot=) -> what the kit's export made of it"""
    def __init__(s, dest, free=None, **k):
        s.free = free; super().__init__(dest, **k); s.items, s.made, s.sampled = [], {}, []
    obj = property(lambda s: s._o, lambda s, v: setattr(s, '_o', next((i for i in s.free if i >= v), 99999) if s.free else v))
    def piece(s, folder, n, ops=None, fields=None, **ids):
        d = s.dest / 'pieces' / n; q = dict(npc=s.npc, object=s.obj, model=s.mid, seq=s.sid); q.update(ids)
        with contextlib.redirect_stdout(io.StringIO()) as say: bad = X.main(str(folder), d, q, name=n, ops=ops)
        if bad: print(n, bad, say.getvalue()[-900:])
        T = d / 'tsps'
        if (T / 'server/data').exists(): shutil.copytree(T / 'server/data', s.S / 'data', dirs_exist_ok=True)
        if (T / 'server/plugins/world/UnifiedAssets.plugin.js').exists(): shutil.copy(T / 'server/plugins/world/UnifiedAssets.plugin.js', s.dest / 'UnifiedAssets.plugin.js')
        f = T / 'merge/custom-definitions.json'; A = json.loads(f.read_text(encoding='utf8'))['assets'] if f.exists() else []; [a.update(name=f'hf_{a["name"].lower()}') for a in A]; s.assets += A; s.sid = max([s.sid] + [a['id'] + 1 for a in A if a['kind'] == 'animation']); s.mid = max([s.mid] + [a['id'] + 1 for a in A if a['kind'] == 'model'])
        f = T / 'merge/custom-items.json'; I = json.loads(f.read_text(encoding='utf8')) if f.exists() else []; s.items += I; s.mid = max([s.mid] + [int(m) + 1 for r in I for m in r.get('models', {})])
        M = json.loads((d / 'made_from.json').read_text(encoding='utf8')); M['definitions'] = []
        for u in (T / 'server/plugins/world/data/unified').glob('*.json') if (T / 'server/plugins/world/data/unified').exists() else []:
            u = json.loads(u.read_text(encoding='utf8')); s.sampled += u.get('sampled') or []; s.sid = max([s.sid] + [r[0]['id'] + 1 for r in u.get('sampled') or []]); [r['fields'].update(fields or {}) for r in u['definitions'] if fields]; s.defs += u['definitions']; M['definitions'] += u['definitions']
        s.obj = max([s.obj] + [r['id'] + 1 for r in M['definitions'] if r['kind'] == 'loc']) if M['definitions'] else s.obj; s.npc = max([s.npc] + [r['id'] + 1 for r in M['definitions'] if r['kind'] == 'npc'])
        s.made[n] = M; M['seqs'] = {a['name']: a['id'] for a in A if a['kind'] == 'animation'}; return M
    def finish(s, plan, name):
        s.write(plan, name); f = s.S / 'plugins/world/data/unified' / f'{name}.json'; d = json.loads(f.read_text(encoding='utf8')); d['sampled'] = s.sampled; f.write_text(json.dumps(d), encoding='utf8'); (s.dest / 'merge/custom-items.json').write_text(json.dumps(s.items), encoding='utf8')
def basics(O, item=50960, spot=62100):
    """the lights, the effects, the grass, the lamps"""
    N = dict(light={}); i = item
    for q in sorted((TH / 'light/items').iterdir()): O.piece(q, 'light-' + q.name, item=i); N['light'][q.name] = i; i += 1
    for r in O.items: r['objType']['examine'] = 'It is not much. Keep it out of the wind.'
    g = O.piece(TH / 'gust', 'gust', spot=spot); N['fx'] = g['graphics']
    t = O.piece(TH / 'tuft', 'tuft', fields=dict(name='null')); N['grass'] = t['definitions'][0]['id']; N['bend'] = next(v for k, v in t['seqs'].items() if k.endswith('lie'))
    t = O.piece(TH / 'sward', 'sward', fields=dict(name='null')); N['sward'] = t['definitions'][0]['id']; N['sway'] = next(v for k, v in t['seqs'].items() if k.endswith('lie')); N['stand'] = next(v for k, v in t['seqs'].items() if k.endswith('stand'))
    N['lamp'] = O.piece(TH / 'lamp', 'lamp', ops=['Take-light'], fields=dict(name='Lamp'))['definitions'][0]['id']; N['lampOut'] = O.piece(TH / 'lamp-out', 'lamp-out', ops=['Light'], fields=dict(name='Lamp'))['definitions'][0]['id']
    N.update(foothold=0, hood=0, stagger=-1); return N, i
