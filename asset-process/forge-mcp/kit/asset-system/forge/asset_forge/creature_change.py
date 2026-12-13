"""Add paired player evidence to the single-model reader without changing its decision rules."""
from copy import deepcopy
import json
from pathlib import Path

import numpy as np

from .creature_read import READ_TOOL as SINGLE_TOOL, _frame, _sha, inspect_creature_read as inspect_single, player_relation

READ_TOOL = deepcopy(SINGLE_TOOL)
READ_TOOL["inputSchema"]["properties"]["compare_fit"] = {
    "type": "object", "required": ["model_bin", "fit"], "additionalProperties": False,
    "properties": {"model_bin": {"type": "string"}, "fit": {"type": "string"}},
    "description": "Original model and fit directory. Requires identical camera, player, stage and definition settings.",
}


def _change(old, new):
    if old["total"] != new["total"] or old["total"] <= 0:
        raise ValueError("Player area differs across matched frames")
    delta = new["hidden"] - old["hidden"]
    low, high = delta - old["ambiguous"], delta + new["ambiguous"]
    # A pixel can only be either hidden or visible. Bounds include both assignments of all unknowns.
    drift = old["outside_changes"] or new["outside_changes"]
    state = ("scene_changed" if drift else "more_hidden" if low > 0 else "less_hidden" if high < 0
             else "unchanged" if low == high == 0 else "uncertain")
    return dict(state=state, before=old["hidden"], after=new["hidden"], total=old["total"],
                additional_possible=old["total"]-old["hidden"], delta_bounds=None if drift else [low, high],
                prior_relation=old["relation"], current_relation=new["relation"],
                clip_changed=old["npc_edges"] != new["npc_edges"])


def challenge_views(rows):
    """Choose on the original player layers alone, never on a proposed edit."""
    valid = [r for r in rows if not r["outside_changes"] and r["total"] > 0]
    available = [r for r in valid if 10*r["visible"] >= r["total"]]
    contact = [r for r in available if r["overlap"] or r["relation"] == "touching"]
    def pick(pool):
        if not pool:
            return None
        return min(pool, key=lambda r: (-r["hidden"]/r["total"], -r["overlap"]/r["total"],
                                        r["ambiguous"]/r["total"], r["view"]))["view"]
    return dict(recovery=pick([r for r in valid if r["hidden"]]), risk=pick(contact),
                low_room=[r["view"] for r in valid if 10*r["visible"] < r["total"]],
                drift=[r["view"] for r in rows if r["outside_changes"]],
                rule="Most confirmed prior cover for recovery. For new loss require contact and at least "
                     "10% definitely visible. If absent, try a different angle. Check all views regardless.")


def _labels(bg, p, n, b):
    """Compact labels on the player footprint only. 0 visible, 1 hidden, 2 disputed."""
    same_p = np.all(p == b, axis=1)
    same_n = np.all(n == b, axis=1)
    return np.where(same_p & ~same_n, 0, np.where(
        same_n & ~same_p & np.any(n != bg, axis=1), 1, 2))


def transitions(original, npc, both):
    """Use the same empty and player layers for both revisions."""
    if any(im.size != original[0].size or im.mode != "RGB" for im in (*original, npc, both)):
        raise ValueError("Need matching RGB actor layers")
    bg, p, n, b = map(np.asarray, original)
    y, x = np.nonzero(np.any(bg != p, axis=2))
    args = bg[y,x], p[y,x]
    a = _labels(*args, n[y,x], b[y,x])
    z = _labels(*args, np.asarray(npc)[y,x], np.asarray(both)[y,x])

    def locate(mark):
        px, py = x[mark], y[mark]
        if not px.size:
            return dict(pixels=0, box=None, xy=None)
        # Pick a real pixel near the centroid even on disjoint patches.
        i = np.argmin((px-px.mean())**2 + (py-py.mean())**2)
        return dict(pixels=int(px.size), xy=[int(px[i]), int(py[i])],
                    box=[int(px.min()), int(py.min()), int(px.max()+1), int(py.max()+1)])
    return dict(lost=locate((a == 0) & (z == 1)), regained=locate((a == 1) & (z == 0)),
                still_hidden=int(((a == 1) & (z == 1)).sum()),
                disputed=int(((a == 2) | (z == 2)).sum()))


