"""Native held-item art, two independently fitted forms and a ground model."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image

from . import paths
from .boss_surfaces import _compile
from .native_renderer import _run_cmd
from .profiles import resolve_profile


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_held_item(spec_path, out_bin, *, polygon_tier="balanced", creativity=8, rev_era="rev239_osrs"):
    from .fable_craft.weapon_kit import export_weapon_forms, copy_donor_skins

    src, out = Path(spec_path), Path(out_bin)
    if rev_era != "rev239_osrs" or not out.name.endswith("-master.bin"):
        raise ValueError("Use rev239_osrs and an output ending in -master.bin")
    tag = out.name[:-len("-master.bin")]
    if not tag or any(not (c.isalnum() or c in "_-") for c in tag):
        raise ValueError("Use an alphanumeric label with underscores or hyphens")
    spec = json.loads(src.read_text(encoding="utf-8-sig"))
    ref = src.parent / spec["reference_png"]
    with Image.open(ref) as image:
        if image.format != "PNG":
            raise ValueError("Provide a local reference PNG")
        image.load()
    donors = [src.parent / spec[k] for k in ("male_fit", "female_fit")]
    if not all(p.is_file() for p in donors):
        raise FileNotFoundError("Both local fit references are required")
    if copy_donor_skins(donors[0]) != copy_donor_skins(donors[1]):
        raise ValueError("The two references require different pose labels")
    profile = resolve_profile("weapon_hd", polygon_tier=polygon_tier, creativity=creativity,
                              scale_tiles="1x1", rev_era=rev_era)
    level = ("classic_low", "balanced", "flagship_max").index(polygon_tier)
    budget = profile["computed_budgets"]["target_tris_per_part"]
    model, parts = _compile(spec, level, budget)
    overrides = spec.get("ground_palette", {})
    if not isinstance(overrides, dict) or overrides.keys() - spec["palette"].keys():
        raise ValueError("Override named palette entries only")
    ground_colors = None
    if overrides:
        # Inventory and floor share one light. Keep the actor's paint independent.
        ground = dict(spec, palette={**spec["palette"], **overrides})
        ground_colors = _compile(ground, level, budget)[0]["colors"]
    # Shared surface compiler outputs cache coordinates. Restore artist axes for fitting.
    vertices = np.array(model["vertices"])[:, [0, 2, 1]] * [1, 1, -1]
    diagnostic = spec.get("debug_sides", False)
    if type(diagnostic) is not bool:
        raise ValueError("Use a boolean for debug_sides")
    if diagnostic:
        a, b, c = vertices[np.asarray(model["faces"])].transpose(1, 0, 2)
        # Native face colours in opposing hues identify which side a camera sees.
        model["colors"] = np.where(np.cross(b-a, c-a)[:, 1] >= 0,
                                   (7 << 7) + 65, (21 << 10) + (7 << 7) + 65).tolist()
    names = [name for name, part in parts.items() for _ in range(part["face_count"])]
    scale, roll = float(spec.get("ground_scale", .62)), float(spec.get("roll_deg", 0))
    if not (.05 <= scale <= 2 and -360 <= roll <= 360):
        raise ValueError("Invalid ground_scale or roll_deg")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp)
        fit = dict(donor_male_bin=donors[0], donor_female_bin=donors[1],
                   roll_deg=roll, ground_scale=scale)
        mesh = (vertices, model["faces"], model["colors"], None, names)
        report = export_weapon_forms(root, tag, mesh, **fit, ground_colors=ground_colors)
        if "inspect_folds" in spec:
            if type(spec["inspect_folds"]) is not bool:
                raise ValueError("inspect_folds must be boolean")
            if spec["inspect_folds"]:
                from .held_folds import exported_folds
                report["folds"] = exported_folds(report["forms"], parts, spec["parts"])
        if "focus_study" in spec:
            from .held_focus import study_accent
            report["focus_study"] = study_accent(root, tag, spec, parts, mesh, fit, ground_colors)
        for info in report["forms"].values():
            p = Path(info["path"])
            info.update(path=str(out.parent / p.name), sha256=_sha(p))
        report.update(ok=True, status="encoded_for_inspection", acceptance_status="pending_owner_verdict",
                      spec_sha256=_sha(src), reference_sha256=_sha(ref), fit_sha256s=[_sha(p) for p in donors],
                      polygon_tier=polygon_tier, triangle_budget=budget, creativity=creativity, rev_era=rev_era,
                      roll_deg=roll, ground_scale=scale, ground_palette=overrides, diagnostic_only=diagnostic)
        (root / (tag+"-report.json")).write_text(json.dumps(report, indent=2), encoding="utf8")
        if any((out.parent / p.name).exists() for p in root.iterdir()):
            raise FileExistsError("Preserve all prior forms. Use a new revision")
        for p in root.iterdir():
            with (out.parent / p.name).open("xb") as target:
                target.write(p.read_bytes())
    return report


def _frames(pose, detail):
    stand, walk, run, cast = pose["seqs"]
    frames = [("front", 0, stand, 0, 300), ("back", 0, stand, 0, 1324),
              ("other", 1, stand, 0, 300), ("cast", 0, cast, pose["af"], 300),
              ("return", 0, cast, pose["af"], 1324), ("other-cast", 1, cast, pose["af"], 300)]
    if detail:
        frames.extend([("side", 0, stand, 0, 812), ("reverse", 0, stand, 0, 1836),
                       ("other-back", 1, stand, 0, 1324), ("other-return", 1, cast, pose["af"], 1324)])
        for g in (0, 1):
            frames.extend([(f"walk-{g}", g, walk, 2, 300), (f"run-{g}", g, run, 2, 300),
                           (f"close-{g}", g, stand, 0, 300), (f"close-back-{g}", g, stand, 0, 1324)])
    return frames


def _actor_image(lab, cache, bmp, entry, g, seq, frame, yaw, w, h, lens, aim, *, pitch=105):
    _run_cmd([str(lab), str(cache), str(bmp), "zoom=984", f"yaw={yaw}", f"pitch={pitch}",
              f"gender={g}", f"cell={w}x{h}", f"aim={aim}", "draw=actor",
              f"seq={seq}", f"frames={frame}", entry],
             env_extra={"W1B_BG": "4c5257", "CRAFT_FOCAL": str(lens), "W1B_LIGHT": "64,850,-30,-50,-30"})
    with Image.open(bmp) as raw:
        if raw.size != (w, h):
            raise ValueError("Native renderer returned an unexpected frame size")
        image = raw.convert("RGB")
        pixels = np.asarray(image)
        y, x = np.where(np.any(pixels != (76, 82, 87), axis=2))
        if not len(x):
            raise ValueError("Empty native capture")
    return image, bool(x.min() == 0 or y.min() == 0 or x.max() == w-1 or y.max() == h-1)


def held_study(model_bin, out_dir, *, female_bin=None, peer_item_id=None, stance="shadow", detail=False):
    """Capture uncropped game frames. A missing renderer never produces a substitute image."""
    from .fable_craft.weapon_kit import REAL_WEAPON_SPECS

    lab, cache = paths.get_w1b_lab_exe(require_eclipse_track=False), paths.get_rev239_cache_dir()
    if not lab or not cache:
        raise FileNotFoundError("Configure OSRS_W1B_LAB_EXE and OSRS_CACHE_239")
    if stance not in REAL_WEAPON_SPECS:
        raise ValueError("Select a known stance")
    pose = REAL_WEAPON_SPECS[stance]
    hashes = []
    if peer_item_id is not None:
        if model_bin or female_bin or peer_item_id != pose["item"]:
            raise ValueError("Use the matching peer stance without replacement models")
        entries = [f"item:{int(peer_item_id)}"] * 2
    else:
        if not model_bin or not female_bin:
            raise ValueError("Provide both fitted forms")
        files = [Path(p).resolve() for p in (model_bin, female_bin)]
        hashes = [_sha(p) for p in files]
        entries = [f"model:{p}@weapon" for p in files]

    dest = Path(out_dir)
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError("Use a new study directory")
    dest.mkdir(exist_ok=True, parents=True)
    frames = _frames(pose, detail)
    views = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, g, seq, frame, yaw in frames:
            close = name.startswith("close")
            w, h, lens = (480, 520, 1250) if close else (250, 264, 520)
            aim = 120 if close else 142
            bmp = Path(tmp) / (name+".bmp")
            image, edge = _actor_image(lab, cache, bmp, entries[g], g, seq, frame, yaw,
                                       w, h, lens, aim)
            file = dest / (name+".png")
            image.save(file)
            views[name] = dict(sha256=_sha(file), gender=g, sequence=seq, frame=frame, yaw=yaw,
                               lens=lens, aim=aim, size=[w, h],
                               edge=edge)
    report = dict(ok=not any(v["edge"] for v in views.values()), renderer="native_rev239_w1b_lab",
                  stance=stance, model_sha256s=hashes, peer_item_id=peer_item_id, views=views,
                  acceptance_status="pending_owner_verdict")
    (dest / "study.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    return report
