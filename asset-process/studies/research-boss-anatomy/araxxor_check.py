"""Question 5: can the proven classic rebuild harness (research-creatures gate_npc / reencode_npc, and the Royal Titans
sheet chain in tools-titan-sheets, which goes through research-tone/tl.py) take Araxxor 13668?

Every tool is used UNCHANGED; their storage is redirected into THIS folder (work-araxxor/), as titan.py's setup does.
usage: araxxor_check.py inventory | merge | gate | controls | sheet      -> data/araxxor-*.json, work-araxxor/
"""
import sys, os, json, pathlib, collections, contextlib, io, runpy
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
B = HERE.parent
sys.path[:0] = [str(B / 'research-tone'), str(B / 'research-paint' / 'detail'), str(B / 'research-creatures'), str(B / 'research-npc')]
import numpy as np
import tl, cmesh, meshio
import rebuild_lib as L
W = HERE / 'work-araxxor'; (W / 'data').mkdir(parents=True, exist_ok=True)
tl.WORK = W; cmesh.DATA = W / 'data'; L.HERE = W; tl.RENDER = W
NPC = 13668
DATA = HERE / 'data'

def jdump(p, o): pathlib.Path(p).write_text(json.dumps(o, indent=1, default=lambda x: x.item() if hasattr(x, 'item') else str(x)), encoding='utf-8')

def names():
    out = {}
    for line in (B / 'research-authorship' / 'all-names.txt').read_text().splitlines():
        t = line.split()
        if len(t) >= 3: out.setdefault(t[0], {})[int(t[1])] = t[2]
    return out

def inventory():
    d = L.npc_def(NPC); seqs = L.sequences(NPC); nm = names()
    files, kv = tl.real_files(NPC)
    parts = [meshio.load(f) for f in files]
    models = L.census('models')
    sk = L.seq_frames(seqs['stand'])[2]
    on_base = sorted([dict(id=s['id'], name=nm.get('seq', {}).get(s['id'], '?'), frames=s.get('frames'), cycles=s.get('length'), kind=s.get('kind'))
                      for s in L.census('sequences').values() if s['skeleton'] == sk], key=lambda x: x['id'])
    by = json.loads((L.CENSUS / 'by-skeleton.json').read_text()).get(str(sk))
    skel = {k: (v if k != 'labels' else len(v)) for k, v in L.census('skeletons')[sk].items()}
    per_model = []
    for mid, p in zip(d['models'], parts):
        a = collections.Counter(p['alpha'])
        per_model.append(dict(model=mid, census=models.get(mid), vertices=len(p['vertices']), faces=len(p['faces']),
                              alpha_bytes=dict(sorted(a.items())), labels=sorted(set(p['vertex_skins'])),
                              label_counts=dict(sorted(collections.Counter(p['vertex_skins']).items())),
                              face_labels=dict(sorted(collections.Counter(p['face_skins']).items())),
                              flat=sum(1 for r in p['render_types'] if r & 1), priorities=dict(collections.Counter(p['priorities']))))
    # coincident positions between the two models (Model::combine merges them; a plain concatenation would not)
    pos0 = collections.Counter(parts[0]['vertices']); pos1 = set(parts[1]['vertices'])
    shared = sum(1 for v in pos0 if v in pos1)
    forms = [dict(id=i, name=x['name'], models=x['models'], combat=x.get('combat'), size=x.get('size')) for i, x in L.census('npcs').items()
             if 'araxxor' in str(x.get('name', '')).lower()]
    out = dict(npc=d, sequences_used=seqs, frame_base=sk, base=skel, base_shared_by=by, sequences_on_base=on_base, models=per_model,
               shared_positions_between_models=shared, araxxor_forms=forms, kv=kv)
    jdump(DATA / 'araxxor-inventory.json', out)
    print(json.dumps(dict(models=[(x['model'], x['vertices'], x['faces'], x['alpha_bytes']) for x in per_model], base=sk,
                          seqs=len(on_base), shared=shared, used=seqs), default=str))
    return out

