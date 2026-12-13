"""Counterfactual inspection of a declared aperture and adjacent player in native captures."""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image


READ_TOOL = {
    "name": "inspect_creature_read",
    "description": ("Inspect one native colour build against its clay study. Find enclosed gaps, "
                    "test a promised opening at a nominated pixel and optionally remeasure all player views. "
                    "Use full study directories and the original colour bin. No art grade."),
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "required": ["model_bin", "colour", "clay"],
        "properties": {
            "model_bin": {"type": "string"}, "colour": {"type": "string"}, "clay": {"type": "string"},
            "fit": {"type": "string"},
            "reach": {"type": "object", "description": "Optional protected whole-body extrema in signed author units. Compare against the previous receipt.",
                      "additionalProperties": False, "properties": {k: {"type": "integer"} for k in
                      ("min_x", "max_x", "min_y", "max_y", "min_z", "max_z")}},
            "hud_boxes": {"type": "object", "maxProperties": 16,
                          "description": "Optional named UI rectangles measured on a matching fit viewport, [left,top,right,bottom] exclusive at right and bottom.",
                          "additionalProperties": {"type": "array", "items": {"type": "integer"}, "minItems": 4, "maxItems": 4}},
            "supports": {"type": "object", "description": "Map each named foot to its intended lowest author z before npc_scale, including deliberate hover.",
                         "additionalProperties": {"type": "integer"}},
            "openings": {"type": "object", "description": "Optional view names to [x,y] pixels in original 512 by 334 frames.",
                         "additionalProperties": {"type": "array", "items": {"type": "integer"}, "minItems": 2, "maxItems": 2}},
        },
    },
}


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _frame(folder, stem, digest):
    raw = (Path(folder) / (stem + ".png")).read_bytes()
    if _sha(raw) != digest:
        raise ValueError("Frame no longer matches receipt")
    with Image.open(io.BytesIO(raw)) as image:
        if image.format != "PNG" or image.size not in ((512, 334), (1256, 708)):
            raise ValueError("Use full standard native frames")
        return image.convert("RGB")


def gaps(mask, seed=None):
    """A closed island of matching pixels is a candidate for visible background."""
    from scipy.ndimage import label, find_objects, distance_transform_edt
    if mask.ndim != 2 or mask.dtype != bool or not mask.any():
        raise ValueError("Need a nonempty foreground difference")
    h, w = mask.shape
    components, _ = label(~mask)
    rows = {}
    for idx, sl in enumerate(find_objects(components), 1):
        y, x = sl
        if x.start == 0 or y.start == 0 or y.stop == h or x.stop == w:
            continue
        patch = components[sl] == idx
        distance = distance_transform_edt(np.pad(patch, 1))[1:-1, 1:-1]
        py, px = np.unravel_index(distance.argmax(), patch.shape)
        rows[idx] = dict(area=int(patch.sum()), box=[x.start, y.start, x.stop, y.stop],
                         center=[int(x.start+px), int(y.start+py)], radius=round(float(distance.max()), 2))
    result = dict(changed=int(mask.sum()), largest=sorted(
        (v for v in rows.values() if v["area"] >= 3), key=lambda v: -v["area"])[:5])
    if seed is not None:
        if (not isinstance(seed, list) or len(seed) != 2 or any(type(n) is not int for n in seed)
                or not 0 <= seed[0] < w or not 0 <= seed[1] < h):
            raise ValueError("Use an in-frame integer pixel [x,y]")
        x, y = seed
        row = rows.get(components[y, x])
        if row is None:
            neighbours = [r for r in rows.values() if r["radius"] > 1]
            if neighbours:
                nearest = min(neighbours, key=lambda r: np.linalg.norm(np.subtract(r["center"], seed)))
                result["nearest_candidate"] = nearest
                result["caution"] = "Inspect the nearby opening before editing. It may be shifted or unrelated."
        if mask[y, x]:
            result.update(status="surface_at_target", next="Inspect the covering rim in boss_focus. Thin the wall along the view axis and retest from the opposite side.")
        elif row is None:
            result.update(status="open_to_exterior", next="Check whether the intended rim ends here or a seam opened.")
        elif row["radius"] <= 1:
            result.update(status="uncertain_sliver", target=row, next="Inspect another angle before changing the shape.")
        else:
            result.update(status="enclosed_candidate", target=row, next="Confirm visible background against both frames and the reverse profile.")
    return result


