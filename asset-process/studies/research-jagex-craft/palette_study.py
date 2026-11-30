"""palette_study.py: the 8 pre-registered colour measures (PREREG-palette.md) on 16 real and 6 of our assets.

  palette_study.py render     draw every subject (data/pictures/*.png + masks), 2 views each, HIGH-RES 3x
  palette_study.py measure    -> data/palette.json (values per view and per subject), data/palette-stats.json
  palette_study.py board      -> render/research-jagex-craft-proof/palette-board.png (pictures, palettes, values)
Run with -I. Private: pictures and numbers are cache-derived and stay on this machine.
"""
import json, os, sys
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(TF / "studies/tools-render-quality"))
import quality as Q
import equip_board as E

L = Q.L
DATA = HERE / "data"
PICS = DATA / "pictures"
PROOF = TF / "render/research-jagex-craft-proof"
B = TF / "builds"
YAWS = (192, 1216)
RES = 3

REAL_BOSSES = [("Branda", 12596), ("Sol Heredit", 12821), ("Nex", 11278), ("The Nightmare", 9425), ("Doom of Mokhaiotl", 14707),
               ("Yama", 14176), ("Araxxor", 13668), ("Vardorvis", 12223), ("Akkha", 11789), ("Tekton", 7541)]
REAL_GEAR = [("Torva platebody", 26384, "body"), ("Oathplate chest", 30753, "body"), ("Justiciar chestguard", 22327, "body"),
             ("Neitiznot faceguard", 24271, "head"), ("Ava's assembler", 22109, "cape"), ("Diving apparatus", 7535, "cape")]
OURS_CREATURES = [("Warden-General IV", B / "boss-warden-general-4/boss-warden-general-4.json"),
                  ("Watcher IV", B / "creature-stone-watcher-4/creature-stone-watcher-4.json"),
                  ("Star hound III", B / "creature-star-hound-3/creature-star-hound-3.json"),
                  ("Unsetting A", B / "boss-unsetting-a/submission.json"),
                  ("Unsetting B", B / "boss-unsetting-b/submission.json")]
OURS_GEAR = [("Astrolabe Pack", "model:" + (B / "hd-original-astrolabe-pack/male-worn-labelled.bin").as_posix() + "@cape", "cape")]


def subjects():
    out = [dict(name=n, kind="boss", group="real", npc=i) for n, i in REAL_BOSSES]
    out += [dict(name=n, kind="gear", group="real", entry=f"item:{i}", slot=s) for n, i, s in REAL_GEAR]
    out += [dict(name=n, kind="boss", group="ours", json=str(p)) for n, p in OURS_CREATURES]
    out += [dict(name=n, kind="gear", group="ours", entry=e, slot=s) for n, e, s in OURS_GEAR]
    return out


def slug(s):
    return "".join(c if c.isalnum() else "-" for c in s.lower()).strip("-")


# ---------------------------------------------------------------- pictures
def render_boss(s, scratch):
    if "npc" in s:
        seqs = {k: v for k, v in L.sequences(s["npc"]).items() if k == "stand"}
        lo, hi, _, _ = L.size_after_scale(s["npc"])
        entry = L.entry_real(s["npc"], seqs)
    else:
        j = json.loads(Path(s["json"]).read_text())
        seqs = {"stand": j["stand"]} if j.get("stand") and L.seq_frames(j["stand"])[0] > 0 else {}
        lo, hi, _, _ = L.size_after_scale(s["json"])
        entry = L.entry_ours(s["json"], seqs, scratch)
    row = "stand:0" if seqs else "bind"
    H = float(hi[1] - lo[1]); Wd = float(max(hi[0] - lo[0], hi[2] - lo[2]))
    focal = Q.FOCAL * RES
    dist = int(focal * max(H, 0.8 * Wd) / 675)
    aim = int(-lo[1] / 2) if lo[1] < 0 else int(H / 2)
    ims = []
    for yaw in YAWS:
        Q.YAW = yaw
        ims.append(Q.draw([entry], [row], scratch, focal=focal, distance=dist, aim=aim, size=(900, 900)))
    Q.YAW = 192
    bg = np.array(Q.BG, np.uint8)
    return [(im, ~(np.asarray(im) == bg).all(2)) for im in ims], dict(row=row, distance=dist, focal=focal, aim=aim)


