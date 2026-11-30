"""equip_board.py: one clear review board for a WORN equipment piece and its GROUND item, beside two real references.

Answers the owner's "[quoted words withheld]" (sitting 2026-11-30-f, standing-1x.png: six
whole figures in 578 x 472). Everything is drawn by the client's own code, compiled here by build_lenses.py:
craft_pose.exe (examples/asset_pose.rs: the standard male figure assembled, lit once at rest and posed exactly as the
client poses a player, painted by the live client's priority pass; only its lens is an environment variable) and the
INSTALLED live_ground.exe (examples/live_ground.rs = meridian_ground.rs + LIVE_FOCAL: the ground-item model, scale,
recolours and light the client uses for an object on a tile; fixed close camera, 766 x 210, flat checker tiles).
(A ground renderer with a free camera and terrain colour was compiled by build_lenses.py --ground, but Windows
Application Control blocked the file on this machine; it is not used and the policy was not worked around.)

THE CAMERA. Always the client's rig: pitch 128/2048 and distance 984 (PRESETS.md FAITHFUL); what changes is the lens,
as the client's zoom changes it: GAME = default zoom (focal 256 on 512 x 334, 33.3 px per tile); CLOSE = the vanilla
inner zoom limit, 1.75 x the default (zoom 896; focal 448). HIGH-RES 3x multiplies focal and raster by 3; MAGNIFIED 2x
repeats each native pixel 2 x 2 (nearest). `aim` points the camera at the slot's height (asset_pose's own option).

THE BOARD (top to bottom)
  A  CLOSE-UP, HIGH-RES 3x   rows: front 3/4, rear 3/4, side; columns: ours | ref 1 | ref 2 on STANDARD clothes, then the
                             same three on the MATCHING SET. One crop window per row (all six columns register pixel for
                             pixel), cut to the slot's height band and to the drawn pixels: no empty margin.
  B  CLOSE-UP, FAITHFUL 2x   the same, drawn at 1x (focal 448) and magnified 2x nearest: the pixels the game makes.
  C  IN-GAME 1x STRIP        whole figures at the default zoom, natural size, front 3/4 and rear 3/4, generous spacing.
  D  GROUND                  ref 1 | ours | ref 2 one tile apart (live_ground's close camera): the native picture
                             magnified 2x nearest, and HIGH-RES 2x (lens doubled, each item drawn in the middle slot,
                             its central 300 px window). No default-zoom game view of the ground (the camera is fixed).

usage (run with -I; build_lenses.py first):
  equip_board.py OUT.png --slot SLOT --ours ENTRY --refs ENTRY ENTRY [--labels OURS REF1 REF2]
                 [--set SETENTRY] [--ground-ours PATH.bin [--ground-view VIEW.json]] [--ground-refs ID ID]
                 [--ground-focal 700|495] [--title TEXT] [--keep DIR]
  SLOT   head body legs cape weapon hands feet (sets the height band and the aim)
  ENTRY  an asset_pose entry: item:ID | model:PATH@SLOT[+HIDE..] (ours) | several joined by '+'
  --set  the matching outfit (asset_pose pieces joined by '+') worn under every column in the set half
  --ground-view  item view JSON for our ground model (itemcodec keys: scale, ambient, contrast, recolor...); default {}
Writes OUT.png and OUT.json (cameras, crop windows, files); --keep DIR also keeps every raw panel.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import argparse, json, math, os, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.path.insert(0, str(TF / "builds/player-set-v5-complete"))
import itemcodec

CACHE = _AP.fix(r"<OSRS_CACHE_239>")
POSE = _AP.exe('craft_pose.exe', HERE)
GROUND = _AP.bindir() / 'live_ground.exe'   # installed; read-only use
FOCAL, DIST, PITCH = 256, 984, 128          # PRESETS.md faithful rig
CLOSE_ZOOM = 1.75                           # vanilla inner zoom limit 896 / default 512
STAND = 808

# slot -> (aim height, band low, band high) in worn-space units (feet 0, crown ~196; asset_pose's scale)
SLOTS = {"head": (178, 122, 224), "body": (132, 66, 210), "legs": (56, -6, 120), "cape": (150, 86, 216),
         "weapon": (110, 30, 214), "hands": (100, 44, 150), "feet": (20, -8, 70)}
VIEWS = [("front 3/4", 192), ("rear 3/4", 1216), ("side", 512)]


def font(n, bold=False):
    try:
        return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", n)
    except OSError:
        return ImageFont.load_default()


def pose(entries, yaw, focal, cell, aim, scratch, seq=STAND):
    out = scratch / "pose.bmp"
    args = [POSE, CACHE, out, "draw=actor", f"zoom={DIST}", f"pitch={PITCH}", f"aim={aim}", f"yaw={yaw}",
            f"cell={cell[0]}x{cell[1]}", f"seq={seq}", "frames=0", *entries]
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True, env={**os.environ, "CRAFT_FOCAL": f"{focal:g}"})
    if r.returncode or "NOT APPLIED" in r.stdout or "WARNING" in r.stdout:
        raise SystemExit("craft_pose failed:\n" + " ".join(map(str, args)) + "\n" + r.stdout[-1500:] + r.stderr[-1500:])
    with Image.open(out) as im:
        im = im.convert("RGB")
    out.unlink()
    return [im.crop((k * cell[0], 0, (k + 1) * cell[0], cell[1])) for k in range(len(entries))]


def drawn_box(ims):
    """Union box of pixels differing from each image's corner (the cell background)."""
    box = None
    for im in ims:
        a = np.asarray(im)
        m = (a != a[0, 0]).any(2)
        ys, xs = np.nonzero(m)
        if not len(xs):
            continue
        b = [xs.min(), ys.min(), xs.max() + 1, ys.max() + 1]
        box = b if box is None else [min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3])]
    return box


