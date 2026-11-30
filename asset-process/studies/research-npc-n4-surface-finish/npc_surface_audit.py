"""npc_surface_audit.py: N4 surface-finish audit of one boss / NPC against the 24-real-boss band (data/census.json).

usage (adapter venv, python -I -B):
  npc_surface_audit.py KEY                 a w3lib subject (vorkath, sol, kragox, vaelgor3, ...)
  npc_surface_audit.py def:PATH.def        one of ours: a text definition (models=A.bin|B.bin, ambient=, contrast=, ...)
  options: --json OUT.json   --picture   (also draws a 480 px 3/4 hero through asset_npc and measures it; KEY only)

What it reports, on the client's own assembled rest mesh (single model kept as stored, multi-model welded):
  split vertices, flat-face share, header ambient / contrast and the light swing they give, bevel strips, crevices,
  painted value (dead L <= 12, dark saturation), painted light (top-light vs side-sun within material), HOT emissive
  (share, L, s, frame contrast, head share), PALE accent share, translucent / alpha-254 ratios, textures.
Each measure is flagged LOW / HIGH when outside the real interquartile range (p25-p75) and OUT when outside the real
min-max. A flag is a prompt to look, not a verdict: every band here is UNTESTED against owner judgments, and the real
bosses differ widely by design (Yama is 57% dead black and fine).
Private: cache-derived. Nothing leaves this machine."""
import argparse, json, math, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import n4lib as N

CHECKS = [
    ('split_verts', 'surviving split vertices'), ('flat_area_share', 'flat-shaded area'),
    ('dir_amplitude_smooth', 'light swing (smooth faces)'), ('bevel_strip_area_share', 'narrow bevel strips (armour only)'),
    ('concave35_len_share', 'concave >= 35 deg crevices'), ('dark_dead12_share', 'dead black L <= 12'),
    ('dark25_share', 'dark L <= 25'), ('S_dark', 'saturation of darks'), ('wm_corr_up', 'baked top light (within material)'),
    ('wm_corr_side', 'baked side-sun (within material)'), ('pale_area_share', 'pale accent (bone/teeth/metal)'),
    ('hot_area_share', 'hot emissive share'), ('hot_mean_L', 'hot mean L'), ('hot_mean_S', 'hot saturation'),
    ('hot_frame_contrast', 'hot frame contrast'), ('translucent_area_ratio', 'translucent / opaque'),
    ('textured_area_share', 'textured area'),
]


def band(census, key):
    v = [a[key] for a in census.values() if a['group'] == 'real' and isinstance(a.get(key), (int, float)) and not math.isnan(a[key])]
    return (float(np.min(v)), float(np.percentile(v, 25)), float(np.median(v)), float(np.percentile(v, 75)), float(np.max(v))) if v else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('subject'); ap.add_argument('--json'); ap.add_argument('--picture', action='store_true')
    a = ap.parse_args()
    census = json.loads((N.DATA / 'census.json').read_text())['subjects']
    if a.subject.startswith('def:'):
        m = N.client_mesh(defpath=a.subject[4:], tag=Path(a.subject[4:]).stem)
        res = N.audit(m)
    else:
        m = N.client_mesh(a.subject); hf, how = N.head_faces(a.subject, m)
        res = N.audit(m, hf); res['head_method'] = how
        if a.picture:
            res['image_hero'] = N.image_metrics(N.tile(a.subject, 1750, 110, target=480, out=540))
    print(f"{a.subject}: {res['faces']} faces, {res['models']} model(s) ({'welded by Model::combine' if res['welded_by_combine'] else 'kept as stored'}), "
          f"header ambient {res['ambient']} contrast {res['contrast_stored']} (base x{(64 + res['ambient']) / 64:.2f}, swing +-{res['dir_amplitude_smooth']:.0f})")
    print(f"{'measure':40s} {'value':>9s}   real min / p25 / median / p75 / max")
    for k, lab in CHECKS:
        v = res.get(k)
        bd = band(census, k)
        if v is None or (isinstance(v, float) and math.isnan(v)):
            print(f'{lab:40s} {"-":>9s}'); continue
        flag = ''
        if bd:
            if v < bd[0] or v > bd[4]: flag = 'OUT'
            elif v < bd[1]: flag = 'LOW'
            elif v > bd[3]: flag = 'HIGH'
        bs = ' / '.join(f'{x:.3g}' for x in bd) if bd else ''
        print(f'{lab:40s} {v:9.3f}   {bs:44s} {flag}')
    if a.json:
        N.jdump(a.json, res)


if __name__ == '__main__':
    main()
