"""Native counterfactual paint study for an authored, named fantasy ornament."""
from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import paths
from .held_study import _actor_image, _sha
from .native_renderer import render_native_item_icon

_CAMERA = dict(zoom2d=(1, 65535), xan2d=(0, 2047), yan2d=(0, 2047), zan2d=(0, 2047),
               offsetX2d=(-32768, 32767), offsetY2d=(-32768, 32767),
               ambient=(-128, 127), contrast=(-640, 635))


def _validate(spec, parts, poses):
    cfg = spec["focus_study"]
    if (not isinstance(cfg, dict) or set(cfg) - {"part", "stance", "camera", "pitch", "start_yaw", "motion_checks", "companions"}
            or not isinstance(cfg.get("part"), str) or cfg["part"] not in parts
            or not isinstance(cfg.get("stance"), str) or cfg["stance"] not in poses):
        raise ValueError("focus_study needs a part present at this tier, a known stance and optional camera")
    from .held_visibility import requested
    requested(cfg)
    if "companions" in cfg:
        names = cfg["companions"]
        if (not isinstance(names, list) or not 1 <= len(names) <= 2
                or not all(isinstance(n, str) and n in parts for n in names)
                or len(set(names + [cfg["part"]])) != len(names)+1 or "motion_checks" not in cfg):
            raise ValueError("Choose one or two other named parts for the motion checks")
    for name,limit in (("pitch",383), ("start_yaw",2047)):
        if name in cfg and (type(cfg[name]) is not int or not 0 <= cfg[name] <= limit):
            raise ValueError(f"{name} must be an integer from 0 to {limit}")
    if spec.get("debug_sides"):
        raise ValueError("Disable debug_sides to study the original colours")
    if "camera" in cfg:
        cam = cfg["camera"]
        if (not isinstance(cam, dict) or cam.keys() != _CAMERA.keys()
                or any(type(cam[k]) is not int or not lo <= cam[k] <= hi
                       for k, (lo, hi) in _CAMERA.items()) or cam["contrast"] % 5):
            raise ValueError("Supply the complete camera from an exact native icon receipt")


def _measure(original, a, b, *, icon=False):
    """Only the selected faces differ between a and b. Never threshold the artwork by hue."""
    if not original.size == a.size == b.size:
        raise ValueError("Unmatched image sizes")
    rgb = np.asarray(original.convert("RGB"))
    mask = np.any(np.asarray(a.convert("RGB")) != np.asarray(b.convert("RGB")), axis=2)
    if icon:
        alpha = np.asarray(original.getchannel("A"))
        if any(not np.array_equal(alpha, np.asarray(p.getchannel("A"))) for p in (a, b)):
            raise ValueError("Icon coverage changed between paint probes")
        mask &= alpha != 0
    y, x = np.where(mask)
    result = dict(pixels=int(len(x)), box_xyxy=None, median_rgb=None, background_contact_px=None)
    if len(x):
        result.update(box_xyxy=[int(x.min()), int(y.min()), int(x.max()), int(y.max())],
                      median_rgb=np.rint(np.median(rgb[mask], axis=0)).astype(int).tolist())
    if not icon:
        bg = np.pad(np.all(rgb == (76, 82, 87), axis=2), 1)
        contact = bg[1:-1, :-2] | bg[1:-1, 2:] | bg[:-2, 1:-1] | bg[2:, 1:-1]
        result["background_contact_px"] = int((mask & contact).sum())
    return result, Image.fromarray(mask)


def _markers(tmp, mesh, fit, ground, part):
    # Re-export through the same quantizer. Face indices can shift on the smaller form.
    from .fable_craft.weapon_kit import export_weapon_forms

    vertices, faces, colors, flat, names = mesh
    selected = np.ones(len(names), dtype=bool) if part is None else np.asarray(names) == part
    for label, hue in (("hot", 0), ("cold", 32)):
        marker = (hue << 10) | (7 << 7) | 64
        paint = np.where(selected, marker, colors)
        floor = np.where(selected, marker, colors if ground is None else ground)
        export_weapon_forms(tmp, label, (vertices, faces, paint, flat, names), **fit,
                            ground_colors=floor)
        yield tmp / label


