"""inscene_boss.py: a boss standing in a REAL arena of the revision-239 map with a REAL player beside it for scale.

Every picture is drawn by the client's own map loader, actor path and software painter (`arena_view.exe` =
examples/asset_arena.rs + `plane N`, the renderer of research-arenas and of tools-render-quality/scene_quality.py),
classic mode, no shader of ours. Two cameras, each at two presets of tools-render-quality/PRESETS.md:

  Both views keep the CLIENT'S CAMERA RIG: distance = 600 + 3 x pitch (984 at the native pitch 128, PRESETS.md);
  what is fitted to the batch is the LENS, as the client's zoom does (default zoom = focal 256 on 512 x 334; the
  focal used is printed in inscene.json and on the board; zoom-in is capped at 1.75 x the default).
  played   yaw 0 (looking north), pitch 192/2048 (33.75 deg), rig distance 1176, zoomed out so the tallest boss of
           the batch and the player both fit; target between player and boss.
           The player stands WEST of the boss on the boss's middle row (same depth: a fair yardstick), facing it.
  close34  yaw 14336 (camera south-west of the boss, a three-quarter view of its front), pitch 128/2048 (the native
           pitch), rig distance 984, zoomed to fill the frame; the player stands on the south-east diagonal (perpendicular
           to the view, so at the boss's depth), facing it. (From the south-east a Colosseum column stood behind
           every boss's head; the south-west background is open.)
  faithful 1x = 512 x 334, focal 256; hires 3x = 1536 x 1002, focal 768 (the same camera, three times the samples).

ONE camera per view for the whole batch (fixed by the tallest boss), so bosses are compared at one scale.
The boss always stands on the same centre tile, facing south (angle 0); the scene is pinned (animated map objects
start at frame 0) and drawn at client cycle 2, so the only thing that changes between rows is the boss.

usage (run with -I):
  inscene_boss.py OUTDIR BOSS[=LABEL] [BOSS[=LABEL] ..] [--arena KEY] [--board PNG] [--title TEXT] [--player ITEMS]
  BOSS = npc:ID                      a real NPC by id (drawn from the source cache)
       | submission:PATH.json        ours: an NPC definition JSON (name, models [paths], size, scale, ambient,
                                     contrast, stand, walk, recolor, zbuffer; optional "sequences" {id: loose dir}
                                     and "bases" {id: base_B.dat} as fxpack.py takes them). It is packed ONCE into a
                                     private cache copy under studies/research-jagex-craft/caches/ (fxpack.py: every
                                     id checked free, everything read back byte for byte) and drawn by id from there.
       | packed:CACHE_DIR:NPC_ID     ours, already packed (e.g. render/boss-unsetting-a-cache/selected:16380)
  --arena KEY   a PLANE-0 key of research-arenas/arenas.py (the player line draws on plane 0 only); default colosseum: the Fortis Colosseum floor, Sol Heredit's
                own arena); the boss stands where that arena's real boss stands (its centre tile).
  --player      worn item ids for the yardstick player, comma separated (default: none = standard clothes)
writes OUTDIR/<slug>-<view>-<preset>.png for every boss, OUTDIR/plate-<view>-<preset>.png (the arena with the player
and no boss), OUTDIR/inscene.json (cameras, tiles, masks, checks) and, with --board, the board.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import argparse, hashlib, json, math, os, re, shutil, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.path.insert(0, str(TF / "studies/tools-render-quality"))
sys.path.insert(0, str(TF / "studies/research-arenas"))
sys.path.insert(0, str(TF / "tools"))
import quality as Q                     # the shared presets (raster_factor, PITCH, FOCAL) and the rebuild library
from arenas import BY as ARENAS
import osrscache as OC

ARENA_EXE = _AP.bindir() / 'arena_view.exe'
FXPACK = TF / "studies/research-effects2/fxpack.py"
SOURCE = Path(Q.L.cmesh.CACHE)
CACHES = HERE / "caches"
PY = Path(sys.executable)

VIEWS = {  # yaw (16384ths), pitch (2048ths), distance rule, target height rule
    "played": dict(yaw=0, pitch=192),
    "close34": dict(yaw=14336, pitch=128),
}
PRESETS = {"faithful": 1, "hires": 3}


def font(n, bold=False):
    try:
        return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", n)
    except OSError:
        return ImageFont.load_default()


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# ---------------------------------------------------------------- bosses
def model_height(paths, scale_y):
    top = 0.0
    for p in paths:
        v = OC.decode_model(Path(p).read_bytes())["vertices"]
        top = min(top, min(q[1] for q in v))
    return -top * scale_y / 128


def free_ids(n_models):
    """First model id and NPC id for a packed copy. Each submission gets its OWN cache copy, so the ids only need to
    be free in the source cache; fxpack.py checks that before writing a byte (an id in use stops the run)."""
    return 62900, 16420


def pack_submission(path):
    path = Path(path).resolve()
    sub = json.loads(path.read_text(encoding="utf-8"))
    rel = lambda p: Path(p) if Path(p).is_absolute() else (path.parent / p)
    models = [rel(m) for m in sub["models"]]
    digest = hashlib.sha256(json.dumps(sub, sort_keys=True).encode() + b"".join(m.read_bytes() for m in models)).hexdigest()[:16]
    m0, npc_id = free_ids(len(models))
    out = CACHES / digest
    if not (out / "packed.json").is_file():
        CACHES.mkdir(parents=True, exist_ok=True)
        for k in ("stand", "walk"):
            s = sub.get(k)
            if s is not None and str(s) not in sub.get("sequences", {}) and Q.L.seq_frames(s)[0] <= 0:
                raise SystemExit(f"{path}: {k} sequence {s} is not in the source cache and not in 'sequences'; "
                                 "pack it with its own sequences or use packed:CACHE:ID")
        man = {"models": {str(m0 + i): str(m) for i, m in enumerate(models)},
               "npcs": {str(npc_id): {"name": sub.get("name", "ours"), "models": [m0 + i for i in range(len(models))],
                                      "size": int(sub.get("size", 1)), "scale": sub.get("scale", [128, 128]),
                                      "ambient": int(sub.get("ambient", 0)), "contrast": int(sub.get("contrast", 0)),
                                      "zbuffer": bool(sub.get("zbuffer", True)), "recolor": sub.get("recolor", []),
                                      **{k: sub[k] for k in ("stand", "walk") if sub.get(k) is not None}}}}
        for k in ("sequences", "bases"):
            if sub.get(k):
                man[k] = {i: str(rel(d)) for i, d in sub[k].items()}
        tmp = CACHES / (digest + ".partial")
        if tmp.exists():
            shutil.rmtree(tmp)
        mf = CACHES / (digest + ".manifest.json")
        mf.write_text(json.dumps(man, indent=1), encoding="utf-8")
        r = subprocess.run([PY, "-I", FXPACK, SOURCE, tmp, mf], capture_output=True, text=True)
        (CACHES / (digest + ".pack.log")).write_text(r.stdout + r.stderr, encoding="utf-8")
        if r.returncode or "byte for byte: OK" not in r.stdout:
            raise SystemExit(f"fxpack failed for {path}:\n{r.stdout[-1500:]}{r.stderr[-1500:]}")
        tmp.rename(out)
        (out / "packed.json").write_text(json.dumps(dict(submission=str(path), npc=npc_id, manifest=man), indent=1), encoding="utf-8")
    info = json.loads((out / "packed.json").read_text(encoding="utf-8"))
    return dict(cache=out, npc=info["npc"], size=int(sub.get("size", 1)),
                height=model_height(models, sub.get("scale", [128, 128])[1]), name=sub.get("name", path.stem))


def resolve(spec):
    spec, _, label = spec.partition("=")
    if spec.startswith("npc:"):
        i = int(spec[4:])
        d = Q.L.npc_def(i)
        lo, hi, _, _ = Q.L.size_after_scale(i)
        b = dict(cache=SOURCE, npc=i, size=d["size"], height=float(-lo[1]), name=f"{d['name']} ({i})", real=True)
    elif spec.startswith("submission:"):
        b = pack_submission(spec[11:]); b["real"] = False
    elif spec.startswith("packed:"):
        cache, _, i = spec[7:].rpartition(":")
        b = dict(cache=Path(cache), npc=int(i), size=None, height=None, name=f"packed {i}", real=False)
    else:
        raise SystemExit(f"unknown boss spec {spec}")
    b["label"] = label or b["name"]
    b["spec"] = spec
    return b


# ---------------------------------------------------------------- drawing
def camera_lines(tile, yaw, pitch, dist, up, res, focal=Q.FOCAL):
    a = pitch * math.tau / 2048
    return [f"size {512 * res} {334 * res}", f"focal {focal * res:g}",
            f"camera {tile[0]:.4f} {tile[1]:.4f} {yaw} {dist * math.cos(a):.6f} {dist * math.sin(a):.6f} {up:.2f}"]


def capture(cache, lines, scratch, cycle=2):
    script = scratch / "stage.txt"
    prefix = scratch / "frame"
    script.write_text("\n".join([*lines, f"render {cycle} {prefix.as_posix()}"]) + "\n", encoding="utf-8")
    r = subprocess.run([ARENA_EXE, cache, script], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("arena_view failed:\n" + "\n".join(lines) + "\n" + r.stdout[-1500:] + r.stderr[-1500:])
    bmp = scratch / f"frame-{cycle:04}.bmp"
    with Image.open(bmp) as im:
        rgb = im.convert("RGB")
    bmp.unlink()
    size = re.search(r'size (\d+) at', r.stdout)
    return rgb, (int(size.group(1)) if size else None), r.stdout


def stage(arena, size):
    """Boss south-west tile so its centre sits on the arena's boss centre; player tiles for each view."""
    a = ARENAS[arena]
    bx0, by0 = a["boss"][1], a["boss"][2]
    cx, cy = bx0 + a["size"] / 2, by0 + a["size"] / 2
    bx, by = math.floor(cx - size / 2 + 1e-9), math.floor(cy - size / 2 + 1e-9)
    ccx, ccy = bx + size / 2, by + size / 2
    k = size / 2 + 2                                   # two clear tiles between the boss's edge and the player
    return dict(plane=a["plane"], boss=(bx, by), centre=(ccx, ccy),
                player={"played": (bx - 3, by + size // 2, 1536),                 # west, middle row, facing east
                        "close34": (math.floor(ccx + k - 1), math.floor(ccy - k), 768)})  # south-east, facing north-west


def rig_distance(pitch):
    """The client's camera rig: distance 600 + 3 x pitch (PRESETS.md: pitch 128 -> 984)."""
    return 600 + 3 * pitch


def cameras(tallest, centre, player_tile):
    """The camera stays on the client's rig (distance from pitch); the batch is fitted with the LENS, which is what
    the client's zoom changes. Frame-filling distances found by eye (played 2.0 H, close 1.3 H at focal 256) are
    converted to the equivalent focal at the rig distance. Default zoom = focal 256 on 512 x 334."""
    H = max(tallest, 200.0)
    tgt = ((player_tile[0] + 0.5 + centre[0]) / 2, centre[1])
    cams = {"played": dict(tile=tgt, fit=max(1300.0, 2.0 * H), up=max(100.0, 0.18 * H), **VIEWS["played"]),
            "close34": dict(tile=centre, fit=max(700.0, 1.3 * H), up=0.31 * H, **VIEWS["close34"])}
    for c in cams.values():
        c["dist"] = rig_distance(c["pitch"])
        c["focal"] = round(min(Q.FOCAL * 1.75, Q.FOCAL * c["dist"] / c.pop("fit")), 1)
    return cams


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("outdir", type=Path)
    ap.add_argument("bosses", nargs="+")
    # arena_view's `player` line always stands the player on plane 0 (client.data.position = [0, x, y]): on an
    # upper-plane arena (Tekton, Xarpus, Akkha, the Wardens, the Nightmare) the yardstick is not drawn. Plane 0 only.
    ap.add_argument("--arena", default="colosseum", choices=sorted(k for k, v in ARENAS.items() if v["plane"] == 0))
    ap.add_argument("--board", type=Path)
    ap.add_argument("--title", default="Bosses in a real arena, a standard player beside each")
    ap.add_argument("--player", default="-")
    a = ap.parse_args()
    out = a.outdir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bosses = [resolve(s) for s in a.bosses]
    with TemporaryDirectory(dir=out) as tmp:
        scratch = Path(tmp)
        for b in bosses:                     # packed bosses: learn size from the client, height from a default
            if b["size"] is None:
                _, b["size"], _ = capture(b["cache"], ["size 64 64", "focal 32", "plane 0", "camera 3200 3200 0 600 300 0",
                                                       f"npc {b['npc']} 3200 3200 0"], scratch)
                b["height"] = b["size"] * 128 * 1.2
        tallest = max(b["height"] for b in bosses)
        big = max(b["size"] for b in bosses)
        st0 = stage(a.arena, big)
        cams = cameras(tallest, st0["centre"], st0["player"]["played"])
        record = dict(arena=a.arena, arena_name=ARENAS[a.arena]["name"], renderer=str(ARENA_EXE), source_cache=str(SOURCE),
                      cycle=2, cameras={k: dict(v, tile=list(v["tile"])) for k, v in cams.items()}, bosses=[], player_items=a.player)
        # every boss is put on the SAME centre; the player keeps the tile fixed by the largest boss (one yardstick place)
        for view, cam in cams.items():
            ptile = st0["player"][view]
            for preset, res in PRESETS.items():
                base = ["plane %d" % st0["plane"], *camera_lines(cam["tile"], cam["yaw"], cam["pitch"], cam["dist"], cam["up"], res, cam["focal"]), "pin"]
                pl = f"player {ptile[0]} {ptile[1]} 0 {ptile[2]} {a.player}"
                plate, _, _ = capture(SOURCE, base + [pl], scratch)
                plate.save(out / f"plate-{view}-{preset}.png")
                empty, _, _ = capture(SOURCE, base, scratch)
                ys, xs = np.nonzero((np.asarray(empty) != np.asarray(plate)).any(2))
                record.setdefault("player_boxes", {})[f"{view}-{preset}"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
                for b in bosses:
                    st = stage(a.arena, b["size"])
                    im, sz, log = capture(b["cache"], base + [f"npc {b['npc']} {st['boss'][0]} {st['boss'][1]} 0", pl], scratch)
                    name = f"{slug(b['label'])}-{view}-{preset}.png"
                    im.save(out / name)
                    diff = (np.asarray(im) != np.asarray(plate)).any(2)
                    ys, xs = np.nonzero(diff)
                    b.setdefault("renders", {})[f"{view}-{preset}"] = dict(
                        file=name, boss_tile=list(st["boss"]), player_tile=list(ptile[:2]),
                        changed_pixels=int(diff.sum()),
                        changed_box=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None)
                    print(name, b["renders"][f"{view}-{preset}"]["changed_box"], flush=True)
        for b in bosses:
            record["bosses"].append({k: (str(v) if isinstance(v, Path) else v) for k, v in b.items()})
        (out / "inscene.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
    if a.board:
        board(out, record, a.board, a.title)


# ---------------------------------------------------------------- board
def union_box(record, key, pad, w, h, player_box):
    boxes = [b["renders"][key]["changed_box"] for b in record["bosses"] if b["renders"][key]["changed_box"]] + [player_box]
    x0 = max(0, min(b[0] for b in boxes) - pad); y0 = max(0, min(b[1] for b in boxes) - pad)
    x1 = min(w, max(b[2] for b in boxes) + pad); y1 = min(h, max(b[3] for b in boxes) + pad)
    return x0, y0, x1, y1


def board(out, record, path, title):
    """Rows = bosses. Columns: played faithful 1x (whole frame, natural size) | played hires 3x (crop) |
    close three-quarter hires 3x (crop). Crops are integer windows of the renders (no resampling); every crop window
    is the SAME for every row, so position and size compare across rows."""
    cols = []
    cp, cc = record["cameras"]["played"], record["cameras"]["close34"]
    lp = f"pitch {cp['pitch']}, distance {cp['dist']}, focal {cp['focal']:g}"
    lc = f"pitch {cc['pitch']}, distance {cc['dist']}, focal {cc['focal']:g}"
    for key, pad, label in (("played-faithful", 0, f"Played · FAITHFUL 1× whole frame · {lp}"),
                            ("played-hires", 36, f"Played · HIGH-RES 3× crop · same camera"),
                            ("close34-hires", 36, f"Close three-quarter · HIGH-RES 3× crop · {lc} (×3)")):
        with Image.open(out / record["bosses"][0]["renders"][key]["file"]) as im:
            w, h = im.size
        plate = np.asarray(Image.open(out / f"plate-{key}.png").convert("RGB"))
        if pad == 0:
            box = (0, 0, w, h)
        else:
            box = union_box(record, key, pad, w, h, record["player_boxes"][key])   # every boss and the player
        cols.append((key, box, label))
    LH, TH, GAP, LW = 34, 92, 18, 0
    widths = [b[2] - b[0] for _, b, _ in cols]
    heights = [b[3] - b[1] for _, b, _ in cols]
    rowh = max(heights) + LH
    W = sum(widths) + GAP * (len(cols) + 1)
    H = TH + len(record["bosses"]) * (rowh + GAP) + 80
    page = Image.new("RGB", (W, H), (24, 25, 28))
    d = ImageDraw.Draw(page)
    d.text((GAP, 10), title, font=font(30, True), fill="white")
    d.text((GAP, 52), f"{record['arena_name']} · client map loader, actor path and software painter (arena_view, classic) · "
                      "open at 100%: every panel is an unscaled window of a render", font=font(17), fill=(200, 205, 210))
    y = TH
    panels = []
    for b in record["bosses"]:
        x = GAP
        d.text((GAP, y + 4), ("REAL · " if b["real"] else "OURS · ") + b["label"], font=font(21, True),
               fill=(235, 235, 235) if b["real"] else (255, 214, 120))
        for (key, box, label), w in zip(cols, widths):
            with Image.open(out / b["renders"][key]["file"]) as im:
                crop = im.convert("RGB").crop(box)
            page.paste(crop, (x, y + LH))
            panels.append(dict(file=b["renders"][key]["file"], box=list(box), at=[x, y + LH]))
            x += w + GAP
        y += rowh + GAP
    x = GAP
    for (key, box, label), w in zip(cols, widths):
        d.text((x, H - 70), label.replace(" · ", "\n", 2), font=font(15, True), fill=(169, 214, 210))
        x += w + GAP
    page.save(path)
    record["board"] = dict(file=str(path), columns=[dict(key=k, box=list(b)) for k, b, _ in cols], panels=panels)
    (out / "inscene.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