def reach_read(mesh, targets=None):
    """Signed limits of referenced, decoded coordinates. No presumed size or symmetry."""
    p = np.asarray(mesh["vertices"])[np.unique(mesh["faces"])]
    author = p[:, [0, 2, 1]] * [1, 1, -1]
    limits = {name+"_"+axis: int(fn(author[:, i])) for i, axis in enumerate("xyz")
              for name, fn in (("min", np.min), ("max", np.max))}
    expected = {} if targets is None else targets
    if (not isinstance(expected, dict) or set(expected)-limits.keys() or
            any(type(v) is not int or abs(v) > 65535 for v in expected.values())):
        raise ValueError("Supply signed integer min_x, max_x, min_y, max_y, min_z or max_z")
    for axis in "xyz":
        if expected.get("min_"+axis, -65536) > expected.get("max_"+axis, 65536):
            raise ValueError("A protected maximum cannot be below its minimum")
    misses = {}
    for k, target in expected.items():
        if limits[k] == target:
            continue
        sign, axis = k.split("_")
        displacement = target-limits[k]
        tip = author[author[:, "xyz".index(axis)] == limits[k]][0]
        misses[k] = dict(target=target, observed=limits[k], tip=tip.tolist(), correction=displacement)
    return dict(limits=limits, misses=misses, next=(
        "Inspect the named side at the reported tip. Restore only the affected contour and compare other sides."
        if misses else "Inspect the whole contour. Extremes can stay fixed while the shape between them changes."))


def support_read(mesh, parts, supports=None):
    """Only diagnose an explicit author promise. No default assumption of grounding."""
    expected = {} if supports is None else supports
    if (not isinstance(expected, dict) or set(expected)-parts.keys()
            or any(type(v) is not int or abs(v) > 4095 for v in expected.values())):
        raise ValueError("Use existing part names and integer author heights")
    v = np.asarray(mesh["vertices"])
    faces = np.asarray(mesh["faces"])
    names = np.zeros(len(faces), dtype=bool)
    lows, findings = {}, {}
    for k, span in parts.items():
        start, count = span["first_face"], span["face_count"]
        if (type(start) is not int or type(count) is not int or min(start, count-1) < 0
                or start+count > len(faces) or names[start:start+count].any()):
            raise ValueError("Invalid support face ranges")
        names[start:start+count] = True
        p = v[np.unique(faces[start:start+count])]
        z = -p[:, 1]
        h = lows[k] = int(z.min())
        if k not in expected:
            continue
        soles = p[z == h][:, [0, 2]]
        delta = h-expected[k]
        findings[k] = dict(z=h, target=expected[k], error=delta,
                           status="above" if delta > 0 else "below" if delta < 0 else "at_target",
                           tip_count=len(soles), extent_xy=[soles.min(0).tolist(), soles.max(0).tolist()])
        if delta:
            findings[k]["next"] = ("Check the intended stance. Use plant on this part with z set to the target "
                                   "and lock_above at the joint. Check the seam and reverse view after snapping."
                                   if int(z.max()) > expected[k] else "Move the limb root first. The entire part is below the target.")
    if not names.all() or not lows:
        raise ValueError("Missing support faces")
    lowest = min(lows.values())
    report = dict(lowest_z=lowest, highest_z=int(-v[:, 1].min()),
                  lowest_parts=[k for k, h in lows.items() if h == lowest],
                  promises=findings, scope="Rest mesh in model units. Terrain, animation and collision unknown.")
    errors = {r["error"] for r in findings.values()}
    if len(errors) == 1 and 0 not in errors and (len(findings) >= 2 or report["highest_z"] < 0):
        report["candidate_root_delta"] = [0, 0, -next(iter(errors))]
        report["next"] = ("All declared contacts miss by the same amount. If the entire body moved, "
                          "add candidate_root_delta to root_offset in a new copy and check all contacts. "
                          "If one joint moved, leave the origin alone.")
    return report


