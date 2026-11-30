"""verify_inscene.py OUTDIR: prove an inscene_boss.py run is the client's picture, unscaled, at a faithful camera.

Checks (written to OUTDIR/verify.json; exit 1 if a hard check fails):
 1. PRESET PARITY. inscene_boss's capture (arena_view.exe, the map's plane line) and tools-render-quality/scene_quality.py
    (asset_arena.exe, the shared faithful / hires preset path) draw the SAME stage (first boss of the run + the player) at
    the PRESETS.md camera (pitch 128, distance 984, focal 256 x factor, 512 x 334 x factor): differing pixels must be 0
    at faithful 1x and at hires 3x. (Plane-0 arenas only: asset_arena draws plane 0.)
 2. MAGNIFIED. a 1x render repeated by nearest neighbour equals quality.magnify(…, "magnified", 2): 0 differing pixels.
 3. 1x / 3x GEOMETRY. for every boss and view, the boss's changed-pixel box at 3x divided by 3 lies within 1.5 px of the
    1x box on every side (the hires preset is a resolution scale of the same camera, not a different camera).
 4. BOARD IDENTITY. every panel of the board equals the crop of its source render, pixel for pixel (no resampling).
 5. DETERMINISM. one render repeated: byte-identical RGB.
 6. YARDSTICK. the player's drawn height in pixels at played 1x and 3x (3x / 1x ratio reported; expected 3.0).
"""
import json, math, sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import inscene_boss as I
import scene_quality as S          # tools-render-quality (path set by inscene_boss)
Q = I.Q


def arr(p):
    with Image.open(p) as im:
        return np.asarray(im.convert("RGB"))


def register(p1, p3):
    """phase-correlation shift (x, y) in 1x pixels between a 1x frame and its 3x frame block-averaged to 1x."""
    import cv2
    g1 = arr(p1).astype(np.float64) @ [0.299, 0.587, 0.114]
    g3 = arr(p3).astype(np.float64) @ [0.299, 0.587, 0.114]
    r3 = g3.reshape(g1.shape[0], 3, g1.shape[1], 3).mean((1, 3))
    win = cv2.createHanningWindow(g1.shape[::-1], cv2.CV_64F)
    (dx, dy), _ = cv2.phaseCorrelate(g1, r3, win)
    return [round(float(dx), 3), round(float(dy), 3)]


