"""armour_set_audit.py: Part 2 (D1.2) full-set architecture audit of 9 real endgame sets + Meridian v5 (ours).

    P -I armour_set_audit.py mesh       # per-slot census, cascade, palette, seams -> data/sets-mesh.json
    P -I armour_set_audit.py mannequin  # writes work/mannequin-{0,1}.bin (body kits, magenta, priority 0)
    P -I armour_set_audit.py motion     # gap test in the client across 6 sequences -> data/sets-motion.json
    P -I armour_set_audit.py renders    # still renders for the board -> work/sets/
    P -I armour_set_audit.py board      # render/research-w1b-armour-sets/board-02-full-armour-sets-anatomy.png

GAP TEST: each outfit is drawn by the client with a loose copy of the standard body kits merged in, painted magenta,
using the client's per-pixel DEPTH painter (draw=depth). Magenta pixels = body surface that no armour face covers from
that view (a gap, tear or see-through hole; in game the hidden kits are absent, so these show background or the far
side of the armour). Isolated 1-px specks (coplanar z-fight) are removed with a 2x2 opening. (A first design used the
actor painter with the mannequin at priority 0; it is invalid because the client interleaves priority 10/11 faces
by depth with priorities 0-5, so far priority-10 sleeves were painted under the mannequin.) Measured at every frame of each
sequence, front and rear. Caveat: Model::combine welds mannequin vertices that coincide with armour vertices; this
can shift armour lighting in these diagnostic frames only.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, math, sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lab import lab, nearest, WORN_LIGHT
from sets import SETS, ALL, LABEL, SLOTS, piece, outfit, mesh, TF, B

DATA = HERE / "data"; WORK = HERE / "work"; SW = WORK / "sets"; SW.mkdir(parents=True, exist_ok=True)
RENDER = TF / "render/research-w1b-armour-sets"
SEQS = {"walk": 819, "run": 824, "slash": 390, "2h": 7045, "bow": 426, "cast": 1167}
NFR = {"walk": 8, "run": 8, "slash": 10, "2h": 19, "bow": 10, "cast": 14}
MAGENTA = (53 << 10) | (7 << 7) | 66
INSET = 2.0
KITS = {0: [28515, 26632, 176, 28285, 181], 1: [18554, 3476, 353, 14423, 358]}

BANDS = [("helm", 160, 230), ("neck", 152, 165), ("shoulder", 140, 175), ("chest", 132, 150), ("waist", 112, 126),
         ("hips", 95, 112), ("thigh", 62, 95), ("knee", 45, 62), ("shin", 22, 45), ("boot", 0, 22)]
SEAMS = [("neck", "head", "body"), ("waist", "body", "legs"), ("wrist", "body", "hands"), ("ankle", "legs", "feet")]


def area(V, F):
    t = V[F]
    return np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2


# --------------------------------------------------------------------------------------------- mesh census
def census(m):
    V = np.asarray(m["V"], float); F = np.asarray(m["F"], int); keep = np.asarray(m["keep"], bool)
    a = area(V, F); k = keep & (a > 1e-9)
    L = np.asarray(m["l"]); S = np.asarray(m["s"]); H = np.asarray(m["h"])
    A = a[k].sum()
    raw = np.asarray(m["raw"])[k]
    cols = Counter()
    for c, w in zip(raw, a[k]):
        cols[int(c)] += w
    top = [(c, round(w / A, 3)) for c, w in cols.most_common(5)]
    pr = Counter(int(p) for p in np.asarray(m["prio"])[k])
    used = np.unique(F[k])
    lab_ = Counter(int(x) for x in np.asarray(m["vskin"])[used])
    return dict(tris=int(k.sum()), verts=int(len(used)), colours=int(len(cols)),
                dark_share=round(float(a[k][L[k] <= 14].sum() / A), 3),
                light_share=round(float(a[k][L[k] >= 80].sum() / A), 3),
                mean_L=round(float((L[k] * a[k]).sum() / A), 1), mean_S=round(float((S[k] * a[k]).sum() / A), 2),
                grey_share=round(float(a[k][S[k] == 0].sum() / A), 3),
                top_colours=top, priorities=dict(sorted(pr.items())), labels=dict(sorted(lab_.items())),
                box=[[round(float(x), 1) for x in V[used].min(0)], [round(float(x), 1) for x in V[used].max(0)]],
                area=round(float(A), 1), flat=round(float(np.asarray(m["flat"])[k].mean()), 3))


ARM_LABELS = set(range(17, 29))      # upper arm .. hand labels of the standard kits (author-pack body-kits.json)


def cascade(meshes, core=False):
    """widths (x extent) and depths (z extent) of the union of worn pieces per height band; bind pose.
    core=True drops faces with any arm/hand-labelled vertex (the torso and legs alone)."""
    Vs = []
    for m in meshes:
        V = np.asarray(m["V"], float); F = np.asarray(m["F"], int); k = np.asarray(m["keep"], bool).copy()
        if core:
            arm = np.isin(np.asarray(m["vskin"]), list(ARM_LABELS))
            k &= ~arm[F].any(1)
        # sample triangle surfaces densely so thin plates count
        t = V[F[k]]
        r = np.random.default_rng(0).random((len(t), 6, 2))
        r = np.where(r.sum(2, keepdims=True) > 1, 1 - r, r)
        P = t[:, None, 0] + r[..., :1] * (t[:, None, 1] - t[:, None, 0]) + r[..., 1:] * (t[:, None, 2] - t[:, None, 0])
        Vs.append(P.reshape(-1, 3)); Vs.append(t.reshape(-1, 3))
    P = np.vstack(Vs)
    out = {}
    for n, lo, hi in BANDS:
        s = P[(P[:, 1] >= lo) & (P[:, 1] < hi)]
        out[n] = dict(w=round(float(np.ptp(s[:, 0])), 1), d=round(float(np.ptp(s[:, 2])), 1)) if len(s) else None
    prof = []
    for y in range(0, 232, 4):
        s = P[(P[:, 1] >= y) & (P[:, 1] < y + 4)]
        prof.append([y, round(float(np.ptp(s[:, 0])), 1) if len(s) > 2 else 0.0,
                     round(float(s[:, 0].min()), 1) if len(s) > 2 else 0, round(float(s[:, 0].max()), 1) if len(s) > 2 else 0])
    out["profile"] = prof
    out["top"] = round(float(P[:, 1].max()), 1)
    return out


def seam(upper, lower, name):
    """vertical overlap of two pieces at a seam (bind pose). For the wrist the body's sleeve end vs the glove top
    is measured on the arm (|x| > 18). Positive overlap = the pieces overlap; negative = a gap in height."""
    Vu = np.asarray(upper["V"], float)[np.unique(np.asarray(upper["F"])[np.asarray(upper["keep"], bool)])]
    Vl = np.asarray(lower["V"], float)[np.unique(np.asarray(lower["F"])[np.asarray(lower["keep"], bool)])]
    if name == "wrist":
        Vu = Vu[np.abs(Vu[:, 0]) > 18]; Vl = Vl[np.abs(Vl[:, 0]) > 18]
    if name == "neck":
        u_low = float(Vu[:, 1].min()); l_high = float(Vl[np.abs(Vl[:, 0]) < 14][:, 1].max())
    else:
        u_low = float(Vu[:, 1].min()); l_high = float(Vl[:, 1].max())
    ov = l_high - u_low
    zone = (min(u_low, l_high) - 4, max(u_low, l_high) + 4)
    def labs(m, V):
        vs = np.asarray(m["vskin"]); Vall = np.asarray(m["V"], float)
        sel = (Vall[:, 1] >= zone[0]) & (Vall[:, 1] <= zone[1])
        if name == "wrist":
            sel &= np.abs(Vall[:, 0]) > 18
        return dict(sorted(Counter(int(x) for x in vs[sel]).items()))
    def prios(m):
        Vall = np.asarray(m["V"], float); F = np.asarray(m["F"]); c = Vall[F].mean(1)
        sel = (c[:, 1] >= zone[0]) & (c[:, 1] <= zone[1]) & np.asarray(m["keep"], bool)
        if name == "wrist":
            sel &= np.abs(c[:, 0]) > 18
        return dict(sorted(Counter(int(x) for x in np.asarray(m["prio"])[sel]).items()))
    return dict(upper_bottom=round(u_low, 1), lower_top=round(l_high, 1), overlap=round(ov, 1),
                upper_labels=labs(upper, Vu), lower_labels=labs(lower, Vl), upper_prio=prios(upper), lower_prio=prios(lower))


def palette_links(ms):
    sets_ = {s: set(int(c) for c in np.asarray(m["raw"])[np.asarray(m["keep"], bool)]) for s, m in ms.items()}
    out = {}
    pairs = [("head", "body"), ("body", "legs"), ("legs", "feet"), ("body", "hands"), ("head", "legs")]
    for a, b in pairs:
        if a in sets_ and b in sets_:
            u = sets_[a] | sets_[b]
            out[f"{a}-{b}"] = round(len(sets_[a] & sets_[b]) / max(len(u), 1), 3)
    core = [s for s in ("head", "body", "legs") if s in sets_]
    allc = Counter(c for s in core for c in sets_[s])
    out["core_shared_colours"] = sum(1 for c, n in allc.items() if n >= 2)
    out["core_union_colours"] = len(allc)
    return out


def do_mesh():
    res = {}
    for key in ALL:
        R = {}
        for g in (0, 1):
            ms = {}
            for s in SLOTS:
                try:
                    ms[s] = mesh(key, s, g)
                except Exception as e:
                    print("skip", key, s, g, e)
            per = {s: census(m) for s, m in ms.items()}
            own = [s for s in ("head", "body", "legs") if s in per]
            R[g] = dict(slots=per,
                        tris_core=sum(per[s]["tris"] for s in own),
                        tris_all=sum(v["tris"] for v in per.values()),
                        cascade=cascade([ms[s] for s in ("head", "body", "legs", "hands", "feet") if s in ms]),
                        core=cascade([ms[s] for s in ("body", "legs", "feet") if s in ms], core=True),
                        seams={n: seam(ms[u], ms[l], n) for n, u, l in SEAMS if u in ms and l in ms},
                        palette=palette_links(ms))
            c = R[g]["cascade"]; cc = R[g]["core"]
            R[g]["ratios"] = dict(
                shoulder_over_waist=round(c["shoulder"]["w"] / cc["waist"]["w"], 3),
                chest_over_waist=round(cc["chest"]["w"] / cc["waist"]["w"], 3),
                hips_over_waist=round(cc["hips"]["w"] / cc["waist"]["w"], 3),
                thigh_over_waist=round(cc["thigh"]["w"] / cc["waist"]["w"], 3),
                waist_core=cc["waist"]["w"], shoulder_full=c["shoulder"]["w"],
                helm_over_shoulder=round(c["helm"]["w"] / c["shoulder"]["w"], 3),
                boot_over_shin=round(c["boot"]["w"] / c["shin"]["w"], 3),
                pauldron_rise=round(per["body"]["box"][1][1] - 165, 1),
                height=c["top"])
            print(key, g, R[g]["ratios"], R[g]["palette"], {n: v["overlap"] for n, v in R[g]["seams"].items()})
        res[key] = R
    (DATA / "sets-mesh.json").write_text(json.dumps(res, indent=1))


# ------------------------------------------------------------------------------------------------ mannequin
def do_mannequin():
    sys.path.insert(0, str(B / "research-items"))
    import itemlib as IL
    for g, ids in KITS.items():
        m = IL.concat(ids)
        n = len(m["F"])
        V = m["V"].astype(float); F = m["F"]
        # inset every vertex by INSET u along its (area-weighted) normal, oriented away from the part's axis, so armour
        # that lies ON the skin (real bodies reuse the kit torso surface) covers it instead of z-fighting with it
        t = V[F]; fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        vn = np.zeros_like(V)
        for k in range(3):
            np.add.at(vn, F[:, k], fn)
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
        axis = np.zeros_like(V); axis[:, 1] = V[:, 1]                       # vertical body axis x=z=0
        out = V - axis; out[:, 1] = 0
        sign = np.sign((vn * out).sum(1).mean()) or 1.0                     # winding -> outward
        Vi = np.rint(V - INSET * sign * vn).astype(int)
        IL.save_bin(WORK / f"mannequin-{g}.bin", m, V=Vi, colors=[MAGENTA] * n, priorities=[0] * n, face_skins=None)
        print("mannequin", g, len(m["V"]), n, "outward sign", sign)


def magenta_mask(img):
    a = np.asarray(img).astype(int)
    r, gch, b = a[..., 0], a[..., 1], a[..., 2]
    return (r > 90) & (b > 70) & (gch < 0.55 * np.minimum(r, b)) & (np.abs(r - b) < 90)


def lab_frames(entry, seq, frames, yaw, gender, cell, focal=700, aim=100, bg="302b25", draw="actor"):
    """-> list of PIL images (one per frame) for ONE entry."""
    import os, subprocess
    from tempfile import TemporaryDirectory
    from lab import LAB, CACHE, SCR
    with TemporaryDirectory(dir=SCR) as t:
        out = Path(t) / "o.bmp"
        args = [str(LAB), CACHE, str(out), f"aim={aim}", f"yaw={yaw}", "pitch=128", "zoom=984", f"cell={cell[0]}x{cell[1]}",
                f"gender={gender}", f"draw={draw}", f"seq={seq}", "frames=" + ",".join(map(str, frames)), entry]
        r = subprocess.run(args, capture_output=True, text=True, env={**os.environ, "CRAFT_FOCAL": str(focal), "W1B_BG": bg})
        if r.returncode or "NOT APPLIED" in r.stdout or "WARNING" in r.stdout:
            raise RuntimeError(" ".join(args) + r.stdout[-1500:] + r.stderr[-800:])
        with Image.open(out) as im:
            im = im.convert("RGB")
    return [im.crop((0, i * cell[1], cell[0], (i + 1) * cell[1])) for i in range(len(frames))]


def do_motion():
    res = {}
    cell = (170, 230)
    worst_frames = {}
    for key in ALL:
        R = {}
        for g in (0, 1):
            man = f"model:{(WORK / f'mannequin-{g}.bin').as_posix()}"
            ent = outfit(key, g, ["head", "body", "legs", "hands", "feet"]) + "+" + man
            per = {}
            for sname, sid in SEQS.items():
                frames = list(range(NFR[sname]))
                vals = {}
                for yaw, vname in ((0, "front"), (1024, "rear"), (512, "side")):
                    ims = lab_frames(ent, sid, frames, yaw, g, cell, draw="depth")
                    counts = []
                    for f, im in zip(frames, ims):
                        m = ndimage.binary_opening(magenta_mask(im), structure=np.ones((2, 2)))
                        ys = np.nonzero(m)[0]
                        counts.append(int(m.sum()))
                        if m.sum() > worst_frames.get((key, g, sname), (0,))[0]:
                            worst_frames[(key, g, sname)] = (int(m.sum()), vname, f)
                            im.save(SW / f"gap-{key}-{g}-{sname}.png")
                    vals[vname] = counts
                per[sname] = dict(max=max(max(v) for v in vals.values()),
                                  mean=round(float(np.mean([x for v in vals.values() for x in v])), 1),
                                  frames_with_gap=sum(1 for v in vals.values() for x in v if x > 3),
                                  frames=sum(len(v) for v in vals.values()), worst=worst_frames.get((key, g, sname)))
            # bind reference: the same outfit and mannequin, no sequence (bind pose) front
            R[g] = per
            print(key, g, {s: (v["max"], v["frames_with_gap"]) for s, v in per.items()})
        res[key] = R
    (DATA / "sets-motion.json").write_text(json.dumps(res, indent=1))


# -------------------------------------------------------------------------------------------------- renders
def do_renders():
    for g in (0, 1):
        ents = [outfit(k, g) for k in ALL]
        for yaw, nm in ((0, "front"), (192, "q34"), (1024, "rear"), (512, "side")):
            cols, _ = lab(ents, yaw=yaw, pitch=128, dist=984, focal=1100, aim=104, cell=(210, 290), gender=g)
            for k, c in zip(ALL, cols):
                c.save(SW / f"{k}-{g}-{nm}.png")
        cols, _ = lab(ents, yaw=192, pitch=128, dist=984, focal=256, aim=100, cell=(60, 70), gender=g)   # 1x default zoom
        for k, c in zip(ALL, cols):
            c.save(SW / f"{k}-{g}-1x.png")
        # one motion strip per set (no mannequin): walk 3, run 2, slash 4, 2h 8, bow 4, cast 6
        for k in ALL:
            strip = []
            for sname, f in (("walk", 3), ("run", 2), ("slash", 4), ("2h", 8), ("bow", 4), ("cast", 6)):
                strip += lab_frames(outfit(k, g), SEQS[sname], [f], 192, g, (150, 210), focal=800, aim=104)
            w = Image.new("RGB", (150 * len(strip), 210))
            for i, s in enumerate(strip):
                w.paste(s, (150 * i, 0))
            w.save(SW / f"{k}-{g}-motion.png")
    print("renders done")


# ---------------------------------------------------------------------------------------------------- board
def font(n, bold=False):
    return ImageFont.truetype(_AP.fix("<FONT_DIR>/segoeuib.ttf") if bold else _AP.fix("<FONT_DIR>/segoeui.ttf"), n)


INK, MUTED, GOLD = (236, 233, 225), (190, 190, 185), (236, 197, 121)
C_OURS, C_REAL = (231, 102, 36), (51, 140, 237)


def profile_plot(d, x, y, w, h, prof, bare=None, col=C_REAL):
    """front silhouette half-widths by height (x: width, y: height), the cascade."""
    d.rectangle((x, y, x + w, y + h), outline=(60, 64, 68))
    sy = h / 232; sx = w / 110
    cx = x + w / 2
    if bare:
        pts_l = [(cx + p[2] * sx, y + h - p[0] * sy) for p in bare if p[1] > 0]
        pts_r = [(cx + p[3] * sx, y + h - p[0] * sy) for p in bare if p[1] > 0]
        d.line(pts_l, fill=(110, 110, 110), width=1); d.line(pts_r, fill=(110, 110, 110), width=1)
    pts_l = [(cx + p[2] * sx, y + h - p[0] * sy) for p in prof if p[1] > 0]
    pts_r = [(cx + p[3] * sx, y + h - p[0] * sy) for p in prof if p[1] > 0]
    d.line(pts_l, fill=col, width=2); d.line(pts_r, fill=col, width=2)
    for yy in (165, 119, 78, 22):
        d.line((x, y + h - yy * sy, x + 6, y + h - yy * sy), fill=MUTED)


def do_board():
    M = json.loads((DATA / "sets-mesh.json").read_text())
    MO = json.loads((DATA / "sets-motion.json").read_text())
    rowh, top = 330, 250
    W = 3640
    im = Image.new("RGB", (W, top + rowh * len(ALL) + 1300), (22, 24, 27))
    d = ImageDraw.Draw(im)
    d.text((16, 10), "Board 02 - Full endgame armour sets: silhouette cascade, palette system, seams and motion (male, client renderer)",
           font=font(32, True), fill=INK)
    d.text((16, 56), "Each row: one complete outfit (own helm/body/legs + the gloves/boots/cape endgame players pair with it, marked *). Stills: pitch 128, d984, focal 1100 (hi-res lens); "
           "1x = the game's default zoom, 3x nearest. Motion strip: Walk 819 f3, Run 824 f2, Slash 390 f4, 2H 7045 f8, Bow 426 f4, Cast 1167 f6.",
           font=font(17), fill=MUTED)
    d.text((16, 80), "Cascade plot: front silhouette (bind) by height; grey = bare body. Gap test: a magenta copy of the body kits, inset 2 u, drawn with the client's per-pixel depth painter; magenta = body no armour covers (worst frame of 6 sequences x front/rear/side). "
           "UNTESTED rules; numbers describe, they do not grade.", font=font(17), fill=MUTED)
    heads = [("front", 220), ("3/4", 220), ("rear", 220), ("side", 220), ("1x (3x nearest)", 190), ("motion: walk run slash 2H bow cast", 6 * 112 + 10),
             ("cascade", 190), ("worst gap frame", 190), ("measures", 1000)]
    xs = [16 + 170]
    for _, w in heads[:-1]:
        xs.append(xs[-1] + w + 10)
    for (nm, _), x in zip(heads, xs):
        d.text((x, top - 34), nm, font=font(18, True), fill=GOLD)
    bare = None
    for i, key in enumerate(ALL):
        y = top + i * rowh
        R = M[key]["0"]
        col = C_OURS if key == "meridian" else C_REAL
        d.text((16, y + 8), LABEL[key], font=font(20, True), fill=col)
        if key != "meridian":
            st = SETS[key]
            d.text((16, y + 36), st[1], font=font(15), fill=MUTED)
            d.text((16, y + 56), "* " + " ".join(f"{s}:{st[2][s]}" for s in sorted(st[3])), font=font(11), fill=MUTED)
        for j, nm in enumerate(("front", "q34", "rear", "side")):
            im.paste(Image.open(SW / f"{key}-0-{nm}.png").crop((5, 0, 215, 290)).resize((220, 304)), (xs[j], y))
        im.paste(nearest(Image.open(SW / f"{key}-0-1x.png"), 3).crop((0, 0, 180, 210)), (xs[4], y + 40))
        ms = Image.open(SW / f"{key}-0-motion.png")
        ms = ms.resize((ms.width * 3 // 4, ms.height * 3 // 4), Image.Resampling.LANCZOS)
        im.paste(ms, (xs[5], y + 70))
        profile_plot(d, xs[6], y + 10, 190, 300, R["cascade"]["profile"], col=col)
        # worst gap frame across sequences
        mo = MO[key]["0"]
        worst = max(mo.items(), key=lambda kv: kv[1]["max"])
        gp = SW / f"gap-{key}-0-{worst[0]}.png"
        if gp.exists():
            im.paste(Image.open(gp).resize((170, 230)), (xs[7], y + 30))
        d.text((xs[7], y + 6), f"{worst[0]} {worst[1]['worst'][1]} f{worst[1]['worst'][2]}: {worst[1]['max']} px", font=font(13), fill=MUTED)
        # measures
        r = R["ratios"]; pal = R["palette"]; sl = R["slots"]
        tx = xs[8]
        lines = [
            f"tris  head {sl['head']['tris']} | body {sl['body']['tris']} | legs {sl['legs']['tris']} | hands {sl['hands']['tris']} | feet {sl['feet']['tris']} | cape {sl.get('cape', {}).get('tris', '-')}   core {R['tris_core']}  all {R['tris_all']}",
            f"colours head {sl['head']['colours']} | body {sl['body']['colours']} | legs {sl['legs']['colours']}   shared by >=2 core slots {pal['core_shared_colours']}/{pal['core_union_colours']}   Jaccard head-body {pal.get('head-body')} body-legs {pal.get('body-legs')}",
            f"shoulder/waist {r['shoulder_over_waist']:.2f}   chest/waist {r['chest_over_waist']:.2f}   hips/waist {r['hips_over_waist']:.2f}   thigh/waist {r['thigh_over_waist']:.2f}   helm/shoulder {r['helm_over_shoulder']:.2f}   boot/shin {r['boot_over_shin']:.2f}   pauldron rise {r['pauldron_rise']:+.0f} u   top {r['height']:.0f} u",
            f"widths (u): shoulder+pauldrons {R['cascade']['shoulder']['w']:.0f} | torso core: chest {R['core']['chest']['w']:.0f}  waist {R['core']['waist']['w']:.0f}  hips {R['core']['hips']['w']:.0f}  thigh {R['core']['thigh']['w']:.0f}  knee {R['core']['knee']['w']:.0f}  shin {R['core']['shin']['w']:.0f}  boot {R['core']['boot']['w']:.0f}",
            "dark L<=14 area: " + "  ".join(f"{s} {100 * sl[s]['dark_share']:.0f}%" for s in ("head", "body", "legs")) + "    light L>=80: " + "  ".join(f"{s} {100 * sl[s]['light_share']:.0f}%" for s in ("head", "body", "legs")) + "    S=0 grey: " + "  ".join(f"{s} {100 * sl[s]['grey_share']:.0f}%" for s in ("head", "body", "legs")),
            "seam overlap (u, + = overlap):  " + "  ".join(f"{n} {v['overlap']:+.0f}" for n, v in R["seams"].items()),
            "seam priorities upper/lower:  " + "  ".join(f"{n} {list(v['upper_prio'])}/{list(v['lower_prio'])}" for n, v in R["seams"].items()),
            "seam labels (upper | lower):  " + "  ".join(f"{n} {list(v['upper_labels'])[:6]}|{list(v['lower_labels'])[:6]}" for n, v in R["seams"].items()),
            "gap px max per seq (front/rear/side, 170x230 cell):  " + "  ".join(f"{s} {v['max']}" for s, v in mo.items()),
            "body priorities " + str(sl["body"]["priorities"]) + "   legs " + str(sl["legs"]["priorities"]) + "   head " + str(sl["head"]["priorities"]),
        ]
        for k, t in enumerate(lines):
            d.text((tx, y + 6 + 30 * k), t, font=font(15), fill=INK if k < 4 else MUTED)
        d.line((10, y + rowh - 6, W - 10, y + rowh - 6), fill=(45, 48, 52))
    # bottom: overlay of all cascades + 1x lineup
    y = top + rowh * len(ALL) + 20
    d.text((16, y), "All ten silhouettes at the game's default zoom (front 3/4, 1x native then 3x nearest) and the cascade overlay (blue = real, orange = Meridian v5)",
           font=font(20, True), fill=INK)
    for i, key in enumerate(ALL):
        t = Image.open(SW / f"{key}-0-1x.png")
        im.paste(t, (16 + i * 64, y + 40))
        im.paste(nearest(t, 3), (16 + i * 190, y + 120))
        d.text((16 + i * 190, y + 330), LABEL[key][:18], font=font(14), fill=C_OURS if key == "meridian" else C_REAL)
    ox = 16 + 10 * 190 + 60
    for key in ALL:
        profile_plot(d, ox, y + 40, 420, 640, M[key]["0"]["cascade"]["profile"], col=C_OURS if key == "meridian" else C_REAL)
    female_ratio_table(d, 16, y + 380, M)
    im = im.crop((0, 0, W, y + 1260))
    im.save(RENDER / "board-02-full-armour-sets-anatomy.png")
    print("board", im.size)


def female_ratio_table(d, x, y, M):
    d.text((x, y), "System numbers, male (all sets)", font=font(20, True), fill=INK)
    cols = ["set", "core tris", "all tris", "sh/waist", "hips/waist", "helm/sh", "pauldron", "Jacc h-b", "Jacc b-l", "shared", "neck ov", "waist ov", "wrist ov", "ankle ov"]
    cw = [190, 90, 80, 90, 95, 80, 85, 85, 85, 70, 80, 85, 80, 80]
    xx = x
    for c, w in zip(cols, cw):
        d.text((xx, y + 34), c, font=font(14, True), fill=GOLD); xx += w
    for i, key in enumerate(ALL):
        R = M[key]["0"]; r = R["ratios"]; p = R["palette"]; s = R["seams"]
        vals = [LABEL[key][:20], R["tris_core"], R["tris_all"], f"{r['shoulder_over_waist']:.2f}", f"{r['hips_over_waist']:.2f}",
                f"{r['helm_over_shoulder']:.2f}", f"{r['pauldron_rise']:+.0f}", p.get("head-body"), p.get("body-legs"),
                f"{p['core_shared_colours']}/{p['core_union_colours']}"] + [f"{s[n]['overlap']:+.0f}" if n in s else "-" for n in ("neck", "waist", "wrist", "ankle")]
        xx = x
        for v, w in zip(vals, cw):
            d.text((xx, y + 60 + 26 * i), str(v), font=font(14), fill=C_OURS if key == "meridian" else INK); xx += w


if __name__ == "__main__":
    {"mesh": do_mesh, "mannequin": do_mannequin, "motion": do_motion, "renders": do_renders, "board": do_board}[sys.argv[1]]()
