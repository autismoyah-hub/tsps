"""Connect three original costume registrations to the actual six fitted files."""
import json
from pathlib import Path
import shutil

from .armour_study import SLOTS, FITS, LIGHT, ACCESSORIES, _sha, frame_plan
from .held_package import _check_png, check_icon_binding, item_row


def bind_set(models, options):
    from .armour_build import conflicting_joints
    from .fable_craft.armour_kit import Piece

    paths = [Path(p) for p in models]
    expected = [f"{s}-{g}.bin" for s in SLOTS for g in (*FITS, "ground")]
    if [p.name for p in paths] != expected:
        raise ValueError("Supply helm, body then legs, each in male/female/ground order")
    hashes = [_sha(p) for p in paths]
    if len(set(hashes)) != 9:
        raise ValueError("Check duplicate fitted or ground files")
    by_name = {p.name: Piece.from_bin(p) for p in paths}
    for fit in FITS:
        if conflicting_joints(by_name[f"{s}-{fit}.bin"] for s in SLOTS):
            raise ValueError(f"Conflicting {fit} joint labels at the same position")
    for name, obj in by_name.items():
        topo = obj.topo()
        if topo["open_edges"] or topo["nonmanifold_edges"]:
            raise ValueError(f"Open or shared seam in the authored costume at {name}")
    study = Path(options["study"])
    actor = json.loads(study.read_bytes())
    worn = {p.name: h for p, h in zip(paths, hashes) if not p.name.endswith("-ground.bin")}
    if (actor.get("renderer") != "native_rev239_w1b_lab" or actor.get("ok") is not True
            or actor.get("peer") is not None or actor.get("model_sha256s") != worn
            or actor.get("accessories") != list(ACCESSORIES) or actor.get("light") != LIGHT
            or actor.get("pitch") != 105 or actor.get("zoom") != 984):
        raise ValueError("Need a matching native outfit study with standard accessories and lighting")
    frames = {}
    for key, g, seq, frame, yaw, (w, h, lens, aim) in frame_plan(True):
        info = actor.get("views", {}).get(key, {})
        camera = dict(gender=g, sequence=seq, frame=frame, yaw=yaw, lens=lens, aim=aim, size=[w, h])
        if any(info.get(k) != v for k, v in camera.items()) or info.get("edge") is not False:
            raise ValueError(f"Incomplete or mismatched actor camera at {key}")
        _check_png(study.parent / (key + ".png"), info["sha256"], (w, h))
        frames[key] = info["sha256"]
    items = {}
    for i, slot in enumerate(SLOTS):
        conf = options[slot]
        item, base, name = conf["item_id"], conf["base_item_id"], conf["name"]
        if (type(item) is not int or not 50000 <= item < 65535 or type(base) is not int
                or not 0 < base < 50000 or not isinstance(name, str) or not name.strip()):
            raise ValueError(f"Supply unused item ID, stock base and name for {slot}")
        receipt = Path(conf["icon_receipt"])
        image, camera = check_icon_binding(receipt, conf["icon_png"], hashes[i*3+2])
        items[slot] = dict(name=name, item_id=item, base_item_id=base, camera=camera,
                           model_sha256s=hashes[i*3:i*3+3], icon_sha256=image["sha256"],
                           icon_receipt_sha256=_sha(receipt), icon=f"icons/{slot}-36x32.png")
    for key in ("item_id", "base_item_id"):
        if len({v[key] for v in items.values()}) != len(items):
            raise ValueError(f"All slots need different {key} values")
    return dict(study_sha256=_sha(study), frame_sha256s=frames, model_sha256s=hashes, items=items,
                scope="local_file_consistency_only")


def write_set(root, model_ids, models, proof, options):
    rows = []
    defs = []
    for j, slot in enumerate(SLOTS):
        part = proof["items"][slot]
        icon = root / part["icon"]
        icon.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(options[slot]["icon_png"], icon)
        _check_png(icon, part["icon_sha256"], (36, 32))
        sl = slice(3*j, 3*j+3)
        ids = model_ids[sl]
        rows.append(item_row(root, part["name"], part["item_id"], ids, models[sl], part, "Wear"))
        defs.append(dict(slot=slot, id=part["item_id"], name=part["name"], inventoryModel=ids[2],
                         maleModel0=ids[0], femaleModel0=ids[1], icon_36x32=part["icon"]))
    (root / "custom-items.fragment.json").write_text(json.dumps(rows, indent=2)+"\n", encoding="utf8")
    return defs