def closeups(slot, columns, res, magnify, scratch):
    """rows of (view label, [images]) cropped to one window per row. columns: list of entries (6)."""
    aim, lo, hi = SLOTS[slot]
    focal = FOCAL * CLOSE_ZOOM * res
    ppu = focal / DIST                                       # pixels per unit near the target
    ch = int((hi - lo) * ppu) + 8 * res
    cw = int(max(ch * 1.25, 230 * ppu))
    cell = (cw, ch)
    shift = int((aim - (lo + hi) / 2) * ppu)               # the band's centre relative to the aim point (screen rows)
    rows, windows = [], []
    for label, yaw in VIEWS:
        ims = pose(columns, yaw, focal, (cw, ch + 2 * abs(shift)), aim, scratch)
        top = abs(shift) - shift                             # band window inside the taller cell
        ims = [im.crop((0, top, cw, top + ch)) for im in ims]
        pad = 6 * res
        b = drawn_box(ims) or [0, 0, cw, ch]
        win = (max(0, b[0] - pad), max(0, b[1] - pad), min(cw, b[2] + pad), min(ch, b[3] + pad))
        ims = [im.crop(win) for im in ims]
        if magnify > 1:
            ims = [im.resize((im.width * magnify, im.height * magnify), Image.Resampling.NEAREST) for im in ims]
        rows.append((label, ims)); windows.append(dict(view=label, yaw=yaw, cell=[cw, ch], window=list(map(int, win))))
    return rows, dict(focal=focal, distance=DIST, pitch=PITCH, aim=aim, band=[lo, hi], res=res, magnify=magnify, windows=windows)


def strip(columns, scratch):
    """whole figures at the GAME camera, 1x, front 3/4 and rear 3/4."""
    out = []
    for label, yaw in VIEWS[:2]:
        ims = pose(columns, yaw, FOCAL, (150, 110), 98, scratch)
        b = drawn_box(ims)
        win = (max(0, b[0] - 4), max(0, b[1] - 4), min(150, b[2] + 4), min(110, b[3] + 4))
        out.append((label, [im.crop(win) for im in ims]))
    return out, dict(focal=FOCAL, distance=DIST, pitch=PITCH, aim=98)


def ground(specs, scratch, focal):
    """live_ground.exe: 3 ground items one tile apart (left, middle, right) on flat tiles, fixed close camera
    (eye 28,-278,-340 -> target 0,-4,0: about 440 units, 39 degrees down), frame 766 x 210, lens LIVE_FOCAL."""
    out = scratch / "ground.bmp"
    r = subprocess.run([str(GROUND), CACHE, str(out), *specs], capture_output=True, text=True,
                       env={**os.environ, "LIVE_FOCAL": f"{focal:g}"})
    if r.returncode:
        raise SystemExit("live_ground failed:\n" + r.stdout + r.stderr)
    with Image.open(out) as im:
        im = im.convert("RGB")
    out.unlink()
    return im, dict(focal=focal, size=list(im.size), specs=[s.split("+model:")[-1] for s in specs], log=r.stdout.strip())


