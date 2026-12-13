"""Compare presented TSPS story frames with fresh, local 1x renders. No host access."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from PIL import Image, ImageChops

from .interface_pack import _key
from .interface_preview import _preview
from .interface_values import _integer


# Central widget parent on each of the two supported TSPS 242 roots.
_PARENTS = {"fixed": (548, 41), "resizable": (161, 16)}


def _state(data, mode):
    controls = data["controls"]
    managed = {k for c in controls.values() for face in c.values() for k in face["show"]}
    shown = {k for c in controls.values() for k in c[mode]["show"]}
    actions = {k: data["components"][c[mode]["action"]] for k, c in controls.items()
               if c[mode].get("action")}
    visible, sprites, positions = [], {}, {}
    art = {sid: key for key, sid in data["art"].items()}
    owners = {k: control for control, faces in controls.items() for k in faces[mode]["show"]}
    for i, n in enumerate(data["nodes"]):
        x, y, parent_visible = positions[n["parent"]] if i else (0, 0, True)
        x, y = x + n.get("rawX", 0), y + n.get("rawY", 0)
        key = n["key"]
        present = parent_visible and (key in shown if key in managed else not n.get("hidden"))
        positions[i] = x, y, present
        if present:
            visible.append(i)
            if key in shown and n.get("spriteId") in art:
                sprites[key] = (art[n["spriteId"]], (x, y, x+n["rawWidth"], y+n["rawHeight"]))
            elif key in owners and n.get("spriteId") in data.get("generated_plates", []):
                sprites[key] = ("plate:" + owners[key], (x, y, x+n["rawWidth"], y+n["rawHeight"]))
    if not set(actions.values()).issubset(visible):
        raise ValueError(f"An action is hidden in {mode}")
    return visible, actions, sprites


def _omissions(sprites, delta, observed, render):
    """Search minimum explanations. Skip crowded pair searches instead of truncating them."""
    box = delta.getbbox()
    if not box:
        return [], [], False
    singles, pairs, candidates = [], [], []
    for key, (art, bounds) in sprites.items():
        x,y,r,d = bounds
        if not delta.crop(bounds).getbbox():
            continue
        candidates.append(key)
        if x <= box[0] and y <= box[1] and r >= box[2] and d >= box[3]:
            if not ImageChops.difference(render(key), observed).getbbox():
                singles.append(art)
    skipped = not singles and len(candidates) > 8
    if not singles and not skipped:
        for a,b in combinations(candidates, 2):
            rest = delta.copy()
            for k in (a,b):
                rest.paste((0,0,0), sprites[k][1])
            if not rest.getbbox() and not ImageChops.difference(render((a,b)), observed).getbbox():
                pairs.append([sprites[a][0], sprites[b][0]])
    return singles, pairs, skipped


def _affected(data, actions, delta):
    """Count changed pixels inside each actual hit rectangle. Cause stays unknown."""
    result = {}
    for key, index in actions.items():
        node = data["nodes"][index]
        x, y = node["rawX"], node["rawY"]
        parent = node["parent"]
        while parent:
            n = data["nodes"][parent]
            x, y, parent = x+n["rawX"], y+n["rawY"], n["parent"]
        region = (x, y, x+node["rawWidth"], y+node["rawHeight"])
        r,g,b = delta.crop(region).split()
        histogram = ImageChops.lighter(r, ImageChops.lighter(g,b)).histogram()
        changed = sum(histogram[1:])
        if changed:
            result[key] = dict(box=region, changed_pixels=changed)
    return result


def _frame(path, size):
    with Image.open(path) as im:
        if im.format != "PNG" or im.size != size or im.n_frames != 1:
            raise ValueError("Use an uncropped panel at 1x in a single PNG")
        if "forge_ui_intent" in im.info:
            raise ValueError("A tagged preview cannot serve as a presented frame")
        if "A" in im.getbands() or "transparency" in im.info:
            if im.convert("RGBA").getchannel("A").getextrema() != (255, 255):
                raise ValueError("Capture the opaque client composite")
        return im.convert("RGB")


def inspect_playback(pack_dir, cache_file, trace_file):
    """One recorded route. Keep repeated visits separate even when the art is identical."""
    trace = Path(trace_file).resolve()
    request = json.loads(trace.read_bytes())
    folder = (trace.parent / request.get("frame_dir", ".")).resolve()
    pack = Path(pack_dir).resolve()
    raw_manifest = (pack/"interface.json").read_bytes()
    identity = sha256(raw_manifest).hexdigest()
    if identity != request["manifest_sha256"]:
        raise ValueError("Trace and widget pack differ")
    manifest = json.loads(raw_manifest)
    # A paint-only edit can leave every component and action ID unchanged.
    for entry, checksum in manifest["files"].items():
        actual = (pack/entry).resolve()
        if not actual.is_relative_to(pack) or sha256(actual.read_bytes()).hexdigest() != checksum:
            raise ValueError("Interface payload changed")
    name = _key(manifest["name"])
    path = f"plugins/interface/{name}.widgets.json"
    raw = (pack/path).read_bytes()
    digest = sha256(raw).hexdigest()
    if digest != manifest["files"][path]:
        raise ValueError("Trace and widget pack differ")
    data = json.loads(raw)
    ledger = data.get("ledger")
    if data.get("revision") != 242 or not data.get("story"):
        raise ValueError("Use a TSPS 242 story")
    graph = data["story"]
    layout = request["layout"]
    if layout not in _PARENTS:
        raise ValueError("Specify fixed or resizable")
    root, child = _PARENTS[layout]
    route = request["route"]
    if not isinstance(route, list) or not 1 <= len(route) <= 256 or any(m not in graph for m in route):
        raise ValueError("List 1..256 modes in order, including repeats")
    snapshots = request.get("snapshots")
    if ledger and (not isinstance(snapshots, list) or len(snapshots) != len(route)):
        raise ValueError("Supply one server snapshot per ledger visit")
    for a, b in zip(route, route[1:]):
        if (b not in graph[a]["on"].values() and graph[a].get("after", [0, None])[1] != b
                and not (ledger and b == ledger["changed"])):
            raise ValueError(f"Impossible transition {a} to {b}")
    samples = request["frames"]
    if not isinstance(samples, list) or len(samples) > 20000:
        raise ValueError("Supply a list of up to 20000 frames")
    prior_start, prior_end, last, seen = 0, 0, -1, set()
    groups = [[] for _ in route]
    for row in samples:
        t = _integer(row["t"], 0, 2**53-1)
        if t <= last:
            raise ValueError("Use increasing sample times in milliseconds")
        last = t
        src = (folder / row["file"]).resolve()
        if not src.is_relative_to(folder) or src in seen or not src.is_file():
            raise ValueError("Use a distinct frame file inside the capture directory")
        seen.add(src)
        before, after = row["ev"], row["end"]
        n = len(before)
        if (not n or before != route[:n] or after != route[:len(after)]
                or n < prior_start or len(after) < max(n, prior_end)):
            raise ValueError("Server histories must be growing prefixes of the route")
        # An event sampler may bracket several paints with the same two reads.
        # Both history bounds must move forward. Overlapping brackets never count as exact.
        prior_start, prior_end = n, len(after)
        groups[n-1].append((row, src))

    @lru_cache(maxsize=12)
    def render(index, omit=None):
        values = snapshots[index]["values"] if ledger else None
        if ledger and "scarcity" in data["ledger"]:
            values = snapshots[index]
        return _preview(pack, cache_file, None, route[index], "", omit, snapshot=values)

    visits = []
    counts = Counter()
    suggestions = set()
    spent = set()
    expected_counts = None
    for index, (mode, group) in enumerate(zip(route, groups)):
        view = data
        if ledger:
            from .interface_ledger import project_visit
            view = json.loads(raw)
            snap = snapshots[index]
            project_visit(view, mode, snap, spent)
            if "scarcity" in ledger:
                if snap.get("mode", mode) != mode:
                    raise ValueError("Snapshot mode differs from route")
                if expected_counts is not None and expected_counts != snap["remaining"]:
                    raise ValueError("Remaining counts changed outside the recorded visits")
                if index:
                    previous = graph[route[index - 1]]
                    possible = {previous["on"][k] for _, k in snapshots[index - 1]["actions"]}
                    possible.add(ledger["changed"])
                    if "after" in previous:
                        possible.add(previous["after"][1])
                    if mode not in possible:
                        raise ValueError("Route used an unavailable control")
                expected_counts = snap["remaining"].copy()
                for _, key in snap["actions"]:
                    label = data["controls"][key][mode]["action"]
                    if label in expected_counts:
                        expected_counts[label] -= 1
        view["generated_plates"] = manifest.get("generated_plates", [])
        visible, actions, sprites = _state(view, mode)
        target = dict(root=root, owner=(root << 16) | child, visible=visible)
        expected = render(index)
        first, exact, issue = None, None, None
        results = Counter()
        for row, src in group:
            pic = _frame(src, expected.size)
            a, b = row["a"], row["b"]
            if (a != b or row["ev"] != row["end"]):
                results["boundary"] += 1
                continue
            if (not isinstance(a, dict) or a != target or
                    any(type(i) is not int for i in [a["root"], a["owner"], *a["visible"]])):
                results["wrong_widgets"] += 1
                continue
            if first is None:
                first = row["t"]
            delta = ImageChops.difference(expected, pic)
            box = delta.getbbox()
            if box is None:
                if exact is None:
                    exact = row["t"]
                results["exact"] += 1
                continue
            results["wrong_pixels"] += 1
            if issue is None:
                matches, pairs, skipped = _omissions(
                    sprites, delta, pic, lambda omit: render(index, omit))
                issue = dict(file=row["file"], region=list(box), omission_matches=matches,
                             pair_matches=pairs, pair_search_skipped=skipped,
                             affected_actions=_affected(view, actions, delta))
                if exact is None and len(matches) == 1:
                    suggestions.add(matches[0])
                if exact is None and len(pairs) == 1:
                    suggestions.update(pairs[0])
        counts.update(results)
        visits.append(dict(mode=mode, actions=actions, samples=dict(results),
                           timer_ms=graph[mode].get("after", [None])[0],
                           first_widgets_ms=first, first_exact_ms=exact,
                           observed_lag_ms=None if exact is None else exact-first,
                           first_pixel_difference=issue))
    return dict(layout=layout, manifest_sha256=identity, widgets_sha256=digest, group=data["group"], visits=visits,
                samples=dict(counts), missing_visits=[i for i,v in enumerate(visits) if v["first_exact_ms"] is None],
                test_preload=sorted(suggestions),
                scope="User-supplied records. Times span observations only. A matching omission is a visual "
                      "hypothesis. Unhovered pixels and visible component IDs cannot prove click handling, "
                      "continuous visibility, capture provenance or player understanding.")
