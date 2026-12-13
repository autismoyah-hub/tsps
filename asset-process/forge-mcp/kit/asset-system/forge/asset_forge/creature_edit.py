"""Apply a reversible branch pose in a new source and verify unchanged native faces."""
import hashlib
import json
from pathlib import Path
import tempfile


POSE_TOOL = {
    "name": "pose_creature_region",
    "description": ("Repose a named branch in a new sibling source. Use degrees for a rigid turn or bend_degrees for a gradual curve. "
                    "Recompile both versions and protect listed regions by snapped geometry and colour. "
                    "Locate the most compressed or stretched face on the decoded model. Keep the old source for undo. Use build_cad_asset on the new spec to render."),
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "required": ["boss_spec", "new_spec", "part", "edit"],
        "properties": {
            "boss_spec": {"type": "string"}, "new_spec": {"type": "string"},
            "part": {"type": "string"},
            "edit": {"type": "object", "required": ["region"], "additionalProperties": False,
                     "properties": {"region": {"type": "string"}, "degrees": {"type": "number"},
                                    "bend_degrees": {"type": "number", "minimum": -180, "maximum": 180,
                                                     "description": "Turn progressively around axis from the fixed root to the free tip, before any rigid move."},
                                    **{k: {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}
                                       for k in ("axis", "move", "pivot")}}},
            "protect": {"type": "array", "items": {"type": "string"}},
            "scale_tiles": {"type": "string"},
            "polygon_tier": {"enum": ["classic_low", "balanced", "flagship_max"]},
        },
    },
}


def _region_faces(model, row):
    """Use decoded triangle corners, including the reflected side after grid rounding."""
    import numpy as np

    names = row["regions"] * (2 if row["mirrored"] else 1)
    first = row["first_face"]
    indices = model["faces"][first:first + row["face_count"]]
    if len(names) != len(indices) or len(indices) != row["face_count"]:
        raise ValueError("Face count disagrees with skin regions")
    triangles = np.asarray(model["vertices"], dtype=float)[np.asarray(indices)]
    # Invert the author-to-game axis conversion. Vertex IDs may change during welding.
    xyz = triangles[:, :, [0, 2, 1]] * [1, 1, -1]
    return first, names, xyz


def _stretch(before, after, changed):
    """Measure principal stretches on corresponding faces. Pure turns have unit stretch."""
    import numpy as np

    first, names, original = before
    if after[:2] != (first, names):
        raise ValueError("Pose changed the skin's face correspondence")
    selected = np.flatnonzero(np.isin(names, changed))
    if not len(selected):
        raise ValueError("No faces correspond to the edited regions")
    reference, current = original[selected], after[2][selected]

    # Each edge pair is 3x2. Express the first pair in its own orthonormal
    # basis, then solve J R = E' to map unit tangent vectors to the new face.
    def edges(xyz):
        return (xyz[:, 1:] - xyz[:, :1]).transpose(0, 2, 1)

    a, b = edges(reference), edges(current)
    r = np.linalg.qr(a, mode="r")
    weight = np.abs(np.linalg.det(r))
    if weight.min() < 1e-8:
        raise ValueError("Source triangle collapsed after rounding")
    if (np.linalg.norm(np.cross(b[:, :, 0], b[:, :, 1]), axis=1) < 1e-8).any():
        raise ValueError("Edited triangle collapsed after rounding")
    jacobian_t = np.linalg.solve(r.transpose(0, 2, 1), b.transpose(0, 2, 1))
    stretch = np.linalg.svd(jacobian_t, compute_uv=False)
    if np.any(stretch <= 0) or not np.isfinite(stretch).all():
        raise ValueError("Edited triangle collapsed after rounding")
    stretch[np.isclose(stretch, 1, atol=1e-12, rtol=0)] = 1
    loss = np.abs(np.log(stretch)).max(axis=1)
    order = np.argsort(loss, kind="stable")
    cumulative = np.cumsum(weight[order])

    def quantile(q):
        return float(loss[order[np.searchsorted(cumulative, q*cumulative[-1])]])

    worst = int(loss.argmax())
    face = int(selected[worst])
    return dict(
        scope="Decoded triangles of changed regions. Local stretch misses folds, occlusion and intent.",
        triangles=len(selected), median_abs_log=quantile(.5), p95_abs_log=quantile(.95),
        peak_abs_log=float(loss[worst]),
        worst=dict(face_index=first+face, region=names[face],
                   short_ratio=float(stretch[worst, 1]), long_ratio=float(stretch[worst, 0]),
                   before_xyz=reference[worst].astype(int).tolist(),
                   after_xyz=current[worst].astype(int).tolist()),
    )


