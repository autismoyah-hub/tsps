"""pack_cache.py: one private revision-239 cache copy holding our classic-rig builds (+ the W3-A pilot when present) with
their own stand / walk sequences and frame bases, so the client's own NPC path draws them exactly as judged.
Uses research-effects2/fxpack.py (read-only): every id checked FREE in the source cache, everything read back byte for
byte.  usage: pack_cache.py NAME [pilot]      -> work/cache-NAME/, work/cache-NAME.manifest.json, data/npc-ids.json"""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import w3lib as W
B = W.B
name = sys.argv[1]
withpilot = 'pilot' in sys.argv[2:]
CLASSIC = {   # key: (submission folder, submission json)
    'kragox': ('boss-kragox', 'submission.json'), 'vaelgor3': ('w1-proof-vaelgor-v3', 'submission-final.json'),
    'vaelgor2': ('val-v6-vaelgor-v2', 'submission-final.json'), 'vaelgor1': ('boss-vaelgor', 'submission-stage4.json'),
    'kaelith1': ('boss-eclipse-archon-b', 'submission.json'), 'kaelith2': ('boss-eclipse-archon-b-v2', 'submission.json'),
    'archonA': ('boss-eclipse-archon-a', 'submission.json'),
}
if withpilot:      # the Fortis cache only needs the two classic builds it shows
    CLASSIC = {k: CLASSIC[k] for k in ('kragox', 'vaelgor3')}
man = dict(models={}, npcs={}, sequences={}, bases={})
ids = {}
mid, nid = 64100, 17100
for k, (folder, sub) in CLASSIC.items():
    d = json.loads((B / folder / sub).read_text())
    o = W.OURS[k]
    man['models'][str(mid)] = str(o['bin'])
    for sid, rel in d['sequences'].items():
        if int(sid) in (d.get('stand'), d.get('walk')):
            man['sequences'][sid] = str(B / folder / rel)
    for bid, rel in d.get('bases', {}).items():
        man['bases'][bid] = str(B / folder / rel)
    man['npcs'][str(nid)] = dict(name=d['name'], models=[mid], size=d['size'], scale=list(o['scale']),
                                 ambient=o['amb'], contrast=o['con'], zbuffer=True, recolor=[],
                                 stand=d['stand'], walk=d.get('walk', d['stand']))
    ids[k] = dict(npc=nid, model=mid, stand=d['stand'], cache=str(HERE / f'work/cache-{name}'))
    mid += 1; nid += 1
for k in (() if withpilot else ('hound3', 'watcher4', 'watcher1')):
    o = W.OURS[k]
    man['models'][str(mid)] = str(o['bin'])
    man['npcs'][str(nid)] = dict(name=o['label'], models=[mid], size=o['size'], scale=list(o['scale']), ambient=o['amb'],
                                 contrast=o['con'], zbuffer=True, recolor=[], stand=o['stand'][2], walk=o['stand'][2])
    ids[k] = dict(npc=nid, model=mid, stand=o['stand'][2], cache=str(HERE / f'work/cache-{name}'))
    mid += 1; nid += 1
if withpilot:
    pj = json.loads((HERE / 'pilot/npcs.json').read_text())
    # Kaelith v5 (weighted rig, own packer) enters as its stand-frame-0 pose, written as a static model (w3lib.static_def)
    W.static_def('kaelith5')
    pj['npcs'].append(dict(key='kaelith5_static', name='Kaelith v5 (stand pose, static)', bin=str(W.WORK / 'static/kaelith5/stand.bin'),
                           size=3, scale=[212, 212], ambient=0, contrast=0, stand=-1))
    for p in pj['npcs']:
        man['models'][str(mid)] = str(HERE / 'pilot' / p['bin'])
        nd = dict(name=p['name'], models=[mid], size=p['size'], scale=p['scale'], ambient=p['ambient'],
                  contrast=p['contrast'], zbuffer=True, recolor=[])
        if p.get('stand', -1) >= 0: nd.update(stand=p['stand'], walk=p['stand'])     # no sequence: drawn in its bind pose
        man['npcs'][str(nid)] = nd
        ids[p['key']] = dict(npc=nid, model=mid, stand=p.get('stand', -1), cache=str(HERE / f'work/cache-{name}'))
        mid += 1; nid += 1
mf = HERE / f'work/cache-{name}.manifest.json'
mf.write_text(json.dumps(man, indent=1))
out = HERE / f'work/cache-{name}'
if not out.exists():
    r = subprocess.run([W.PY, '-I', '-B', str(B / 'research-effects2/fxpack.py'), W.CACHE, str(out), str(mf)],
                       capture_output=True, text=True)
    (HERE / f'work/cache-{name}.pack.log').write_text(r.stdout + r.stderr)
    if r.returncode: raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
idf = HERE / 'data/npc-ids.json'
allids = json.loads(idf.read_text()) if idf.exists() else {}
allids[name] = ids
W.jdump(idf, allids)
print(json.dumps(ids, indent=1))
