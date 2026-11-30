"""ground_vs_worn.py: Part 1 (D1.1) forensic ablation of "the helmets appear better as ground objects than worn".

Every picture is the client's own code (w1b_lab.exe: Model::combine weld, Model::light, the actor priority painter;
live_ground.exe for the reproduction check). Run with -I from anywhere:
    P -I ground_vs_worn.py render     # all cells + metrics -> data/ground-vs-worn.json, work/gvw/*.png
    P -I ground_vs_worn.py light      # analytic per-face light of worn vs ground light on every helm mesh
    P -I ground_vs_worn.py weld       # helm/body coincident-vertex census (what Model::combine welds)
    P -I ground_vs_worn.py board      # render/research-w1b-armour-sets/board-01-ground-vs-worn-mystery.png

THE CHAIN (S0 -> S7): S0 reproduces the sitting-j board's GROUND cell (live_ground's close camera, inventory mesh,
ground light, green tiles); each later step changes ONE variable, ending at the board's WORN HERO cell conditions.
THE FLIPS (F*): from the worn hero baseline W (= S7), each single variable is put back to its ground value alone.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, math, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lab import (lab, boxes, live_ground, mask, nearest, WORN_LIGHT, ground_light, G_DIST, G_PITCH, BODY_ALL)

TF = HERE.parents[1]
B = TF / "builds"
OUT = HERE / "work/gvw"
OUT.mkdir(parents=True, exist_ok=True)
DATA = HERE / "data"
RENDER = TF / "render/research-w1b-armour-sets"

GREEN = "587d4a"          # live_ground tile (sampled from its own output)
DARK = "302b25"           # asset_pose / sitting-j board cell background
GYAW = 27                 # live_ground eye (28, -278, -340): 4.7 deg right of front (verified below)
HERO_YAW = 128            # sitting-j "Hero" row
G_FOCAL = 700

# key: (label, worn entry piece, ground entry piece, (amb, con) of the definition, matching set body pieces)
HELMS = {
    "warhelm_v1": ("[quoted words withheld]",
                   f"model:{(TF/'render/equip-eclipse-warhelm-final/male-worn.bin').as_posix()}@head+hair+jaw",
                   f"model:{(TF/'render/equip-eclipse-warhelm-final/ground.bin').as_posix()}", (0, 0),
                   "item:26384+item:26386"),
    "warhelm_v2": ("[quoted words withheld]",
                   f"model:{(B/'val-v5-warhelm-v2/male-worn.bin').as_posix()}@head+hair+jaw",
                   f"model:{(B/'val-v5-warhelm-v2/ground.bin').as_posix()}", (0, 0),
                   "item:26384+item:26386"),
    "meridian_v5": ("Meridian helm v5 (fashionscape Yes)",
                    f"model:{(B/'meridian-helm-v5-astra/meridian-helm-v5-astra-labelled.bin').as_posix()}@head+hair+jaw",
                    f"model:{(B/'player-set-v5-complete/completed/helm/inventory.bin').as_posix()}", (0, 0),
                    "+".join(f"model:{(B/p).as_posix()}@{s}" for p, s in [
                        ("meridian-cuirass-v5/meridian-cuirass-v5-labelled.bin", "body+arms"),
                        ("meridian-legs-v5/meridian-legs-v5-labelled.bin", "legs")])),
    "torva": ("Torva full helm 26382", "item:26382", "model:inv=26382", (0, 0), "item:26384+item:26386"),
    "oathplate": ("Oathplate helm 30750", "item:30750", "model:inv=30750", (10, 75), "item:30753+item:30756"),
    "justiciar": ("Justiciar faceguard 22326", "item:22326", "model:inv=22326", (0, 0), "item:22327+item:22328"),
}


def ground_piece(g):
    return f"{g}@head+{BODY_ALL.split('head+')[1]}"


def worn_alone(w):
    """the worn helm with every body kit hidden (the helm alone, in worn space)."""
    if w.startswith("item:"):
        return f"{w}@head+{BODY_ALL.split('head+')[1]}"
    return w.split("@")[0] + "@" + BODY_ALL


# ------------------------------------------------------------------------------------------------- cells
CELL = (150, 150)


def conditions(key):
    """-> ordered dict name -> condition dict. Each condition: mesh (ground|worn), body (none|bare|set), light
    (ground|worn), bg, yaw, pitch, dist, focal."""
    amb, con = HELMS[key][3]
    S0 = dict(mesh="ground", body="none", light="ground", bg=GREEN, yaw=GYAW, pitch=G_PITCH, dist=G_DIST, focal=G_FOCAL)
    steps = [("S0 board ground cell", {}),
             ("S1 mesh: worn model", dict(mesh="worn")),
             ("S2 background: dark", dict(bg=DARK)),
             ("S3 light: player light", dict(light="worn")),
             ("S4 yaw: hero 3/4", dict(yaw=HERO_YAW)),
             ("S5 pitch: level (0)", dict(pitch=0)),
             ("S6 body: bare red shirt", dict(body="bare")),
             ("S7 lens: board worn (d300 f512)", dict(dist=300, focal=512))]
    out, cur = {}, dict(S0)
    for name, ch in steps:
        cur = {**cur, **ch}
        out[name] = dict(cur)
    W = dict(cur)
    flips = [("F1 W + ground light", dict(light="ground")),
             ("F2 W + ground pitch 39deg", dict(pitch=G_PITCH)),
             ("F3 W + no body", dict(body="none")),
             ("F4 W + green ground", dict(bg=GREEN)),
             ("F5 W + matching set body", dict(body="set")),
             ("F6 W + set + ground light", dict(body="set", light="ground")),
             ("F7 W + set + pitch 39deg", dict(body="set", pitch=G_PITCH))]
    for name, ch in flips:
        out[name] = {**W, **ch}
    return out


def entry_for(key, c):
    label, worn, ground, _, setp = HELMS[key]
    if c["mesh"] == "ground":
        return ground_piece(ground)
    if c["body"] == "none":
        return worn_alone(worn)
    if c["body"] == "bare":
        return worn
    return worn + "+" + setp


def render_cell(key, c, aim, bg=None):
    amb, con = HELMS[key][3]
    light = ground_light(amb, con) if c["light"] == "ground" else WORN_LIGHT
    cells, out = lab([entry_for(key, c)], yaw=c["yaw"], pitch=c["pitch"], dist=c["dist"], focal=c["focal"], aim=aim,
                     cell=CELL, light=light, bg=bg or c["bg"])
    return cells[0], out


def helm_mask(key, c, aim):
    """pixels covered by the helm ALONE under this camera (two backgrounds -> exact coverage)."""
    c2 = {**c, "body": "none"}
    a, _ = render_cell(key, c2, aim, "000000")
    b, _ = render_cell(key, c2, aim, "ffffff")
    return (np.asarray(a) == np.asarray(b)).all(2), a


def luma(a):
    a = np.asarray(a).astype(float)
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def metrics(img, m, bgcol, solo):
    """measures of the helm's pixels in this picture."""
    Y = luma(img)
    ys, xs = np.nonzero(m)
    if not len(xs):
        return {}
    inside = Y[m]
    # ring of pixels just outside the helm silhouette
    from scipy import ndimage
    ring = ndimage.binary_dilation(m, iterations=2) & ~m
    rim = ndimage.binary_erosion(m, iterations=1)
    edge_in = m & ~rim
    rgb = np.asarray(img).astype(int)
    changed = (np.abs(rgb - np.asarray(solo).astype(int)).sum(2) > 0) & m
    h = ys.max() - ys.min() + 1
    top = Y[m & (np.arange(Y.shape[0])[:, None] < ys.min() + h / 3)]
    mid = Y[m & (np.arange(Y.shape[0])[:, None] >= ys.min() + h / 3) & (np.arange(Y.shape[0])[:, None] < ys.min() + 2 * h / 3)]
    return dict(px=int(m.sum()), h=int(h), w=int(xs.max() - xs.min() + 1),
                mean=round(float(inside.mean()), 1), p5=round(float(np.percentile(inside, 5)), 1),
                p95=round(float(np.percentile(inside, 95)), 1),
                range=round(float(np.percentile(inside, 95) - np.percentile(inside, 5)), 1),
                std=round(float(inside.std()), 1), tones=int(len(np.unique(rgb[m], axis=0))),
                top=round(float(top.mean()), 1) if len(top) else None, mid=round(float(mid.mean()), 1) if len(mid) else None,
                edge_sep=round(float(abs(Y[edge_in].mean() - Y[ring].mean())), 1),
                overpaint=round(float(changed.mean() / max(m.mean(), 1e-9)), 4))