def pose_creature_region(boss_spec, new_spec, part, edit, protect=None, scale_tiles=None, polygon_tier=None):
    from .boss_surfaces import build_boss_surfaces
    from .osrs_codec import decode_model
    from .surface_contacts import compare_joins

    source = Path(boss_spec).resolve(strict=True)
    dst = Path(new_spec).resolve()
    if dst.parent != source.parent or dst.suffix.lower() != ".json" or dst.exists():
        raise ValueError("Choose a fresh sibling .json. Keep the original for undo")
    original = source.read_bytes()
    spec = json.loads(original.decode("utf-8-sig"))
    plan = spec.get("boss_plan", {}).get("inputs", {})
    controls = {k: plan[k] for k in ("scale_tiles", "polygon_tier", "rev_era", "creativity", "palette_guard") if k in plan}
    if scale_tiles is not None:
        controls["scale_tiles"] = scale_tiles
    if polygon_tier is not None:
        controls["polygon_tier"] = polygon_tier
    if not isinstance(edit, dict) or not isinstance(edit.get("region"), str):
        raise ValueError("Supply an edit with a named region")
    protected = [] if protect is None else protect
    if not isinstance(protected, list) or not all(isinstance(k, str) for k in protected):
        raise ValueError("Protect a list of region names within the chosen skin")
    selected = next((p for p in spec["parts"] if p["name"] == part), None)
    if not selected or "skin" not in selected:
        raise ValueError("Choose a named skin part without era selectors")

    def read(src, output, joins):
        built = build_boss_surfaces(src, output, join_map=joins, **controls)
        tags = json.loads(Path(built["surface_manifest"]).read_bytes())["parts"]
        if part not in tags or "region_sha256" not in tags[part]:
            raise ValueError("Selected skin is absent at this polygon tier")
        model = decode_model(output.read_bytes())
        others = hashlib.sha256()
        for name, row in tags.items():
            if name == part:
                continue
            start = row["first_face"]
            for i in range(start, start+row["face_count"]):
                face = [model["vertices"][j] for j in model["faces"][i]]
                others.update(json.dumps([name, face, model["colors"][i]]).encode())
        return built, tags[part]["region_sha256"], others.digest(), _region_faces(model, tags[part])

    with tempfile.TemporaryDirectory(prefix="pose-") as temp:
        root = Path(temp)
        old_joins, new_joins = {}, {}
        before, a, rest, original_faces = read(source, root/"before.bin", old_joins)
        selected["skin"].setdefault("pose", []).append(edit)
        updated = json.dumps(spec, indent=2, allow_nan=False).encode()
        spec["reference_png"] = str((source.parent/spec["reference_png"]).resolve(strict=True))
        staged = root/"trial.json"
        staged.write_text(json.dumps(spec), encoding="utf-8")
        after, b, rest_after, revised_faces = read(staged, root/"trial.bin", new_joins)
        changes = sorted(key for key in a if a[key] != b.get(key))
        if not changes:
            raise ValueError("No native change after snapping")
        if rest_after != rest or set(protected) - a.keys() or set(changes).intersection(protected):
            raise ValueError("Unknown or changed protected region, or unrelated faces changed")
        if after["surface_contacts"]["self_pairs"]:
            raise ValueError("Pose folds the surface. Reduce the bend or redraw the joint. "
                             + str(after["surface_contacts"]["examples"])[:480])
        stretch = _stretch(original_faces, revised_faces, changes)
        if source.read_bytes() != original:
            raise ValueError("Source changed during preview")
        with dst.open("xb") as stream:
            stream.write(updated)
    return dict(status="posed_for_inspection", boss_spec=str(dst), undo=str(source),
                changed=changes, unchanged=sorted(a.keys()-set(changes)),
                other_faces_unchanged=True, before=before["model_sha256"], after=after["model_sha256"],
                surface_stretch=stretch, join_pairs=after["surface_contacts"]["join_pairs"],
                joins=compare_joins(old_joins, new_joins),
                next="Rebuild with build_cad_asset. Inspect clay, reverse view, neighbouring shading and player overlap.")