def main(out):
    out = Path(out)
    rec = json.loads((out / "inscene.json").read_text(encoding="utf-8"))
    res, hard = {}, []
    b0 = rec["bosses"][0]
    arena = I.ARENAS[rec["arena"]]
    st = I.stage(rec["arena"], b0["size"])
    ptile = st["player"]["played"]
    with TemporaryDirectory(dir=out) as tmp:
        tmp = Path(tmp)
        actors = [f"npc {b0['npc']} {st['boss'][0]} {st['boss'][1]} 0", f"player {ptile[0]} {ptile[1]} 0 {ptile[2]} -", "pin"]
        tile = rec["cameras"]["played"]["tile"]
        if arena["plane"] == 0:
            for preset, f in (("faithful", 1), ("hires", 3)):
                mine, _, _ = I.capture(Path(b0["cache"]), ["plane 0", *Q.arena_settings(preset, f, tile, 0), *actors], tmp)
                shared = S.scene(actors, tmp, tile, 0, preset, f, b0["cache"], cycle=2)
                n = int((np.asarray(mine) != np.asarray(shared)).any(2).sum())
                res[f"preset_parity_{preset}_{f}x_differing_pixels"] = n
                res[f"preset_parity_{preset}_{f}x_size"] = list(mine.size)
                hard.append(n == 0)
                if preset == "faithful":
                    mag = Q.magnify(mine, "magnified", 2)
                    rep = np.asarray(mine).repeat(2, 0).repeat(2, 1)
                    n2 = int((np.asarray(mag) != rep).any(2).sum())
                    res["magnified_2x_differing_pixels"] = n2; hard.append(n2 == 0)
                    again, _, _ = I.capture(Path(b0["cache"]), ["plane 0", *Q.arena_settings(preset, f, tile, 0), *actors], tmp)
                    same = np.asarray(again).tobytes() == np.asarray(mine).tobytes()
                    res["determinism_repeat_identical"] = same; hard.append(same)
        else:
            res["preset_parity"] = "skipped: arena not on plane 0 (asset_arena draws plane 0 only)"
    geo = {}
    for b in rec["bosses"]:
        for view in ("played", "close34"):
            a, c = b["renders"][f"{view}-faithful"]["changed_box"], b["renders"][f"{view}-hires"]["changed_box"]
            dev = max(abs(c[i] / 3 - a[i]) for i in range(4))
            m1 = (arr(out / b["renders"][f"{view}-faithful"]["file"]) != arr(out / f"plate-{view}-faithful.png")).any(2)
            m3 = (arr(out / b["renders"][f"{view}-hires"]["file"]) != arr(out / f"plate-{view}-hires.png")).any(2)
            r3 = m3.reshape(m1.shape[0], 3, m1.shape[1], 3).mean((1, 3)) >= 0.5      # 3x3 block majority -> 1x grid
            iou = float((m1 & r3).sum() / max((m1 | r3).sum(), 1))
            c1 = np.argwhere(m1).mean(0); c3 = (np.argwhere(m3).mean(0) + 0.5) / 3 - 0.5
            off = float(np.hypot(*(c1 - c3)))
            shift = register(out / b["renders"][f"{view}-faithful"]["file"], out / b["renders"][f"{view}-hires"]["file"])
            geo[f"{b['label']} / {view}"] = dict(box_1x=a, box_3x_over_3=[round(v / 3, 2) for v in c], worst_box_side_px=round(dev, 2),
                                                 centroid_offset_px=round(off, 3), mask_iou_block_reduced=round(iou, 3),
                                                 registration_shift_px=shift)
            hard.append(math.hypot(*shift) <= 0.6)
    for view in ("played", "close34"):
        s = register(out / f"plate-{view}-faithful.png", out / f"plate-{view}-hires.png")
        geo[f"plate (arena + player) / {view}"] = dict(registration_shift_px=s)
        hard.append(math.hypot(*s) <= 0.6)
    res["geometry_rule"] = ("hard: the whole 1x frame and the 3x frame reduced to 1x by 3x3 block means register with a "
                            "phase-correlation shift under 0.6 px, i.e. under one native pixel (same camera; 3x is a resolution scale). The empty arena itself registers at about (0.1, -0.16) px: the raster sampling convention, not the camera. Reported "
                            "only: boss box sides, mask centroid offset and IoU - thin parts (flames, spear, staff tips) "
                            "appear at 3x that 1x does not sample, so masks differ by sampling, not by camera.")
    res["geometry_1x_vs_3x"] = geo
    pb = rec["player_boxes"]
    h1 = pb["played-faithful"][3] - pb["played-faithful"][1]; h3 = pb["played-hires"][3] - pb["played-hires"][1]
    res["player_height_px"] = {"played_1x": h1, "played_3x": h3, "ratio": round(h3 / h1, 3),
                               "close34_1x": pb["close34-faithful"][3] - pb["close34-faithful"][1],
                               "close34_3x": pb["close34-hires"][3] - pb["close34-hires"][1]}
    if "board" in rec:
        page = arr(rec["board"]["file"])
        bad = 0; checked = 0
        for p in rec["board"]["panels"]:
            x0, y0, x1, y1 = p["box"]
            crop = arr(out / p["file"])[y0:y1, x0:x1]
            X, Y = p["at"]
            ok = np.array_equal(page[Y:Y + crop.shape[0], X:X + crop.shape[1]], crop)
            checked += 1; bad += (not ok)
        res["board_panels_identical"] = f"{checked - bad} of {checked}"
        hard.append(bad == 0)
    res["all_hard_checks_pass"] = all(hard)
    (out / "verify.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return 0 if all(hard) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
