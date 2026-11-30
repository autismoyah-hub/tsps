"""female_icons.py: Part 4 (D1.4) male -> female remodelling, and Part 5 (D1.5) bank-grid icons + dialogue heads.

    P -I female_icons.py female    # -> data/female-fit.json
    P -I female_icons.py renders   # male/female close-ups, icons, chatheads -> work/fi/
    P -I female_icons.py icons     # -> data/icons.json (definition views + pixel measures)
    P -I female_icons.py board     # render/research-w1b-armour-sets/board-04-female-fit-and-bank-icons.png

Icons are drawn by the client's own icon code (research_items.exe icons: Models::inventory -> Model::light ->
icon_vertices -> Frame::draw_icon -> outline 1 + shadow 302020, bank background 3e3529), read-only use.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, os, re, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lab import lab, nearest, CACHE, LAB, SCR
from sets import SETS, ALL, LABEL, MERIDIAN, piece, mesh, TF, B, MV

sys.path.insert(0, str(B / "player-set-v5-complete"))
import itemcodec

DATA = HERE / "data"; OUT = HERE / "work/fi"; OUT.mkdir(parents=True, exist_ok=True)
RENDER = TF / "render/research-w1b-armour-sets"
ITEMS_EXE = _AP.bindir() / 'research_items.exe'
WH1 = TF / "render/equip-eclipse-warhelm-final"
WH2 = B / "val-v5-warhelm-v2"


# ----------------------------------------------------------------------------------------------- female fit
def region_stats(V, lo, hi):
    s = V[(V[:, 1] >= lo) & (V[:, 1] < hi)]
    if len(s) < 3:
        return None
    return dict(w=round(float(np.ptp(s[:, 0])), 1), d=round(float(np.ptp(s[:, 2])), 1),
                zfront=round(float(s[:, 2].min()), 1), n=int(len(s)))


def compare(m, f, slot):
    Vm = np.asarray(m["V"], float); Vf = np.asarray(f["V"], float)
    Fm = np.asarray(m["F"]); Ff = np.asarray(f["F"])
    same_topo = len(Vm) == len(Vf) and len(Fm) == len(Ff) and np.array_equal(Fm, Ff)
    same_cols = len(m["raw"]) == len(f["raw"]) and np.array_equal(np.asarray(m["raw"]), np.asarray(f["raw"]))
    out = dict(male_tris=int(len(Fm)), female_tris=int(len(Ff)), male_verts=int(len(Vm)), female_verts=int(len(Vf)),
               same_topology=bool(same_topo), same_face_colours=bool(same_cols))
    if same_topo:
        # per-axis scale + translation fit female ~ s*male + t; residual = remodelling beyond a uniform warp
        s, t = [], []
        for k in range(3):
            A_ = np.c_[Vm[:, k], np.ones(len(Vm))]
            sol = np.linalg.lstsq(A_, Vf[:, k], rcond=None)[0]
            s.append(sol[0]); t.append(sol[1])
        pred = Vm * np.array(s) + np.array(t)
        res = np.linalg.norm(Vf - pred, axis=1)
        disp = np.linalg.norm(Vf - Vm, axis=1)
        out.update(scale=[round(float(x), 3) for x in s], offset=[round(float(x), 2) for x in t],
                   disp_mean=round(float(disp.mean()), 2), disp_max=round(float(disp.max()), 1),
                   residual_mean=round(float(res.mean()), 2), residual_p90=round(float(np.percentile(res, 90)), 2),
                   moved_share=round(float((disp > 0.5).mean()), 3))
        # where the residual lives (by male height band)
        bands = {"neck/collar": (150, 175), "chest": (130, 150), "waist": (112, 130), "hips": (95, 112), "thigh": (60, 95),
                 "below": (-10, 60), "head": (175, 240)}
        out["residual_by_band"] = {n: round(float(res[(Vm[:, 1] >= lo) & (Vm[:, 1] < hi)].mean()), 2)
                                   for n, (lo, hi) in bands.items() if ((Vm[:, 1] >= lo) & (Vm[:, 1] < hi)).sum() > 2}
    bands = {"head": {"rim": None}, "body": {}, "legs": {}}
    if slot == "head":
        for nm, V in (("male", Vm), ("female", Vf)):
            lo = V[:, 1].min()
            out[f"{nm}_rim"] = dict(bottom_y=round(float(lo), 1), height=round(float(np.ptp(V[:, 1])), 1),
                                    rim=region_stats(V, lo, lo + 6), skull=region_stats(V, 175, 190))
        out["neck_drop"] = round(out["male_rim"]["bottom_y"] - out["female_rim"]["bottom_y"], 1)
    if slot == "body":
        for nm, V in (("male", Vm), ("female", Vf)):
            out[nm] = {b: region_stats(V, lo, hi) for b, (lo, hi) in
                       {"collar": (160, 175), "shoulder": (145, 165), "chest": (130, 145), "waist": (112, 126)}.items()}
            out[nm]["top_y"] = round(float(V[:, 1].max()), 1)
    if slot == "legs":
        for nm, V in (("male", Vm), ("female", Vf)):
            out[nm] = {b: region_stats(V, lo, hi) for b, (lo, hi) in
                       {"waist": (105, 120), "hips": (90, 105), "thigh": (60, 90), "shin": (20, 60)}.items()}
    return out


def do_female():
    sys.path[:0] = [str(B / "research-armour-craft"), str(TF / "tools")]
    import armlib as A
    res = {}
    for key in ALL:
        res[key] = {s: compare(mesh(key, s, 0), mesh(key, s, 1), s) for s in ("head", "body", "legs")}
        print(key, {s: (v["same_topology"], v.get("scale"), v.get("residual_mean")) for s, v in res[key].items()})
    for nm, (mp, fp) in {"warhelm_v1": (WH1 / "male-worn.bin", WH1 / "female-worn.bin"),
                         "warhelm_v2": (WH2 / "male-worn.bin", WH2 / "female-worn.bin")}.items():
        res[nm] = {"head": compare(A.worn_ours(mp), A.worn_ours(fp), "head")}
        print(nm, res[nm]["head"].get("neck_drop"), res[nm]["head"]["female_rim"])
    (DATA / "female-fit.json").write_text(json.dumps(res, indent=1))


# -------------------------------------------------------------------------------------------------- icons
REAL_ICONS = [  # (id, short label, group)
    (26382, "Torva helm", "helm"), (30750, "Oathplate helm", "helm"), (22326, "Justiciar guard", "helm"),
    (24419, "Inquisitor helm", "helm"), (27235, "Masori mask (f)", "helm"), (26241, "Virtus mask", "helm"),
    (21018, "Ancestral hat", "helm"), (23971, "Crystal helm", "helm"),
    (26384, "Torva body", "body"), (30753, "Oathplate chest", "body"), (22327, "Justiciar chest", "body"),
    (27238, "Masori body (f)", "body"), (21021, "Ancestral top", "body"), (26243, "Virtus top", "body"),
    (26386, "Torva legs", "legs"), (22328, "Justiciar legs", "legs"), (21024, "Ancestral bottom", "legs"),
    (21295, "Infernal cape", "cape"), (28951, "Dizana's quiver", "cape"), (22109, "Ava's assembler", "cape"),
    (20997, "Twisted bow", "weapon"), (25865, "Bow of faerdhinen", "weapon"), (22325, "Scythe of vitur", "weapon"),
    (27275, "Tumeken's shadow", "weapon"), (26219, "Osmumten's fang", "weapon"),
]


def ours_icons():
    """-> list of (spec, label, group, view dict)."""
    out = []
    tmp = OUT / "defs"; tmp.mkdir(exist_ok=True)
    v1 = json.loads((WH1 / "stage4-icon-view.json").read_text())
    p = tmp / "warhelm-v1.def"; p.write_bytes(itemcodec.encode(dict(model=1000000, name="Warhelm v1", **v1)))
    out.append((f"def:{p}+model:{WH1 / 'ground.bin'}", "Warhelm v1 (ours)", "helm", v1))
    j = json.loads((WH2 / "item.json").read_text())["definition"]
    v2 = dict(zoom=j["zoom"], angles=j["angles"], offset=j["offset"], ambient=0, contrast=0)
    out.append((f"def:{WH2 / 'eclipse-warhelm.def'}+model:{WH2 / 'ground.bin'}", "Warhelm v2 (ours)", "helm", v2))
    cb = json.loads((B / "weapon-caldera-bow/stage4-icon-view.json").read_text())
    p = tmp / "caldera.def"; p.write_bytes(itemcodec.encode(dict(model=1000000, name="Caldera", **cb)))
    out.append((f"def:{p}+model:{TF / 'render/weapon-caldera-bow-final/ground.bin'}", "Caldera Bow (ours)", "weapon", cb))
    for slot, nm, grp in (("helm", "Meridian helm", "helm"), ("cuirass", "Meridian cuirass", "body"), ("legs", "Meridian legs", "legs"),
                          ("gauntlets", "Meridian gauntlets", "hands"), ("boots", "Meridian boots", "feet"), ("cape", "Meridian cape", "cape")):
        d = json.loads(subprocess.run([sys.executable, "-I", str(B / "player-set-v5-complete/itemcodec.py"), "show", str(MV / slot / "item.def")],
                                      capture_output=True, text=True).stdout)
        out.append((f"def:{MV / slot / 'item.def'}+model:{MV / slot / 'inventory.bin'}", nm + " (ours)", grp,
                    dict(zoom=d["zoom"], angles=d["angles"], offset=d["offset"], ambient=d.get("ambient", 0), contrast=d.get("contrast", 0))))
    # Quiver v4 has no authored icon view: Dizana's quiver 28951's view is borrowed (stated on the board)
    dz = real_view(28951)
    p = tmp / "quiver.def"; p.write_bytes(itemcodec.encode(dict(model=1000000, name="Quiver v4", **dz)))
    out.append((f"def:{p}+model:{B / 'val-v1-smooth-rolemap/C/ground.bin'}", "Quiver v4 C (ours, Dizana view)", "cape", dz))
    return out


_views = {}


def real_view(iid):
    if iid not in _views:
        r = subprocess.run([str(LAB), CACHE, "info", f"item:{iid}"], capture_output=True, text=True)
        g = re.search(r"W1BDEF ambient=(-?\d+) contrast=(-?\d+) zoom=(\d+) angles=\[(\d+), (\d+), (\d+)\] offset=\[(-?\d+), (-?\d+)\]", r.stdout)
        a = list(map(int, g.groups()))
        _views[iid] = dict(zoom=a[2], angles=a[3:6], offset=a[6:8], ambient=a[0], contrast=a[1])
    return _views[iid]


def draw_icons(specs, bg="3e3529"):
    with TemporaryDirectory(dir=SCR) as t:
        out = Path(t) / "i.bmp"
        r = subprocess.run([str(ITEMS_EXE), CACHE, "icons", str(out), f"bg={bg}"] + specs, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stdout + r.stderr)
        with Image.open(out) as im:
            im = im.convert("RGB")
    return [im.crop((36 * k, 0, 36 * k + 36, 32)) for k in range(len(specs))], r.stdout


def icon_measure(a, b):
    """a: icon on the bank colour, b: the same icon on white -> drawn mask; measures of the 36x32 sprite."""
    A_ = np.asarray(a).astype(int); B_ = np.asarray(b).astype(int)
    m = (A_ == B_).all(2)
    ys, xs = np.nonzero(m)
    Y = 0.299 * A_[..., 0] + 0.587 * A_[..., 1] + 0.114 * A_[..., 2]
    inner = m & ~(Y < 2)                               # drop the black outline
    rgb = A_[inner]
    mx, mn = rgb.max(1), rgb.min(1)
    sat = (mx - mn) / np.maximum(mx, 1)
    from scipy import ndimage
    # accents: pixels whose chroma is far above the icon's median chroma (the one bright accent idea)
    acc = sat > max(0.35, float(np.median(sat)) + 0.25)
    return dict(px=int(m.sum()), fill=round(float(m.mean()), 3),
                box=[int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())] if len(xs) else None,
                box_fill=round(float(m.sum() / ((np.ptp(xs) + 1) * (np.ptp(ys) + 1))), 3) if len(xs) else None,
                luma_mean=round(float(Y[inner].mean()), 1), luma_range=round(float(np.percentile(Y[inner], 95) - np.percentile(Y[inner], 5)), 1),
                tones=int(len(np.unique(rgb, axis=0))), accent_share=round(float(acc.mean()), 3),
                accent_blobs=int(ndimage.label(_acc_img(inner, acc))[1]),
                dark_share=round(float((Y[inner] < 40).mean()), 3), light_share=round(float((Y[inner] > 150).mean()), 3))


def _acc_img(inner, acc):
    img = np.zeros(inner.shape, bool)
    img[inner] = acc
    return img


def do_icons():
    specs = [(f"item:{i}", lab_, g, real_view(i)) for i, lab_, g in REAL_ICONS] + ours_icons()
    a, so = draw_icons([s[0] for s in specs], "3e3529")
    b, _ = draw_icons([s[0] for s in specs], "ffffff")
    res = []
    for (spec, lab_, g, v), x, y in zip(specs, a, b):
        x.save(OUT / f"icon-{len(res):02d}.png")
        mm = icon_measure(x, y)
        res.append(dict(spec=spec, label=lab_, group=g, ours="(ours" in lab_, view=v, **mm))
        print(lab_, v, {k: mm[k] for k in ("px", "fill", "box_fill", "luma_range", "tones", "accent_share", "accent_blobs")})
    (DATA / "icons.json").write_text(json.dumps(res, indent=1))


# ------------------------------------------------------------------------------------------------ renders
def pose_cells(entries, gender, yaw, aim, focal, cell, extra=()):
    with TemporaryDirectory(dir=SCR) as t:
        out = Path(t) / "p.bmp"
        args = [str(LAB), CACHE, str(out), f"aim={aim}", f"yaw={yaw}", "pitch=128", "zoom=984", f"cell={cell[0]}x{cell[1]}",
                f"gender={gender}", *extra, *entries]
        r = subprocess.run(args, capture_output=True, text=True, env={**os.environ, "CRAFT_FOCAL": str(focal)})
        if r.returncode or "NOT APPLIED" in r.stdout:
            raise RuntimeError(r.stdout[-1500:] + r.stderr[-800:])
        with Image.open(out) as im:
            im = im.convert("RGB")
    return [im.crop((k * cell[0], 0, (k + 1) * cell[0], cell[1])) for k in range(len(entries))]


def do_renders():
    core = ["head", "body", "legs"]
    for g in (0, 1):
        ents = ["+".join(piece(k, s, g) for s in core) for k in ALL]
        for yaw, nm in ((0, "front"), (512, "side")):
            for k, c in zip(ALL, pose_cells(ents, g, yaw, 150, 2200, (200, 260))):
                c.save(OUT / f"torso-{k}-{g}-{nm}.png")
        # our two warhelms on the bare figure (their female neck guard question)
        wh = [f"model:{(WH1 / ('female-worn.bin' if g else 'male-worn.bin')).as_posix()}@head+hair+jaw",
              f"model:{(WH2 / ('female-worn.bin' if g else 'male-worn.bin')).as_posix()}@head+hair+jaw",
              piece("meridian", "head", g), "item:26382", "item:30750", "item:22326"]
        for k, c in zip(["wh1", "wh2", "mer", "torva", "oath", "just"], pose_cells(wh, g, 128, 170, 2600, (170, 190))):
            c.save(OUT / f"neck-{k}-{g}.png")
    # dialogue heads (the board's own dialogue camera: head=1, widget painter, yaw 1882, pitch 40, zoom 1800)
    heads = [f"model:{(WH1 / 'chathead-male.bin').as_posix()}@head+hair+jaw", f"model:{(WH2 / 'chathead.bin').as_posix()}@head+hair+jaw",
             f"model:{(MV / 'helm/head-0.bin').as_posix()}@head+hair+jaw", "item:26382", "item:30750", "item:22326", "item:24419", "item:27235"]
    with TemporaryDirectory(dir=SCR) as t:
        out = Path(t) / "h.bmp"
        r = subprocess.run([str(LAB), CACHE, str(out), "head=1", "draw=widget", "yaw=1882", "pitch=40", "zoom=1800", "cell=72x72", *heads],
                           capture_output=True, text=True, env={**os.environ, "CRAFT_FOCAL": "512"})
        if r.returncode:
            raise RuntimeError(r.stdout + r.stderr)
        with Image.open(out) as im:
            im = im.convert("RGB")
            for k in range(len(heads)):
                im.crop((72 * k, 0, 72 * k + 72, 72)).save(OUT / f"chat-{k}.png")
    print("renders done")


# --------------------------------------------------------------------------------------------------- board
def font(n, bold=False):
    return ImageFont.truetype(_AP.fix("<FONT_DIR>/segoeuib.ttf") if bold else _AP.fix("<FONT_DIR>/segoeui.ttf"), n)


INK, MUTED, GOLD = (236, 233, 225), (190, 190, 185), (236, 197, 121)
C_OURS, C_REAL = (231, 102, 36), (51, 140, 237)


def bank_grid(icons, scale, cols=8):
    """OSRS bank layout: 8 columns, 48 px column pitch, 36 px row pitch, items 36x32, bank brown."""
    rows = (len(icons) + cols - 1) // cols
    W, H = (cols * 48 + 12) * scale, (rows * 36 + 12) * scale
    g = Image.new("RGB", (W, H), (0x3e, 0x35, 0x29))
    for i, ic in enumerate(icons):
        x = (6 + (i % cols) * 48) * scale; y = (6 + (i // cols) * 36) * scale
        g.paste(nearest(ic, scale) if scale > 1 else ic, (x, y))
    return g


def do_board():
    FF = json.loads((DATA / "female-fit.json").read_text())
    IC = json.loads((DATA / "icons.json").read_text())
    W = 4300
    im = Image.new("RGB", (W, 4300), (22, 24, 27))
    d = ImageDraw.Draw(im)
    d.text((16, 10), "Board 04 - Female fit (male vs female worn meshes) and bank-grid icon / dialogue-head readability",
           font=font(32, True), fill=INK)
    d.text((16, 56), "Top: helm + body + legs of each set, male | female, front and side (pitch 128, hi-res lens 2200, client painter). Middle: neck/collar close-ups incl. our Warhelms. "
           "Bottom: the client's own icon code (outline 1, shadow 302020) in a simulated bank grid, 1x and 3x nearest. UNTESTED.", font=font(17), fill=MUTED)
    y = 100
    d.text((16, y), "A. Torso remodelling, male | female (front, side)", font=font(22, True), fill=INK)
    y += 36
    cw = 200 * 0.8
    for i, k in enumerate(ALL):
        x = 16 + (i % 5) * 850
        yy = y + (i // 5) * 300
        col = C_OURS if k == "meridian" else C_REAL
        d.text((x, yy), LABEL[k], font=font(17, True), fill=col)
        for j, (g, nm) in enumerate(((0, "front"), (1, "front"), (0, "side"), (1, "side"))):
            t = Image.open(OUT / f"torso-{k}-{g}-{nm}.png").resize((160, 208), Image.Resampling.LANCZOS)
            im.paste(t, (x + j * 165, yy + 26))
        b = FF[k]["body"]
        sc = b.get("scale"); r = b.get("residual_by_band", {})
        txt = (f"body: same mesh {'yes' if b['same_topology'] else 'NO'}; scale x{sc[0]:.2f} y{sc[1]:.2f} z{sc[2]:.2f}; residual {b['residual_mean']} u"
               if sc else f"body: remodelled topology ({b['male_tris']} -> {b['female_tris']} tris)")
        d.text((x, yy + 238), txt, font=font(13), fill=MUTED)
        if r:
            d.text((x, yy + 256), "residual by band: " + "  ".join(f"{n} {v}" for n, v in r.items() if n in ("neck/collar", "chest", "waist", "hips")),
                   font=font(13), fill=MUTED)
    y += 2 * 300 + 20
    d.text((16, y), "B. Neck rim / collar, male | female (hero 3/4, pitch 128): our Warhelm v1, v2, Meridian v5 vs Torva, Oathplate, Justiciar", font=font(22, True), fill=INK)
    y += 36
    names = {"wh1": ("Warhelm v1", "warhelm_v1"), "wh2": ("Warhelm v2", "warhelm_v2"), "mer": ("Meridian v5", "meridian"),
             "torva": ("Torva", "torva"), "oath": ("Oathplate", "oathplate"), "just": ("Justiciar", "justiciar")}
    for i, (k, (lab_, fk)) in enumerate(names.items()):
        x = 16 + i * 710
        col = C_OURS if k in ("wh1", "wh2", "mer") else C_REAL
        d.text((x, y), lab_, font=font(17, True), fill=col)
        for g in (0, 1):
            im.paste(Image.open(OUT / f"neck-{k}-{g}.png").resize((340, 380), Image.Resampling.LANCZOS), (x + g * 345, y + 26))
        h = FF[fk]["head"]
        d.text((x, y + 412), f"rim y m {h['male_rim']['bottom_y']} / f {h['female_rim']['bottom_y']}  (drop {h['neck_drop']:+} u)", font=font(14), fill=MUTED)
        mr, fr = h["male_rim"]["rim"], h["female_rim"]["rim"]
        d.text((x, y + 432), f"rim w x d: m {mr['w']} x {mr['d']}  f {fr['w']} x {fr['d']}   height m {h['male_rim']['height']} f {h['female_rim']['height']}",
               font=font(14), fill=MUTED)
        d.text((x, y + 452), f"same mesh: {h['same_topology']}  scale {h.get('scale')}  residual {h.get('residual_mean')}", font=font(14), fill=MUTED)
    y += 490
    # icons
    d.text((16, y - 14), "C. Bank grid (8 cols, 48 x 36 pitch, 36 x 32 items, bank brown 3e3529): 25 real endgame items, then ours (orange box). 1x native", font=font(22, True), fill=INK)
    real = [Image.open(OUT / f"icon-{i:02d}.png") for i, r in enumerate(IC) if not r["ours"]]
    ours = [Image.open(OUT / f"icon-{i:02d}.png") for i, r in enumerate(IC) if r["ours"]]
    g1 = bank_grid(real + ours, 1)
    im.paste(g1, (16, y + 40))
    # mark ours
    for j in range(len(ours)):
        i = len(real) + j
        x0 = 16 + 6 + (i % 8) * 48; y0 = y + 40 + 6 + (i // 8) * 36
        d.rectangle((x0 - 2, y0 - 2, x0 + 37, y0 + 33), outline=C_OURS)
    g3 = bank_grid(real + ours, 3)
    d.text((16 + g1.width + 40, y + 16), "3x nearest (same grid)", font=font(18, True), fill=GOLD)
    im.paste(g3, (16 + g1.width + 40, y + 44))
    for j in range(len(ours)):
        i = len(real) + j
        x0 = 16 + g1.width + 40 + (6 + (i % 8) * 48) * 3; y0 = y + 44 + (6 + (i // 8) * 36) * 3
        d.rectangle((x0 - 3, y0 - 3, x0 + 36 * 3 + 2, y0 + 32 * 3 + 2), outline=C_OURS, width=2)
    # labels list under 1x grid
    yy = y + 40 + g1.height + 14
    for i, r in enumerate(IC):
        d.text((16 + (i // 18) * 230, yy + (i % 18) * 19), f"{i + 1:2d} {r['label'][:28]}", font=font(13), fill=C_OURS if r["ours"] else MUTED)
    # dialogue heads
    hx = 16 + g1.width + 40 + g3.width + 40
    d.text((hx, y), "D. Dialogue heads (head=1, widget painter): 1x | 4x nearest", font=font(18, True), fill=GOLD)
    hl = ["Warhelm v1", "Warhelm v2", "Meridian v5", "Torva", "Oathplate", "Justiciar", "Inquisitor", "Masori (f)"]
    for k in range(8):
        t = Image.open(OUT / f"chat-{k}.png")
        yy2 = y + 40 + (k % 4) * 322
        xk = hx + (k // 4) * 470
        im.paste(t, (xk, yy2 + 110)); im.paste(nearest(t, 4), (xk + 80, yy2))
        d.text((xk + 80, yy2 + 292 - 4), hl[k], font=font(15, True), fill=C_OURS if k < 3 else C_REAL)
    # table
    ty = yy + 19 * 18 + 20
    d.text((16, ty), "E. Icon measures (client definition view + drawn sprite)", font=font(22, True), fill=INK)
    cols = ["#", "item", "zoom", "xan,yan,zan", "xof,yof", "px", "box fill", "luma range", "tones", "accent %", "accent blobs", "dark %", "light %"]
    cw_ = [40, 300, 70, 140, 90, 60, 90, 100, 70, 90, 110, 80, 80]
    xx = 16
    for c, w in zip(cols, cw_):
        d.text((xx, ty + 36), c, font=font(14, True), fill=GOLD); xx += w
    for i, r in enumerate(IC):
        v = r["view"]
        vals = [i + 1, r["label"][:34], v["zoom"], ",".join(map(str, v["angles"])), ",".join(map(str, v["offset"])), r["px"], r["box_fill"],
                r["luma_range"], r["tones"], round(100 * r["accent_share"], 1), r["accent_blobs"], round(100 * r["dark_share"]), round(100 * r["light_share"])]
        xx = 16
        for val, w in zip(vals, cw_):
            d.text((xx, ty + 60 + 21 * i), str(val), font=font(13), fill=C_OURS if r["ours"] else INK); xx += w
    im = im.crop((0, 0, W, max(ty + 80 + 21 * len(IC), y + 40 + 4 * 322) + 20))
    im.save(RENDER / "board-04-female-fit-and-bank-icons.png")
    print("board", im.size)


if __name__ == "__main__":
    {"female": do_female, "icons": do_icons, "renders": do_renders, "board": do_board}[sys.argv[1]]()