def merged_mesh():
    files, kv = tl.real_files(NPC); parts = [meshio.load(f) for f in files]
    m = {k: [] for k in parts[0]}
    off = 0
    for p in parts:
        for k, v in p.items():
            if k == 'faces': m[k] += [(a + off, b + off, c + off) for a, b, c in v]
            else: m[k] += list(v)
        off += len(p['vertices'])
    return m, kv

def merge():
    """The adapter: ONE model holding both of Araxxor's models in order. Drawn against the real NPC, every row of every
    sequence the gate samples plus every frame of stand, walk, and each attack: pixel-identical?"""
    m, kv = merged_mesh()
    d = dict(tl.real_def(NPC), zbuffer=kv['zbuffer'] == '1')
    path = tl.write_variant('araxxor-one-model', m, d, 'merge')
    back, _ = tl.ours_mesh(path); assert back == m, 'round trip'
    seqs = L.sequences(NPC)
    res = {}
    cam = tl.camera(NPC)
    nm = names()['seq']
    allseq = {k: v for k, v in seqs.items()}
    inv = json.loads((DATA / 'araxxor-inventory.json').read_text())
    for s in inv['sequences_on_base']: allseq.setdefault(s['name'], s['id'])
    tot_px = 0; tot_diff = 0; cells = 0
    for name, sid in sorted(allseq.items(), key=lambda t: t[1]):
        nfr = int(L.seq_frames(sid)[0])
        rows = ['bind'] + [f'seq:{sid}:{i}' for i in range(nfr)]
        for yaw in (192, 704):
            real = L.entry_real(NPC, {}); ours = tl.entry(path, {})
            g, text = tl.draw([real, ours], rows, cam, yaw)
            for r in range(len(rows)):
                A, Bc = g[r][0], g[r][1]
                diff = int((A != Bc).any(2).sum()); px = int(tl.mask(A).sum())
                tot_diff += diff; tot_px += px; cells += 1
                res.setdefault(name, dict(id=sid, frames=nfr, differing=0, figure_px=0))
                res[name]['differing'] += diff; res[name]['figure_px'] += px
        print(name, sid, res[name], flush=True)
    out = dict(adapter='two models concatenated into one model file, faces and per-vertex data in order (meshio, native codec)',
               cells=cells, figure_pixels=tot_px, differing_pixels=tot_diff, per_sequence=res, definition=str(path))
    jdump(DATA / 'araxxor-merge.json', out)
    return out

def gate_one(ours, attack, tag, death):
    import gate_npc
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code, rows, R = gate_npc.gate(NPC, str(ours), 6, dict(attack=attack, death=death), None)
    (W / 'gates').mkdir(exist_ok=True); (W / 'gates' / f'{tag}-{attack}.txt').write_text(buf.getvalue())
    fails = [r for r in rows if r.get('level') in ('FAIL', 'BORDERLINE')] if isinstance(rows, list) and rows and isinstance(rows[0], dict) else None
    return dict(verdict=gate_npc.LEVELS[code], code=code, worst=[(r.get('name'), r.get('value'), r.get('level')) for r in (fails or [])][:12])

def reencode(outdir, *extra):
    argv = sys.argv
    sys.argv = ['reencode_npc.py', str(NPC), str(outdir)] + list(extra)
    try:
        with contextlib.redirect_stdout(io.StringIO()) as buf: runpy.run_path(str(B / 'research-creatures' / 'reencode_npc.py'), run_name='__main__')
    finally: sys.argv = argv
    return buf.getvalue().split('|')[0].strip()

def attacks():
    inv = json.loads((DATA / 'araxxor-inventory.json').read_text())
    return [s['id'] for s in inv['sequences_on_base'] if 'attack' in s['name']], inv

def gate():
    att, inv = attacks(); death = inv['sequences_used'].get('death')
    ceil = reencode(W / 'ceiling')
    one = json.loads((DATA / 'araxxor-merge.json').read_text())['definition']
    out = dict(attacks=att, death=death, ceiling_two_models={}, ceiling_one_model={})
    for a in att:
        out['ceiling_two_models'][a] = gate_one(ceil, a, 'ceiling2', death)
        out['ceiling_one_model'][a] = gate_one(one, a, 'ceiling1', death)
        print(a, out['ceiling_two_models'][a]['verdict'], out['ceiling_one_model'][a]['verdict'], flush=True)
    jdump(DATA / 'araxxor-gate.json', out)

