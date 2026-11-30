"""soft_gear.py: Part 3 (D1.3) soft gear: capes, quivers, assemblers, robes vs Meridian Quiver v4.

    P -I soft_gear.py measure   # -> data/soft-gear.json
    P -I soft_gear.py render    # client renders + wire/label/priority views -> work/soft/
    P -I soft_gear.py board     # render/research-w1b-armour-sets/board-03-soft-gear-cloth-quivers.png
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, math, re, sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lab import lab, nearest, boxes, ground_light, BODY_ALL
from sets import TF, B

sys.path[:0] = [str(B / "research-armour-craft"), str(TF / "tools")]
import armlib as A
import craftgeo as G

DATA = HERE / "data"; OUT = HERE / "work/soft"; OUT.mkdir(parents=True, exist_ok=True)
RENDER = TF / "render/research-w1b-armour-sets"
QA = B / "hd-original-meridian-quiver-v4"
QC = B / "val-v1-smooth-rolemap/C"

# key: label, slot, real item id or (worn path, ground path), group
ITEMS = {
    "quiver_v4": ("Meridian Quiver v4 (Usable)", "cape", (QA / "male-worn-labelled.bin", QA / "ground.bin"), "ours"),
    "quiver_v4c": ("Quiver v4 + V1 smooth role map ('bag better')", "cape", (QC / "worn.bin", QC / "ground.bin"), "ours"),
    "dizana": ("Dizana's quiver 28951", "cape", 28951, "back"),
    "ava": ("Ava's assembler 22109", "cape", 22109, "back"),
    "infernal": ("Infernal cape 21295", "cape", 21295, "back"),
    "max": ("Max cape 13342", "cape", 13342, "back"),
    "anc_top": ("Ancestral robe top 21021", "body", 21021, "robe"),
    "anc_bot": ("Ancestral robe bottom 21024", "legs", 21024, "robe"),
    "vir_top": ("Virtus robe top 26243", "body", 26243, "robe"),
    "vir_bot": ("Virtus robe bottom 26245", "legs", 26245, "robe"),
    "mas_body": ("Masori body (f) 27238", "body", 27238, "robe"),
    "mas_chaps": ("Masori chaps (f) 27241", "legs", 27241, "robe"),
}
LABEL_COLS = {}


def load(key, gender=0):
    it = ITEMS[key][2]
    return A.worn_ours(it[0]) if isinstance(it, tuple) else A.worn_real(it, gender)


def entry(key):
    it = ITEMS[key][2]
    slot = ITEMS[key][1]
    if isinstance(it, tuple):
        return f"model:{it[0].as_posix()}@{slot}" + ("+arms" if slot == "body" else "")
    return f"item:{it}"


def body_kit():
    d = json.loads((TF / "author-pack/labels/body-kits.json").read_text())["slots"]
    Vs, Fs, o = [], [], 0
    for k in ("body", "arms", "legs"):
        V = np.array(d[k]["vertices"], float); F = np.array(d[k]["faces"], int)
        Vs.append(V); Fs.append(F + o); o += len(V)
    return np.vstack(Vs), np.vstack(Fs)


def surface_points(V, F, n=8):
    t = V[F]
    r = np.random.default_rng(1).random((len(t), n, 2))
    r = np.where(r.sum(2, keepdims=True) > 1, 1 - r, r)
    return (t[:, None, 0] + r[..., :1] * (t[:, None, 1] - t[:, None, 0]) + r[..., 1:] * (t[:, None, 2] - t[:, None, 0])).reshape(-1, 3)


def measure_one(key):
    m = load(key)
    keep = np.asarray(m["keep"], bool)
    V = np.asarray(m["V"], float); F = np.asarray(m["F"], int)[keep]
    a = np.linalg.norm(np.cross(V[F][:, 1] - V[F][:, 0], V[F][:, 2] - V[F][:, 0]), axis=1) / 2
    vid = A.weld_ids(V)
    comp = A.components(F, len(V), vid)
    cards, parts = 0, []
    for c in np.unique(comp):
        f = F[comp == c]
        P = V[np.unique(f)]
        ev = np.sort(np.linalg.svd(P - P.mean(0), compute_uv=False)) if len(P) > 2 else np.zeros(3)
        thick = float(np.ptp((P - P.mean(0)) @ np.linalg.svd(P - P.mean(0))[2][-1])) if len(P) > 3 else 0.0
        is_card = thick < 0.75 and len(f) <= 16
        cards += is_card
        parts.append(dict(tris=int(len(f)), verts=int(len(P)), thick=round(thick, 2), card=bool(is_card)))
    # edges: open share, folds
    sub = A.sub(m, keep)
    fo, (fa, fb, ln, dih) = A.folds(sub)
    e = Counter()
    for f in F:
        for i in range(3):
            u, v = sorted((vid[f[i]], vid[f[(i + 1) % 3]]))
            e[(u, v)] += 1
    open_share = sum(1 for c in e.values() if c == 1) / max(len(e), 1)
    pl = A.plates(sub)
    pa = np.bincount(pl, weights=a, minlength=pl.max() + 1)
    L = np.asarray(m["l"])[keep]; S = np.asarray(m["s"])[keep]
    raw = np.asarray(m["raw"])[keep]
    used = np.unique(F)
    labs = Counter(int(x) for x in np.asarray(m["vskin"])[used])
    pr = Counter(int(x) for x in np.asarray(m["prio"])[keep])
    # drape: hem flare and back stand-off (the item's rear-facing surface behind the bare torso and a Torva body)
    Pv = V[used]
    ylo, yhi = Pv[:, 1].min(), Pv[:, 1].max(); h = yhi - ylo
    top = Pv[Pv[:, 1] >= yhi - 0.15 * h]; bot = Pv[Pv[:, 1] <= ylo + 0.15 * h]
    flare = float(np.ptp(bot[:, 0]) / max(np.ptp(top[:, 0]), 1e-6))
    # ripple count along a horizontal cut at mid height on the rear surface: sign changes of dz/dx
    pts = surface_points(V, F, 10)
    band = pts[np.abs(pts[:, 1] - (ylo + 0.45 * h)) < 1.5]
    ripples = None
    if len(band) > 20:
        xs = np.linspace(band[:, 0].min(), band[:, 0].max(), 25)
        zz = []
        for x0 in xs:
            s = band[np.abs(band[:, 0] - x0) < 1.5]
            zz.append(s[:, 2].max() if len(s) else np.nan)
        zz = np.array(zz); zz = zz[~np.isnan(zz)]
        dz = np.sign(np.diff(zz)); dz = dz[dz != 0]
        ripples = int((np.diff(dz) != 0).sum())
    standoff = {}
    if ITEMS[key][1] == "cape":
        bk_V, bk_F = body_kit()
        bk = surface_points(bk_V, bk_F, 6)
        torva = A.worn_real(26384)
        tv = surface_points(np.asarray(torva["V"], float), np.asarray(torva["F"])[np.asarray(torva["keep"], bool)], 6)
        from scipy.spatial import cKDTree
        rear = pts[pts[:, 2] > 0]
        for nm, ref in (("bare", bk), ("torva_body", tv)):
            d, _ = cKDTree(ref).query(rear)
            # inside-ness: points of the item that lie inside the reference's back (z less than ref's max z at that height)
            standoff[nm] = dict(median=round(float(np.median(d)), 1), p10=round(float(np.percentile(d, 10)), 1))
        front = pts[pts[:, 2] < -6]
        standoff["front_strap_area_share"] = round(float(len(front) / len(pts)), 3)
    return dict(label=ITEMS[key][0], group=ITEMS[key][3], tris=int(len(F)), verts=int(len(used)), parts=len(parts),
                cards=int(cards), card_tris=int(sum(p["tris"] for p in parts if p["card"])),
                biggest_part=max(p["tris"] for p in parts), open_edge_share=round(open_share, 3),
                folds=dict(flat=round(fo["flat"], 3), soft=round(fo["soft"], 3), firm=round(fo["firm"], 3), sharp=round(fo["sharp"], 3)),
                soft_lt30=round(fo["flat"] + fo["soft"], 3),
                mean_plate=round(float(pa.mean()), 1), top5_plate_share=round(float(np.sort(pa)[-5:].sum() / pa.sum()), 3),
                colours=int(len(set(raw.tolist()))), L_range=[int(L.min()), int(L.max())],
                dark_share=round(float(a[L <= 20].sum() / a.sum()), 3), mean_S=round(float((S * a).sum() / a.sum()), 2),
                flat_faces=round(float(np.asarray(m["flat"])[keep].mean()), 3),
                labels=dict(sorted(labs.items())), priorities=dict(sorted(pr.items())),
                extent=[round(float(x), 1) for x in np.ptp(Pv, 0)], y_range=[round(float(ylo), 1), round(float(yhi), 1)],
                hem_flare=round(flare, 2), ripples_mid=ripples, standoff=standoff)


def swing(key):
    """posed box of the item (client) over walk 819 and run 824 frames, rear camera: z/y travel of the item."""
    out = {}
    for sname, sid, n in (("walk", 819, 8), ("run", 824, 8)):
        _, so = lab([entry(key)], seq=sid, frame=",".join(map(str, range(n))), cell=(8, 8))
        bx = boxes(so)
        if not bx:
            continue
        mins = np.array([b[0] for b in bx], float); maxs = np.array([b[1] for b in bx], float)
        out[sname] = dict(zmax_travel=round(float(np.ptp(maxs[:, 2])), 1), ylow_travel=round(float(np.ptp(maxs[:, 1])), 1),
                          xspan_travel=round(float(np.ptp(maxs[:, 0] - mins[:, 0])), 1))
    return out


def do_measure():
    res = {}
    for k in ITEMS:
        r = measure_one(k)
        r["swing"] = swing(k)
        res[k] = r
        print(k, {x: r[x] for x in ("tris", "parts", "cards", "soft_lt30", "mean_plate", "colours", "hem_flare", "ripples_mid", "standoff", "swing")})
    (DATA / "soft-gear.json").write_text(json.dumps(res, indent=1))


# ---------------------------------------------------------------------------------------------- local views
def paint_view(m, view, mode, size=260, yaw=200):
    """painter's-algorithm drawing of the worn mesh: mode paint | wire | labels | prio. yaw in degrees about y (rear 3/4
    default: 180 = straight rear)."""
    keep = np.asarray(m["keep"], bool)
    V = np.asarray(m["V"], float); F = np.asarray(m["F"], int)[keep]
    th = math.radians(yaw)
    R = np.array([[math.cos(th), 0, math.sin(th)], [0, 1, 0], [-math.sin(th), 0, math.cos(th)]])
    P = V @ R.T
    used = np.unique(F)
    lo = P[used].min(0); hi = P[used].max(0)
    s = (size - 20) / max(hi[0] - lo[0], hi[1] - lo[1])
    X = (P[:, 0] - (lo[0] + hi[0]) / 2) * s + size / 2
    Y = size / 2 - (P[:, 1] - (lo[1] + hi[1]) / 2) * s
    im = Image.new("RGB", (size, size), (30, 32, 35))
    d = ImageDraw.Draw(im)
    depth = P[F][:, :, 2].mean(1)
    order = np.argsort(-depth)                  # far (+z after turn) first: camera looks from -z
    rgb = 255 * np.array([A.osrscache.hsl_to_rgb(int(c)) for c in np.asarray(m["raw"])[keep]])
    t = P[F]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    shade = np.clip(0.55 + 0.45 * (-n[:, 2] * 0.7 + n[:, 1] * 0.5), 0.25, 1.0)
    lab_v = np.asarray(m["vskin"])
    pr = np.asarray(m["prio"])[keep]
    pal = [(230, 25, 75), (60, 180, 75), (255, 225, 25), (0, 130, 200), (245, 130, 48), (145, 30, 180), (70, 240, 240),
           (240, 50, 230), (210, 245, 60), (250, 190, 212), (0, 128, 128), (220, 190, 255), (170, 110, 40), (255, 250, 200),
           (128, 0, 0), (170, 255, 195), (128, 128, 0), (255, 215, 180), (0, 0, 128), (128, 128, 128)]
    for i in order:
        if n[i, 2] > 0.05 and mode != "wire":
            pass
        poly = [(X[v], Y[v]) for v in F[i]]
        if mode == "paint":
            c = tuple(int(x) for x in rgb[i] * shade[i])
            d.polygon(poly, fill=c)
        elif mode == "wire":
            c = tuple(int(x * 0.35 + 20) for x in rgb[i])
            d.polygon(poly, fill=c, outline=(215, 215, 210))
        elif mode == "labels":
            lb = Counter(int(lab_v[v]) for v in F[i]).most_common(1)[0][0]
            c = pal[lb % len(pal)]
            d.polygon(poly, fill=tuple(int(x * (0.5 + 0.5 * shade[i])) for x in c))
        elif mode == "prio":
            p = int(pr[i]); v = int(40 + 18 * p)
            d.polygon(poly, fill=(min(255, v), int(v * 0.8), 255 - min(200, 18 * p)))
    return im


def do_render():
    for k in ITEMS:
        m = load(k)
        for mode in ("paint", "wire", "labels", "prio"):
            yaw = 180 + 35 if ITEMS[k][1] == "cape" else 30
            paint_view(m, None, mode, 300, yaw).save(OUT / f"{k}-{mode}.png")
        e = entry(k)
        slot = ITEMS[k][1]
        aim = 140 if slot in ("cape", "body") else 70
        for yaw, nm in ((1216, "rear34"), (512, "side"), (192, "front34")):
            c, _ = lab([e], yaw=yaw, pitch=128, dist=984, focal=1500, aim=aim, cell=(260, 300))
            c[0].save(OUT / f"{k}-{nm}.png")
        # over a bulky platebody (Torva body + legs) and on our Meridian v5 set
        over = e + "+item:26384+item:26386"
        c, _ = lab([over], yaw=1216, pitch=128, dist=984, focal=1500, aim=aim, cell=(260, 300))
        c[0].save(OUT / f"{k}-over-torva.png")
        c, _ = lab([e], yaw=1216, pitch=128, dist=984, focal=256, aim=100, cell=(60, 70))
        c[0].save(OUT / f"{k}-1x.png")
        # walk swing: 4 frames rear side
        fr = []
        for f in (0, 2, 4, 6):
            c, _ = lab([e], yaw=1536, pitch=128, dist=984, focal=1400, aim=aim, cell=(170, 220), seq=819, frame=f)
            fr.append(c[0])
        strip = Image.new("RGB", (170 * 4, 220))
        for i, t in enumerate(fr):
            strip.paste(t, (170 * i, 0))
        strip.save(OUT / f"{k}-walk.png")
        # ground drop (inventory model on the tile, ground light)
        it = ITEMS[k][2]
        g = f"model:{it[1].as_posix()}@head+" + BODY_ALL.split("head+")[1] if isinstance(it, tuple) else f"model:inv={it}@head+" + BODY_ALL.split("head+")[1]
        _, so = lab([g], cell=(8, 8))
        bx = boxes(so)[-1]
        gc = round(-(bx[0][1] + bx[1][1]) / 2)
        c, _ = lab([g], yaw=27, pitch=223, dist=440, focal=700 if max(abs(bx[0][0]), bx[1][0]) < 65 else 495, aim=gc, cell=(240, 200),
                   light=ground_light(), bg="587d4a")
        c[0].save(OUT / f"{k}-ground.png")
        print("rendered", k)


# ---------------------------------------------------------------------------------------------------- board
def font(n, bold=False):
    return ImageFont.truetype(_AP.fix("<FONT_DIR>/segoeuib.ttf") if bold else _AP.fix("<FONT_DIR>/segoeui.ttf"), n)


INK, MUTED, GOLD = (236, 233, 225), (190, 190, 185), (236, 197, 121)
C_OURS, C_REAL = (231, 102, 36), (51, 140, 237)


def do_board():
    R = json.loads((DATA / "soft-gear.json").read_text())
    keys = list(ITEMS)
    rowh, top = 330, 190
    cols = [("client rear 3/4", 260), ("side", 260), ("over Torva body", 260), ("walk 819 f0/2/4/6 (side)", 4 * 120), ("ground", 240),
            ("paint (local)", 300), ("wire", 300), ("vertex labels", 300), ("priority", 300), ("measures", 900)]
    W = 170 + sum(w + 10 for _, w in cols) + 20
    im = Image.new("RGB", (W, top + rowh * len(keys) + 20), (22, 24, 27))
    d = ImageDraw.Draw(im)
    d.text((16, 10), "Board 03 - Soft gear: quivers, capes, assemblers and robes vs Meridian Quiver v4 (client renders + local mesh views)",
           font=font(32, True), fill=INK)
    d.text((16, 56), "Client: pitch 128, d984, focal 1500 (hi-res lens), player light. Local views (not the client): flat painter's sort of the worn mesh; wire = every edge; labels = vertex-label groups "
           "(one colour per label); priority = face priority (brighter/bluer = higher).", font=font(17), fill=MUTED)
    d.text((16, 80), "Rows 1-2 ours (orange): v4 as shipped, and v4 with the V1 smooth 10-colour role map the owner called better. UNTESTED.", font=font(17, True), fill=GOLD)
    x = 170
    xs = []
    for nm, w in cols:
        xs.append(x); d.text((x, top - 32), nm, font=font(17, True), fill=GOLD); x += w + 10
    for i, k in enumerate(keys):
        y = top + i * rowh
        r = R[k]
        col = C_OURS if r["group"] == "ours" else C_REAL
        words = r["label"].split(" ")
        line, yy = "", y + 8
        for w_ in words:
            if len(line) + len(w_) > 17:
                d.text((12, yy), line, font=font(17, True), fill=col); yy += 22; line = ""
            line += w_ + " "
        d.text((12, yy), line, font=font(17, True), fill=col)
        for j, nm in enumerate(("rear34", "side", "over-torva")):
            im.paste(Image.open(OUT / f"{k}-{nm}.png").crop((0, 0, 260, 300)), (xs[j], y))
        wk = Image.open(OUT / f"{k}-walk.png")
        wk = wk.resize((wk.width * 120 // 170, wk.height * 120 // 170), Image.Resampling.LANCZOS)
        im.paste(wk, (xs[3], y + 70))
        im.paste(Image.open(OUT / f"{k}-ground.png"), (xs[4], y + 50))
        for j, nm in enumerate(("paint", "wire", "labels", "prio")):
            im.paste(Image.open(OUT / f"{k}-{nm}.png"), (xs[5 + j], y))
        sw = r["swing"]
        so = r["standoff"]
        lines = [f"tris {r['tris']}  parts {r['parts']}  flat cards {r['cards']} ({r['card_tris']} tris)  biggest part {r['biggest_part']}",
                 f"folds <30deg {100 * r['soft_lt30']:.0f}%  >50deg {100 * r['folds']['sharp']:.0f}%   mean plate {r['mean_plate']} u2  top-5 {100 * r['top5_plate_share']:.0f}%",
                 f"colours {r['colours']}  L {r['L_range'][0]}-{r['L_range'][1]}  dark(L<=20) {100 * r['dark_share']:.0f}%  mean S {r['mean_S']}  flat faces {100 * r['flat_faces']:.0f}%",
                 f"extent {r['extent']}  y {r['y_range']}  hem flare x{r['hem_flare']}  ripples {r['ripples_mid']}  open edges {100 * r['open_edge_share']:.0f}%",
                 (f"stand-off from bare back {so['bare']['median']} u (p10 {so['bare']['p10']}), from Torva body {so['torva_body']['median']} u; front strap share {100 * so['front_strap_area_share']:.0f}%" if so else ""),
                 "swing (client posed box): " + "  ".join(f"{s} z {v['zmax_travel']} u, hem y {v['ylow_travel']} u" for s, v in sw.items()),
                 "labels " + str(r["labels"])[:110],
                 "priorities " + str(r["priorities"])]
        for kk, t in enumerate(lines):
            d.text((xs[9], y + 8 + 30 * kk), t, font=font(15), fill=INK if kk < 4 else MUTED)
        d.line((10, y + rowh - 6, W - 10, y + rowh - 6), fill=(45, 48, 52))
    im.save(RENDER / "board-03-soft-gear-cloth-quivers.png")
    print("board", im.size)


if __name__ == "__main__":
    {"measure": do_measure, "render": do_render, "board": do_board}[sys.argv[1]]()
