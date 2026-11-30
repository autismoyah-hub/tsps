"""armour_recipes.py: osrs_paint recipes for end-game helms and plate armour, measured on real revision-239 items.  UNTESTED.

Nothing painted with these has been judged by the owner. Measured basis: data/materials.txt (per-material ramps of 19
real helm / body / legs pieces with the black visor voids taken out), data/tables.md (paint table), PAINT-STUDY.md.

USE (inside Blender, exactly like osrs_paint's own recipes):
    import sys
    sys.path.insert(0, r'<ROOT>\\studies\\tools-blender-craft')
    sys.path.insert(0, r'<ROOT>\\studies\\research-armour-craft')
    import osrs_paint as op
    from armour_recipes import ARMOUR_RECIPES, pick
    recipes = pick('helm_dark_steel', 'gold_trim', 'void', 'eye_glow')       # a dict for op.paint_objects
    report = op.paint_objects(collection.objects, tag, recipes)              # tag(ob, poly) -> one of those keys

CLI (venv, no Blender):
    P armour_recipes.py table                     the recipes and the real numbers each came from
    P armour_recipes.py validate                  repaint REAL geometry with the named recipes; compare paint numbers
                                                  with the real paint; write work/repaint-*.bin for boards.py
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, pathlib, json
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, _AP.fix(r'<ROOT>\studies\tools-blender-craft'))
import osrs_paint as op

# Weights shared by the armour metals: exposed faces lighter (real s0 steel +14..+36 L, open quartile minus occluded),
# creases darker (-9..-29), a moderate up-lean (r(L,up) real 0.0..0.67, median ~0.3), and tone by plane so flat areas
# change paint 0.10..0.28 of their edge length (real helms) instead of our 0.03..0.07.
_METAL = dict(w_up=0.25, w_height=0.10, w_open=0.40, w_crease=0.35, w_ridge=0.0, w_plane=0.30)

ARMOUR_RECIPES = {
    # --- steels (s 0: neutral; NO hue shift on a neutral) ------------------------------------------------------
    # Torva full helm steel: L p10/50/90 18/26/49, 8 tones, cavity +14, crease -9.  Dark steel helm.
    'helm_dark_steel': op.recipe('metal', base=(0, 0, 27), spread=30, tones=8, **_METAL),
    # Torva platebody / Inquisitor hauberk steel: 18/22/47 (14 tones) and 16/28/45. Big plates: more tones.
    # Calibrated on the Torva platebody itself (work/grid.py, 16 settings): with _METAL it leaned up +0.49 against the
    # real -0.02 and changed flat areas 0.39 against 0.25. Chosen: no up-lean, weak openness, strong tone-by-plane, more
    # smoothing -> span 28, r(L,up) +0.06, cavity +8.7, crease -2.9, flat change 0.20 (real 29, -0.02, +6.3, +2.9, 0.25).
    'plate_dark_steel': op.recipe('metal', base=(0, 0, 25), spread=28, tones=12, smooth=4,
                                  w_up=0.0, w_height=0.10, w_open=0.15, w_crease=0.25, w_ridge=0.0, w_plane=0.5),
    # Justiciar faceguard / chestguard silver: 49/61/74 and 12/61/74; cavity +15..+35. Light steel.
    'bright_steel': op.recipe('metal', base=(0, 0, 61), spread=26, tones=6, **_METAL),
    # Neitiznot faceguard: 35/76/119, cavity +36, crease -29: polished, the widest real ramp measured.
    'polished_steel': op.recipe('metal', base=(0, 0, 74), spread=60, tones=8, **_METAL),
    # Oathplate helm / chest: hue 0 sat 2, 12/24/33 and 12/28/39, 6 tones. Dark red-black lacquer.
    'dark_lacquer': op.recipe('metal', base=(0, 2, 25), spread=22, tones=6, **dict(_METAL, w_open=0.2)),
    # --- trims and accents ------------------------------------------------------------------------------------
    # Justiciar gold 6/3..4, 53/74/80 (helm), 43/53/74 (chest), 3-4 tones. Masori leather-gold 6/5, 28/41/59.
    'gold_trim': op.recipe('accent', base=(6, 4, 66), spread=24, tones=4),
    # Justiciar blue cloth 42/2 at 30-35 (1-3 tones), Ancestral blue 42/2 at 24-47.
    'blue_cloth': op.recipe('cloth', base=(42, 2, 32), spread=10, tones=3),
    # Masori body 6/5: 28/41/53, 6 tones, cavity small. Leather / hide plates.
    'hide_plate': op.recipe('leather', base=(6, 5, 41), spread=24, tones=6),
    # Ancestral robe 6/1: 45/66/76, 7 tones. Pale cloth.
    'pale_robe': op.recipe('cloth', base=(6, 1, 64), spread=28, tones=7),
    # --- the face -------------------------------------------------------------------------------------------
    # Every real helm reaches L 0 (colour 0); the void is ONE flat black, never a ramp (Torva T, Justiciar slits).
    'void': op.recipe('flat', base=(0, 0, 0)),
    # The lit frame round the void. Rim minus void lightness on the accepted helms 21..72 (Torva 72, Justiciar 61,
    # faceguard 59). Board 03 showed the field-driven steel ramp does NOT make it: Torva's rim faces sit at L 49-72, the
    # top of its range, painted on purpose. Tag the faces that touch the void as their own part ('visor_frame').
    'visor_frame': op.recipe('metal', base=(0, 0, 60), spread=14, tones=3, **_METAL),
    # Torva purple eyes 48/6 L 35 (tiny: 3 square units at the front), Virtus 48/3-4 L 20-37. One flat tone.
    'eye_glow': op.recipe('flat', base=(48, 6, 38)),
    # Torva platelegs lining 48/4 at L 8-12; Masori grey under-plates 10..20. Undercuts and linings.
    'lining': op.recipe('flat', base=(0, 0, 10)),
}

SOURCES = {
    'helm_dark_steel': 'Torva full helm 26382 grey 18/26/49, 8 tones; cav +14 crease -9',
    'plate_dark_steel': 'Torva platebody 26384 grey 18/22/47, 14 tones; Inquisitor hauberk 16/28/45',
    'bright_steel': 'Justiciar faceguard 22326 49/61/74; chestguard 22327 12/61/74, cav +35',
    'polished_steel': 'Neitiznot faceguard 24271 35/76/119, cav +36, crease -29',
    'dark_lacquer': 'Oathplate helm 30750 h0 s2 12/24/33; chest 30753 12/28/39',
    'gold_trim': 'Justiciar h6 s3-4 53/74/80 and 43/53/74',
    'blue_cloth': 'Justiciar h42 s2 30-35; Ancestral h42 s2',
    'hide_plate': 'Masori body (f) 27238 h6 s5 28/41/53',
    'pale_robe': 'Ancestral robe top 21021 h6 s1 45/66/76',
    'visor_frame': 'rim minus void L: Torva 72, Justiciar 61, faceguard 59 (accepted 21..72); Torva rim faces L 49-72',
    'void': 'all real helms reach colour 0 (L min 0); Torva void 16% of shell area, Oathplate chest 15%',
    'eye_glow': 'Torva h48 s6 L35; Virtus h48 s3-4 L20-37',
    'lining': 'Torva platelegs h48 s4 L8-12',
}


def pick(*names):
    return {n: ARMOUR_RECIPES[n] for n in names}


# ------------------------------------------------------------------------------------------- validation
# (real item, {real family key -> recipe}) ; families as armlib.families computes them with the void taken out
VALIDATE = [
    ('torva_helm', 26382, {'grey': 'helm_dark_steel'}),
    ('torva_body', 26384, {'grey': 'plate_dark_steel'}),
    ('justiciar_helm', 22326, {'grey': 'bright_steel', 'h6s3': 'gold_trim', 'h42s2': 'blue_cloth'}),
    ('oathplate_helm', 30750, {'h0s2': 'dark_lacquer', 'grey': 'lining'}),
    ('faceguard', 24271, {'grey': 'polished_steel', 'h8s3': 'gold_trim'}),
]


def repaint(m_cache_ids, mapping, ours_path=None, frame=None):
    """repaint a worn mesh; faces whose family is not in mapping keep their paint (void, glow, wearer)."""
    import numpy as np
    import armlib as A
    import itemlib as IL
    if ours_path:
        dec = IL.load_bin(ours_path)
        m = A.worn_ours(ours_path)
    else:
        dec = IL.concat(m_cache_ids)
        m = A.pack(A._decoded(m_cache_ids))
    keep = m['keep'] & ~A.wearer(m)
    void = (m['l'] <= 4) & (m['s'] <= 1)
    fam = A.families(m, keep & ~void)
    keys = [mapping.get(k) if (keep[i] and not void[i]) else None for i, k in enumerate(fam)]
    keys = ['void' if (keep[i] and void[i]) else k for i, k in enumerate(keys)]
    if frame:      # faces sharing a welded edge with a void face, in the face zone -> the frame recipe
        import craftgeo as G
        fa, fb, ln, dih = G.edges(m['V'], m['F'])
        n_, c_, a_ = G.face_frame(m['V'], m['F'])
        zone = (c_[:, 1] > 164) & (c_[:, 2] < -8)
        for x, y in zip(fa, fb):
            for p_, q_ in ((x, y), (y, x)):
                if void[p_] and keep[q_] and not void[q_] and zone[q_] and keys[q_] is not None:
                    keys[q_] = frame
    rec = {k: ARMOUR_RECIPES[k] for k in set(x for x in keys if x)}
    p = op.paint_faces(m['V'], m['F'], keys, rec)
    cols = np.array(dec['colors']).copy()
    for i, k in enumerate(keys):
        if k:
            cols[i] = (int(p['h'][i]) << 10) | (int(p['s'][i]) << 7) | int(p['l'][i])
    return dec, cols, m


def validate():
    import numpy as np
    import armlib as A
    import itemlib as IL
    out = {}
    rows = []
    extra = [('torva_helm_framed', 26382, {'grey': 'helm_dark_steel'}, 'visor_frame'),
             ('umbralC_as_dark_steel', None, {'grey': 'helm_dark_steel'}, None),
             ('umbralC_framed', None, {'grey': 'helm_dark_steel'}, 'visor_frame')]
    for name, iid, mapping, frame in [v + (None,) for v in VALIDATE] + extra:
        if iid:
            ids = IL.worn_ids(A.item(iid), 0)
            dec, cols, m = repaint(ids, mapping, frame=frame)
        else:
            path = A.BB / 'umbral-helm-c/umbral-helm-c-labelled.bin'
            dec, cols, m = repaint(None, mapping, ours_path=path, frame=frame)
        binp = HERE / 'work' / f'repaint-{name}.bin'
        IL.save_bin(binp, dec, colors=cols.tolist())
        m2 = A.worn_ours(binp)
        r_real = A.paint_numbers(A.shell(m)); r_new = A.paint_numbers(A.shell(m2))
        out[name] = dict(real=r_real, repaint=r_new, bin=str(binp))
        for tag, r in (('real', r_real), ('recipe', r_new)):
            rows.append(f"| {name} | {tag} | {r['colours']} | {r['L_min']} | {r.get('main_p50', 0):.0f} | {r.get('main_span', 0):.0f} | "
                        f"{r.get('main_r_up', 0):+.2f} | {r.get('cavity_dL', 0):+.1f} | {(r.get('crease_dL') or 0):+.1f} | {r['flat_change']:.2f} | "
                        f"{(r['across_dL'] or 0):.1f} | {r['dark_share']:.2f} |")
        print(name, 'done', flush=True)
    A.jdump(out, HERE / 'data' / 'recipe-validation.json')
    hdr = ('| piece | paint | colours | L min | main p50 | main span | r(L,up) | cavity dL | crease dL | flat change | across dL | dark<=20 |\n'
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    txt = hdr + '\n' + '\n'.join(rows) + '\n'
    (HERE / 'data' / 'recipe-validation.md').write_text(txt)
    print(txt)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'table'
    if cmd == 'table':
        for k, r in ARMOUR_RECIPES.items():
            print(f"{k:18s} {r['preset']:8s} base {r['base']} spread {r['spread']} tones {r['tones']}  <- {SOURCES[k]}")
    elif cmd == 'validate':
        validate()