def _icon(model, png, cam):
    receipt = render_native_item_icon(
        model, png, zoom=cam["zoom2d"], xof2d=cam["offsetX2d"], yof2d=cam["offsetY2d"],
        xan2d=cam["xan2d"], yan2d=cam["yan2d"], zan2d=cam["zan2d"], ambient=cam["ambient"],
        contrast=cam["contrast"], auto_fit=False, center_model=False)
    if receipt.get("status") not in ("ok", "clipped_icon"):
        raise RuntimeError(f"Native focus icon unavailable: {receipt.get('status')} {receipt.get('missing', '')}")
    if receipt["camera"] != cam or receipt["ground_sha256"] != _sha(model):
        raise ValueError("Focus icon does not match ground file or camera")
    with Image.open(png) as im:
        if im.size != (36, 32):
            raise ValueError("Unexpected inventory size")
        return im.convert("RGBA"), receipt


def _palette_comparison(views, slot, roles):
    """A lit sample, not a colour target. Do not infer a hue from missing pixels."""
    changed = [key for key, pair in roles.items() if pair["worn"] != pair["ground"]]
    result = dict(changed_roles=changed, samples=[])
    if not slot or slot["edge"] or not slot["pixels"]:
        return result
    for fit in ("male", "female"):
        actor = max((v for v in views if v["fit"] == fit and v["pose"] == "stand"
                     and not v["edge"] and v["pixels"]), key=lambda v: v["pixels"], default=None)
        if actor:
            delta = [i - a for i, a in zip(slot["median_rgb"], actor["median_rgb"])]
            result["samples"].append(dict(fit=fit, yaw=actor["yaw"], icon_minus_worn_rgb=delta))
    return result


def _repairs(part, views, slot, comparison):
    advice = []
    for fit in ("male", "female"):
        for pose in ("stand", "cast"):
            group = [v for v in views if v["fit"] == fit and v["pose"] == pose]
            low = min(group, key=lambda v: v["pixels"])
            high = max(group, key=lambda v: v["pixels"])
            opposite = next(v for v in group if v["yaw"] == (low["yaw"] + 1024) % 2048)
            clipped = [v["yaw"] for v in group if v["edge"]]
            if clipped:
                change = f"Inspect clipping at {clipped} on a wider canvas before comparing coverage."
            elif high["pixels"] == 0:
                change = f"Check that {part} survives integer export, then isolate its outline in the drawing."
            elif low["pixels"] * 4 < high["pixels"]:
                change = (f"Test moving {part} off the midplane while keeping roll and paint fixed. "
                          "Check the opposite profile before changing light.")
            elif low["background_contact_px"] == 0:
                change = (f"If {part} should break the outline, open the surrounding arc on this side. "
                          "Compare the opposite view at the same size.")
            else:
                change = "Inspect the thinnest view beside the fullest before revising the drawing."
            advice.append(dict(fit=fit, pose=pose, sequence=low["sequence"], frame=low["frame"],
                               yaw=low["yaw"], pixels=low["pixels"], compare_yaw=high["yaw"],
                               compare_pixels=high["pixels"], opposite_yaw=opposite["yaw"],
                               opposite_pixels=opposite["pixels"], change=change))
    if slot:
        if slot["edge"]:
            advice.append(dict(change="Refit the clipped icon and repeat at the new fixed camera."))
        elif not slot["pixels"]:
            advice.append(dict(change=f"Rotate only the icon camera to expose {part}. Recheck the 36x32 slot."))
        elif comparison["changed_roles"]:
            role = comparison["changed_roles"][0]
            advice.append(dict(change=f"If the slot colour breaks continuity, restore {role} in ground_palette. "
                                      "Keep lighting fixed and verify both worn hashes."))
        else:
            advice.append(dict(change="The focus uses the same paint in both forms. If the slot reads differently, "
                                      "compare lighting and visible facets before changing the palette."))
    return advice


