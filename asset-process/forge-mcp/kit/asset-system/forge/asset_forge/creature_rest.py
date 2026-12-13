"""Recompile and correct one explicit rest constraint, preserving the original edit graph."""
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np

from .osrs_codec import decode_model
from .surface_contacts import compare_joins


REST_TOOL = {
    "name": "correct_creature_rest",
    "description": ("Repair a signed side reach beyond a locked plane or a confirmed whole-body support error. "
                    "Rebuild against the original model and verify decoded triangles before saving a new source."),
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "required": ["boss_spec", "model_bin", "new_spec"],
        "properties": {
            **{k: {"type": "string"} for k in ("boss_spec", "model_bin", "new_spec")},
            "side": {"type": "object", "required": ["limit", "lock", "to"], "additionalProperties": False,
                     "properties": {"limit": {"enum": ["min_x", "max_x", "min_y", "max_y", "max_z"]},
                                    "lock": {"type": "integer"}, "to": {"type": "integer"},
                                    "parts": {"type": "array", "minItems": 1, "uniqueItems": True,
                                              "items": {"type": "string"}}}},
            "restore_ground_or_hover": {"type": "boolean"},
        },
    },
}


def _adjust(spec, before, side, restore):
    if type(restore) is not bool or restore == (side is not None):
        raise ValueError("Choose either a side or a confirmed whole-body support correction")
    if restore:
        delta = before.get("stance", {}).get("candidate_root_delta")
        if delta is None or "reshape_side" in spec:
            raise ValueError("Require uniform support errors with no pending side edit")
        origin = spec.get("root_offset", [0, 0, 0])
        spec["root_offset"] = [a+b for a, b in zip(origin, delta)]
        return dict(delta=delta)
    if not isinstance(side, dict) or set(side) - {"parts"} != {"limit", "lock", "to"}:
        raise ValueError("Supply limit, lock and to")
    k = side["limit"]
    if k not in ("min_x", "max_x", "min_y", "max_y", "max_z") or any(
            type(side[v]) is not int for v in ("lock", "to")):
        raise ValueError("Choose an outer side and signed integer lock and target")
    now = before["reach"]["limits"][k]
    if now == side["to"]:
        raise ValueError("Already at the promised reach")
    edit = spec.get("reshape_side", dict(side, **{"from": now}))
    if (k, side["lock"], side.get("parts")) != (edit["limit"], edit["lock"], edit.get("parts")):
        raise ValueError("Use the original side, parts and lock or reopen the unedited source")
    if side["to"] == edit["from"]:
        del spec["reshape_side"]
    else:
        spec["reshape_side"] = dict(edit, to=side["to"])
    return dict(side=side, observed=now)


def _compare(m0, m1, tags, operation):
    def coordinates(m):
        pts = np.asarray(m["vertices"])[m["faces"]]
        return pts[:, :, [0, 2, 1]] * [1, 1, -1]
    p, q = coordinates(m0), coordinates(m1)
    if p.shape != q.shape or m0["colors"] != m1["colors"]:
        raise ValueError("Triangle count or paint changed")
    if "delta" in operation:
        ok = np.array_equal(q, p + operation["delta"])
    else:
        side = operation["side"]
        name, axis = side["limit"].split("_")
        j = "xyz".index(axis)
        sign = 1 if name == "max" else -1
        lock = side["lock"]
        fixed = sign*(p[:, :, j]-lock) <= 0
        ok = (np.array_equal(q[fixed], p[fixed]) and
              all(np.array_equal(p[:, :, i], q[:, :, i]) for i in range(3) if i != j))
    if not ok:
        raise ValueError("Protected coordinates changed after encoding")
    change = (p != q).any(axis=(1, 2))
    parts = {}
    for name, row in tags.items():
        start = row["first_face"]
        count = int(change[start:start+row["face_count"]].sum())
        if count:
            parts[name] = count
    if not parts:
        raise ValueError("No changed native triangles")
    selection = operation.get("side", {}).get("parts")
    if selection is not None and set(parts) - set(selection):
        raise ValueError("Unselected parts changed after encoding")
    return parts


def correct_creature_rest(boss_spec, model_bin, new_spec, side=None, restore_ground_or_hover=False):
    from .boss_surfaces import build_boss_surfaces

    source = Path(boss_spec).resolve(strict=True)
    old = Path(model_bin).resolve(strict=True)
    dst = Path(new_spec).resolve()
    if dst.parent != source.parent or dst.suffix.lower() != ".json" or dst.exists():
        raise ValueError("Choose a fresh sibling JSON source")
    original, raw = source.read_bytes(), old.read_bytes()
    spec = json.loads(original.decode("utf-8-sig"))
    recipe = json.loads(old.with_suffix(".surfaces.json").read_bytes())["recipe"]
    controls = {k: recipe[k] for k in ("polygon_tier", "rev_era", "creativity", "palette_guard")}
    size = recipe["size_tiles"]
    controls["scale_tiles"] = f"{size}x{size}"
    with tempfile.TemporaryDirectory(prefix="rest-") as temp:
        root = Path(temp)
        old_joins, new_joins = {}, {}
        before = build_boss_surfaces(source, root/"before.bin", join_map=old_joins, **controls)
        if before["recipe"] != recipe or (root/"before.bin").read_bytes() != raw:
            raise ValueError("Original model or matching source has changed")
        operation = _adjust(spec, before, side, restore_ground_or_hover)
        updated = json.dumps(spec, indent=2, allow_nan=False).encode()
        spec["reference_png"] = str((source.parent/spec["reference_png"]).resolve(strict=True))
        trial = root/"trial.json"
        trial.write_text(json.dumps(spec), encoding="utf-8")
        after = build_boss_surfaces(trial, root/"trial.bin", join_map=new_joins, **controls)
        if after["surface_contacts"]["self_pairs"]:
            raise ValueError("This correction folds a surface. Redraw the joint")
        if side is not None and after["reach"]["limits"][side["limit"]] != side["to"]:
            raise ValueError("Target missed after encoding")
        if restore_ground_or_hover and any(v["error"] for v in after["stance"]["promises"].values()):
            raise ValueError("Support promises still differ")
        tags = json.loads(Path(before["surface_manifest"]).read_bytes())["parts"]
        moved = _compare(decode_model(raw), decode_model((root/"trial.bin").read_bytes()), tags, operation)
        if source.read_bytes() != original or old.read_bytes() != raw:
            raise ValueError("Input changed during preview")
        with dst.open("xb") as file:
            file.write(updated)
    return dict(status="rest_corrected_for_inspection", operation=operation, changed_faces=moved,
                joins=compare_joins(old_joins, new_joins),
                before=hashlib.sha256(raw).hexdigest(), after=after["model_sha256"], controls=controls,
                boss_spec=str(dst), undo=str(source), paint_unchanged=True, protected_coordinates_unchanged=True,
                next="Build the new source with the returned controls. Compare held profile, clay and all player sides.")