def body_ratio(img, m, bgcol):
    """helm width / shoulder width (px): drawn pixels of the whole figure vs the helm."""
    a = np.asarray(img).astype(int)
    b = np.array([int(bgcol[i:i + 2], 16) for i in (0, 2, 4)])
    fig = np.abs(a - b).sum(2) > 0
    ys, xs = np.nonzero(m)
    hw = xs.max() - xs.min() + 1
    rows = [r for r in range(ys.max() + 1, a.shape[0]) if fig[r].any()]
    if not rows:
        return None
    widths = [np.ptp(np.nonzero(fig[r])[0]) + 1 for r in rows]
    return dict(helm_w=int(hw), shoulder_w=int(max(widths)), ratio=round(hw / max(widths), 3))


def do_render():
    res = {}
    for key in HELMS:
        # aim: the ground mesh sits on the tile (live_ground target 4 u up); the worn helm is aimed so that its
        # centre lands where the ground mesh's centre lands (same framing for every step).
        _, out_g = lab([ground_piece(HELMS[key][2])], cell=(8, 8))
        _, out_w = lab([worn_alone(HELMS[key][1])], cell=(8, 8))
        gb, wb = boxes(out_g)[-1], boxes(out_w)[-1]
        gc = -(gb[0][1] + gb[1][1]) / 2
        wc = -(wb[0][1] + wb[1][1]) / 2
        off = gc - 4
        R = dict(ground_box=gb, worn_box=wb, cells={})
        for name, c in conditions(key).items():
            aim = 4 if c["mesh"] == "ground" else round(wc - off)
            img, _ = render_cell(key, c, aim)
            m, solo = helm_mask(key, c, aim) if c["mesh"] == "worn" else (None, None)
            if m is None:
                a, _ = render_cell(key, c, aim, "000000"); b, _ = render_cell(key, c, aim, "ffffff")
                m = (np.asarray(a) == np.asarray(b)).all(2); solo = img
            if c["mesh"] == "worn" and c["body"] == "none":
                solo = img
            elif c["mesh"] == "worn":
                solo_c, _ = render_cell(key, {**c, "body": "none"}, aim)
                solo = solo_c
            mt = metrics(img, m, c["bg"], solo)
            if c["body"] != "none":
                mt["body"] = body_ratio(img, m, c["bg"])
            fn = f"{key}--{name.split()[0]}.png"
            img.save(OUT / fn)
            Image.fromarray((m * 255).astype(np.uint8)).save(OUT / ("mask-" + fn))
            R["cells"][name] = dict(cond=c, aim=aim, file=fn, metrics=mt)
            print(key, name, mt)
        # what the owner saw: sitting-j board crops are the reference; and the IN-GAME view at default zoom
        game = {}
        for nm, c in [("game ground", dict(mesh="ground", body="none", light="ground", bg=GREEN, yaw=0, pitch=256, dist=1368, focal=256)),
                      ("game worn", dict(mesh="worn", body="bare", light="worn", bg=GREEN, yaw=0, pitch=256, dist=1368, focal=256)),
                      ("game worn set", dict(mesh="worn", body="set", light="worn", bg=GREEN, yaw=0, pitch=256, dist=1368, focal=256))]:
            aim = 4 if c["mesh"] == "ground" else round(wc)
            amb, con = HELMS[key][3]
            light = ground_light(amb, con) if c["light"] == "ground" else WORN_LIGHT
            cells, _ = lab([entry_for(key, c)], yaw=c["yaw"], pitch=c["pitch"], dist=c["dist"], focal=c["focal"],
                           aim=aim, cell=(40, 40), light=light, bg=c["bg"])
            cells[0].save(OUT / f"{key}--{nm.replace(' ', '_')}.png")
            a, _ = lab([entry_for(key, {**c, 'body': 'none'}) if c["mesh"] == "worn" else entry_for(key, c)], yaw=c["yaw"],
                       pitch=c["pitch"], dist=c["dist"], focal=c["focal"], aim=aim, cell=(40, 40), light=light, bg="000000")
            b, _ = lab([entry_for(key, {**c, 'body': 'none'}) if c["mesh"] == "worn" else entry_for(key, c)], yaw=c["yaw"],
                       pitch=c["pitch"], dist=c["dist"], focal=c["focal"], aim=aim, cell=(40, 40), light=light, bg="ffffff")
            mm = (np.asarray(a[0]) == np.asarray(b[0])).all(2)
            game[nm] = dict(px=int(mm.sum()), h=int(np.ptp(np.nonzero(mm)[0]) + 1) if mm.any() else 0)
        R["game"] = game
        res[key] = R
    (DATA / "ground-vs-worn.json").write_text(json.dumps(res, indent=1))


