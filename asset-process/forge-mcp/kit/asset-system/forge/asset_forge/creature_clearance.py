"""Balance a real opening in opposed views by translating the free lip of one skin."""
from pathlib import Path
import hashlib
import json
import math
import tempfile

import numpy as np

from .osrs_codec import decode_model
from .surface_contacts import compare_joins


CLEARANCE_TOOL = {
    "name": "balance_creature_opening",
    "description": ("Bend the upper lip of one pierced skin for the worst of two opposed views. "
                    "Supply vertical sections across the empty opening in author coordinates. "
                    "Rebuild and check the locked half before saving a new source."),
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "required": ["boss_spec", "model_bin", "new_spec", "part", "depth", "sections",
                     "lock", "free", "pitch", "max_shift"],
        "properties": {
            **{k: {"type": "string"} for k in ("boss_spec", "model_bin", "new_spec", "part")},
            "depth": {"enum": ["x", "y"], "description": "y for front/back, x for left/right"},
            "sections": {"type": "array", "items": {"type": "integer"}, "minItems": 1, "maxItems": 9,
                         "uniqueItems": True, "description": "Local x for depth y, local y for depth x"},
            **{k: {"type": "integer", "minimum": -4095, "maximum": 4095} for k in ("lock", "free")},
            "pitch": {"type": "integer", "minimum": 1, "maximum": 511,
                      "description": "Elevation in 2048 units per turn, e.g. 256"},
            "max_shift": {"type": "integer", "minimum": 1, "maximum": 512}
        },
    },
}


def _sections(tri, depth, cuts, lock, free, pitch):
    """Exact intersection of each triangular edge with the vertical section."""
    j = 1-depth
    a, b = tri.reshape(-1, 3), np.roll(tri, 1, axis=1).reshape(-1, 3)
    angle = math.tau*pitch/2048
    rows = []
    for cut in cuts:
        mask = (a[:,j] < cut) & (b[:,j] > cut) | (a[:,j] > cut) & (b[:,j] < cut)
        u, v = a[mask], b[mask]
        ratio = (cut-u[:,j])/(v[:,j]-u[:,j])
        # Include edges lying in the section. A diagonal between lips also blocks it.
        pts = np.vstack((a[a[:,j] == cut], u + ratio[:,None]*(v-u)))
        lo, hi = pts[:,2] <= lock, pts[:,2] >= free
        if not lo.any() or not hi.any() or not (lo | hi).all():
            raise ValueError(f"Section {cut} needs a clear interval above lock and below free")
        # If a projected triangle spans the entire interval at this section,
        # it may have no vertex in the interval. Test its horizontal slice.
        mid = (lock+free)/2
        crosses = ((a[:,2] < mid) != (b[:,2] < mid))
        x = np.full(len(a), np.nan)
        l, r = a[crosses], b[crosses]
        x[crosses] = l[:,j]+(mid-l[:,2])*(r[:,j]-l[:,j])/(r[:,2]-l[:,2])
        x = x.reshape(-1,3)
        if ((x <= cut).any(1) & (x >= cut).any(1)).any():
            raise ValueError(f"Section {cut} crosses a bridge")
        projected = (pts[:,2,None]*math.cos(angle) +
                     pts[:,depth,None]*math.sin(angle)*np.array([1,-1]))
        rows.append(projected[hi].min(0) - projected[lo].max(0))
    return np.array(rows)


def _choose(rows, pitch, bound):
    def score(k):
        return rows + k*math.sin(math.tau*pitch/2048)*np.array([1,-1])
    shift = max(range(-bound, bound+1), key=lambda k: (round(float(score(k).min()), 8), -abs(k)))
    return shift, score(shift)


def _triangles(raw):
    model = decode_model(raw)
    tri = np.asarray(model["vertices"], dtype=float)[model["faces"]]
    return tri[:,:,[0,2,1]]*[1,1,-1], model["colors"]


