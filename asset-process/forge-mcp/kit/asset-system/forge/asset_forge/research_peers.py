"""Local discovery and native evidence for same-function NPC references."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from . import paths

_IDS = {"type": "array", "items": {"type": "integer", "minimum": 0}, "uniqueItems": True}
PEER_TOOL = {
    "name": "research_npc_peers",
    "description": "Find real NPC references by name words and footprint. Reads the configured local cache. Give a fresh out_dir. Set render=true for native 239 frames and a comparison sheet. Inspect matches before adopting any lesson.",
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "required": ["out_dir", "size_tiles"],
        "properties": {
            "out_dir": {"type": "string", "minLength": 1},
            "size_tiles": {"type": "integer", "minimum": 1, "maximum": 16},
            "terms": {"type": "array", "items": {"type": "string"}, "description": "Alternative whole name words or phrases for combat bodies."},
            "anchors": {**_IDS, "description": "Optional exact IDs to put first, in the order supplied."},
            "exclude": {**_IDS, "description": "Withhold these IDs and transitively linked components."},
            "relatives": {"type": "array", "items": {**_IDS, "minItems": 2}, "description": "Manual sets of related IDs to keep together."},
            "limit": {"type": "integer", "minimum": 1, "maximum": 8, "default": 3},
            "render": {"type": "boolean", "default": False},
            "alternate_cache": {"type": "string", "description": "Read a second compatible local cache for definition and assembly changes only."},
        },
    },
}


def _views(out, peer):
    from .native_renderer import render_npc_study
    return render_npc_study([], out / str(peer["id"]), peer_npc_id=peer["id"], size_tiles=peer["size"])


def _measure(matte):
    """Find a possible opening beneath the body without assuming the cause."""
    import numpy as np
    from PIL import Image
    with Image.open(matte) as im:
        mask = np.asarray(im.getchannel("A")) > 0
    ys, xs = np.nonzero(mask)
    if not len(xs):
        raise ValueError("Empty native subject")
    x0, y0 = int(xs.min()), int(ys.min())
    box = [x0, y0, int(xs.max()) + 1, int(ys.max()) + 1]
    body = mask[y0:box[3], x0:box[2]]
    # Longest empty run bounded by the subject on each scanline in the lower third.
    # Require persistence over three consecutive rows to ignore single-pixel flicker.
    best = None
    for y in range(2 * len(body) // 3, len(body) - 2):
        strip = body[y:y+3]
        if not strip.any(axis=1).all():
            continue
        lo = int(strip.argmax(axis=1).max())
        hi = body.shape[1] - int(strip[:, ::-1].argmax(axis=1).max())
        if hi <= lo:
            continue
        xs = np.flatnonzero(strip.any(axis=0)[lo:hi]) + lo
        if len(xs) < 2:
            continue
        i = int(np.diff(xs).argmax())
        width = int(xs[i+1] - xs[i] - 1)
        if width and (not best or width > best["width"]):
            best = dict(width=width, left=x0 + int(xs[i]) + 1, y=y0 + y)
    return {"box": box, "possible_opening": best}


def _board(out, rows):
    from PIL import Image, ImageDraw
    names = ("front34", "side", "rear34", "top")
    # Use one crop size for every subject and retain every source pixel at 1x.
    boxes = [r["measurements"][v]["box"] for r in rows for v in names]
    w = max(160, max(b[2]-b[0] for b in boxes) + 20)
    h = max(96, max(b[3]-b[1] for b in boxes) + 20)
    board = Image.new("RGB", (4*w, len(rows)*(h+32)), "#171e23")
    draw = ImageDraw.Draw(board)
    for i, row in enumerate(rows):
        y = (h+32)*i
        label = f'{row["name"]}   #{row["id"]}   {row["size"]} tiles   |   front 3/4    /    side    /    rear 3/4    /    above'
        draw.text((9, y+9), label, fill="#ebf2f3")
        for j, v in enumerate(names):
            l, t, r, b = row["measurements"][v]["box"]
            with Image.open(out / str(row["id"]) / (v+"-difference.png")) as im:
                cut = im.crop((l, t, r, b))
                slot = (w*j+(w-r+l)//2, y+32+(h-b+t)//2)
                board.paste(cut, slot, cut.getchannel("A"))
    board.save(out / "references.png")


def _advice(rows):
    advice = []
    if not rows:
        return ["No illustrated peer. Try a different name, inspect missing dependencies or supply an exact ID."]
    for row in rows:
        front, side = (row["measurements"][k]["possible_opening"] for k in ("front34", "side"))
        name = row["name"]
        if bool(front) != bool(side):
            advice.append(f"{name} has a lower opening in only one projection. Identify the overlapping masses in the other view. Test moving the stance in depth and inspect the rear.")
        elif front and side:
            advice.append(f"{name} has candidate gaps of {front['width']} and {side['width']} pixels. Trace which parts frame them. Try a staggered stance and check weight and floor contact.")
        else:
            advice.append(f"{name} has no detected lower gap in either view. Inspect whether value breaks distinguish the limbs before creating extra space.")
    return advice


def _capture(out, candidates):
    def inspect(peer):
        try:
            receipt = _views(out, peer)
            if not receipt["ok"]:
                return {"status": receipt["status"], "missing": receipt.get("missing", [])}
            folder = out / str(peer["id"])
            return {"status": "illustrated",
                    "study": str(folder / "study.json"),
                    "measurements": {v: _measure(folder / (v + "-difference.png")) for v in receipt["views"]}}
        except (OSError, ValueError, RuntimeError) as exc:
            return {"status": "capture_failed", "message": str(exc)[:256]}

    with ThreadPoolExecutor(max_workers=2) as pool:
        for peer, observed in zip(candidates, pool.map(inspect, candidates)):
            peer.update(observed)
    good = [p for p in candidates if p["status"] == "illustrated"]
    if good:
        _board(out, good)
    return good


def research_npc_peers(out_dir, size_tiles, terms=None, anchors=None, exclude=None,
                       relatives=None, limit=3, render=False, alternate_cache=None):
    from functools import partial
    from . import npc_corpus as corpus
    if type(render) is not bool:
        raise ValueError("render must be boolean")
    cache = paths.get_rev239_cache_dir()
    if not cache:
        return {"ok": False, "status": "unavailable", "missing": ["OSRS_CACHE_239"]}
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError("Choose 1 to 8 peers")
    alt = Path(alternate_cache).resolve(strict=True) if alternate_cache else None
    if alt and alt == cache.resolve():
        raise ValueError("Use a different alternate cache")
    out = Path(out_dir).resolve()
    if out.exists() or any(out.is_relative_to(p.resolve()) for p in (cache, alt) if p):
        raise ValueError("Use a fresh output directory outside the caches")
    rows, models, coverage = corpus.read_catalog(cache)
    query = {k: [] if v is None else v for k, v in dict(terms=terms, anchors=anchors, exclude=exclude, relatives=relatives).items()}
    if query["exclude"] and coverage["unsupported"]:
        raise ValueError("Incomplete catalogue cannot enforce exclusions")
    chosen, lookup = corpus.shortlist(rows, models, size_tiles=size_tiles, limit=8, **query)
    if alt:
        comparison, other_models, secondary = corpus.read_catalog(alt)
    load = partial(corpus._part, cache, models)
    candidates, skipped, stamps = [], [], {}
    for row, members in chosen:
        if len(candidates) == limit:
            break
        i = row["id"]
        try:
            shape = corpus.describe(row, load)
        except (ValueError, OSError, IndexError) as exc:
            skipped.append({"id": i, "reason": str(exc)})
            continue
        stamp = shape["point_stamp"]
        if stamp in stamps:
            skipped.append({"id": i, "same_rest_points_as": stamps[stamp]})
            continue
        stamps[stamp] = i
        if alt:
            v = comparison.get(i)
            state = "unavailable"
            if v:
                try:
                    hashes = [corpus._part(alt, other_models, mid)[1] for mid in v["models"]]
                    state = {"same_definition": v["digest"] == row["digest"],
                             "same_ordered_model_bytes": hashes == shape["model_sha256"]}
                except (ValueError, OSError, IndexError) as exc:
                    state = {"unresolved": str(exc)}
            shape["alternate"] = state
        peer = {k: row[k] for k in ("id", "name", "size", "combat", "scale", "ambient", "contrast",
                                     "models", "digest", "idle", "walk", "exclusion_group")}
        peer.update(shape, look_variants=len(members), status="metadata_only")
        candidates.append(peer)
    out.mkdir(parents=True)
    good = _capture(out, candidates) if render and candidates else []
    if not candidates:
        status = "no_renderable_matches" if skipped else "no_matches"
    elif render:
        status = "illustrated" if len(good) == len(candidates) else "incomplete"
    else:
        status = "metadata_only"
    report = dict(status=status, query=dict(**query, size_tiles=size_tiles, limit=limit),
                  primary=coverage, alternate=secondary if alt else None, lookup=lookup,
                  peers=candidates, skipped=skipped,
                  scope=("Discovery only. Multiple looks may belong to one exclusion group. "
                         "Withholding links names, shared models and CRCs, switches, idle/walk pairs and declared relatives. "
                         "It may overgroup shared equipment and miss altered siblings. Audit actual lineage before a sealed trial. "
                         "Geometry spans are scaled bind-pose estimates. Lighting uses effective contrast. "
                         "Native difference masks include shadows. Confirm any opening in the full views. "
                         "Alternate checks cover definition and model files only."))
    path = out / "references.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return dict(ok=status in ("illustrated", "metadata_only"), status=status, report=str(path),
                sheet=str(out / "references.png") if good else None,
                peers=[{k: r[k] for k in ("id", "name", "size", "exclusion_group", "status")} for r in candidates],
                advice=_advice(good) if render else ["Inspect the matches, then request render=true in a new directory."],
                caution="1x difference crops can include shadows. Inspect full frames for context. Scores and independent families cannot be inferred from name matches.")