FAIR = [(0, "pitch 0 (board)"), (128, "pitch 128 (game min)"), (256, "pitch 256 (game mid)")]


def do_fair():
    """each helm worn on its matching set at the board's lens and hero yaw, at the game's own pitches."""
    for key in HELMS:
        _, out_w = lab([worn_alone(HELMS[key][1])], cell=(8, 8))
        wb = boxes(out_w)[-1]
        aim = round(-(wb[0][1] + wb[1][1]) / 2) - 14
        for p, _ in FAIR:
            for bg in (DARK, GREEN):
                c = dict(mesh="worn", body="set", light="worn", bg=bg, yaw=HERO_YAW, pitch=p, dist=300, focal=512)
                img, _ = render_cell(key, c, aim)
                img.save(OUT / f"fair-{key}-{p}-{bg}.png")
    print("fair done")


def validate():
    """S0 against the installed live_ground.exe: the middle slot of item:N item:ID item:N."""
    rep = {}
    for key in ("torva", "justiciar", "oathplate"):
        iid = HELMS[key][1][5:]
        live = np.asarray(live_ground(["item:22326", f"item:{iid}", "item:22326"])).astype(int)
        best = None
        for yaw in (GYAW, 2048 - GYAW):
            c = dict(conditions(key)["S0 board ground cell"], yaw=yaw)
            amb, con = HELMS[key][3]
            a, _ = lab([entry_for(key, c)], yaw=yaw, pitch=c["pitch"], dist=c["dist"], focal=G_FOCAL, aim=4,
                       cell=(766, 210), light=ground_light(amb, con), bg="000000")
            b, _ = lab([entry_for(key, c)], yaw=yaw, pitch=c["pitch"], dist=c["dist"], focal=G_FOCAL, aim=4,
                       cell=(766, 210), light=ground_light(amb, con), bg="ffffff")
            A = np.asarray(a[0]).astype(int); m = (A == np.asarray(b[0]).astype(int)).all(2)
            ys, xs = np.nonzero(m)
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    d = np.abs(live[ys + dy, xs + dx] - A[ys, xs]).sum(1)
                    s = dict(yaw=yaw, dx=dx, dy=dy, exact=round(float((d == 0).mean()), 3),
                             within12=round(float((d <= 12).mean()), 3), mean_abs_rgb=round(float(d.mean() / 3), 2), px=int(m.sum()))
                    if best is None or s["within12"] > best["within12"]:
                        best = s
        rep[key] = best
        print("validate", key, best)
    (DATA / "ground-validate.json").write_text(json.dumps(rep, indent=1))


