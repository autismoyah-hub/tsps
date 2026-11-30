"""weapon_recipes.py: osrs_paint recipes for endgame weapons and off-hands, calibrated on 17 real items.  UNTESTED.

Every base and spread below is a measured real material (data/weapons.json, `surface.paint.materials`: area-weighted
lightness p10 / p50 / p90 and tone count inside one (hue, saturation) material). None of it has been judged by the
owner on one of OUR assets: a model painted with these recipes is READY TO SHOW, not good.

USE (inside Blender, beside osrs_mesh / osrs_paint; see WEAPONS-CRAFT-GUIDE.md):
    import sys
    sys.path.insert(0, r'<ROOT>\\studies\\tools-blender-craft')
    sys.path.insert(0, r'<ROOT>\\studies\\research-weapons-craft')
    import osrs_paint as op, weapon_recipes as wr
    recipes = wr.recipes(op, ['dark_metal', 'gold_trim', 'grip_leather'])
    report = op.paint_objects(objs, tag, recipes)          # tag(ob, poly) -> one of the keys above
    # translucent roles (crystal, spirit_glass, glow) are NOT painted by a ramp: give those faces the material name
    # wr.alpha_material('crystal', l) -> 'hsl_32_1_102_flat_a75' and leave them out of `tag` (return None).
Pure-array self-test (no Blender): P weapon_recipes.py selftest   (builds, paints, labels, exports and weaponchecks a
synthetic 1h test weapon; it is a pipeline test, not a design).
"""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CRAFT = HERE.parents[0] / 'tools-blender-craft'
for p in (str(HERE), str(CRAFT)):
    if p not in sys.path:
        sys.path.insert(0, p)

# role -> (osrs_paint preset, base (h, s, L50), spread p10..p90, tones, measured sources)
ROLES = {
    # opaque materials --------------------------------------------------------------------------------------------
    'dark_metal':   ('metal',   (0, 0, 22),  40, 8, 'Twisted bow 8/24/94 (8 tones), Scythe 16/24/61 (10), Elder maul 0/16/33 (4), '
                                                  'Voidwaker 16/39/45 (8), Dragonfire ward 12/20/101 (7), Avernic 12/12/43 (8)'),
    'mid_metal':    ('metal',   (42, 0, 47), 26, 7, 'Soulreaper 41/55/66 (8), Osmumten\'s fang 39/47/49 (4), Ghrazi rapier 14/39/82 (7), '
                                                  'Twisted buckler 8/35/78 (11, h7 s1)'),
    'bow_wood':     ('leather', (1, 4, 28),  29, 6, 'Dark bow limbs h1 s4 10/28/39 (6 tones)'),
    'blood_trim':   ('leather', (0, 4, 24),  12, 4, 'Scythe red binding h0 s4 16/24/28 (4)'),
    'void_purple':  ('accent',  (50, 4, 24), 10, 3, 'Voidwaker h50 s4 18/26/26 (3)'),
    'gold_trim':    ('accent',  (7, 7, 70),  40, 7, "Tumeken's shadow gold h6 s7 59/76/88 (7), Elidinis' ward gold h7 s7 47/70/88 (7)"),
    'ember_accent': ('accent',  (5, 7, 62),  6, 2,  'Elder maul inlays h4 s7 L64 and h7 s7 L61 (1 tone each, 23 % of area)'),
    'grip_leather': ('leather', (6, 2, 30),  12, 4, 'Blade of saeldor grip h6 s2 26/30/39 (3), Fang hilt h7 s5 61/61/70 (3)'),
    'shadow_core':  ('flat',    (0, 0, 12),  0, 2,  "Tumeken's shadow black core h0 s0 0/12/12 (2 tones, 22 %)"),
}
# translucent materials: one or few tones, flat shading or not, alpha and priority as measured (not ramp-painted)
ALPHA = {
    'crystal':      dict(h=32, s=1, L=(99, 105), alpha=75, flat=True, priority=10,
                         src='Bow of faerdhinen 95 % alpha 75, L 105, 2 tones, 88 % flat-shaded; Blade of saeldor 75 %, L 99-105, 84 % flat'),
    'inner_crystal': dict(h=32, s=1, L=(43, 99), alpha=75, flat=True, priority=4,
                          src='Blade of saeldor: 24 inner alpha faces on priority 4 (drawn under the outer crystal)'),
    'spirit_glass': dict(h=35, s=7, L=(37, 84), alpha=(75, 150), flat=False, priority=10,
                         src='Elysian spirit shield: 132 faces alpha 75 + 108 faces alpha 150, h35 s4-7, white sigil L127 opaque'),
    'ward_glass':   dict(h=31, s=7, L=(37, 68), alpha=(100, 130), flat=False, priority=10,
                         src="Elidinis' ward (f): 132 faces alpha 100 + 91 alpha 130, h29-32 s7"),
    'bow_energy':   dict(h=50, s=5, L=(64, 88), alpha=150, flat=False, priority=10,
                         src='Venator bow: 84 faces alpha 150, h48-50 s5, L 70-88 (the string and blade glow)'),
    'glow':         dict(h=5, s=7, L=(60, 70), alpha=140, flat=False, priority=11,
                         src="Tumeken's shadow: 48 faces alpha 140 on priority 11, h5 s7 L66 (drawn OVER the staff)"),
}
# what the real items spend their area on, per class (area shares of data/weapons.json; ranges over the class)
CLASS_BUDGET = {
    'bow':    dict(dark_share=(0.00, 0.37), bright_share=(0.00, 0.95), alpha_share=(0.0, 0.95), accent_patch_px_1x=(0, 17),
                   colours=(3, 12), note='two families: dark opaque (Twisted, Dark bow) or translucent crystal/energy (Bowfa, Venator)'),
    '2h':     dict(dark_share=(0.00, 0.52), bright_share=(0.00, 0.08), alpha_share=(0.0, 0.08), accent_patch_px_1x=(0, 77),
                   colours=(6, 16), note='dark or mid metal mass + ONE saturated accent family (red, gold, ember)'),
    '1h':     dict(dark_share=(0.00, 0.22), bright_share=(0.00, 0.84), alpha_share=(0.0, 0.75), accent_patch_px_1x=(0, 10),
                   colours=(6, 14), note='blade metal 4-8 tones + small hilt accent (3-25 % area)'),
    'shield': dict(dark_share=(0.00, 0.61), bright_share=(0.00, 0.62), alpha_share=(0.0, 0.89), accent_patch_px_1x=(0, 61),
                   colours=(4, 14), note='face material 59-92 % of area, one trim family; spirit/ward = translucent face'),
}