def panel_risks(bg, p, n, b, panels):
    """Test actual foreground differences in user-supplied rectangles, never the entire bounding box."""
    if not isinstance(panels, dict) or len(panels) > 16:
        raise ValueError("Use up to sixteen named HUD rectangles")
    h, w = bg.shape[:2]
    risks = {}
    for name, coords in panels.items():
        if (not isinstance(name, str) or not name.strip() or not isinstance(coords, list) or len(coords) != 4
                or any(type(i) is not int for i in coords)
                or not (0 <= coords[0] < coords[2] <= w and 0 <= coords[1] < coords[3] <= h)):
            raise ValueError("Use named integer rectangles inside the fit viewport")
        left, top, right, bottom = coords
        area = np.s_[top:bottom, left:right]
        same_n = np.all(b[area] == n[area], axis=2)
        same_p = np.all(b[area] == p[area], axis=2)
        changed = np.any(b[area] != bg[area], axis=2)
        risks[name] = dict(npc=int((changed & same_n & ~same_p).sum()),
                           player=int((changed & same_p & ~same_n).sum()),
                           uncertain=int((changed & (same_n == same_p)).sum()))
    return risks


def player_relation(empty, player, npc, both, hud_boxes=None):
    """Separate neighbouring outlines from lost player pixels. Inputs may include shadows."""
    from .npc_fit import _measure
    from scipy.ndimage import distance_transform_edt
    count = _measure(empty, player, npc, both)
    bg, p, n, b = map(np.asarray, (empty, player, npc, both))
    y, x = np.nonzero(np.any(p != bg, axis=2))
    h, w = bg.shape[:2]
    # Only a one-pixel border outside the player can matter for a tangent.
    box = np.s_[max(0, y.min()-1):min(h, y.max()+2), max(0, x.min()-1):min(w, x.max()+2)]
    pm, nm = [np.any(img[box] != bg[box], axis=2) for img in (p, n)]
    hidden = pm & nm & np.all(b[box] == n[box], axis=2) & np.any(b[box] != p[box], axis=2)
    overlap = int((pm & nm).sum())
    point = None
    if hidden.any():
        dy, dx = np.unravel_index(distance_transform_edt(np.pad(hidden, 1)).argmax(),
                                  (hidden.shape[0]+2, hidden.shape[1]+2))
        point = [int(box[1].start+dx-1), int(box[0].start+dy-1)]
        state = "covered"
    elif count["ambiguous_px"] or count["outside_player_changes"]:
        state = "ambiguous"
    elif overlap:
        state = "player_in_front"
    elif ((pm[1:] & nm[:-1]) | (pm[:-1] & nm[1:])).any() or (
            (pm[:, 1:] & nm[:, :-1]) | (pm[:, :-1] & nm[:, 1:])).any():
        state = "touching"
    else:
        state = "separate"
    panels = {} if hud_boxes is None else panel_risks(bg, p, n, b, hud_boxes)
    return dict(visible=count["visible_px"], total=count["player_px"], hidden=count["hidden_px"],
                npc_edges=count["npc_edges"], panel_risks=panels,
                ambiguous=count["ambiguous_px"], outside_changes=count["outside_player_changes"],
                overlap=overlap, relation=state, covered_xy=point,
                remaining=round(count["visible_px"]/count["player_px"], 4))


