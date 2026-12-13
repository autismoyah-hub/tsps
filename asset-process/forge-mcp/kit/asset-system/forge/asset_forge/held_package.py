"""Verify local native evidence and emit a TSPS custom-items import fragment."""
import json
from pathlib import Path

from PIL import Image

from .held_study import _frames, _sha


def _check_png(path, digest, size):
    if _sha(path) != digest:
        raise ValueError(f"Changed native image {path.name}")
    with Image.open(path) as frame:
        if frame.format != "PNG" or frame.size != size:
            raise ValueError(f"Unexpected format or dimensions for {path.name}")
        frame.load()


def bind_held(models, study, icon, png):
    from .fable_craft.weapon_kit import REAL_WEAPON_SPECS

    if not study or not icon or not png or not models or len(models) != 3:
        raise ValueError("Supply a detailed held study, exact icon receipt, PNG and male/female/ground models")
    study, icon = Path(study), Path(icon)
    hashes = [_sha(Path(p)) for p in models]
    if len({Path(p).stem.casefold() for p in models}) != 3 or len(set(hashes)) != 3:
        raise ValueError("Use three distinct models with unique stems")
    actor = json.loads(study.read_bytes())
    pose = REAL_WEAPON_SPECS.get(actor.get("stance"))
    if (not pose or actor.get("ok") is not True or actor.get("peer_item_id") is not None
            or actor.get("model_sha256s") != hashes[:2] or actor.get("renderer") != "native_rev239_w1b_lab"):
        raise ValueError("Mismatched or incomplete native held study")
    frames = {}
    for key, gender, sequence, frame, yaw in _frames(pose, True):
        info = actor["views"].get(key, {})
        w, h, lens, aim = (480, 520, 1250, 120) if key.startswith("close") else (250, 264, 520, 142)
        expected = dict(gender=gender, sequence=sequence, frame=frame, yaw=yaw, lens=lens, aim=aim, size=[w, h])
        if any(info.get(k) != v for k, v in expected.items()) or info.get("edge") is not False:
            raise ValueError(f"Incomplete, clipped or nonstandard native view {key}")
        _check_png(study.parent / (key + ".png"), info["sha256"], (w, h))
        frames[key] = info["sha256"]
    image, camera = check_icon_binding(icon, png, hashes[2])
    return dict(study_sha256=_sha(study), icon_receipt_sha256=_sha(icon), icon_sha256=image["sha256"],
                frame_sha256s=frames, model_sha256s=hashes, base_item_id=pose["item"], camera=camera,
                scope="local_file_consistency_only")


def check_icon_binding(icon, png, ground_sha256):
    image = json.loads(icon.read_bytes())
    fit = image.get("fitted_params", {})
    if (image.get("ok") is not True or image.get("diagnostic_only") is not False
            or image.get("renderer_mode") != "native_rev239_research_items"
            or image.get("ground_sha256") != ground_sha256 or fit.get("clipped") is not False):
        raise ValueError("Use an unclipped native icon of the exact ground model")
    _check_png(Path(png), image["sha256"], (36, 32))
    camera = image.get("camera", {})
    limits = dict(zoom2d=(1, 65535), xan2d=(0, 2047), yan2d=(0, 2047), zan2d=(0, 2047),
                  offsetX2d=(-32768, 32767), offsetY2d=(-32768, 32767), ambient=(-128, 127), contrast=(-640, 635))
    if (set(camera) != set(limits) or any(type(camera[k]) is not int or not lo <= camera[k] <= hi
                                         for k, (lo, hi) in limits.items())
            or camera["contrast"] % 5 or any(camera[k] != fit.get(f) for k, f in
                                             (("zoom2d", "zoom"), ("offsetX2d", "xof2d"), ("offsetY2d", "yof2d")))):
        raise ValueError("Invalid or mismatched item camera")
    return image, camera


def write_fragment(root, asset_name, item_id, model_ids, models, proof):
    row = item_row(root, asset_name, item_id, model_ids, models, proof, "Wield")
    (root / "custom-items.fragment.json").write_text(json.dumps([row], indent=2) + "\n", encoding="utf8")


def item_row(root, asset_name, item_id, model_ids, models, proof, action):
    if [_sha(p) for p in models] != proof["model_sha256s"]:
        raise ValueError("Packaged forms differ from study")
    files = {}
    for mid, src, kind in zip(model_ids, models, ("male", "female", "ground")):
        rel = f"forge-{item_id}/{kind}.dat"
        dst = root / "models" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())
        files[str(mid)] = rel
    props = dict(name=asset_name, model=model_ids[2], maleModel=model_ids[0], femaleModel=model_ids[1],
                 maleModel1=-1, maleModel2=-1, femaleModel1=-1, femaleModel2=-1,
                 recolorFrom=[], recolorTo=[], retextureFrom=[], retextureTo=[],
                 inventoryActions=[action, None, None, None, "Drop"], isTradable=False,
                 note=-1, noteTemplate=-1, unnotedId=-1, notedId=-1, placeholder=-1,
                 placeholderTemplate=-1, **proof["camera"])
    row = dict(id=item_id, baseItemId=proof["base_item_id"], objType=props,
               itemDef=dict(tradeable=False), models=files)
    return row