def recipes(op, roles=None):
    """osrs_paint recipes for the chosen roles (all opaque roles if None)."""
    out = {}
    for k in (roles or ROLES):
        preset, base, spread, tones, _ = ROLES[k]
        if preset == 'flat':
            out[k] = op.recipe('flat', base=base)
        else:
            out[k] = op.recipe(preset, base=base, spread=spread, tones=tones)
    return out


def alpha_material(role, L=None, priority=None, alpha=None):
    """Blender material name for a translucent role (the house naming hsl_H_S_L[_flat][_pP][_aA] osrs_paint keeps)."""
    a = ALPHA[role]
    L = L if L is not None else a['L'][1]
    al = alpha if alpha is not None else (a['alpha'] if isinstance(a['alpha'], int) else a['alpha'][0])
    pr = priority if priority is not None else a['priority']
    return f"hsl_{a['h']}_{a['s']}_{int(L)}" + ('_flat' if a['flat'] else '') + (f'_p{pr}' if pr != 10 else '') + f'_a{al}'


# ------------------------------------------------------------------------------------------------ self-test
def selftest():
    import osrs_mesh as om
    import osrs_paint as op
    import wlib as W
    import weaponcheck as C
    # a synthetic 1h test weapon in GAME units, y-up, built along +y from the guard, then turned so the blade points
    # forward (-z) from the right hand: the bind-pose rule of the study (grip 0.14 of the length from the pommel).
    s = om.faceted_blade(110, 14, 5, bevel=1.5, tag='blade')
    s.merge(om.tapered_limb([(0, -30, 0), (0, -20, 0), (0, -8, 0), (0, 0, 0)], [4.0, 3.2, 3.0, 3.4], ring=8, tag='grip'))
    s.merge(om.beveled_plate(30, 8, 6, sides=8, rings=2).moved(0, 0, 0, rot_x_deg=90) if hasattr(om, 'beveled_plate') else om.Shape())
    V, F, T, P = s.arrays()
    tags = ['grip' if t in ('grip', 'cap') else ('guard' if t not in ('blade', 'edge', 'base') else 'blade') for t in T]
    keys = {'blade': 'dark_metal', 'grip': 'grip_leather', 'guard': 'gold_trim'}
    rec = recipes(op, ['dark_metal', 'grip_leather', 'gold_trim'])
    res = op.paint_faces(V, F, [keys[t] for t in tags], rec, parts=tags, groups=P)
    # bind pose and ground pose copied from a real reference (weapon_pose.py): grip point = y -10 on the handle
    import weapon_pose as wp
    Vt, info = wp.bind_like(V, 26219, grip=(0, -10.0, 0))
    hand = W.hands()[27]
    print('bind_like onto Osmumten fang 26219:', info['ref_grip'], 'hand', hand.round(1).tolist())
    Vg, ginfo = wp.ground_like(V, 26219)
    gpath = W.DATA / 'bins' / 'selftest-1h-ground.bin'
    W.IL.save_bin(gpath, dict(V=np.rint(Vg * [1, -1, 1]).astype(np.int32), F=F[:, ::-1].astype(np.int32), colors=
                  [(int(h) << 10) | (int(s_) << 7) | int(l) for h, s_, l in zip(res['h'], res['s'], res['l'])]),
                  vertex_skins=None, face_skins=None, priorities=[10] * len(F))
    cache_V = np.rint(Vt * [1, -1, 1]).astype(np.int32)
    cache_F = F[:, ::-1].astype(np.int32)                                    # y flip reverses the winding
    colors = [(int(h) << 10) | (int(s_) << 7) | int(l) for h, s_, l in zip(res['h'], res['s'], res['l'])]
    m = dict(V=cache_V, F=cache_F, colors=colors)
    out = W.DATA / 'bins' / 'selftest-1h.bin'
    W.IL.save_bin(out, m, vertex_skins=[50] * len(cache_V), face_skins=[29] * len(cache_F), priorities=[10] * len(cache_F))
    print('self-test weapon:', out, len(cache_V), 'vertices', len(cache_F), 'faces')
    print(op.format_report(op.diagnose(V, F, res['h'], res['s'], res['l'], res['texture'], [keys[t] for t in tags])))
    Rp, _ = C.check(str(out), '1h', str(gpath))
    print(Rp.text())
    print('VERDICT', Rp.worst())
    return Rp.worst()


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        sys.exit(0 if selftest() != 'FAIL' else 1)
    for k, (preset, base, spread, tones, src) in ROLES.items():
        print(f'{k:13s} {preset:8s} base {base} spread {spread:2d} tones {tones}   <- {src}')
    for k, a in ALPHA.items():
        print(f'{k:13s} alpha    {alpha_material(k):28s}  <- {a["src"]}')
