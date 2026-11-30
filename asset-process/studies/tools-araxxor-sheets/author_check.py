"""Author-side check for an Araxxor 13668 rebuild. Reads ONLY the author's own submission and packet-13668/ (never the
real mesh, never private fixtures). It is a self-check, not acceptance.

usage (Git Bash):
  <PYTHON> -I -B <ROOT>/studies/tools-araxxor-sheets/author_check.py \
      PATH/submission.json [OUTDIR]
Writes OUTDIR (default: PATH/../author-check/) check.json and compare-VIEW.png for the six axis views:
  sheet paint | your paint | difference (red = only the sheet has body there, blue = only yours, yellow = both, other paint)
and prints: structure (one model, dome last), label / alpha / effect-part / bristle-card counts against the packet's
aggregate tables, and per view the outline overlap and same-paint share against the sheet's paint views.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent
BUILDS = HERE.parent
sys.path[:0] = [str(BUILDS / 'research-tone'), str(BUILDS / 'research-npc'), str(BUILDS.parent / 'author-pack' / 'tools')]
import json, collections
import numpy as np
from PIL import Image
import meshio, ortho, gamecol
PACKET = HERE / 'packet-13668'
EFFECT = {4, 5, 255}
TABLE = gamecol.table()

def main(sub, out):
    out.mkdir(parents=True, exist_ok=True); rep = {}
    j = json.loads(sub.read_text()); rep['model_files'] = len(j['models'])
    if len(j['models']) != 1: print('FIX: deliver ONE model file (body first, dome last)');
    m = meshio.load(sub.parent / j['models'][0])
    V = np.array(m['vertices'], float); F = np.array(m['faces'], int); C = np.array(m['colors'], int); A = np.array(m['alpha'], int)
    Lb = np.array(m['vertex_skins'], int); FS = np.array(m['face_skins'], int); T = np.array(m['render_types'], int)
    sheet = json.loads((PACKET / 'sheet.json').read_text()); mat = json.loads((PACKET / 'materials.json').read_text())
    eff = json.loads((PACKET / 'effects' / 'effects.json').read_text())
    nf = len(F); tail = np.arange(max(0, nf - 380), nf)
    rep['faces'] = [nf, mat['faces_total']]
    rep['dome_last'] = [int(((A[tail] == 254) & (FS[tail] == 255)).sum()), 380]
    rep['alpha_bytes'] = [dict(sorted(collections.Counter(A.tolist()).items())), mat['alpha_bytes']]
    rep['labels_not_in_reference'] = sorted(set(Lb.tolist()) - set(mat['vertex_labels_used']))
    rep['reference_labels_missing'] = sorted(set(mat['vertex_labels_used']) - set(Lb.tolist()))
    effsel = {lab: (np.isin(Lb[F], [lab]).sum(1) >= 2) for lab in EFFECT}
    rep['effect_parts'] = {str(l): [int(s.sum()), eff['parts'][str(l)]['faces']] for l, s in effsel.items()}
    rep['bristle_card_faces_alpha10'] = [int((A == 10).sum()), eff['bristle_cards']['faces']]
    # label centroids against the sheet's label table (the gate scores the centroid gap)
    gaps = []
    for l, rec in sheet['labels'].items():
        if 'centroid' in rec and (Lb == int(l)).any():
            gaps.append(float(np.linalg.norm(V[Lb == int(l)].mean(0) - np.array(rec['centroid']))))
    rep['label_centroid_gap_median'] = round(float(np.median(gaps)), 1) if gaps else None
    # pictures: body only (effects undrawn), opaque faces, same frames as packet views
    body = ~np.any([s for s in effsel.values()], axis=0) & (A == 0) & (T < 2)
    views = {v['name']: v for v in sheet['views']}; px = sheet['pixels_per_unit']; rep['views'] = {}
    for name, c in ortho.SIX:
        v = views[name]; fr = (v['origin'][0], v['origin'][1], v['size'][0], v['size'][1])
        ids, _, _ = ortho.raster(V, F, c, fr, px, np.flatnonzero(body), np.array(m['depth'], float) * .5)
        ref = np.asarray(Image.open(PACKET / 'views' / f'{name}-paint.png'))
        rok = ref[..., 3] > 0; ook = ids >= 0
        mine = np.zeros(ref.shape[:2] + (3,), np.uint8); mine[:] = 30; mine[ook] = TABLE[C[ids[ook]]]
        same = rok & ook & (np.abs(ref[..., :3].astype(int) - mine.astype(int)).sum(2) == 0)
        diff = np.zeros_like(mine); diff[:] = 20; diff[rok & ~ook] = (220, 60, 60); diff[ook & ~rok] = (60, 110, 230)
        diff[rok & ook] = (200, 190, 60); diff[same] = (60, 60, 66)
        refrgb = np.where(rok[..., None], ref[..., :3], 30).astype(np.uint8)
        Image.fromarray(np.concatenate([refrgb, mine, diff], 1)).save(out / f'compare-{name}.png')
        u = (rok | ook).sum()
        rep['views'][name] = dict(outline_overlap=round(float((rok & ook).sum() / max(u, 1)), 3), same_paint_share=round(float(same.sum() / max(rok.sum(), 1)), 3))
    (out / 'check.json').write_text(json.dumps(rep, indent=1))
    for k, v in rep.items(): print(k, '|', v)
    print('pictures:', out)

if __name__ == '__main__':
    s = Path(sys.argv[1]).resolve()
    main(s, Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else s.parent / 'author-check')
