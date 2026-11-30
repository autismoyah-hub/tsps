"""form_study.py: form language of our originals against real ones. DESCRIPTIVE ONLY: nothing here is a pre-registered
test (the corpus per question is 3 to 10 items). GAP.md's silhouette measures (P4 sil_turn, C5 sil_cut) FAILED on
creatures and are NOT repeated; what is new here is ground-item staging and axis-aligned (primitive) construction.

  form_study.py measure   -> data/form.json, printed table
  form_study.py board     -> render/research-jagex-craft-proof/form-board.png
Run with -I. Reads models from the cache (tools/osrscache.py) and from our build folders; writes only here.

Mesh numbers (each on the drawn faces; area-weighted; y is up after flipping the cache's y-down):
  axis_share   share of surface area whose face normal lies within 10 degrees of one of the six axis directions
               (planes built square to the model's own axes: boxes, slabs, cylinders' caps). Higher = more primitive.
  up_share     share of surface area facing straight up within 15 degrees (a flat top: a slab lying on the ground).
  lift         height / longest horizontal extent (how much a ground item stands up off the tile).
  tilt_deg     angle between the vertices' longest principal axis and the ground plane (a staged object lies at an
               angle; a box dropped square lies at about 0).
  turn_deg     angle of the footprint's principal axis from the tile's x axis, folded to 0..45 (set at an angle on
               the tile vs square to it).
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.path.insert(0, str(TF / "tools"))
sys.path.insert(0, str(HERE))
import osrscache as OC

DATA = HERE / "data"
PROOF = TF / "render/research-jagex-craft-proof"
B = TF / "builds"
PACK = B / "hd-original-astrolabe-pack"

# real ground (inventory) model ids read from research-items/data/items.jsonl (the client's own item decoder)
GROUND = {"OURS Astrolabe Pack (ground.bin)": PACK / "ground.bin", "Diving apparatus 7535": 13813, "Ava's accumulator 10499": 20454,
          "Ava's assembler 22109": 35041, "Infernal cape 21295": 33144, "Fire cape 6570": 9631, "Torva platebody 26384": 49458,
          "Oathplate chest 30753": 56224, "Justiciar chestguard 22327": 35750, "Neitiznot faceguard 24271": 38897}
WORN = {"OURS Astrolabe Pack (male-worn.bin)": PACK / "male-worn.bin", "Diving apparatus 7535 (12758)": 12758,
        "Ava's assembler 22109 (34628)": 34628, "Ava's accumulator 10499 (20423)": 20423}
BOSSES = {"OURS Warden-General IV": [B / "boss-warden-general-4/boss-warden-general-4.bin"],
          "OURS Watcher IV": [B / "creature-stone-watcher-4/creature-stone-watcher-4.bin"],
          "OURS Unsetting A": [B / "boss-unsetting-a/unsetting.bin"],
          "OURS Unsetting B": [B / "boss-unsetting-b" / n for n in ("photosphere.bin", "veil.bin", "flare.bin")],
          "Sol Heredit 12821": [52580, 52582, 52578, 52585], "Branda 12596": [55951], "Nex 11278": [43209],
          "Tekton 7541": [32682], "Vardorvis 12223": [49298, 49299], "Araxxor 13668": [54289, 54290]}


def load(src):
    srcs = src if isinstance(src, list) else [src]
    V, F = [], []
    for s in srcs:
        m = OC.decode_model(Path(s).read_bytes()) if isinstance(s, Path) else OC.model(s)
        v = np.array(m["vertices"], float).reshape(-1, 3)
        f = np.array(m["faces"], int).reshape(-1, 3)
        keep = np.ones(len(f), bool)
        if m.get("alpha") is not None and len(m["alpha"]) == len(f):
            keep &= np.array(m["alpha"]) < 255            # fully transparent faces are not drawn
        if m.get("render_types") is not None and len(m["render_types"]) == len(f):
            keep &= (np.array(m["render_types"]) & 3) < 2   # 2/3 = hidden faces
        F.append(f[keep] + sum(len(x) for x in V)); V.append(v)
    V = np.concatenate(V); F = np.concatenate(F)
    V[:, 1] *= -1                                  # y up
    return V, F


def numbers(V, F):
    t = V[F]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    area = np.linalg.norm(n, axis=1) / 2
    ok = area > 0
    n = n[ok] / np.linalg.norm(n[ok], axis=1)[:, None]; area = area[ok]
    A = area.sum()
    axis = (np.abs(n).max(1) >= np.cos(np.radians(10)))
    up = np.abs(n[:, 1]) >= np.cos(np.radians(15))        # sign of y depends on winding: count both faces of a slab
    used = V[np.unique(F)]
    ext = used.max(0) - used.min(0)
    c = used - used.mean(0)
    w, vec = np.linalg.eigh(np.cov(c.T))
    main = vec[:, -1]
    tilt = np.degrees(np.arcsin(min(1.0, abs(main[1]))))
    fp = np.cov(c[:, [0, 2]].T); fw, fv = np.linalg.eigh(fp)
    turn = np.degrees(np.arctan2(abs(fv[1, -1]), abs(fv[0, -1]))) % 90
    return dict(faces=int(len(F)), axis_share=float(area[axis].sum() / A), up_share=float(area[up].sum() / A),
                lift=float(ext[1] / max(ext[0], ext[2])), tilt_deg=float(tilt), turn_deg=float(min(turn, 90 - turn)),
                extent=[round(float(x)) for x in ext])


def measure():
    out = {}
    for group, table in (("ground", GROUND), ("worn", WORN), ("boss", BOSSES)):
        out[group] = {}
        for name, src in table.items():
            V, F = load(src)
            out[group][name] = numbers(V, F)
            r = out[group][name]
            print(f"{group:6s} {name:38s} faces {r['faces']:5d} axis {r['axis_share']:.2f} up {r['up_share']:.2f} "
                  f"lift {r['lift']:.2f} tilt {r['tilt_deg']:5.1f} turn {r['turn_deg']:5.1f} ext {r['extent']}")
    DATA.mkdir(exist_ok=True)
    (DATA / "form.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- board
def font(n, bold=False):
    return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", n)


def silhouette(mask, h):
    ys, xs = np.nonzero(mask)
    m = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    im = Image.fromarray(np.where(m, 0, 255).astype(np.uint8))
    s = h / im.height
    return im.resize((max(1, round(im.width * s)), h), Image.Resampling.NEAREST).convert("RGB")


def ground_cells():
    """2x high-res ground cells from the equip board proof (equip-panels) cut into three, with tile-colour masks."""
    p = PROOF / "equip-panels"
    f = next(p.glob("ground-CLOSE-HIGH-RES2*.png"))
    im = Image.open(f).convert("RGB"); a = np.asarray(im)
    cells = []
    for k, name in enumerate(["Diving apparatus 7535", "OURS Astrolabe Pack", "Ava's accumulator 10499"]):
        c = a[:, k * 312:k * 312 + 300]
        cols, counts = np.unique(c.reshape(-1, 3), axis=0, return_counts=True)
        tiles = cols[np.argsort(-counts)[:2]]                      # the two flat tile colours
        mask = ~((c[..., None, :] == tiles[None, None]).all(3).any(2))
        cells.append((name, Image.fromarray(c), mask))
    return cells


def board():
    form = json.loads((DATA / "form.json").read_text())
    pics = DATA / "pictures"
    bosses = [("REAL Sol Heredit", "sol-heredit"), ("REAL Branda", "branda"), ("REAL Nex", "nex"), ("REAL Tekton", "tekton"),
              ("OURS Warden-General IV", "warden-general-iv"), ("OURS Unsetting A", "unsetting-a"), ("OURS Unsetting B", "unsetting-b")]
    worn = [("REAL Diving apparatus", "diving-apparatus"), ("REAL Ava's assembler", "ava-s-assembler"), ("OURS Astrolabe Pack", "astrolabe-pack")]
    W = 1700
    page = Image.new("RGB", (W, 2400), (24, 25, 28)); d = ImageDraw.Draw(page)
    d.text((20, 12), "Form language: black silhouettes and ground staging, real against ours", font=font(28, True), fill="white")
    d.text((20, 52), "Silhouettes are the item's / creature's own drawn pixels from the HIGH-RES 3× pictures of the palette study, "
                     "scaled (nearest) to a common height to compare SHAPE, not size. Descriptive; nothing here is a test.",
           font=font(15), fill=(200, 205, 210))
    y = 96
    for title, items, h in (("Bosses · front three-quarter (top) and rear three-quarter (below)", bosses, 230),
                            ("Worn back pieces · item pixels only · rear three-quarter (top) and front three-quarter (below)", worn, 170)):
        d.text((20, y), title, font=font(19, True), fill="white"); y += 30
        for row, yaw in enumerate((192, 1216) if items is bosses else (1216, 192)):
            x = 20
            for name, s in items:
                m = np.asarray(Image.open(pics / f"{s}-{yaw}-mask.png")) > 0
                sil = silhouette(m, h)
                if row == 0:
                    d.text((x, y), name, font=font(14, True), fill=(255, 214, 120) if name.startswith("OURS") else (230, 230, 230))
                page.paste(sil, (x, y + 22)); x += max(sil.width, 150) + 24
            y += h + 34
        y += 10
    d.text((20, y), "Ground items · client ground render (live_ground, high-res 2×) and silhouette from the same camera", font=font(19, True), fill="white"); y += 30
    x = 20
    gh = 0
    for name, im, mask in ground_cells():
        d.text((x, y), name, font=font(14, True), fill=(255, 214, 120) if name.startswith("OURS") else (230, 230, 230))
        page.paste(im, (x, y + 22))
        page.paste(silhouette(mask, 120), (x, y + 22 + im.height + 10))
        x += 330; gh = im.height
    y += 22 + gh + 10 + 120 + 30
    d.text((20, y), "Mesh numbers (descriptive; data/form.json)", font=font(19, True), fill="white"); y += 30
    for group in ("ground", "worn", "boss"):
        for name, r in form[group].items():
            d.text((20, y), f"{group:7s}", font=font(14), fill=(170, 170, 170))
            d.text((90, y), name, font=font(14, True), fill=(255, 214, 120) if name.startswith("OURS") else (230, 230, 230))
            d.text((470, y), f"axis-aligned area {r['axis_share']:.2f}   flat-top area {r['up_share']:.2f}   lift {r['lift']:.2f}   "
                             f"tilt {r['tilt_deg']:.0f}°   turn {r['turn_deg']:.0f}°   faces {r['faces']}", font=font(14), fill=(220, 220, 220))
            y += 21
        y += 8
    page = page.crop((0, 0, W, y + 20))
    page.save(PROOF / "form-board.png")
    print(PROOF / "form-board.png", page.size)


if __name__ == "__main__":
    {"measure": measure, "board": board}[sys.argv[1]]()
