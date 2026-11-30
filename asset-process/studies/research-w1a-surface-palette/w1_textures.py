"""w1_textures.py: Part 3 (D0.3) census of real texture, transparency and priority use in revision-239 models.
Venv Python. Read-only on the cache. -> data/textures.json, data/texture-defs.json, work/tex/*.png
usage: python -I -B w1_textures.py census [MIN_MODEL_ID]     (default 35000, ~2018 onwards)
       python -I -B w1_textures.py defs                       (texture definitions + tile images)

Per model with any textured or translucent face:
  faces, textured faces, texture id counts, translucent faces (0 < alpha < 254) and their alpha values,
  alpha on textured faces, priorities on textured / translucent / plain faces,
  FRAMING: share of the edges of textured faces that border an UNTEXTURED opaque face (how much a texture patch is
           framed by bare HSL) and the mean painted L of those framing faces;
  COVERAGE: textured share of the model's drawn area (whole solid wrapped in one tile vs an inset patch);
  EMISSIVE: translucent faces with L >= 90 (white-hot cores) vs translucent shells.
Owners from the private reference archive (<REFERENCE_ARCHIVE>), best effort.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, struct, sys, time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import w1lib as W
OC = W.OC
ARCH = Path(_AP.fix(r'<REFERENCE_ARCHIVE>'))
TEX = W.WORK / 'tex'; TEX.mkdir(exist_ok=True)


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
    # items.jsonl (complete): worn + inventory models
    for d in W.I.items().values():
        if not W.I.plain(d):
            continue
        for g in (0, 1):
            for i in d['wear_models'][g]:
                if i >= 0: own[i].append(f"item {d['id']} {d['name']}")
        if d.get('model', -1) >= 0:
            own[d['model']].append(f"item-inv {d['id']} {d['name']}")
    return own


def model_record(mid, m):
    F = np.array(m['faces'], int); n = len(F)
    tex = np.array(m['face_textures'], int)
    al = np.array(m['alpha'] or [0] * n, int)
    pr = np.array(m['priorities'] or [0] * n, int)
    col = np.array(m['colors'], int)
    textured = tex >= 0
    transl = (al > 0) & (al < 254)
    if not textured.any() and not transl.any():
        return None
    V = np.array(m['vertices'], float)
    a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    drawn = (al < 254) & (col < 65534)
    A = a[drawn].sum() or 1
    rec = dict(id=mid, faces=n, textured=int(textured.sum()), translucent=int(transl.sum()),
               tex_ids={str(k): int(v) for k, v in Counter(tex[textured].tolist()).items()},
               alpha_values={str(k): int(v) for k, v in Counter(al[transl].tolist()).items()},
               alpha_on_textured=int((textured & transl).sum()),
               textured_area=float(a[textured & drawn].sum() / A), translucent_area=float(a[transl & drawn].sum() / A),
               prio_textured=sorted(set(pr[textured].tolist())), prio_transl=sorted(set(pr[transl].tolist())),
               prio_plain=sorted(set(pr[~textured & ~transl].tolist())))
    L = col & 127
    rec['transl_L_median'] = float(np.median(L[transl & ~textured])) if (transl & ~textured).any() else None
    rec['transl_hot_share'] = float(((L >= 90) & transl & ~textured).sum() / max((transl & ~textured).sum(), 1))
    # framing by bare HSL
    if textured.any():
        key = {}
        pid = np.array([key.setdefault(tuple(p), len(key)) for p in m['vertices']])
        ed = defaultdict(list)
        for i, f in enumerate(F):
            for u, v in ((0, 1), (1, 2), (2, 0)):
                p, q = pid[f[u]], pid[f[v]]
                ed[(min(p, q), max(p, q))].append(i)
        tot = fr = 0; frL = []
        for fs in ed.values():
            ts = [i for i in fs if textured[i]]
            if not ts:
                continue
            tot += 1
            ps = [i for i in fs if not textured[i] and not transl[i]]
            if ps:
                fr += 1; frL += [int(L[i]) for i in ps]
        rec['tex_edges'] = tot
        rec['tex_framed_share'] = fr / max(tot, 1)
        rec['frame_L_median'] = float(np.median(frL)) if frL else None
    return rec


def census(min_id=35000):
    n = (Path(W.CACHE) / 'main_file_cache.idx7').stat().st_size // 6
    own = owners()
    rows, bad, scanned = [], 0, 0
    t = time.time()
    for mid in range(min_id, n):
        try:
            raw = OC.group(7, mid)
            if not raw:
                continue
            m = OC.decode_model(OC.unpack(raw))
        except Exception:
            bad += 1; continue
        scanned += 1
        r = model_record(mid, m)
        if r:
            r['owners'] = own.get(mid, [])[:6]
            rows.append(r)
        if scanned % 2000 == 0:
            print(scanned, len(rows), f'{time.time() - t:.0f}s', flush=True)
    W.jdump(W.DATA / 'textures.json', dict(min_id=min_id, max_id=n - 1, scanned=scanned, undecodable=bad, rows=rows))
    print('done', scanned, len(rows), bad)


def tex_defs():
    sys.path.insert(0, str(W.B / 'research-animation'))
    import animlib
    cache = animlib.Cache(OC.CACHE)
    defs = cache.files(9, 0)
    out = {}
    for tid, b in sorted(defs.items()):
        sprite, avg, opaque, direction, speed = struct.unpack('>HHBBB', bytes(b)[:7])
        raw = cache.file(8, sprite, 0)
        count = int.from_bytes(raw[-2:], 'big')
        meta = len(raw) - 7 - count * 8
        w, h, npal = struct.unpack_from('>HHB', raw, meta)
        x, y, sw, sh = (struct.unpack_from('>H', raw, meta + 5 + i * 2 * count)[0] for i in range(4))
        pal = np.vstack(([0, 0, 0], np.frombuffer(raw[meta - 3 * npal:meta], np.uint8).reshape(npal, 3))).astype(np.uint8)
        idx = np.frombuffer(raw[1:1 + sw * sh], np.uint8)
        idx = idx.reshape(sw, sh).T if raw[0] & 1 else idx.reshape(sh, sw)
        cv = Image.new('RGB', (w, h)); cv.paste(Image.fromarray(pal[idx]), (x, y))
        cv.save(TEX / f'tex-{tid}.png')
        arr = np.asarray(cv).astype(float)
        out[tid] = dict(sprite=sprite, avg_hsl=avg, opaque=opaque, direction=direction, speed=speed, w=w, h=h,
                        mean_rgb=[float(v) for v in arr.reshape(-1, 3).mean(0)],
                        lstar_std=float(W.lstar(arr).std()), transparent_px=float((idx == 0).mean()))
    W.jdump(W.DATA / 'texture-defs.json', out)
    print(len(out), 'texture defs;', sum(1 for d in out.values() if d['speed']), 'animated')


if __name__ == '__main__':
    if sys.argv[1] == 'census':
        census(int(sys.argv[2]) if len(sys.argv) > 2 else 35000)
    else:
        tex_defs()