def render_gear(s, scratch):
    aim = E.SLOTS[s["slot"]][0]
    focal = E.FOCAL * E.CLOSE_ZOOM * RES
    out = []
    for yaw in YAWS:
        bare, item = E.pose(["none", s["entry"]], yaw, focal, (720, 720), aim, scratch)
        a, b = np.asarray(bare), np.asarray(item)
        bg = b[0, 0]
        mask = (a != b).any(2) & ~(b == bg).all(2)
        out.append((item, mask))
    return out, dict(focal=focal, aim=aim, distance=E.DIST)


def render_all():
    PICS.mkdir(parents=True, exist_ok=True)
    meta = {}
    with TemporaryDirectory(dir=HERE) as tmp:
        for s in subjects():
            views, info = (render_boss if s["kind"] == "boss" else render_gear)(s, Path(tmp))
            for yaw, (im, m) in zip(YAWS, views):
                im.save(PICS / f"{slug(s['name'])}-{yaw}.png")
                Image.fromarray((m * 255).astype(np.uint8)).save(PICS / f"{slug(s['name'])}-{yaw}-mask.png")
            meta[s["name"]] = dict(s, **info, pixels=[int(m.sum()) for _, m in views])
            print(s["name"], meta[s["name"]]["pixels"], flush=True)
    (DATA / "pictures.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- measures
def lab_of(rgb):
    f = rgb.astype(np.float32)[None] / 255.0
    return cv2.cvtColor(f, cv2.COLOR_RGB2Lab)[0]


def hls_sat(rgb):
    f = rgb.astype(np.float64) / 255.0
    mx, mn = f.max(1), f.min(1)
    l = (mx + mn) / 2
    d = mx - mn
    s = np.where(d == 0, 0, d / np.where(l < 0.5, mx + mn, 2 - mx - mn + 1e-12))
    return s


def kmeans(lab, k=5):
    rng = np.random.default_rng(0)
    x = lab if len(lab) <= 40000 else lab[rng.choice(len(lab), 40000, replace=False)]
    cv2.setRNGSeed(0)
    _, labels, centres = cv2.kmeans(x.astype(np.float32), k, None,
                                    (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.05), 6, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(labels.ravel(), minlength=k) / len(x)
    return centres, share


def measures(rgb):
    lab = lab_of(rgb)
    Ls, a, b = lab[:, 0], lab[:, 1], lab[:, 2]
    C = np.hypot(a, b)
    centres, share = kmeans(lab)
    p = int(np.argmax(share))
    cand = [i for i in range(len(share)) if share[i] >= 0.03 and i != p]
    acc = max(cand, key=lambda i: np.linalg.norm(centres[i] - centres[p])) if cand else p
    chroma = C >= 10
    hues = (np.degrees(np.arctan2(b[chroma], a[chroma])) % 360 // 30).astype(int)
    fam = int((np.bincount(hues, minlength=12) / max(chroma.sum(), 1) >= 0.05).sum()) if chroma.any() else 0
    return dict(sat_mean=float(hls_sat(rgb).mean()), chroma_p90=float(np.percentile(C, 90)),
                L_range=float(np.percentile(Ls, 95) - np.percentile(Ls, 5)), neutral_share=float((C < 10).mean()),
                accent_dE=float(np.linalg.norm(centres[acc] - centres[p])), accent_dL=float(abs(centres[acc][0] - centres[p][0])),
                hue_families=fam, focal_contrast=float(np.percentile(Ls, 99) - np.median(Ls)),
                _palette=[dict(lab=[round(float(v), 2) for v in centres[i]], share=round(float(share[i]), 4)) for i in np.argsort(-share)],
                _primary=int(p), _accent=int(acc))


NAMES = ["sat_mean", "chroma_p90", "L_range", "neutral_share", "accent_dE", "accent_dL", "hue_families", "focal_contrast"]
HIGHER = {n: True for n in NAMES}
HIGHER["neutral_share"] = False


def auc(real, ours, higher):
    r, o = np.asarray(real)[:, None], np.asarray(ours)[None, :]
    v = ((r > o) + 0.5 * (r == o)).mean() if higher else ((r < o) + 0.5 * (r == o)).mean()
    return float(v)


def test(vals, groups, name):
    v = np.asarray(vals, float); g = np.asarray(groups)
    real, ours = v[g == "real"], v[g == "ours"]
    hi = HIGHER[name]
    obs = auc(real, ours, hi)
    rng = np.random.default_rng(0)
    perm = np.array([auc(v[p == "real"], v[p == "ours"], hi) for p in (rng.permutation(g) for _ in range(20000))])
    pval = float((perm >= obs - 1e-12).mean())
    mid = (np.median(real) + np.median(ours)) / 2
    ours_side = int(((ours < mid) if hi else (ours > mid)).sum())
    direction = (np.median(real) > np.median(ours)) == hi
    return dict(real_median=float(np.median(real)), ours_median=float(np.median(ours)), real_p10_p90=[float(np.percentile(real, 10)), float(np.percentile(real, 90))],
                auc=obs, perm_p=pval, midpoint=float(mid), ours_on_ours_side=f"{ours_side} of {len(ours)}", direction_as_predicted=bool(direction),
                separates=bool(direction and obs >= 0.80 and pval <= 0.05 and ours_side >= 5))


def measure_all():
    meta = json.loads((DATA / "pictures.json").read_text())
    out = {}
    for name, s in meta.items():
        per = []
        for yaw in YAWS:
            im = np.asarray(Image.open(PICS / f"{slug(name)}-{yaw}.png").convert("RGB"))
            m = np.asarray(Image.open(PICS / f"{slug(name)}-{yaw}-mask.png")) > 0
            if m.sum() < 500:
                raise SystemExit(f"{name} yaw {yaw}: mask has {m.sum()} pixels")
            per.append(measures(im[m]))
        out[name] = dict(group=s["group"], kind=s["kind"], views={str(y): p for y, p in zip(YAWS, per)},
                         value={n: float(np.mean([p[n] for p in per])) for n in NAMES})
    (DATA / "palette.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    groups = [v["group"] for v in out.values()]
    stats = {"main: REAL 16 vs OURS 6": {n: test([v["value"][n] for v in out.values()], groups, n) for n in NAMES}}
    sub = {k: v for k, v in out.items() if v["kind"] == "boss"}
    stats["descriptive: real bosses 10 vs our creatures 5"] = {
        n: dict(real_median=float(np.median([v["value"][n] for v in sub.values() if v["group"] == "real"])),
                ours_median=float(np.median([v["value"][n] for v in sub.values() if v["group"] == "ours"])),
                auc=auc([v["value"][n] for v in sub.values() if v["group"] == "real"],
                        [v["value"][n] for v in sub.values() if v["group"] == "ours"], HIGHER[n])) for n in NAMES}
    gear = {k: v for k, v in out.items() if v["kind"] == "gear"}
    stats["descriptive: Astrolabe Pack vs 6 real gear"] = {
        n: dict(pack=gear["Astrolabe Pack"]["value"][n],
                real_gear_min_median_max=[float(f([v["value"][n] for v in gear.values() if v["group"] == "real"])) for f in (np.min, np.median, np.max)])
        for n in NAMES}
    (DATA / "palette-stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
    for n, t in stats["main: REAL 16 vs OURS 6"].items():
        print(f"{n:15s} real {t['real_median']:.3f} ours {t['ours_median']:.3f} auc {t['auc']:.2f} p {t['perm_p']:.4f} "
              f"{t['ours_on_ours_side']} dir {t['direction_as_predicted']} -> {'SEPARATES' if t['separates'] else 'no'}")
    print("\nper subject:")
    for k, v in out.items():
        print(f"{v['group']:5s} {k:22s} " + " ".join(f"{v['value'][n]:.3f}" for n in NAMES))


# ---------------------------------------------------------------- board
def font(n, bold=False):
    return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", n)


def lab_to_rgb(lab):
    x = np.array(lab, np.float32)[None, None]
    return tuple(int(round(v * 255)) for v in np.clip(cv2.cvtColor(x, cv2.COLOR_Lab2RGB)[0, 0], 0, 1))


def board():
    data = json.loads((DATA / "palette.json").read_text())
    stats = json.loads((DATA / "palette-stats.json").read_text())["main: REAL 16 vs OURS 6"]
    order = sorted(data, key=lambda k: (data[k]["group"] != "real", data[k]["kind"], k))
    TW, TH = 220, 220
    rows = len(order)
    W = 20 + TW + 20 + 300 + 20 + 8 * 92 + 20
    H = 150 + rows * (TH // 2 + 16) + 140
    page = Image.new("RGB", (W, H), (24, 25, 28)); d = ImageDraw.Draw(page)
    d.text((20, 12), "Palette and material contrast: 16 real endgame assets against 6 of ours", font=font(28, True), fill="white")
    d.text((20, 52), "Front three-quarter, HIGH-RES 3× render reduced 6× (box) for overview only; palette = k-means k=5 in Lab, "
                     "bar width = share; values = mean of front and rear three-quarter (PREREG-palette.md).", font=font(15), fill=(200, 205, 210))
    x0 = 20 + TW // 2 + 20 + 300 + 20
    for j, n in enumerate(NAMES):
        t = stats[n]
        d.text((x0 + j * 92, 84), n.replace("_", "\n", 1), font=font(13, True),
               fill=(255, 214, 120) if t["separates"] else (169, 214, 210))
        d.text((x0 + j * 92, 118), f"AUC {t['auc']:.2f}", font=font(12), fill=(200, 200, 200))
    y = 150
    for k in order:
        v = data[k]
        im = Image.open(PICS / f"{slug(k)}-192.png").convert("RGB")
        m = np.asarray(Image.open(PICS / f"{slug(k)}-192-mask.png")) > 0
        ys, xs = np.nonzero(m)
        crop = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        s = max(crop.width / (TW // 2), crop.height / (TH // 2))
        crop = crop.resize((max(1, int(crop.width / s)), max(1, int(crop.height / s))), Image.Resampling.BOX)
        page.paste(crop, (20 + (TW // 2 - crop.width) // 2, y))
        d.text((20 + TW // 2 + 20, y + 4), ("REAL · " if v["group"] == "real" else "OURS · ") + k, font=font(15, True),
               fill=(235, 235, 235) if v["group"] == "real" else (255, 214, 120))
        px = 20 + TW // 2 + 20
        for c in v["views"]["192"]["_palette"]:
            w = max(2, int(280 * c["share"]))
            d.rectangle((px, y + 30, px + w, y + 70), fill=lab_to_rgb(c["lab"])); px += w
        for j, n in enumerate(NAMES):
            d.text((x0 + j * 92, y + 30), f"{v['value'][n]:.2f}" if n != "hue_families" else f"{v['value'][n]:.1f}",
                   font=font(15), fill=(235, 235, 235) if v["group"] == "real" else (255, 214, 120))
        y += TH // 2 + 16
    d.text((20, y + 10), "Medians · REAL: " + "  ".join(f"{n} {stats[n]['real_median']:.2f}" for n in NAMES), font=font(14), fill=(220, 220, 220))
    d.text((20, y + 32), "Medians · OURS: " + "  ".join(f"{n} {stats[n]['ours_median']:.2f}" for n in NAMES), font=font(14), fill=(255, 214, 120))
    d.text((20, y + 58), "A measure in gold SEPARATES by the pre-registered rule (direction, AUC >= 0.80, permutation p <= 0.05, "
                         ">= 5 of 6 ours on our side); the rest do not.", font=font(14), fill=(200, 205, 210))
    page = page.crop((0, 0, W, y + 90))
    page.save(PROOF / "palette-board.png")
    print(PROOF / "palette-board.png", page.size)


if __name__ == "__main__":
    {"render": render_all, "measure": measure_all, "board": board}[sys.argv[1]]()