def inspect_creature_read(model_bin, colour, clay, fit=None, openings=None, supports=None, hud_boxes=None, reach=None):
    from .npc_fit import _views, LENSES
    from .osrs_codec import decode_model
    model = Path(model_bin)
    meta = json.loads(model.with_suffix(".surfaces.json").read_bytes())
    sources = [model, model.with_suffix(".clay.bin")]
    raw = [p.read_bytes() for p in sources]
    hashes = list(map(_sha, raw))
    if hashes != [meta["model_sha256"], meta["clay_sha256"]] or hashes[0] == hashes[1]:
        raise ValueError("Use matching colour and clay companions with distinct paint")
    a, b = map(decode_model, raw)
    if any(a[k] != b[k] for k in a if k != "colors") or len(set(b["colors"])) != 1:
        raise ValueError("Only paint may change in the clay build")
    studies = [json.loads((Path(d)/"study.json").read_bytes()) for d in (colour, clay)]
    order = studies[0]
    size = meta["recipe"]["size_tiles"]
    views = {"front34": (1792, 150), "side": (1536, 150), "rear34": (768, 150), "top": (1792, 400)}
    if openings is None:
        openings = {}
    if not isinstance(openings, dict) or not openings.keys() <= views.keys():
        raise ValueError("Choose front34, side, rear34 or top for opening targets")
    for s, digest in zip(studies, hashes):
        if (s["model_sha256s"] != [digest] or s["size_tiles"] != size or not s["ok"]
                or s["renderer_mode"] != "native_rev239_arena_view" or s["peer_npc_id"] is not None
                or any(s[k] != order[k] for k in ("npc_scale", "ambient", "contrast", "yaw_offset", "show_player"))):
            raise ValueError("Mismatched study settings or model")
    report = {}
    for name, (yaw, pitch) in views.items():
        frames = []
        for folder, s in zip((colour, clay), studies):
            v = s["views"][name]
            if (v["touches_edge"] or v["focal"] != 256 or v["pitch"] != pitch
                    or v["yaw"] != (yaw + s["yaw_offset"]) % 2048
                    or v["distance"] != 600+3*pitch or v["up"] != (250 if pitch == 150 else 60)):
                raise ValueError("Use matched, unclipped study cameras at 1x")
            frame = _frame(folder, name, v["sha256"])
            if frame.size != (512, 334):
                raise ValueError("Unexpected study size")
            frames.append(np.asarray(frame))
        report[name] = gaps(np.any(frames[0] != frames[1], axis=2), openings.get(name))
    player = None
    if hud_boxes is not None and fit is None:
        raise ValueError("Supply matching fit layers for HUD estimates")
    if fit is not None:
        fit_data = json.loads((Path(fit)/"fit.json").read_bytes())
        lens = LENSES.get(fit_data["npc_fit"])
        if (fit_data["model_sha256s"] != [hashes[0]] or not fit_data["ok"]
                or fit_data["peer_npc_id"] is not None or fit_data["viewport"] != [1256, 708]
                or lens is None or [fit_data[k] for k in ("lens", "distance", "elevation", "target_up", "tick")] != [lens, 1210, 1206, 50, 1]
                or fit_data["renderer_mode"] != order["renderer_mode"]
                or any(fit_data[k] != order[k] for k in ("size_tiles", "npc_scale", "ambient", "contrast"))):
            raise ValueError("Use a matching default or wide player test for the same definition")
        rows = []
        for name, anchor, tile, yaw in _views(size):
            v = fit_data["views"][name]
            if v["yaw"] != yaw or list(tile) != v["tile"] or list(anchor) != v["anchor"]:
                raise ValueError("Player or camera mismatch")
            layers = [_frame(fit, name+"-"+k, v["sha256"][k]) for k in ("empty", "player", "npc", "both")]
            if any(im.size != (1256, 708) for im in layers):
                raise ValueError("Unexpected fit size")
            rows.append(dict(view=name, **player_relation(*layers, hud_boxes=hud_boxes)))
        worst = min(rows, key=lambda r: r["remaining"])
        player = dict(worst=worst, rows=rows, hud_boxes=hud_boxes, npc_fit=fit_data["npc_fit"], lens=lens,
                      inspect_edges=[r["view"] for r in rows if r["npc_edges"]],
                      inspect_panels=[r["view"] for r in rows if any(any(v.values()) for v in r["panel_risks"].values())],
                      next=("Inspect covered_xy against the player and NPC layers. Probe the covering part before scaling."
                            if worst["hidden"] else "Resolve ambiguous layers at another angle before changing geometry."
                            if any(v["ambiguous"] or v["outside_changes"] for v in rows)
                            else "Inspect live click coverage and HUD. Touching edges alone do not prove occlusion."))
    if supports is None and "stance" in meta:
        supports = {k: r["target"] for k, r in meta["stance"]["promises"].items()}
    return dict(status="inspection_only", model_sha256=hashes[0], views=report, player=player, reach=reach_read(a, reach),
                stance=support_read(a, meta["parts"], supports),
                limits=("Matching paint can imitate gaps. Colour versus clay excludes unchanged shadows. "
                        "Player layers can include shadows. HUD risks assume fixed opaque rectangles and matching placement. "
                        "Intent, preference and live behaviour remain unknown."))
