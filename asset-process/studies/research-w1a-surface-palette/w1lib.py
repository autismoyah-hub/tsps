"""w1lib.py: shared helpers for research track W1-A (wide-sample surface "texturing", crisp detail, depth, real texture
and alpha use, endgame palettes).  Venv Python 3.13, numpy + Pillow.

Every rule drawn from these measurements is UNTESTED until the owner judges an asset built to it.

What this module does
* SUBJECTS: >= 110 subjects. Real revision-239 cache models:
    boss     an NPC, built exactly as the client builds it (asset_npc `npc:ID`: npc_model::mesh, combine, recolour)
    armour / weapon   the item's MALE worn model(s) with the item's recolours (item_model.rs wearable)
    scenery  a loc's shape-10 model(s) with recolours and resize (research-environments-craft/env_study.merged)
  and our own judged builds (Winners and Weak/Regressed, from docs/verdicts), read from the shipped .bin files.
* load(key) -> dict with the decoded parts (recolours applied in `colors`), the raw bytes, light values, and a
  render entry for the client harness.
* render(): the real client renderer (client-build examples/asset_npc.exe `draw`), via research-r2's r2lib (imported
  read-only; its WORK and DATA globals are redirected to THIS folder so nothing is written outside W1-A).
  Scenery is drawn with the NPC light and a contrast chosen to match the object light (r2lib.object_as_npc_light);
  the light DIRECTION differs from the live loc path (flagged on the boards).

Private: everything read here is cache-derived and stays on this machine.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, math, re, sys, subprocess, tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
B = TF / 'builds'
WORK = HERE / 'work'; WORK.mkdir(exist_ok=True)
DATA = HERE / 'data'; DATA.mkdir(exist_ok=True)
RENDER = TF / 'render/research-w1a-surface-palette'; RENDER.mkdir(parents=True, exist_ok=True)
sys.dont_write_bytecode = True
sys.path[:0] = [str(B / 'research-r2-jagex-shading'), str(B / 'research-items'), str(B / 'research-effects'),
                str(B / 'research-effects2'), str(B / 'research-environments-craft'), str(TF / 'tools')]
import r2lib as R          # noqa: E402  read-only use
R.WORK = WORK              # redirect temp dirs + npcdef json cache into W1-A
R.DATA = DATA
import osrscache as OC     # noqa: E402
import itemlib as I        # noqa: E402
import objlib              # noqa: E402
import env_study as ES     # noqa: E402
import fxlib               # noqa: E402

CACHE = R.CACHE
NPC_EXE = R.NPC_EXE
PY = _AP.fix('<PYTHON>')

# ------------------------------------------------------------------------------------------------ subjects
# (key, npc id, label, release year)  -- release year from public OSRS history, for the 2020-2025 filter (approx.)
BOSSES = [
    ('vorkath', 8061, 'Vorkath', 2018), ('araxxor', 13668, 'Araxxor', 2024), ('sol', 12821, 'Sol Heredit', 2024),
    ('branda', 12596, 'Branda (Royal Titans)', 2025), ('eldric', 14147, 'Eldric (Royal Titans)', 2025),
    ('yama', 14176, 'Yama', 2025), ('doom', 14707, 'Doom of Mokhaiotl', 2025), ('maggot', 15742, 'Maggot King', 2025),
    ('verzik2', 8372, 'Verzik P2', 2018), ('verzik3', 8374, 'Verzik P3', 2018), ('olm', -29881, 'Great Olm head (loc)', 2017),
    ('zebak', 11730, 'Zebak', 2022), ('kephri', 11719, 'Kephri', 2022), ('baba', 11778, 'Ba-Ba', 2022),
    ('akkha', 11790, 'Akkha', 2022), ('tumeken', 11762, 'Tumeken Warden P3', 2022),
    ('elidinis', 11761, "Elidinis' Warden P3", 2022), ('vardorvis', 12223, 'Vardorvis', 2023),
    ('duke', 12191, 'Duke Sucellus', 2023), ('leviathan', 12214, 'The Leviathan', 2023),
    ('whisperer', 12204, 'The Whisperer', 2023), ('nex', 11278, 'Nex', 2022), ('nightmare', 9425, 'The Nightmare', 2020),
    ('muspah', 12077, 'Phantom Muspah', 2023), ('scurrius', 15548, 'Scurrius', 2024),
    ('huey', 14009, 'Hueycoatl head', 2024), ('amox', 13685, 'Amoxliatl', 2024), ('bloodmoon', 13011, 'Blood Moon', 2024),
    ('bluemoon', 13013, 'Blue Moon', 2024), ('eclipsemoon', 13012, 'Eclipse Moon', 2024),
    ('tormented', 13599, 'Tormented Demon', 2024), ('hydra', 8615, 'Alchemical Hydra', 2019),
    ('sotetseg', 8388, 'Sotetseg', 2018), ('minotaur', 12812, 'Colosseum Minotaur', 2024),
    ('manticore', 12818, 'Colosseum Manticore', 2024), ('javelin', 12817, 'Javelin Colossus', 2024),
    ('frostdragon', 14922, 'Frost dragon', 2025), ('tekton', 7541, 'Tekton', 2017),
    ('maiden', 8360, 'Maiden of Sugadinti', 2018), ('nylo', 8355, 'Nylocas Vasilias', 2018),
]
# (key, item id, label, year)
ARMOUR = [
    ('torva_h', 26382, 'Torva full helm', 2022), ('torva_b', 26384, 'Torva platebody', 2022),
    ('torva_l', 26386, 'Torva platelegs', 2022), ('oath_h', 30750, 'Oathplate helm', 2025),
    ('oath_b', 30753, 'Oathplate chest', 2025), ('oath_l', 30756, 'Oathplate legs', 2025),
    ('just_h', 22326, 'Justiciar faceguard', 2018), ('just_b', 22327, 'Justiciar chestguard', 2018),
    ('masori_h', 27235, 'Masori mask (f)', 2022), ('masori_b', 27238, 'Masori body (f)', 2022),
    ('masori_l', 27241, 'Masori chaps (f)', 2022), ('virtus_h', 26241, 'Virtus mask', 2023),
    ('virtus_b', 26243, 'Virtus robe top', 2023), ('virtus_l', 26245, 'Virtus robe bottom', 2023),
    ('inq_h', 24419, "Inquisitor's great helm", 2020), ('inq_b', 24420, "Inquisitor's hauberk", 2020),
    ('inq_l', 24421, "Inquisitor's plateskirt", 2020), ('anc_h', 21018, 'Ancestral hat', 2017),
    ('anc_b', 21021, 'Ancestral robe top', 2017), ('dizana', 28951, "Dizana's quiver", 2024),
    ('infernal', 21295, 'Infernal cape', 2017), ('maxcape', 13280, 'Max cape', 2015),
    ('sunfire_h', 28933, 'Sunfire fanatic helm', 2024), ('sunfire_b', 28936, 'Sunfire fanatic cuirass', 2024),
    ('bloodm_h', 29028, 'Blood moon helm', 2024), ('bloodm_b', 29022, 'Blood moon chestplate', 2024),
    ('bluem_h', 29019, 'Blue moon helm', 2024), ('bluem_b', 29013, 'Blue moon chestplate', 2024),
    ('eclm_h', 29010, 'Eclipse moon helm', 2024), ('eclm_b', 29004, 'Eclipse moon chestplate', 2024),
    ('radiant_h', 30777, 'Radiant oathplate helm', 2025), ('ferocious', 22981, 'Ferocious gloves', 2018),
    ('avernic_t', 31088, 'Avernic treads', 2025), ('huey_body', 30076, 'Hueycoatl hide body', 2024),
    ('dizana_max', 28902, "Dizana's max cape", 2024),
]
WEAPONS = [
    ('tbow', 20997, 'Twisted bow', 2017), ('bowfa', 25867, 'Bow of faerdhinen (c)', 2020),
    ('scythe', 22325, 'Scythe of vitur', 2018), ('soulreaper', 25484, 'Soulreaper axe', 2023),
    ('noxious', 29796, 'Noxious halberd', 2024), ('shadow', 27275, "Tumeken's shadow", 2022),
    ('venator', 27610, 'Venator bow', 2023), ('fang', 26219, "Osmumten's fang", 2022),
    ('avernic_d', 22322, 'Avernic defender', 2018), ('ward_f', 27251, "Elidinis' ward (f)", 2022),
    ('elysian', 12817, 'Elysian spirit shield', 2014), ('zcb', 26374, 'Zaryte crossbow', 2022),
    ('voidwaker', 27690, 'Voidwaker', 2023), ('emberlight', 29589, 'Emberlight', 2024),
    ('bclaws', 29577, 'Burning claws', 2024), ('elder', 21003, 'Elder maul', 2017),
    ('sang', 22323, 'Sanguinesti staff', 2018), ('purging', 29594, 'Purging staff', 2024),
    ('scorching', 29591, 'Scorching bow', 2024), ('macuahuitl', 28997, 'Dual macuahuitl', 2024),
    ('bluespear', 28988, 'Blue moon spear', 2024), ('atlatl', 29000, 'Eclipse atlatl', 2024),
    ('keris', 25981, 'Keris partisan of breaching', 2022), ('ralos', 28922, 'Tonalztics of ralos', 2024),
    ('ayak', 31113, 'Eye of ayak', 2025), ('dhcb', 21012, 'Dragon hunter crossbow', 2017),
]
# (key, loc id, label, year)
SCENERY = [
    ('wardens', 45582, 'Wardens pillar (ToA)', 2022), ('necro', 44296, 'Necropolis obelisk (ToA)', 2022),
    ('scabaras_st', 45205, 'Scabaras statue 3x3 (ToA)', 2022), ('crondis_st', 45206, 'Crondis statue 3x3 (ToA)', 2022),
    ('toa_brazier', 45204, 'ToA brazier 2x2', 2022), ('toa_obelisk', 44824, 'ToA vault obelisk', 2022),
    ('toa_sarc', 44825, 'ToA vault sarcophagus', 2022), ('fortis', 52490, 'Colosseum arena pillar (Fortis)', 2024),
    ('kourend_col', 52704, 'Column of Kourend (Civitas)', 2024), ('maximus', 52716, 'Statue of King Maximus', 2024),
    ('dizana_st', 51895, 'Varlamore Dizana statue 4x4', 2024), ('dt2pillar', 49238, 'DT2 broken pillar (Scar)', 2023),
    ('vard_st', 48800, 'DT2 vault Vardorvis statue', 2023), ('dt2_vault_brz', 46752, 'DT2 desert vault brazier', 2023),
    ('overgrown', 57576, 'Overgrown pillar (Varlamore)', 2025), ('camtorum', 56976, 'Cam Torum brazier', 2024),
    ('pmoon_st', 51372, 'Perilous Moons entry statue (blood)', 2024), ('pmoon_brz', 51052, 'Moons boss brazier lit', 2024),
    ('nex_altar', 42965, 'Nex Zaros altar', 2022), ('tob_statue', 32671, 'ToB large statue', 2018),
    ('crystals', 46701, 'Ancient essence crystals (DT2)', 2023), ('oak', 51772, 'Varlamore oak (textured)', 2024),
]
# atlas-only real exemplars (Part 3): measured and rendered, but NOT part of the class norms (grp='atlas')
ATLAS = [
    ('lava_mask', 12371, 'Lava dragon mask (tex 40 lava)', 2017, 'armour'),
    ('volc_whip', 12773, 'Volcanic abyssal whip (tex 40)', 2017, 'weapon'),
    ('frozen_whip', 12774, 'Frozen abyssal whip (tex 53)', 2017, 'weapon'),
    ('crystal_helm', 23971, 'Crystal helm', 2019, 'armour'),
    ('saeldor', 23995, 'Blade of saeldor', 2019, 'weapon'),
    ('msb_i', 12788, 'Magic shortbow (i) (tex 34 animated)', 2016, 'weapon'),
]
OURS = {
    # judged winners
    'kragox':    dict(label='OURS Kragox', verdict='Strong', grp='win', kind='npc',
                      files=[B / 'boss-kragox/kragox-final.bin'], scale=(128, 128)),
    'caldera_roll': dict(label='OURS Caldera V2-Roll', verdict='Strong', grp='win', kind='worn',
                         files=[B / 'val-v2-caldera-bow-fix/caldera-v2-roll-male.bin']),
    'obelisk':   dict(label='OURS Rift Obelisk v1', verdict='Strong', grp='win', kind='scenery',
                      files=[B / 'scenery-eclipse-obelisk/obelisk-final.bin'], obj_light=(30, 25)),
    'brazier':   dict(label='OURS Solar Brazier', verdict='Strong', grp='win', kind='scenery',
                      files=[B / 'scenery-eclipse-brazier/brazier.bin'], obj_light=None),
    'helm_v5':   dict(label='OURS Meridian Helm v5', verdict='Yes', grp='win', kind='worn',
                      files=[B / 'meridian-helm-v5-astra/meridian-helm-v5-astra.bin']),
    # weak / regressed
    'vaelgor2':  dict(label='OURS Vaelgor v2', verdict='Usable', grp='weak', kind='npc',
                      files=[B / 'val-v6-vaelgor-v2/vaelgor-v2-final.bin'], scale=(128, 128)),
    'kaelith4':  dict(label='OURS Kaelith v4', verdict='Clearly below', grp='weak', kind='npc',
                      files=[B / 'val-v7a-kaelith-v4/work/fig/export/part-0.bin'], scale=(212, 212)),
    'kaelith3':  dict(label='OURS Kaelith v3', verdict='Usable', grp='weak', kind='npc',
                      files=[B / 'boss-eclipse-archon-v3/work/bm/dump/kaelith_v3/model-62650.bin'], scale=(212, 212)),
    'kaelith2':  dict(label='OURS Kaelith v2', verdict='(better than v4)', grp='weak', kind='npc',
                      files=[B / 'boss-eclipse-archon-b-v2/eclipse-archon-v2-final.bin'], scale=(128, 128)),
    'caldera_clean': dict(label='OURS Caldera V2-Clean', verdict='lost to V2-Roll', grp='weak', kind='worn',
                          files=[B / 'val-v2-caldera-bow-fix/caldera-v2-clean-male.bin']),
    'warhelm2':  dict(label='OURS Eclipse Warhelm v2', verdict='Usable', grp='weak', kind='worn',
                      files=[B / 'val-v5-warhelm-v2/male-worn.bin']),
    'quiver4':   dict(label='OURS Meridian Quiver v4', verdict='Usable', grp='weak', kind='worn',
                      files=[B / 'hd-original-meridian-quiver-v4/male-worn-labelled.bin']),
}


def _brazier_light():
    kv = {}
    for line in (B / 'scenery-eclipse-brazier/brazier.loc').read_text().splitlines():
        if '=' in line:
            k, _, v = line.partition('='); kv[k.strip()] = v.strip()
    return int(kv.get('ambient', 0)), int(kv.get('contrast', 0))


def registry():
    """list of dict(key, label, cls, grp, year, verdict)."""
    out = []
    for k, i, lab, y in BOSSES:
        out.append(dict(key=k, label=lab, cls='boss', grp='real', year=y, src=('loc', -i) if i < 0 else ('npc', i)))
    for k, i, lab, y in ARMOUR:
        out.append(dict(key=k, label=lab, cls='armour', grp='real', year=y, src=('item', i)))
    for k, i, lab, y in WEAPONS:
        out.append(dict(key=k, label=lab, cls='weapon', grp='real', year=y, src=('item', i)))
    for k, i, lab, y in SCENERY:
        out.append(dict(key=k, label=lab, cls='scenery', grp='real', year=y, src=('loc', i)))
    for k, i, lab, y, c in ATLAS:
        out.append(dict(key=k, label=lab, cls=c, grp='atlas', year=y, src=('item', i)))
    for k, o in OURS.items():
        cls = {'npc': 'boss', 'worn': 'weapon' if 'caldera' in k else 'armour', 'scenery': 'scenery'}[o['kind']]
        out.append(dict(key=k, label=o['label'], cls=cls, grp=o['grp'], year=2026, verdict=o['verdict'],
                        src=('ours', k)))
    return out


REG = {s['key']: s for s in registry()}


# ------------------------------------------------------------------------------------------------ loading
def _npc_ids(npc):
    d = R.npcdef(npc)
    ids = [int(re.findall(r'\d+', x)[0]) for x in d['models'].split('|') if x]
    rec = []
    if d.get('recolor'):
        for p in d['recolor'].split(','):
            a, b = p.split(':'); rec.append((int(a), int(b)))
    sc = tuple(int(x) for x in d.get('scale', '128,128').split(','))
    return ids, rec, int(d.get('ambient', 0)), int(d.get('contrast', 0)), sc, d


def load(key):
    """dict(key, label, cls, parts=[decoded with recolours applied], datas=[bytes], recolor, ambient, contrast,
    scale, entry (asset_npc entry string or def path), light_kind)."""
    s = dict(REG[key])
    kind, ref = s['src']
    if kind == 'npc':
        ids, rec, amb, con, sc, d = _npc_ids(ref)
        datas = [OC.unpack(OC.group(7, i)) for i in ids]
        s.update(ambient=amb, contrast=con, scale=sc, recolor=rec, entry=f'npc:{ref}', light='npc',
                 model_ids=ids, size=int(d.get('size', 1)))
    elif kind == 'item':
        d = I.items()[ref]
        ids = I.worn_ids(d, 0)
        datas = [OC.unpack(OC.group(7, i)) for i in ids]
        rec = [tuple(x) for x in (d.get('recolor') or [])]
        s.update(ambient=0, contrast=0, scale=(128, 128), recolor=rec, light='worn', model_ids=ids,
                 retexture=d.get('retexture') or [])
    elif kind == 'loc':
        d = objlib.obj(ref)
        shape = objlib.shape_for(d)
        ids = objlib.models_for(d, shape)
        datas = [OC.unpack(OC.group(7, i)) for i in ids]
        rec = [tuple(x) for x in (d['recolor'] or [])]
        amb, con = R.object_as_npc_light(d['ambient'], d['contrast'])
        sx, sy, sz = d['scale']
        s.update(ambient=amb, contrast=con, scale=(sx, sy), recolor=rec, light='scenery(npc-light approx)',
                 model_ids=ids, loc_light=(d['ambient'], d['contrast']), loc_size=list(d['size']))
    else:
        o = OURS[ref]
        datas = [Path(f).read_bytes() for f in o['files']]
        if o['kind'] == 'npc':
            s.update(ambient=0, contrast=0, scale=o['scale'], recolor=[], light='npc')
        elif o['kind'] == 'worn':
            s.update(ambient=0, contrast=0, scale=(128, 128), recolor=[], light='worn')
        else:
            ol = o['obj_light'] if o['obj_light'] else _brazier_light()
            amb, con = R.object_as_npc_light(*ol)
            s.update(ambient=amb, contrast=con, scale=(128, 128), recolor=[], light='scenery(npc-light approx)',
                     loc_light=ol)
        s['model_ids'] = [str(f) for f in o['files']]
    parts = [OC.decode_model(x) for x in datas]
    rc = dict(s['recolor'])
    for p in parts:
        p['colors'] = [rc.get(c, c) for c in p['colors']]
    s.update(parts=parts, datas=datas)
    if kind != 'npc':
        s['entry'] = str(write_def(s))
    return s


def write_def(s, colours=None, name=None, render_types=None):
    """a def file for asset_npc for a non-NPC subject (or a variant with patched colours / render types).
    colours: per-face list over the COMBINED face order (None = shipped)."""
    tag = name or 'shipped'
    d = WORK / 'defs' / s['key'] / tag
    d.mkdir(parents=True, exist_ok=True)
    files = []
    k0 = 0
    for k, (data, p) in enumerate(zip(s['datas'], s['parts'])):
        n = len(p['faces'])
        f = d / f'part-{k}.bin'
        if colours is None and render_types is None:
            f.write_bytes(data)
        else:
            c = None if colours is None else [int(x) for x in colours[k0:k0 + n]]
            rt = None if render_types is None else [int(x) for x in render_types[k0:k0 + n]]
            f.write_bytes(R.patch(data, colors=c, render_types=rt))
        files.append(f); k0 += n
    # when colours are patched in, recolours are already baked into them
    rec = s['recolor'] if colours is None else []
    sc = s.get('scale', (128, 128))
    return R.write_def(d / 'subject.def', files, ambient=s['ambient'], contrast=s['contrast'], recolor=rec,
                       scale=sc if tuple(sc) != (128, 128) else None, name=s['key'],
                       extra=['zbuffer=1'] if s['src'][0] in ('npc', 'ours') and s['cls'] == 'boss' else [])


def combined(s):
    return R.combined(s['parts'])


# ------------------------------------------------------------------------------------------------ rendering
def entry_arg(e):
    e = str(e)
    return e if e.startswith(('npc:', 'player:', 'def:')) else e


def draw(entries, yaw=1700, pitch=128, zoom=900, cell=(400, 400), rows=('bind',), aim='own'):
    """client renderer; entries: npc:ID or def paths. returns [entry][row] RGB images."""
    return R.render(entries, yaw=yaw, pitch=pitch, zoom=zoom, cell=cell, aim=aim, rows=rows)


def fit_zoom(entry, yaw, pitch, cell=(400, 400), frac=0.82, rows=('bind',), z0=900):
    """zoom so the drawn bbox's larger side fills `frac` of the cell (two probes; size ~ 1/zoom)."""
    z = z0
    for _ in range(3):
        im = draw([entry], yaw=yaw, pitch=pitch, zoom=z, cell=cell, rows=rows)[0][0]
        b = R.bbox([im])
        if b is None:
            return z
        w, h = b[2] - b[0], b[3] - b[1]
        r = max(w / cell[0], h / cell[1])
        clipped = b[0] <= 0 or b[1] <= 0 or b[2] >= cell[0] or b[3] >= cell[1]
        if clipped:
            z = int(z * 1.8); continue
        if abs(r - frac) < 0.04:
            break
        z = max(30, int(z * r / frac))
    return z


def lstar(rgb):
    return R.lstar(rgb)


def mask_of(im):
    return R.mask_of(im)


BG = R.BG


def hsl_split(c):
    return R.hsl_split(c)


def hsl_pack(h, s, l):
    return R.hsl_pack(h, s, l)


def hsl_rgb(c):
    """packed HSL16 -> (r, g, b) 0..255: osrscache.hsl_to_rgb (client HLS) with the client palette's brightness
    curve (pow 0.8, the default brightness setting) -- the colour a face shows at brightness 128 (unlit)."""
    return tuple(int(round(255 * (max(v, 0.0) ** 0.8))) for v in OC.hsl_to_rgb(int(c)))


def jdump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o)),
                          encoding='utf-8')
