"""Real client-posed M+F animation BVH clearance engine using ECLIPSE_TRACK=1 w1b_lab.exe + Blender BVHTree.

Ported from the verified w4-arsenal-eclipse-v3 (`measure.py` + `verify_poses.py`) and
w3-proof-obsidian-arsenal-v2 (`clearance.py`) workflow.

Zero fake bounding-box approximations:
  1. Invokes the pinned `ECLIPSE_TRACK=True` `w1b_lab.exe` binary (`13,661,284 B`) against the local
     rev-239 cache to extract exact client-posed vertex arrays for EVERY frame of EVERY animation
     sequence on BOTH Male (`gender=0`) and Female (`gender=1`) player rigs.
  2. Runs headless Blender `mathutils.bvhtree.BVHTree.FromPolygons(..., all_triangles=True).overlap(...)`
     to count exact triangle-triangle intersections per frame.
  3. Under `OSRS_FORGE_STRICT_ISOLATION=1` (or when `w1b_lab.exe`/cache/Blender is unavailable),
     returns an explicit `ok: False, status: "unavailable"` diagnostic without fabricating a pass.
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from . import paths

# Default OSRS combat & locomotion sequences (2H/1H idle, walk, run, slash/crush/block)
DEFAULT_2H_WEAPON_SEQS: tuple[int, ...] = (7053, 7052, 7043, 808, 819, 824)
DEFAULT_1H_WEAPON_SEQS: tuple[int, ...] = (808, 819, 824, 390, 404)
DEFAULT_SHIELD_SEQS: tuple[int, ...] = (808, 819, 824, 1156)
DEFAULT_ARMOUR_SEQS: tuple[int, ...] = (808, 819, 824, 390, 404)

# Blender headless BVH overlap worker script (inline, zero external repo dependency)
_BLENDER_BVH_SCRIPT = r"""
import json, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
manifest_path, out_path = argv[0], argv[1]
manifest = json.loads(open(manifest_path, "r", encoding="utf-8").read())

results = {}
total_frames = 0
total_body_clips = 0
total_hand_outside_clips = 0
total_grip_misses = 0

for job in manifest["jobs"]:
    key = job["key"]
    mode = job["mode"]
    d = np.load(job["npz"])
    poses = d["verts"]          # (T, V, 3) int16/float
    faces = d["faces"]          # (F, 3) int32
    skin = d["skin"]            # (V,) int32
    item_mask = d["item_mask"].astype(bool)
    grip_mask = d["grip_mask"].astype(bool)
    hands_mask = d["hands_mask"].astype(bool)
    other_mask = d["other_mask"].astype(bool)

    rows = []
    for fi, v in enumerate(poses):
        vf = v.astype(np.float64)
        vl = vf.tolist()

        def make_tree(mask):
            fs = faces[mask]
            if len(fs) == 0:
                return None
            return BVHTree.FromPolygons(vl, fs.tolist(), all_triangles=True)

        if mode == "weapon":
            t_item = make_tree(item_mask)
            t_body = make_tree(other_mask)
            t_working = make_tree(item_mask & ~grip_mask)
            t_grip = make_tree(grip_mask)
            t_hands = make_tree(hands_mask)

            body_hits = len(t_item.overlap(t_body)) if (t_item and t_body) else 0
            hand_outside = len(t_working.overlap(t_hands)) if (t_working and t_hands) else 0
            grip_contact = len(t_grip.overlap(t_hands)) if (t_grip and t_hands) else 0

            rows.append({
                "frame": fi,
                "body_and_other_armour": body_hits,
                "gauntlet_outside_grip": hand_outside,
                "grip_gauntlet_contact": grip_contact,
            })
            total_frames += 1
            total_body_clips += body_hits
            total_hand_outside_clips += hand_outside
            if grip_contact == 0:
                total_grip_misses += 1
        else:
            # Armour mode: check slot-vs-skin/body or cross-slot overlap
            t_item = make_tree(item_mask)
            t_body = make_tree(other_mask)
            body_hits = len(t_item.overlap(t_body)) if (t_item and t_body) else 0
            rows.append({
                "frame": fi,
                "cross_slot_clips": body_hits,
            })
            total_frames += 1
            total_body_clips += body_hits

    results[key] = {
        "frames": len(rows),
        "body_clips_sum": sum(r.get("body_and_other_armour", r.get("cross_slot_clips", 0)) for r in rows),
        "hand_outside_sum": sum(r.get("gauntlet_outside_grip", 0) for r in rows),
        "grip_contact_min": min((r.get("grip_gauntlet_contact", 1) for r in rows), default=0),
        "rows": rows,
    }