def study_accent(root, tag, spec, parts, mesh, fit, ground):
    """Called inside the build staging directory. Diagnostic images stay out of delivery forms."""
    from .fable_craft.weapon_kit import REAL_WEAPON_SPECS

    _validate(spec, parts, REAL_WEAPON_SPECS)
    cfg = spec["focus_study"]
    part, stance = cfg["part"], cfg["stance"]
    pose = REAL_WEAPON_SPECS[stance]
    lab, cache = paths.get_w1b_lab_exe(require_eclipse_track=False), paths.get_rev239_cache_dir()
    if not lab or not cache:
        raise FileNotFoundError("Configure OSRS_W1B_LAB_EXE and OSRS_CACHE_239 for focus_study")
    roles = {k: dict(worn=spec["palette"][k], ground=spec.get("ground_palette", {}).get(k, spec["palette"][k]))
             for k in parts[part]["paint_roles"]}
    pitch = cfg.get("pitch",105)
    start = cfg.get("start_yaw",300)
    views, slot = [], None
    sheet = Image.new("RGB", (1000, 4 * 288 + 64), "#182129")
    draw = ImageDraw.Draw(sheet)
    with tempfile.TemporaryDirectory(dir=root) as folder:
        tmp = Path(folder)
        stems = [root / tag, *_markers(tmp, mesh, fit, ground, part)]
        for g, form in enumerate(("male", "female")):
            entries = [f"model:{stem.resolve()}-{form}.bin@weapon" for stem in stems]
            for label, seq, frame in (("stand", pose["seqs"][0], 0), ("cast", pose["seqs"][3], pose["af"])):
                for yaw in [(start + 512*i) % 2048 for i in range(4)]:
                    if "companions" in cfg:
                        from .held_row import actor_row
                        shots = actor_row(lab, cache, tmp / "base.bmp", entries, g, seq, frame, yaw, pitch)
                    else:
                        shots = [_actor_image(lab, cache, tmp / f"{len(views)}-{i}.bmp", entry, g, seq, frame,
                                              yaw, 250, 264, 520, 142, pitch=pitch) for i, entry in enumerate(entries)]
                    data, _ = _measure(*(im for im, _ in shots))
                    x, y = len(views) % 4 * 250, len(views) // 4 * 288
                    sheet.paste(shots[0][0], (x, y + 24))
                    draw.text((x + 6, y + 5), f"{form}  {label}  {yaw}     {data['pixels']} px"
                              + ("   EDGE" if shots[0][1] else ""), fill="white")
                    views.append(dict(fit=form, pose=label, sequence=seq, frame=frame, yaw=yaw,
                                      edge=shots[0][1], **data))
        if "camera" in cfg:
            icons = [_icon(Path(f"{stem}-ground.bin"), tmp / f"{i}.png", cfg["camera"])
                     for i, stem in enumerate(stems)]
            data, mask = _measure(*(im for im, _ in icons), icon=True)
            icon, receipt = icons[0]
            slot = dict(**data, camera=cfg["camera"], sha256=receipt["sha256"],
                        edge=receipt["fitted_params"]["clipped"])
            sheet.paste("#3e3529", (8, 1168, 44, 1200))
            sheet.paste(icon, (8, 1168), icon)
            sheet.paste(mask.convert("RGB"), (54, 1168))
            draw.text((104, 1177), f"36x32   |   focus mask    {data['pixels']} px"
                      + ("   EDGE" if slot["edge"] else ""), fill="white")
        else:
            draw.text((10, 1177), "Inventory omitted. Supply a fixed icon camera for comparison.", fill="white")
        motion = {}
        if "motion_checks" in cfg:
            from .held_visibility import capture
            motion["motion"] = capture(root, tag, tmp, lab, cache, pose, cfg, stems, mesh, fit, ground)
    file = root / (tag + "-focus.png")
    sheet.save(file)
    comparison = _palette_comparison(views, slot, roles)
    return dict(scope="native_repaint_diagnostic_only", part=part, stance=stance, palette=roles,
                pitch=pitch, start_yaw=start,
                sheet=file.name, sheet_sha256=_sha(file), views=views, icon=slot,
                palette_comparison=comparison, inspect=_repairs(part, views, slot, comparison), **motion)