# ------------------------------------------------------------------------------------------- analytic light
def do_light():
    """Per-face client lighting (Model::light arithmetic, smooth vertex normals) of each helm mesh under the
    player light and the ground light; area-weighted brightness by surface orientation."""
    sys.path[:0] = [str(B / "research-armour-craft"), str(TF / "tools")]
    import armlib as A
    meshes = {"warhelm_v1": A.worn_ours(TF / "render/equip-eclipse-warhelm-final/male-worn.bin"),
              "warhelm_v2": A.worn_ours(B / "val-v5-warhelm-v2/male-worn.bin"),
              "meridian_v5": A.worn_ours(B / "meridian-helm-v5-astra/meridian-helm-v5-astra-labelled.bin"),
              "torva": A.worn_real(26382), "oathplate": A.worn_real(30750), "justiciar": A.worn_real(22326)}
    res = {}
    for key, m in meshes.items():
        V = np.asarray(m["V"], float).copy(); F = np.asarray(m["F"], int)
        Vc = V.copy(); Vc[:, 1] *= -1           # back to client coords (y down) for the light arithmetic
        keep = m["keep"] & ~A.wearer(m)
        tri = Vc[F]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        area = np.linalg.norm(n, axis=1) / 2
        nn = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        vn = np.zeros_like(Vc)
        for k in range(3):
            np.add.at(vn, F[:, k], nn)
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
        out = {}
        for nm, (amb, con, *d) in (("worn", WORN_LIGHT), ("ground", ground_light(*HELMS[key][3]))):
            d = np.array(d, float); L = int(math.sqrt((d * d).sum()))
            den = con * L / 256
            br = amb + (vn @ d) * 256 / den                       # per vertex, brightness /128 = factor on L
            fb = np.clip(br[F].mean(1), 2, 126) / 128
            out[nm] = fb
        # orientation classes (client y down: up-facing normal has y < 0); front = -z
        up = nn[:, 1] < -0.6; front = nn[:, 2] < -0.5; side = np.abs(nn[:, 0]) > 0.6; back = nn[:, 2] > 0.5
        def w(x, s):
            s = s & keep
            return round(float((x[s] * area[s]).sum() / max(area[s].sum(), 1e-9)), 3)
        rr = {}
        for cls, s in (("all", np.ones(len(F), bool)), ("up", up), ("front", front), ("side", side), ("back", back)):
            rr[cls] = dict(area_share=round(float(area[s & keep].sum() / area[keep].sum()), 3),
                           worn=w(out["worn"], s), ground=w(out["ground"], s))
        rr["front_minus_up"] = dict(worn=round(rr["front"]["worn"] - rr["up"]["worn"], 3),
                                    ground=round(rr["front"]["ground"] - rr["up"]["ground"], 3))
        # projected screen height vs camera pitch (y up, z: + = rear): a rear-swept crest rises on screen as the
        # camera climbs. sweep = mean z of the top 12 u of the helm relative to the mean z of the face band.
        Vu = V[keep.nonzero()[0]] if False else V[np.unique(F[keep])]
        ph = {}
        for deg in (0, 22.5, 39.2, 45, 67.5):
            p = math.radians(deg)
            s = Vu[:, 1] * math.cos(p) + Vu[:, 2] * math.sin(p)
            ph[str(deg)] = round(float(np.ptp(s)), 1)
        ytop = Vu[:, 1].max()
        top = Vu[Vu[:, 1] >= ytop - 12]
        face = Vu[(Vu[:, 1] > 170) & (Vu[:, 1] < 185)]
        rr["projected_height_u"] = ph
        rr["height_gain_0_to_39"] = round(ph["39.2"] / ph["0"], 3)
        rr["crest_sweep_u"] = round(float(top[:, 2].mean() - face[:, 2].mean()), 1)
        rr["extent_u"] = [round(float(x), 1) for x in np.ptp(Vu, 0)]
        res[key] = rr
        print(key, rr)
    (DATA / "light-analytic.json").write_text(json.dumps(res, indent=1))