def controls():
    att, inv = attacks(); death = inv['sequences_used'].get('death'); a0 = inv['sequences_used'].get('attack')
    # one leg's labels (the front-left leg, labels 170..175 by the part map) frozen to the body's most common label
    cases = {'jitter2-tones16': ['--jitter', '2', '--tones', '16', '--name', 'jt'],
             'jitter5-tones32-hue3': ['--jitter', '5', '--tones', '32', '--hueshift', '3', '--name', 'jth'],
             'one-leg-unlabelled': ['--unlabel', '170,171,172,173,174,175', '--name', 'leg']}
    out = {}
    for k, extra in cases.items():
        p = reencode(W / 'controls', *extra)
        out[k] = gate_one(p, a0, k, death); print(k, out[k]['verdict'], flush=True)
    jdump(DATA / 'araxxor-controls.json', out)

def sheet():
    """The titan sheet chain on Araxxor through the one-model adapter: tl.real_mesh returns the merged model."""
    m1, kv = merged_mesh()
    orig = tl.real_mesh
    tl.real_mesh = lambda n: (merged_mesh() if n == NPC else orig(n))
    import sheet_npc, sheet_boss
    out = W / 'sheet'; res = {}
    for name, fn in (('sheet_npc', lambda: sheet_npc.build(NPC, out)), ('sheet_boss', lambda: sheet_boss.build(NPC, out, old=out / f'sheet-{NPC}.json'))):
        try:
            with contextlib.redirect_stdout(io.StringIO()): fn()
            res[name] = 'ran'
        except SystemExit as e: res[name] = f'stopped: {e}'
        except Exception as e: res[name] = f'error: {type(e).__name__}: {e}'
        print(name, res[name], flush=True)
    res['files'] = sorted(str(p.relative_to(out)) for p in out.rglob('*') if p.is_file())[:60]
    jdump(DATA / 'araxxor-sheet.json', res)

EFFECT_LABELS = {4, 5, 255}      # acid pool disc, pale spiral, alpha-254 dome (by the part maps; data/parts/araxxor.txt)
def body_only(m):
    """The merged mesh with every face of the effect parts set undrawn (alpha 255: still a lighting vote, never drawn), so
    the sheet frames and paints the spider itself. Effect parts are separate shells, so the body's light is unchanged."""
    m = {k: list(v) for k, v in m.items()}
    lab = m['vertex_skins']
    for i, f in enumerate(m['faces']):
        if sum(lab[v] in EFFECT_LABELS for v in f) >= 2: m['alpha'][i] = 255
    return m

def sheetbody():
    """Adapter part 2: the sheet chain framed on the body (effects drawn on their own sheet)."""
    orig = tl.real_mesh
    def rm(n):
        if n != NPC: return orig(n)
        m, kv = merged_mesh(); return body_only(m), kv
    tl.real_mesh = rm
    import sheet_boss
    out = W / 'sheet-body'; res = {}
    try:
        with contextlib.redirect_stdout(io.StringIO()): sheet_boss.build(NPC, out)
        res['sheet_boss'] = 'ran'
    except Exception as e: res['sheet_boss'] = f'error: {type(e).__name__}: {e}'
    m, kv = merged_mesh(); bo = body_only(m)
    res['faces_hidden_from_sheet'] = sum(1 for a, b in zip(m['alpha'], bo['alpha']) if a != b)
    res['files'] = sorted(str(p.relative_to(out)) for p in out.rglob('*') if p.is_file())[:40]
    jdump(DATA / 'araxxor-sheet-body.json', res); print(res['sheet_boss'], res['faces_hidden_from_sheet'])

if __name__ == '__main__':
    dict(inventory=inventory, merge=merge, gate=gate, controls=controls, sheet=sheet, sheetbody=sheetbody)[sys.argv[1]]()