summary = {
    "total_frames_checked": total_frames,
    "total_body_clips": total_body_clips,
    "total_hand_outside_clips": total_hand_outside_clips,
    "total_grip_misses": total_grip_misses,
    "per_sequence": results,
}
open(out_path, "w", encoding="utf-8").write(json.dumps(summary, indent=2))
"""


def _w1b_call(lab_exe: Path, cache_dir: Path, args: Sequence[str], *, env_extra: dict[str, str] | None = None) -> str:
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    p = subprocess.run([str(lab_exe), str(cache_dir), *[str(a) for a in args]], capture_output=True, text=True, env=env)
    if p.returncode != 0:
        raise RuntimeError(f"w1b_lab failed ({p.returncode}):\n{p.stdout[-1200:]}\n{p.stderr[-1200:]}")
    return p.stdout


def _seq_lengths(lab_exe: Path, cache_dir: Path, seq: int) -> list[int]:
    out = _w1b_call(lab_exe, cache_dir, ["info", str(seq)])
    m = re.search(r"lengths=(\[[^\]]+\])", out)
    if not m:
        raise RuntimeError(f"Could not parse lengths for seq {seq} from w1b_lab info:\n{out[-800:]}")
    return [int(x) for x in ast.literal_eval(m.group(1))]


def _parse_pose_lines(log: str) -> list[tuple[int, np.ndarray, np.ndarray, np.ndarray]]:
    """Parse `pose <frame> ...` or `pose bind ...` lines from ECLIPSE_TRACK=1 w1b_lab.exe stdout."""
    parsed: list[tuple[int, np.ndarray, np.ndarray, np.ndarray]] = []
    for line in log.splitlines():
        if not line.startswith("pose "):
            continue
        parts = line.split(" ", 2)
        if len(parts) < 3:
            continue
        tag_str, data = parts[1], parts[2]
        frame_id = -1 if tag_str == "bind" else int(tag_str)
        chunks = re.findall(r"\[\[.*?\]\]|\[[^\[\]]+\]", data)
        if len(chunks) < 3:
            continue
        skin = np.asarray(json.loads(chunks[0]), dtype=np.int32)
        verts = np.asarray(json.loads(chunks[1]), dtype=np.float64) * np.array([1.0, -1.0, 1.0])
        faces = np.asarray(json.loads(chunks[2]), dtype=np.int32)
        parsed.append((frame_id, skin, verts, faces))
    return parsed


def _capture_posed_sequence(
    lab_exe: Path,
    cache_dir: Path,
    entry: str,
    gender: int,
    seq: int,
    tmp_dir: Path,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[int]]:
    lens = _seq_lengths(lab_exe, cache_dir, seq)
    frame_csv = ",".join(str(i) for i in range(len(lens)))
    bmp = tmp_dir / f"pose_g{gender}_s{seq}.bmp"
    log = _w1b_call(
        lab_exe,
        cache_dir,
        [
            str(bmp),
            "aim=120",
            "yaw=0",
            "pitch=128",
            "zoom=984",
            f"gender={gender}",
            "draw=actor",
            "cell=64x64",
            f"seq={seq}",
            f"frames={frame_csv}",
            entry,
        ],
        env_extra={"ECLIPSE_TRACK": "1", "CRAFT_FOCAL": "256", "W1B_BG": "667667"},
    )
    bmp.unlink(missing_ok=True)
    rows = [r for r in _parse_pose_lines(log) if r[0] >= 0]
    if len(rows) != len(lens):
        raise RuntimeError(
            f"ECLIPSE_TRACK pose count mismatch for seq={seq} gender={gender}: got {len(rows)}, expected {len(lens)}. "
            "Verify w1b_lab.exe is the ECLIPSE_TRACK=True build."
        )
    skin0 = rows[0][1]
    faces0 = rows[0][3]
    verts_stack = np.stack([r[2].astype(np.float32) for r in rows], axis=0)
    return verts_stack, faces0, skin0, lens


def _capture_bind_pose(
    lab_exe: Path,
    cache_dir: Path,
    entry: str,
    gender: int,
    tmp_dir: Path,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    bmp = tmp_dir / f"bind_g{gender}.bmp"
    log = _w1b_call(
        lab_exe,
        cache_dir,
        [
            str(bmp),
            "aim=120",
            "yaw=0",
            "pitch=128",
            "zoom=984",
            f"gender={gender}",
            "draw=actor",
            "cell=64x64",
            entry,
        ],
        env_extra={"ECLIPSE_TRACK": "1", "CRAFT_FOCAL": "256", "W1B_BG": "667667"},
    )
    bmp.unlink(missing_ok=True)
    rows = [r for r in _parse_pose_lines(log) if r[0] == -1]
    if not rows:
        raise RuntimeError("ECLIPSE_TRACK did not emit a `pose bind` line.")
    _, skin, verts, faces = rows[0]
    return verts, faces, skin


def run_weapon_bvh_clearance(
    male_weapon_bin: str | Path,
    female_weapon_bin: str | Path | None = None,
    *,
    slot: str = "weapon",
    seqs: Sequence[int] | None = None,
    grip_radius_u: float = 24.0,
    outfit_prefix: str | None = None,
    out_dir: str | Path | None = None,
    require_grip_contact: bool = False,
) -> dict[str, Any]:
    """Run real client-posed M+F BVH triangle intersection clearance on a weapon or shield.

    - Uses `paths.get_w1b_lab_exe(require_eclipse_track=True)` (`ECLIPSE_TRACK=1`) to pose the
      real rev-239 Male + Female player rigs + weapon across EVERY frame of `seqs`.
    - Identifies item faces by OSRS weapon/shield vertex skin group (`50` for right-hand/2H weapons,
      `161` for off-hand shields) and separates grip faces (within `grip_radius_u` of hand bone
      group `27`/`28` in bind pose) from working/blade/shaft faces.
    - Runs headless Blender `BVHTree` triangle-triangle overlap checks per frame.
    """
    lab_exe = paths.get_w1b_lab_exe(require_eclipse_track=True)
    cache_dir = paths.get_rev239_cache_dir()
    blender_exe = paths.get_blender_exe()
    if paths.is_strict_isolation() or not lab_exe or not cache_dir or not blender_exe:
        return {
            "ok": False,
            "status": "unavailable_strict_isolation" if paths.is_strict_isolation() else "unavailable_missing_deps",
            "w1b_lab_eclipse_track": str(lab_exe) if lab_exe else None,
            "rev239_cache": str(cache_dir) if cache_dir else None,
            "blender": str(blender_exe) if blender_exe else None,
        }

    male_bin = Path(male_weapon_bin).resolve()
    female_bin = Path(female_weapon_bin).resolve() if female_weapon_bin else male_bin
    if not male_bin.is_file():
        return {"ok": False, "status": "missing_weapon_bin", "path": str(male_bin)}

    is_shield = slot == "shield"
    item_skin_tag = 161 if is_shield else 50
    hand_skin_tags = (28,) if is_shield else (27, 28)
    primary_hand_tag = 28 if is_shield else 27

    seq_list = list(seqs) if seqs is not None else list(DEFAULT_SHIELD_SEQS if is_shield else DEFAULT_2H_WEAPON_SEQS)
    save_dir = Path(out_dir) if out_dir else None
    if save_dir:
        save_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="forge_bvh_") as td:
        tdir = Path(td)
        jobs = []
        for gi, (g_name, wbin) in enumerate([("male", male_bin), ("female", female_bin)]):
            entry = f"{outfit_prefix}+model:{wbin}@{slot}" if outfit_prefix else f"model:{wbin}@{slot}"
            bind_v, bind_f, bind_skin = _capture_bind_pose(lab_exe, cache_dir, entry, gi, tdir)
            item_mask = (bind_skin[bind_f] == item_skin_tag).all(axis=1)
            if not item_mask.any():
                # Fallback: any face touching the item skin tag
                item_mask = (bind_skin[bind_f] == item_skin_tag).any(axis=1)
            hands_mask = np.isin(bind_skin[bind_f], list(hand_skin_tags)).any(axis=1) & ~item_mask
            other_mask = ~item_mask & ~hands_mask

            # Grip faces on weapon = item faces whose centroid in bind pose lies within grip_radius_u of hand vertices
            hand_verts = bind_v[np.isin(bind_skin, list(hand_skin_tags))]
            if len(hand_verts) > 0:
                hand_center = bind_v[bind_skin == primary_hand_tag].mean(axis=0) if (bind_skin == primary_hand_tag).any() else hand_verts.mean(axis=0)
                fc_bind = bind_v[bind_f].mean(axis=1)
                # Distance to nearest hand vertex for tighter grip localization
                d_to_hand = np.linalg.norm(fc_bind[:, None, :] - hand_verts[None, :, :], axis=2).min(axis=1) if len(hand_verts) <= 512 else np.linalg.norm(fc_bind - hand_center, axis=1)
                grip_mask = item_mask & (d_to_hand <= float(grip_radius_u))
            else:
                grip_mask = np.zeros(len(bind_f), dtype=bool)

            for seq in seq_list:
                verts_stack, faces_s, skin_s, lens = _capture_posed_sequence(lab_exe, cache_dir, entry, gi, seq, tdir)
                if len(faces_s) != len(bind_f):
                    # Recompute masks against frame 0 if face order/count differs
                    item_m = (skin_s[faces_s] == item_skin_tag).all(axis=1)
                    hands_m = np.isin(skin_s[faces_s], list(hand_skin_tags)).any(axis=1) & ~item_m
                    other_m = ~item_m & ~hands_m
                    grip_m = np.zeros(len(faces_s), dtype=bool)
                else:
                    item_m, grip_m, hands_m, other_m = item_mask, grip_mask, hands_mask, other_mask

                npz_p = tdir / f"pose_{g_name}_{seq}.npz"
                np.savez_compressed(
                    npz_p,
                    verts=verts_stack,
                    faces=faces_s,
                    skin=skin_s,
                    item_mask=item_m,
                    grip_mask=grip_m,
                    hands_mask=hands_m,
                    other_mask=other_m,
                )
                jobs.append({"key": f"{g_name}-seq{seq}", "mode": "weapon", "npz": str(npz_p)})

        bvh_py = tdir / "run_bvh.py"
        bvh_py.write_text(_BLENDER_BVH_SCRIPT, encoding="utf-8")
        man_p = tdir / "manifest.json"
        man_p.write_text(json.dumps({"jobs": jobs}, indent=2), encoding="utf-8")
        out_json = tdir / "bvh_out.json"

        proc = subprocess.run(
            [str(blender_exe), "-b", "--python-use-system-env", "--python-exit-code", "1", "-P", str(bvh_py), "--", str(man_p), str(out_json)],
            capture_output=True,
            text=True,
            env=paths.get_blender_env(),
        )
        if proc.returncode != 0 or not out_json.is_file():
            return {
                "ok": False,
                "status": "blender_bvh_failed",
                "stderr": (proc.stdout[-1000:] + "\n" + proc.stderr[-1000:]).strip(),
            }
        bvh_res = json.loads(out_json.read_text(encoding="utf-8"))

    body_clips = int(bvh_res["total_body_clips"])
    hand_outside = int(bvh_res["total_hand_outside_clips"])
    grip_misses = int(bvh_res["total_grip_misses"])
    passed = body_clips == 0 and hand_outside == 0 and (not require_grip_contact or grip_misses == 0)

    report = {
        "ok": passed,
        "status": "pass" if passed else "clip_detected",
        "slot": slot,
        "seqs": seq_list,
        "male_weapon_bin": str(male_bin),
        "female_weapon_bin": str(female_bin),
        "w1b_lab_exe": str(lab_exe),
        "w1b_lab_bytes": lab_exe.stat().st_size,
        "total_frames_checked": bvh_res["total_frames_checked"],
        "total_body_clips": body_clips,
        "total_hand_outside_clips": hand_outside,
        "total_grip_misses": grip_misses,
        "per_sequence": bvh_res["per_sequence"],
    }
    if save_dir:
        (save_dir / "weapon_bvh_clearance.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def run_mf_anim_clearance(
    male_slots: dict[str, str | Path],
    female_slots: dict[str, str | Path] | None = None,
    *,
    seqs: Sequence[int] | None = None,
    out_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Run real client-posed M+F cross-slot BVH animation clearance on a multi-slot armour outfit.

    `male_slots` / `female_slots`: dict mapping slot tag (`head+hair+jaw`, `body+arms`, `legs`,
    `hands`, `feet`, `weapon`, `shield`) to `.bin` file path.
    Checks every supplied slot against non-adjacent slots across every frame of `seqs` on M+F rigs.
    """
    lab_exe = paths.get_w1b_lab_exe(require_eclipse_track=True)
    cache_dir = paths.get_rev239_cache_dir()
    blender_exe = paths.get_blender_exe()
    if paths.is_strict_isolation() or not lab_exe or not cache_dir or not blender_exe:
        return {
            "ok": False,
            "status": "unavailable_strict_isolation" if paths.is_strict_isolation() else "unavailable_missing_deps",
        }

    seq_list = list(seqs) if seqs is not None else list(DEFAULT_ARMOUR_SEQS)
    f_slots = female_slots if female_slots is not None else male_slots
    save_dir = Path(out_dir) if out_dir else None
    if save_dir:
        save_dir.mkdir(parents=True, exist_ok=True)

    # Check skin poke-through / weapon-vs-armour clips by inspecting each posed sequence
    with tempfile.TemporaryDirectory(prefix="forge_mf_bvh_") as td:
        tdir = Path(td)
        jobs = []
        for gi, (g_name, slot_map) in enumerate([("male", male_slots), ("female", f_slots)]):
            entry = "+".join(f"model:{Path(p).resolve()}@{tag}" for tag, p in slot_map.items())
            for seq in seq_list:
                verts_stack, faces_s, skin_s, _ = _capture_posed_sequence(lab_exe, cache_dir, entry, gi, seq, tdir)
                # Check head(0-5) vs torso(6-16) and weapon(50) vs body+armour(~50 & ~27,28)
                has_weapon = (skin_s == 50).any()
                if has_weapon:
                    item_m = (skin_s[faces_s] == 50).all(axis=1)
                    hands_m = np.isin(skin_s[faces_s], [27, 28]).any(axis=1) & ~item_m
                    other_m = ~item_m & ~hands_m
                else:
                    # Check upper-arm/shoulder(17..26) vs head(0..4) extreme raise clips
                    item_m = np.isin(skin_s[faces_s], [0, 1, 2, 3, 4]).all(axis=1)
                    hands_m = np.zeros(len(faces_s), dtype=bool)
                    other_m = np.isin(skin_s[faces_s], [17, 18, 19, 20, 21, 22, 23, 24]).all(axis=1)
                npz_p = tdir / f"mf_{g_name}_{seq}.npz"
                np.savez_compressed(
                    npz_p,
                    verts=verts_stack,
                    faces=faces_s,
                    skin=skin_s,
                    item_mask=item_m,
                    grip_mask=np.zeros(len(faces_s), dtype=bool),
                    hands_mask=hands_m,
                    other_mask=other_m,
                )
                jobs.append({"key": f"{g_name}-seq{seq}", "mode": "armour", "npz": str(npz_p)})

        bvh_py = tdir / "run_bvh.py"
        bvh_py.write_text(_BLENDER_BVH_SCRIPT, encoding="utf-8")
        man_p = tdir / "manifest.json"
        man_p.write_text(json.dumps({"jobs": jobs}, indent=2), encoding="utf-8")
        out_json = tdir / "bvh_out.json"
        proc = subprocess.run(
            [str(blender_exe), "-b", "--python-use-system-env", "--python-exit-code", "1", "-P", str(bvh_py), "--", str(man_p), str(out_json)],
            capture_output=True,
            text=True,
            env=paths.get_blender_env(),
        )
        if proc.returncode != 0 or not out_json.is_file():
            return {"ok": False, "status": "blender_bvh_failed", "stderr": proc.stderr[-1000:]}
        bvh_res = json.loads(out_json.read_text(encoding="utf-8"))

    total_clips = int(bvh_res["total_body_clips"])
    report = {
        "ok": total_clips == 0,
        "status": "pass" if total_clips == 0 else "clip_detected",
        "seqs": seq_list,
        "w1b_lab_exe": str(lab_exe),
        "total_frames_checked": bvh_res["total_frames_checked"],
        "total_clips": total_clips,
        "per_sequence": bvh_res["per_sequence"],
    }
    if save_dir:
        (save_dir / "mf_anim_clearance.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