def balance_creature_opening(boss_spec, model_bin, new_spec, part, depth, sections, lock, free, pitch, max_shift):
    from .boss_surfaces import build_boss_surfaces

    if (depth not in ("x","y") or not isinstance(sections, list) or not 1 <= len(sections) <= 9
            or any(type(v) is not int or abs(v) > 4095 for v in [lock,free,pitch,max_shift,*sections])
            or len(set(sections)) != len(sections) or lock >= free or not 1 <= pitch <= 511
            or not 1 <= max_shift <= 512):
        raise ValueError("Use unique integer sections, lock below free, pitch 1..511 and max_shift 1..512")
    source, old = (Path(p).resolve(strict=True) for p in (boss_spec,model_bin))
    dst = Path(new_spec).resolve()
    if dst.parent != source.parent or dst.suffix.lower() != ".json" or dst.exists():
        raise ValueError("Choose a fresh sibling JSON source")
    original, raw = source.read_bytes(), old.read_bytes()
    spec = json.loads(original.decode("utf-8-sig"))
    skin = next((p for p in spec["parts"] if p["name"] == part), None)
    if (not skin or "skin" not in skin or skin.get("mirror") or "plant" in skin
            or "reshape_side" in spec):
        raise ValueError("Choose an unmirrored skin without plant or a pending side transformation")
    bend = skin.setdefault("bend_above", dict(lock=lock, free=free, dx=0, dy=0))
    if (bend["lock"], bend["free"]) != (lock, free):
        raise ValueError("Keep the existing bend interval")
    recipe = json.loads(old.with_suffix(".surfaces.json").read_bytes())["recipe"]
    controls = {k: recipe[k] for k in ("polygon_tier","rev_era","creativity","palette_guard")}
    size = recipe["size_tiles"]
    controls["scale_tiles"] = f"{size}x{size}"
    axis = "xy".index(depth)
    origin = np.array(spec.get("root_offset",[0,0,0]))
    with tempfile.TemporaryDirectory(prefix="opening-") as td:
        root = Path(td)
        prior, revised = {}, {}
        before = build_boss_surfaces(source,root/"a.bin",join_map=prior,**controls)
        if before["recipe"] != recipe or (root/"a.bin").read_bytes() != raw:
            raise ValueError("Original model or matching source has changed")
        tags = json.loads(Path(before["surface_manifest"]).read_bytes())["parts"][part]
        start = tags["first_face"]
        cut = slice(start, start+tags["face_count"])
        tri, colors = _triangles(raw)
        def measure(t):
            return _sections(t[cut]-origin,axis,sections,lock,free,pitch)
        gaps = measure(tri)
        shift, predicted = _choose(gaps,pitch,max_shift)
        report = dict(before=hashlib.sha256(raw).hexdigest(), part=part, depth=depth,
                      sections=sections, pitch=pitch, shift=shift, old_gaps=gaps.round(3).tolist(),
                      proposed_gaps=predicted.round(3).tolist(), undo=str(source), controls=controls,
                      scope="Signed projected gaps in unscaled model units at each cut, plus then minus depth. "
                            "Orthographic selected skin only. Other parts, projection and player can still occlude.")
        if not shift or predicted.min() <= 0:
            return dict(report,status="keep_source", next="Check other occluders or reshape the aperture.")
        bend["d"+depth] += shift
        updated = json.dumps(spec,indent=2,allow_nan=False).encode()
        spec["reference_png"] = str((source.parent/spec["reference_png"]).resolve(strict=True))
        trial = root/"b.json"
        trial.write_text(json.dumps(spec),encoding="utf8")
        after = build_boss_surfaces(trial,root/"b.bin",join_map=revised,**controls)
        joins = compare_joins(prior,revised)
        if after["surface_contacts"]["self_pairs"] or joins["lost"] or joins["gained"]:
            return dict(report,status="join_risk",joins=joins,next="Reduce max_shift or redraw the lip and joint.")
        moved, paint = _triangles((root/"b.bin").read_bytes())
        if colors != paint or tri.shape != moved.shape:
            raise ValueError("Face count or paint changed")
        delta = moved-tri
        change = np.zeros(tri.shape[:2],bool)
        change[cut] = tri[cut,:,2] > origin[2]+lock
        if (delta[~change].any() or delta[:,:,[1-axis,2]].any()
                or not np.allclose(measure(moved),predicted,rtol=0,atol=1e-6)):
            raise ValueError("Protected coordinates or predicted gap changed after native rounding")
        if source.read_bytes() != original or old.read_bytes() != raw:
            raise ValueError("Input changed during preview")
        with dst.open("xb") as file:
            file.write(updated)
    return dict(report,status="opening_adjusted_for_inspection",boss_spec=str(dst),after=after["model_sha256"],
                changed_faces=int((delta!=0).any(axis=(1,2)).sum()),joins=joins,
                next="Build from the new spec. Check the real aperture on both sides, clay, held profile and players.")