def _aligned(old, new):
    for k in ("renderer_mode", "lens", "npc_fit", "viewport", "distance", "elevation", "target_up",
              "tick", "size_tiles", "npc_scale", "ambient", "contrast"):
        if type(old[k]) is not type(new[k]) or old[k] != new[k]:
            raise ValueError(f"Comparison settings differ at {k}")
    if old["views"].keys() != new["views"].keys():
        raise ValueError("Fit camera set changed")
    for name, ref in old["views"].items():
        other = new["views"][name]
        if (any(ref[k] != other[k] for k in ("anchor", "tile", "yaw")) or
                any(ref["sha256"][k] != other["sha256"][k] for k in ("empty", "player"))):
            raise ValueError(f"Scene, player or placement differs at {name}")


def inspect_creature_read(*, compare_fit=None, **args):
    if compare_fit is None:
        result = inspect_single(**args)
        if result["player"]:
            result["player"]["challenge"] = challenge_views(result["player"]["rows"])
        return result
    if (not args.get("fit") or not isinstance(compare_fit, dict)
            or set(compare_fit) != {"model_bin", "fit"}):
        raise ValueError("Supply current fit and compare_fit with the earlier model_bin and fit")
    old_dir = Path(compare_fit["fit"])
    old = json.loads((old_dir/"fit.json").read_bytes())
    old_hash = _sha(Path(compare_fit["model_bin"]).read_bytes())
    if old["ok"] is not True or old["peer_npc_id"] is not None or old["model_sha256s"] != [old_hash]:
        raise ValueError("Prior fit must match one original authored model")
    current = Path(args["fit"])/"fit.json"
    snapshot = current.read_bytes()
    new = json.loads(snapshot)
    _aligned(old, new)
    result = inspect_single(**args)
    if current.read_bytes() != snapshot:
        raise ValueError("Current fit changed during comparison")
    rows, before = {}, []
    result["player"]["challenge"] = challenge_views(result["player"]["rows"])
    for row in result["player"]["rows"]:
        key = row["view"]
        ref = old["views"][key]
        layers = [_frame(old_dir, key+"-"+k, ref["sha256"][k]) for k in ("empty","player","npc","both")]
        earlier = dict(view=key, **player_relation(*layers))
        before.append(earlier)
        entry = rows[key] = _change(earlier, row)
        if entry["state"] != "scene_changed":
            pair = [_frame(current.parent, key+"-"+k, new["views"][key]["sha256"][k]) for k in ("npc","both")]
            entry["movement"] = transitions(layers, *pair)
    if current.read_bytes() != snapshot:
        raise ValueError("Current fit changed during comparison")
    result["player"]["comparison"] = dict(
        prior_model=old_hash, views=rows,
        prior_challenge=challenge_views(before),
        tradeoffs=[k for k,r in rows.items() if "movement" in r and
                   all(r["movement"][t]["pixels"] for t in ("lost", "regained"))],
        regressions=[k for k,r in rows.items() if r["state"] == "more_hidden"],
        recovered=[k for k,r in rows.items() if r["state"] == "less_hidden"],
        unresolved=[k for k,r in rows.items() if r["state"] in ("scene_changed","uncertain")],
        scope="Signed change in hidden pixels, including possible shadows. Positive is worse. "
              "Movement counts definite transitions only. Boxes are left, top, exclusive right and bottom. "
              "No damage measurement when the scene changed. Check tradeoffs even on an unchanged total.",
        next="Check newly covered sides and clips first. Test walking onto and back off the footprint in a live client.")
    return result
