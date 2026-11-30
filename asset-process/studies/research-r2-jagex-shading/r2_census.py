"""r2_census.py: Part A.4 -- which revision-239 models from the 2022-2025 era (model id >= 43000: Nex, Jan 2022, is
43209; plus Yama's re-used ids 10468/10338/10340) carry textured faces, which texture ids, on what share of faces,
with what alpha, and who uses them (NPC / item / object names from the private reference archive).
P r2_census.py -> data/census.json + printed summary.   (Read-only; private.)"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2lib as R
OC = R.OC
ARCH = Path(_AP.fix(r'<REFERENCE_ARCHIVE>'))

def owners():
    own = defaultdict(list)
    for kind in ('npcs', 'items', 'objects'):
        for p in (ARCH / kind).rglob('*.json'):
            try:
                j = json.loads(p.read_text(encoding='utf-8'))
            except Exception:
                continue
            ids = list(j.get('model_ids') or [])
            for w in (j.get('wear_models') or []):
                if isinstance(w, list): ids += w
                elif isinstance(w, int): ids.append(w)
            if j.get('inventory_model') is not None: ids.append(j['inventory_model'])
            for i in ids:
                if isinstance(i, int) and i >= 0:
                    own[i].append(f"{kind[:-1]} {j.get('id')} {j.get('name')}")
    return own

def main():
    n = (Path(R.CACHE) / 'main_file_cache.idx7').stat().st_size // 6
    ids = list(range(43000, n)) + [10468, 10338, 10340]
    rows = []; bad = 0
    for mid in ids:
        try:
            m = OC.decode_model(OC.unpack(OC.group(7, mid)))
        except Exception:
            bad += 1; continue
        tex = np.array(m['face_textures']); nf = len(tex)
        if nf == 0: continue
        t = tex >= 0
        al = np.array(m['alpha'] or [0] * nf)
        rows.append(dict(id=mid, faces=nf, textured=int(t.sum()), tex_ids=dict(Counter(int(x) for x in tex[t])),
                         alpha_on_textured=int((al[t] > 0).sum()), alpha_faces=int((al > 0).sum())))
    own = owners()
    tx = [r for r in rows if r['textured']]
    for r in tx:
        r['owners'] = sorted(set(own.get(r['id'], [])))[:6]
    by_tex = Counter(); faces_by_tex = Counter()
    for r in tx:
        for k, v in r['tex_ids'].items():
            by_tex[k] += 1; faces_by_tex[k] += v
    share = [r['textured'] / r['faces'] for r in tx]
    summ = dict(models_scanned=len(rows), undecodable=bad, textured_models=len(tx),
                textured_share_of_models=len(tx) / max(len(rows), 1),
                faces_total=int(sum(r['faces'] for r in rows)), faces_textured=int(sum(r['textured'] for r in rows)),
                textured_face_share_inside_textured_models=dict(p10=float(np.percentile(share, 10)), p50=float(np.median(share)), p90=float(np.percentile(share, 90))) if share else None,
                textures_by_models=by_tex.most_common(30), textures_by_faces=faces_by_tex.most_common(30),
                textured_with_alpha=sum(1 for r in tx if r['alpha_on_textured']))
    (R.DATA / 'census.json').write_text(json.dumps(dict(summary=summ, textured=tx), indent=1))
    print(json.dumps(summ, indent=1))
    # owners of the most-textured models that have a named owner
    named = [r for r in tx if r['owners']]
    named.sort(key=lambda r: -r['textured'])
    for r in named[:60]:
        print(r['id'], r['textured'], '/', r['faces'], r['tex_ids'], 'alpha', r['alpha_on_textured'], '|', '; '.join(r['owners'][:3]))

if __name__ == '__main__':
    main()