def ground_panels(refs, ours, scratch, focal):
    """(a) the three side by side at the native close lens, magnified 2x nearest;
    (b) HIGH-RES 2x: lens doubled, each item drawn in the MIDDLE slot (its neighbours kept, so light and tiles match),
    the central window kept: equal to a 2x raster at 2x lens cropped to its centre."""
    order = [refs[0], ours, refs[1]]
    base, info = ground(order, scratch, focal)
    two = base.resize((base.width * 2, base.height * 2), Image.Resampling.NEAREST)
    cells, infos = [], [info]
    for k in range(3):
        mid = [order[(k + 1) % 3], order[k], order[(k + 2) % 3]]       # item k in the middle
        im, inf = ground(mid, scratch, focal * 2)
        w = 300
        cells.append(im.crop(((im.width - w) // 2, 0, (im.width + w) // 2, im.height))); infos.append(inf)
    hi = Image.new("RGB", (3 * 300 + 2 * 12, cells[0].height), (24, 25, 28))
    for k, c in enumerate(cells):
        hi.paste(c, (k * 312, 0))
    return [("CLOSE · native lens · magnified 2× (nearest)", two), ("CLOSE · HIGH-RES 2× · each item centred", hi)], infos


def grid(page, d, x0, y0, rows, heads, gap=14, label_w=96, colgap=None):
    """paste rows of images; every row shares column x positions (max width per column)."""
    ncol = len(rows[0][1])
    colw = [max(r[1][k].width for r in rows) for k in range(ncol)]
    gaps = colgap or [gap] * ncol
    xs, x = [], x0 + label_w
    for k in range(ncol):
        xs.append(x); x += colw[k] + gaps[k]
    y = y0
    f = font(13, True)
    lines_max = 1
    for k, h in enumerate(heads):
        text = h if colw[k] >= 110 else str(k + 1)          # narrow columns: a number, explained in the legend
        lines, cur = [], ""
        for word in text.split():
            trial = (cur + " " + word).strip()
            if d.textlength(trial, font=f) > colw[k] + gaps[k] - 6 and cur:
                lines.append(cur); cur = word
            else:
                cur = trial
        lines.append(cur)
        lines_max = max(lines_max, len(lines))
        d.multiline_text((xs[k], y), "\n".join(lines), font=f, fill=(169, 214, 210) if k % 3 else (255, 214, 120), spacing=2)
    y += 8 + 17 * lines_max
    placed = []
    for label, ims in rows:
        rh = max(im.height for im in ims)
        d.text((x0, y + rh // 2 - 9), label, font=font(15, True), fill=(225, 225, 225))
        for k, im in enumerate(ims):
            page.paste(im, (xs[k] + (colw[k] - im.width) // 2, y))
            placed.append([xs[k] + (colw[k] - im.width) // 2, y, im.width, im.height])
        y += rh + gap
    return x, y, placed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--slot", required=True, choices=sorted(SLOTS))
    ap.add_argument("--ours", required=True)
    ap.add_argument("--refs", nargs=2, required=True)
    ap.add_argument("--labels", nargs=3, default=["Ours", "Reference 1", "Reference 2"])
    ap.add_argument("--set", default="")
    ap.add_argument("--set-label", default="matching set")
    ap.add_argument("--ground-ours", type=Path)
    ap.add_argument("--ground-view", type=Path)
    ap.add_argument("--ground-refs", nargs=2, type=int)
    ap.add_argument("--ground-focal", type=float, default=700.0,
                    help="live_ground lens: 700 (meridian_ground's own for narrow items) or 495 (its wide-item lens)")
    ap.add_argument("--title", default="Equipment review")
    ap.add_argument("--keep", type=Path)
    a = ap.parse_args()
    if not POSE.is_file() or not GROUND.is_file():
        ap.error("run build_lenses.py first")
    std = [a.ours, *a.refs]
    worn = std + ([a.set + "+" + e for e in std] if a.set else [])
    heads = [*a.labels] + ([f"{l} + {a.set_label}" for l in a.labels] if a.set else [])
    rec = dict(slot=a.slot, ours=a.ours, refs=a.refs, set=a.set, labels=a.labels, cache=CACHE,
               renderers=dict(pose=str(POSE), ground=str(GROUND)))
    with TemporaryDirectory(dir=HERE) as tmp:
        tmp = Path(tmp)
        A, rec["closeup_hires"] = closeups(a.slot, worn, 3, 1, tmp)
        B, rec["closeup_faithful"] = closeups(a.slot, worn, 1, 2, tmp)
        C, rec["strip"] = strip(worn, tmp)
        G = []
        if a.ground_ours and a.ground_refs:
            view = json.loads(a.ground_view.read_text()) if a.ground_view else {}
            dfile = tmp / "ours.def"
            dfile.write_bytes(itemcodec.encode(dict(view, model=1000100)))
            specs = [f"item:{a.ground_refs[0]}", f"def:{dfile}+model:{a.ground_ours.resolve()}", f"item:{a.ground_refs[1]}"]
            G, rec["ground"] = ground_panels(specs[::2], specs[1], tmp, a.ground_focal)
        if a.keep:
            a.keep.mkdir(parents=True, exist_ok=True)
            for tag, rows in (("closeup-3x", A), ("closeup-faithful-2x", B), ("strip-1x", C)):
                for label, ims in rows:
                    for k, im in enumerate(ims):
                        im.save(a.keep / f"{tag}-{label.replace(' ', '').replace('/', '')}-{k}.png")
            for name, im in G:
                im.save(a.keep / f"ground-{name.replace(' ', '').replace('·', '-').replace('/', '')}.png")

    # ---------------------------------------------------------------- compose
    half = [18] * 2 + [60] + [18] * 3 if a.set else None    # a wide gap between the standard half and the set half
    def gridsize(rows):
        ncol = len(rows[0][1]); colw = [max(r[1][k].width for r in rows) for k in range(ncol)]
        return 96 + sum(colw) + sum(half or [14] * ncol), 24 + sum(max(im.height for im in r[1]) + 14 for r in rows)
    wa, ha = gridsize(A); wb, hb = gridsize(B); wc, hc = gridsize(C)
    gw = max([im.width for _, im in G] or [0]) + 200
    W = max(wa, wb, wc + 40, gw) + 40
    H = 140 + (ha + 110) + (hb + 110) + (hc + 110) + sum(im.height + 60 for _, im in G) + 200
    page = Image.new("RGB", (W, H), (24, 25, 28))
    d = ImageDraw.Draw(page)
    d.text((20, 12), a.title, font=font(30, True), fill="white")
    d.text((20, 54), f"Slot: {a.slot}. Client pose and ground renderers, client camera rig (pitch {PITCH}, distance {DIST}); "
                     f"CLOSE = vanilla max zoom-in (focal {FOCAL * CLOSE_ZOOM:g} at 1x), GAME = default zoom (focal {FOCAL}). "
                     "Open at 100%: nothing on this board is resampled except the stated nearest-neighbour 2x.",
           font=font(15), fill=(200, 205, 210))
    d.text((20, 76), "Columns: " + " · ".join(f"{k + 1} = {h}" for k, h in enumerate(heads)), font=font(14, True),
           fill=(169, 214, 210))
    y = 108
    sections = []
    for title, rows in (("A · CLOSE-UP · HIGH-RES 3× · one crop window per row", A),
                        ("B · CLOSE-UP · FAITHFUL pixels magnified 2× (nearest) · same camera at 1×", B),
                        ("C · IN-GAME · FAITHFUL 1× · whole figure, default zoom, natural size", C)):
        d.text((20, y), title, font=font(20, True), fill="white"); y += 34
        _, y, placed = grid(page, d, 20, y, rows, heads, colgap=half)
        sections.append(dict(title=title, placed=placed)); y += 26
    if G:
        d.text((20, y), f"D · GROUND · {a.ground_refs[0]} | ours | {a.ground_refs[1]} · one tile apart · client ground-item "
                        "light and placement (live_ground) · flat checker tiles, not a map square", font=font(20, True), fill="white"); y += 34
        for name, im in G:
            d.text((20, y), name, font=font(15, True), fill=(225, 225, 225)); y += 22
            page.paste(im, (20, y)); y += im.height + 20
    page = page.crop((0, 0, W, y + 20))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    page.save(a.out)
    rec["board"] = dict(file=str(a.out), size=list(page.size), sections=sections)
    a.out.with_suffix(".json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print(a.out, page.size)


if __name__ == "__main__":
    main()
