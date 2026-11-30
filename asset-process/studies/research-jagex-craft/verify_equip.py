"""verify_equip.py: the renderers equip_board.py uses are the client's own, unchanged except the lens. Run with -I.

 1. craft_pose.exe with CRAFT_FOCAL=512 (the stock lens) equals the installed asset_pose.exe pixel for pixel, for the
    Astrolabe Pack on standard clothes and on the Meridian v5 set, the diving apparatus and Ava's assembler, 3 yaws.
 2. live_ground.exe with LIVE_FOCAL=700 equals the installed meridian_ground.exe (which picks 700 for narrow items) for
    the board's ground row (7535 | pack | 10499).
 3. MAGNIFIED: a 1x close-up repeated 2 x 2 by numpy equals PIL's nearest-neighbour 2x used on the board.
 4. DETERMINISM: one craft_pose call repeated is byte-identical.
Writes render/research-jagex-craft-proof/verify-equip.json; exit 1 if any check fails.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, os, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import equip_board as E

TF = HERE.parents[1]
EXD = _AP.bindir()
PACK = TF / "builds/hd-original-astrolabe-pack"
SET = "+".join("model:" + Path(p["path"]).as_posix() + "@" + p["slot"] for p in json.loads((PACK / "set.json").read_text())["pieces"])
OURS = "model:" + (PACK / "male-worn-labelled.bin").as_posix() + "@cape"


def bmp(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"))


def main():
    res, ok = {}, []
    entries = [OURS, "item:7535", "item:22109", SET + "+" + OURS]
    with TemporaryDirectory(dir=HERE) as tmp:
        tmp = Path(tmp)
        for yaw in (192, 512, 1216):
            pics = []
            for exe, env in ((_AP.exe('asset_pose.exe', EXD), {}), (E.POSE, {"CRAFT_FOCAL": "512"})):
                out = tmp / f"{exe.stem}-{yaw}.bmp"
                subprocess.run([str(exe), E.CACHE, str(out), "draw=actor", "zoom=984", "pitch=128", "aim=150", f"yaw={yaw}",
                                "cell=200x220", "seq=808", "frames=0", *entries], check=True, capture_output=True,
                               env={**os.environ, **env})
                pics.append(bmp(out))
            n = int((pics[0] != pics[1]).any(2).sum())
            res[f"craft_pose_vs_asset_pose_yaw{yaw}_differing_pixels"] = n; ok.append(n == 0 and pics[0].size > 0)
        d = tmp / "ours.def"
        d.write_bytes(E.itemcodec.encode(dict(model=1000100)))
        specs = ["item:7535", f"def:{d}+model:{(PACK / 'ground.bin').as_posix()}", "item:10499"]
        a = tmp / "stock.bmp"; b = tmp / "live.bmp"
        subprocess.run([str(_AP.exe('meridian_ground.exe', EXD)), E.CACHE, str(a), *specs], check=True, capture_output=True)
        subprocess.run([str(E.GROUND), E.CACHE, str(b), *specs], check=True, capture_output=True, env={**os.environ, "LIVE_FOCAL": "700"})
        n = int((bmp(a) != bmp(b)).any(2).sum())
        res["live_ground_700_vs_meridian_ground_differing_pixels"] = n; ok.append(n == 0)
        one = E.pose([OURS, "item:7535"], 192, E.FOCAL * E.CLOSE_ZOOM, (180, 160), 150, tmp)[0]
        two = one.resize((360, 320), Image.Resampling.NEAREST)
        n = int((np.asarray(one).repeat(2, 0).repeat(2, 1) != np.asarray(two)).any(2).sum())
        res["magnified_2x_differing_pixels"] = n; ok.append(n == 0)
        again = E.pose([OURS, "item:7535"], 192, E.FOCAL * E.CLOSE_ZOOM, (180, 160), 150, tmp)[0]
        same = np.asarray(one).tobytes() == np.asarray(again).tobytes()
        res["determinism_repeat_identical"] = same; ok.append(same)
    res["all_checks_pass"] = all(ok)
    out = TF / "render/research-jagex-craft-proof/verify-equip.json"
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