# ------------------------------------------------------------------------------------------------- weld
def do_weld():
    """Model::combine merges vertices with equal integer coordinates across ALL parts (src/model_merge.rs).
    Count helm vertices that coincide with a body-kit vertex of the standard figure (or of the matching set)."""
    sys.path[:0] = [str(B / "research-armour-craft"), str(TF / "tools")]
    import armlib as A
    kitsj = json.loads((TF / "author-pack/labels/body-kits.json").read_text())["slots"]
    kitV = {k: np.rint(np.array(kitsj[k]["vertices"], float)).astype(int) for k in ("body", "arms", "legs", "hands", "feet")}
    meshes = {"warhelm_v1": A.worn_ours(TF / "render/equip-eclipse-warhelm-final/male-worn.bin"),
              "warhelm_v2": A.worn_ours(B / "val-v5-warhelm-v2/male-worn.bin"),
              "meridian_v5": A.worn_ours(B / "meridian-helm-v5-astra/meridian-helm-v5-astra-labelled.bin"),
              "torva": A.worn_real(26382), "oathplate": A.worn_real(30750), "justiciar": A.worn_real(22326)}
    sets = {"torva": [26384, 26386], "oathplate": [30753, 30756], "justiciar": [22327, 22328],
            "warhelm_v1": [26384, 26386], "warhelm_v2": [26384, 26386],
            "meridian_v5": [B / "meridian-cuirass-v5/meridian-cuirass-v5-labelled.bin"]}
    res = {}
    for key, m in meshes.items():
        H = np.rint(np.asarray(m["V"], float)).astype(int)
        hs = {tuple(v) for v in H}
        within = len(H) - len(hs)
        bare = set()
        for k, V in kitV.items():
            bare |= {tuple(v) for v in V}
        st = set()
        for s in sets[key]:
            mm = A.worn_real(s) if isinstance(s, int) else A.worn_ours(s)
            st |= {tuple(v) for v in np.rint(np.asarray(mm["V"], float)).astype(int)}
        lowest = H[:, 1].min()
        rim = {tuple(v) for v in H if v[1] <= lowest + 3}
        res[key] = dict(helm_vertices=int(len(H)), duplicate_positions_inside_helm=int(within),
                        coincident_with_bare_body=len(hs & bare), coincident_with_matching_set=len(hs & st),
                        rim_vertices=len(rim), helm_bottom_y=int(lowest))
        print(key, res[key])
    (DATA / "weld-census.json").write_text(json.dumps(res, indent=1))


# ------------------------------------------------------------------------------------------------- board
def font(n, bold=False):
    try:
        return ImageFont.truetype(_AP.fix("<FONT_DIR>/segoeuib.ttf") if bold else _AP.fix("<FONT_DIR>/segoeui.ttf"), n)
    except OSError:
        return ImageFont.load_default()


SHORT = {"warhelm_v1": "Warhelm v1 (Rework)", "warhelm_v2": "Warhelm v2 (Usable)", "meridian_v5": "Meridian v5 (Yes)",
         "torva": "Torva 26382", "oathplate": "Oathplate 30750", "justiciar": "Justiciar 22326"}
OURS, REAL = ["warhelm_v1", "warhelm_v2", "meridian_v5"], ["torva", "oathplate", "justiciar"]
C_OURS, C_REAL = (231, 102, 36), (51, 140, 237)          # dataviz dark slots 2 / 1 (validated: ALL CHECKS PASS)
INK, MUTED, GOLD = (236, 233, 225), (190, 190, 185), (236, 197, 121)


def chart(d, x, y, w, h, title, steps, vals_o, vals_r, unit):
    """grouped horizontal bars, one row per step, ours vs real; zero line; value labels at bar ends."""
    d.text((x, y), title, font=font(19, True), fill=INK)
    y0 = y + 34
    vmax = max(1.0, max(abs(v) for v in vals_o + vals_r))
    lab_w = 230
    zx = x + lab_w + (w - lab_w) // 2
    half = (w - lab_w) // 2 - 50
    rh = (h - 40) // len(steps)
    d.line((zx, y0 - 4, zx, y0 + rh * len(steps)), fill=(90, 92, 96), width=1)
    for i, s in enumerate(steps):
        yy = y0 + i * rh
        d.text((x, yy + rh // 2 - 10), s, font=font(15), fill=MUTED)
        for j, (v, col) in enumerate(((vals_o[i], C_OURS), (vals_r[i], C_REAL))):
            by = yy + 4 + j * (rh // 2 - 2)
            bh = rh // 2 - 6
            L = int(half * abs(v) / vmax)
            if v >= 0:
                d.rounded_rectangle((zx, by, zx + max(L, 1), by + bh), radius=3, fill=col)
                d.text((zx + L + 5, by - 3), f"{v:+.1f}", font=font(14), fill=INK)
            else:
                d.rounded_rectangle((zx - max(L, 1), by, zx, by + bh), radius=3, fill=col)
                tw = d.textlength(f"{v:+.1f}", font=font(14))
                d.text((zx - L - 5 - tw, by - 3), f"{v:+.1f}", font=font(14), fill=INK)
    d.text((x + lab_w, y0 + rh * len(steps) + 4), unit, font=font(14), fill=MUTED)


def do_board():
    res = json.loads((DATA / "ground-vs-worn.json").read_text())
    light = json.loads((DATA / "light-analytic.json").read_text())
    weld = json.loads((DATA / "weld-census.json").read_text())
    names = list(conditions("torva").keys())
    K = 2
    cw, ch = CELL[0] * K, CELL[1] * K
    lw, top, gap = 260, 200, 6
    W = lw + len(names) * (cw + gap) + 20
    rowh = ch + 34
    yb = top + len(HELMS) * rowh + 20
    Hh = yb + 3200
    im = Image.new("RGB", (W, Hh), (22, 24, 27))
    d = ImageDraw.Draw(im)
    d.text((16, 10), "Board 01 - Why the helms look better on the ground than worn: single-variable ablation in the client's own renderer",
           font=font(32, True), fill=INK)
    d.text((16, 56), "S0 = the Sitting-j GROUND cell (live_ground close camera: pitch 39 deg, d440 f700; ground light 64+amb / 768+con from (-50,-10,-50); green tiles; inventory mesh). "
           "S1..S7 each change ONE thing; S7 = the board's WORN HERO cell (pitch 0, player light 64/850 from (-30,-50,-30), red shirt).",
           font=font(17), fill=MUTED)
    d.text((16, 80), "F1..F7 start from S7 and change ONE thing back (or add the matching set). Cells: native client pixels, 2x nearest. Under each cell: "
           "helm luma mean | p5-p95 range | edge separation | % helm pixels painted over by the body | helm width / shoulder width.",
           font=font(17), fill=MUTED)
    d.text((16, 106), "UNTESTED (owner verdict is the only acceptance). Ours = orange labels, real = blue.",
           font=font(17, True), fill=GOLD)
    for j, n in enumerate(names):
        x = lw + j * (cw + gap)
        col = GOLD if n.startswith("S") else (140, 200, 236)
        a, b = n.split(" ", 1)
        d.text((x + 4, 146), a, font=font(21, True), fill=col)
        d.text((x + 4, 172), b, font=font(15), fill=col)
    for i, (key, R) in enumerate(res.items()):
        y = top + i * rowh
        col = C_OURS if key in OURS else C_REAL
        d.text((14, y + 6), SHORT[key], font=font(20, True), fill=col)
        l = light[key]
        lines = [f"light x L, front faces:", f"  worn {l['front']['worn']:.2f}  ground {l['front']['ground']:.2f}",
                 f"up-facing area {100 * l['up']['area_share']:.0f}%",
                 f"height gain 0->39deg: x{l['height_gain_0_to_39']:.2f}", f"crest sweep {l['crest_sweep_u']:+.0f} u (+ = rear)",
                 f"neck verts welded: {weld[key]['coincident_with_bare_body']}",
                 f"in-game size: {R['game']['game ground']['h']} px (ground)", f"               {R['game']['game worn']['h']} px (worn)"]
        for k, t in enumerate(lines):
            d.text((14, y + 40 + 22 * k), t, font=font(15), fill=MUTED)
        for j, n in enumerate(names):
            c = R["cells"][n]
            x = lw + j * (cw + gap)
            im.paste(nearest(Image.open(OUT / c["file"]), K), (x, y))
            mt = c["metrics"]
            txt = f"{mt['mean']:.0f} | {mt['range']:.0f} | {mt['edge_sep']:.0f} | {100 * mt['overpaint']:.0f}%"
            if mt.get("body"):
                txt += f" | {mt['body']['ratio']:.2f}"
            d.text((x + 3, y + ch + 4), txt, font=font(15), fill=(220, 220, 214))
    # ---------------- lower left: effect sizes
    d.line((10, yb - 8, W - 10, yb - 8), fill=(60, 64, 68), width=2)
    steps = [n for n in names if n != names[0]]
    def delta(f, n, grp):
        base = "S7 lens: board worn (d300 f512)" if n.startswith("F") else names[names.index(n) - 1]
        return sum(res[k]["cells"][n]["metrics"][f] - res[k]["cells"][base]["metrics"][f] for k in grp) / len(grp)
    short = [n.split(":")[0] if ":" in n else n for n in steps]
    short = [n.replace("W + ", "+").replace(" (d300 f512)", "")[:30] for n in steps]
    cx = 16
    d.text((cx, yb), "Effect of each single change on the helm (mean of 3 ours vs 3 real; S rows vs previous step, F rows vs S7)",
           font=font(22, True), fill=INK)
    d.rounded_rectangle((cx, yb + 40, cx + 18, yb + 54), radius=3, fill=C_OURS)
    d.text((cx + 26, yb + 34), "ours (Warhelm v1, v2, Meridian v5)", font=font(16), fill=INK)
    d.rounded_rectangle((cx + 340, yb + 40, cx + 358, yb + 54), radius=3, fill=C_REAL)
    d.text((cx + 366, yb + 34), "real (Torva, Oathplate, Justiciar)", font=font(16), fill=INK)
    chart(d, cx, yb + 70, 700, 1500, "Helm height on screen (px)", short,
          [delta("h", n, OURS) for n in steps], [delta("h", n, REAL) for n in steps], "px of a ~60-100 px helm")
    chart(d, cx + 720, yb + 70, 700, 1500, "Face-band brightness (luma, middle third)", short,
          [delta("mid", n, OURS) for n in steps], [delta("mid", n, REAL) for n in steps], "luma 0-255")
    chart(d, cx + 1440, yb + 70, 700, 1500, "Silhouette vs surroundings (edge luma step)", short,
          [delta("edge_sep", n, OURS) for n in steps], [delta("edge_sep", n, REAL) for n in steps], "luma 0-255")
    # ---------------- lower right: fair worn view at the game's pitches
    fx = cx + 2180
    d.text((fx, yb), "Worn on its matching set at the GAME's pitches (board lens, hero yaw; dark | green)",
           font=font(22, True), fill=INK)
    d.text((fx, yb + 30), "The game camera never goes below pitch 128 (22.5 deg). The board's worn rows used pitch 0. v1/v2 on Torva body+legs: they have no set.",
           font=font(15), fill=MUTED)
    tw = 300
    for i, key in enumerate(HELMS):
        yy = yb + 90 + i * (tw + 12)
        d.text((fx, yy + 130), SHORT[key], font=font(16, True), fill=C_OURS if key in OURS else C_REAL)
        for j, (p, lbl) in enumerate(FAIR):
            for k, bg in enumerate((DARK, GREEN)):
                xx = fx + 190 + j * (2 * tw + 12) + k * tw
                im.paste(nearest(Image.open(OUT / f"fair-{key}-{p}-{bg}.png"), 2), (xx, yy))
                if i == 0 and k == 0:
                    d.text((xx, yy - 24), lbl, font=font(15, True), fill=GOLD)
    # ---------------- bottom: what the owner saw, and the in-game default zoom
    yo = yb + 90 + 6 * (tw + 12) + 20
    d.text((cx, yo), "What the owner was shown in Sitting j (crop of the review board, unscaled): hero 3x (nearest-magnified, pitch 0) above, ground drop (native pixels, pitch 39) below",
           font=font(19, True), fill=INK)
    sj = Image.open(_AP.fix("<REVIEW_DIR>/sittings/2026-11-30-j/v5-warhelm-board.png"))
    hero = sj.crop((180, 236, 1302, 620)); gnd = sj.crop((180, 2925, 1302, 3100))
    im.paste(hero, (cx, yo + 34)); im.paste(gnd, (cx, yo + 34 + hero.height + 6))
    gx = cx + hero.width + 40
    d.text((gx, yo + 34), "The same six at the game's DEFAULT zoom (pitch 256, focal 256): ground | worn | worn on set, 4x nearest",
           font=font(17, True), fill=INK)
    for i, key in enumerate(HELMS):
        xx = gx + (i % 3) * 540
        yy = yo + 70 + (i // 3) * 210
        d.text((xx, yy), SHORT[key], font=font(15, True), fill=C_OURS if key in OURS else C_REAL)
        for j, nm in enumerate(("game_ground", "game_worn", "game_worn_set")):
            im.paste(nearest(Image.open(OUT / f"{key}--{nm}.png"), 4), (xx + j * 168, yy + 22))
    cx2 = gx + 3 * 540 + 20
    d.text((cx2, yo + 34), "What the cells show (UNTESTED until the owner judges)", font=font(22, True), fill=GOLD)
    findings = [
        "1. CAMERA PITCH is the largest single change, and it hits OUR helms hardest. The judged worn rows used pitch 0, a",
        "   level camera the game never uses (its pitch is 128..383). Going 39 -> 0 deg: ours lose 16-21 px of height",
        "   (~20%) and 23 luma in the face band; Torva/Justiciar lose <=2 px. Our horns and crests sweep backwards",
        "   (projected height x1.17-1.20 from 0 to 39 deg; Torva x0.87, Justiciar x1.09), so they read tall only from above.",
        "2. LIGHT: ground light comes from the side (-50,-10,-50), the player light from above (-30,-50,-30). Front faces",
        "   get 0.75-0.85 of their L on the ground vs 0.58-0.74 worn - for every helm, real and ours. Ours have the least",
        "   up-facing area to catch the top light (v2 7.6%, v5 9.3% vs Torva 14.8%, Oathplate 16.6%).",
        "3. BACKGROUND: the board's dark cell cuts silhouette separation by 20-26 luma for all helms (v2: 62 -> 2).",
        "4. BODY: the red shirt does not change helm pixels (<=7% painted over), but it sets the scale cue: helm width /",
        "   shoulder width on the shirt is 0.52-0.56 for ours vs 0.43 Torva, 0.44 Justiciar (Oathplate 0.53).",
        "5. WELD: Torva, Justiciar, Oathplate and Meridian v5 build the torso kit's 4 neck-ring vertices into the helm, so",
        "   the client welds helm to neck and platebody; Warhelm v2 has none (open neck).",
        "6. IN GAME at default zoom a dropped helm and a worn helm are the same 6-11 px: neither is 'seen better' there.",
    ]
    for k, t in enumerate(findings):
        d.text((cx2, yo + 74 + 25 * k), t, font=font(16), fill=INK)
    im = im.crop((0, 0, W, yo + 34 + hero.height + gnd.height + 30))
    im.save(RENDER / "board-01-ground-vs-worn-mystery.png")
    print("board", im.size)


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"render": do_render, "light": do_light, "weld": do_weld, "board": do_board, "validate": validate, "fair": do_fair}[cmd]()
