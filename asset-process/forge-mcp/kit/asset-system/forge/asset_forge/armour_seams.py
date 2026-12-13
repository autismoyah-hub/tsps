"""Localise expected garment contacts on the combined native actor (rev239)."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image

from . import paths
from .armour_study import ACCESSORIES, FITS, LIGHT, SLOTS, _entries, _sha, visible_regions
from .mf_anim_clearance import _parse_pose_lines, _seq_lengths
from .native_renderer import _run_cmd
from .osrs_codec import decode_model


SEQUENCES = (808, 819, 824, 390)
# Neutral study accessories only. Sign is actor X at bind, independent of yaw.
JOINTS = {"cuff-": (19,), "hand-": (27,), "boot-": (32, 45, 48),
          "cuff+": (22,), "hand+": (28,), "boot+": (38, 46, 47)}


def _dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def _divide(x, y):
    return np.divide(x, y, out=np.zeros_like(x), where=y != 0)


def _toward_face(a, b):
    """Edges piercing a face, and vertices whose projection is inside it."""
    origin = b[:, :1]
    sides = np.roll(b, -1, axis=1) - b
    normal = np.cross(sides[:, :1], sides[:, 1:2])
    norm2 = _dot(normal, normal)
    height = _dot(a - origin, normal)
    other = np.roll(height, -1, axis=1)
    t = _divide(height, height - other)
    hit = a + t[..., None] * (np.roll(a, -1, axis=1) - a)
    foot = a - _divide(height, norm2)[..., None] * normal

    def inside(p):
        inward = np.cross(normal, sides)
        return (norm2 > 0) & (_dot(p[:, :, None] - b[:, None], inward[:, None]) >= -1e-8).all(2)

    yield hit, hit, (height != other) & (t >= 0) & (t <= 1) & inside(hit)
    yield a, foot, inside(foot)


def _edge_pairs(a, b):
    """Constrained nearest points on nine pairs, including collapsed segments."""
    u = (np.roll(a, -1, axis=1) - a)[:, :, None]
    v = (np.roll(b, -1, axis=1) - b)[:, None]
    p, q = a[:, :, None], b[:, None]
    w = p - q
    uu, uv, vv = _dot(u, u), _dot(u, v), _dot(v, v)
    uw, vw = _dot(u, w), _dot(v, w)
    s = _divide(uv * vw - vv * uw, uu * vv - uv * uv).clip(0, 1)
    t = _divide(vw + uv * s, vv).clip(0, 1)
    s = _divide(uv * t - uw, uu).clip(0, 1)
    return p + s[..., None] * u, q + t[..., None] * v


def closest(a, b):
    """Unsigned triangle-surface gap and witnesses. Inputs are two (N,3,3) arrays."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    # A vertex pair gives a safe upper bound. Reject boxes only if farther.
    best = np.inf
    lo, hi = b.min(1), b.max(1)
    for start in range(0, len(a), 64):
        batch = a[start:start+64]
        w = batch[:, None, 0] - b[None, :, 0]
        bound = min(best, _dot(w, w).min())
        delta = np.maximum(0, np.maximum(lo - batch.max(1)[:, None], batch.min(1)[:, None] - hi))
        ii, jj = np.where(_dot(delta, delta) <= bound)
        for offset in range(0, len(ii), 512):
            i, j = ii[offset:offset+512], jj[offset:offset+512]
            x, y = batch[i], b[j]
            candidates = list(_toward_face(x, y))
            candidates.extend((q, p, mask) for p, q, mask in _toward_face(y, x))
            candidates.append((*_edge_pairs(x, y), True))
            for p, q, valid in candidates:
                distances = np.where(valid, _dot(p-q, p-q), np.inf)
                k = np.unravel_index(distances.argmin(), distances.shape)
                if distances[k] < best:
                    best = distances[k]
                    witness = int(start+i[k[0]]), int(j[k[0]]), p[k], q[k]
                    if best == 0:
                        return 0., witness
    if not np.isfinite(best):
        raise ValueError("Need two nonempty finite triangle sets")
    return float(np.sqrt(best)), witness


def _key(triangle):
    return tuple(sorted(map(tuple, triangle)))


def _groups(root, fit, models, skin, bind, faces):
    """Recover named source faces by bind coordinates, never assumed actor order."""
    lookup = {}
    for i, tri in enumerate(bind[faces]):
        key = _key(tri)
        lookup[key] = None if key in lookup else i
    groups, used = {}, set()
    for slot in SLOTS:
        name = f"{slot}-{fit}"
        path = root / (name + ".bin")
        info = models[name]
        if _sha(path) != info["sha256"]:
            raise ValueError(f"Stale build.json for {name}")
        model = decode_model(path.read_bytes())
        vertices = np.asarray(model["vertices"]) * [1, -1, 1]
        triangles = np.asarray(model["faces"])
        labels = np.asarray(model["vertex_skins"])
        covered = np.zeros(len(triangles), bool)
        for part, span in info["parts"].items():
            first, count = span["first_face"], span["face_count"]
            end = first + count
            if first < 0 or count < 1 or end > len(triangles) or covered[first:end].any():
                raise ValueError(f"Invalid part span for {name}/{part}")
            covered[first:end] = True
            group = groups[f"{slot}/{part}"] = []
            for ids in triangles[first:end]:
                index = lookup.get(_key(vertices[ids]))
                if index is None or index in used:
                    raise ValueError(f"Ambiguous or missing actor face in {name}/{part}")
                used.add(index)
                group.append(index)
                actual = dict(zip(map(tuple, bind[faces[index]]), skin[faces[index]]))
                for vertex in ids:
                    if labels[vertex] != actual[tuple(vertices[vertex])]:
                        raise ValueError(f"{name}/{part}: merged skin at {vertices[vertex].tolist()} "
                                         f"expected {labels[vertex]}, got {actual[tuple(vertices[vertex])]}")
        if not covered.all():
            raise ValueError(f"Incomplete part spans for {name}")
    residual = np.array(sorted(set(range(len(faces))) - used), dtype=int)
    for name, labels in JOINTS.items():
        groups[name] = residual[np.isin(skin[faces[residual]], labels).all(1)].tolist()
    for sign in "-+":
        groups["glove"+sign] = groups["cuff"+sign] + groups["hand"+sign]
    return groups


def _measure(bind, posed, faces, skin, left, right):
    gap, (i, j, p, q) = closest(posed[faces[left]], posed[faces[right]])
    # Map the posed direction back through the dominant nearby rigid joint.
    # A mixed-label edge may bend. Keep its source triangle for manual review.
    tri = faces[left[i]]
    joint = int(skin[tri[np.linalg.norm(posed[tri]-p, axis=1).argmin()]])
    row = dict(gap=round(gap, 5), separated=gap > 1e-7, actor_faces=[left[i], right[j]],
               source_triangle=bind[tri][:, [0, 2, 1]].astype(int).tolist(),
               skins=skin[tri].tolist(), nearest_skin=joint)
    if row["separated"]:
        x, y = bind[skin == joint], posed[skin == joint]
        x, y = x-x.mean(0), y-y.mean(0)
        u, s, vt = np.linalg.svd(x.T @ y)
        if s[1] > 1e-8:
            u[:, -1] *= np.sign(np.linalg.det(u @ vt))
            rot = u @ vt
            row["joint_rms"] = round(float(np.sqrt(np.mean(np.sum((x @ rot-y)**2, axis=1)))), 3)
            row["trial_direction_x_depth_height"] = ((q-p) @ rot.T / gap)[[0, 2, 1]].round(3).tolist()
    return row


def _resolve(groups, pairs):
    for a, b in pairs:
        for key in (a, b):
            if not groups.get(key):
                raise ValueError(f"Missing seam endpoint {key}. Available: {sorted(groups)}")
        if set(groups[a]).intersection(groups[b]):
            raise ValueError(f"Overlapping seam selections {a}, {b}")
        if b in ("glove-", "glove+") and not (groups["hand"+b[-1]] and groups["cuff"+b[-1]]):
            raise ValueError(f"Incomplete accessory labels for {b}")


def _downstream(row, measure, source, sign):
    """A sleeve touching either half can still leave the hand isolated."""
    cuff, hand = "cuff"+sign, "hand"+sign
    across = measure(cuff, hand)
    # Routes to the hand are direct, or via a touching glove cuff.
    row["internal_gap"] = across["gap"]
    row["hand_isolated"] = row["separated"] or (
        across["separated"] and measure(source, hand)["separated"])


def _card(dest, fit, row):
    seq, frame = row["sequence"], row["frame"]
    card = Image.new("RGB", (360, 150))
    for i, yaw in enumerate((0, 512, 1536)):
        with Image.open(dest / f"{fit}-{seq}-{yaw}.png") as strip:
            card.paste(strip.crop((0, frame*150, 120, frame*150+150)), (120*i, 0))
    name = f"{fit}-{seq}-frame-{frame}.png"
    card.save(dest / name)
    return name


def _capture(lab, cache, tmp, entry, gender, yaw, sequence=None, count=1, track=True):
    bmp = Path(tmp) / "strip.bmp"
    cmd = [str(lab), str(cache), str(bmp), "zoom=984", f"yaw={yaw}", "pitch=105",
           f"gender={gender}", *(["jaw=0"] if gender else []), "cell=120x150",
           "aim=95", "draw=actor"]
    if sequence is not None:
        cmd.extend([f"seq={sequence}", "frames=" + ",".join(map(str, range(count)))])
    log = _run_cmd([*cmd, entry], env_extra={"W1B_BG": "4c5257", "CRAFT_FOCAL": "520",
                                            "W1B_LIGHT": LIGHT, "ECLIPSE_TRACK": str(int(track))})
    poses = _parse_pose_lines(log) if track else []
    expected = [-1] if sequence is None else list(range(count))
    if track and [p[0] for p in poses] != expected:
        raise RuntimeError("Need ordered native pose dumps. Check ECLIPSE_TRACK support.")
    with Image.open(bmp) as raw:
        if raw.size != (120, 150*count):
            raise ValueError("Unexpected native strip dimensions")
        return poses, raw.convert("RGB")


def _views(dest, fit, sequence, yaw, strip):
    path = dest / f"{fit}-{sequence}-{yaw}.png"
    strip.save(path)
    frames = []
    for y in range(0, strip.height, 150):
        regions = visible_regions(strip.crop((0, y, 120, y+150)))
        if not regions:
            raise ValueError("Empty native frame")
        edge = any(x == 0 or top == 0 or right == 120 or bottom == 150
                   for x, top, right, bottom in (r["box"] for r in regions))
        frames.append(dict(edge=edge, regions=regions))
    return dict(path=path.name, sha256=_sha(path), frames=frames)


def _summary(pair, rows):
    worst = max(rows, key=lambda r: (r["separated"], r["gap"]))
    if not worst["separated"]:
        trial = "Inspect both profiles for penetration, a gap farther down, or exposed lining."
    elif pair[0] in JOINTS or pair[0] in ("glove-", "glove+"):
        trial = "Compare the stock join on a peer. Test a tapered lining bridging the gap."
    else:
        trial = (f"Check whether {pair[0]} should meet {pair[1]}. If visible, extend only "
                 "the indicated rim toward the second part. Keep shoulder labels fixed.")
    result = dict(pair=pair, separated_frames=sum(r["separated"] for r in rows),
                  sampled=len(rows), worst=worst, trial=trial)
    if "hand_isolated" in worst:
        missed = [r for r in rows if r["hand_isolated"] and not r["separated"]]
        result["isolated_despite_contact"] = len(missed)
        if missed:
            result["downstream_peak"] = max(missed, key=lambda r: r["internal_gap"])
            result["downstream_trial"] = ("Compare the glove split on a peer. Test a tapered "
                                          "lining inside the glove reaching the hand.")
    return result


def _trim_roles(joins, trim):
    by_pair = {tuple(j["pair"]): j for j in joins}
    for ornament, joint, support in trim:
        detail = by_pair[(ornament, joint)]
        bridge = by_pair[(support, joint)]
        detail.update(role="ornament", support_pair=bridge["pair"])
        if bridge["separated_frames"] or bridge.get("isolated_despite_contact"):
            detail["trial"] = "Inspect the supporting join and downstream contact first. Ornament clearance is separate."
        else:
            detail["trial"] = ("Support stayed in measured contact. Preserve intentional trim clearance. "
                               "Check the silhouette and overlap in the native strips.")


def scan_armour_seams(model_dir, out_dir, pairs, *, peer=None, trim=None):
    """Named expected joins for authored models, or identical visual strips for a peer."""
    if (not isinstance(pairs, list) or len(pairs) > 16 or
            any(not isinstance(p, list) or len(p) != 2 or
                not all(isinstance(x, str) and x for x in p) for p in pairs)):
        raise ValueError("Give up to 16 pairs of endpoint names")
    if peer is not None and pairs:
        raise ValueError("Use [] for a stock peer. Its parts have no authored names.")
    trim = [] if trim is None else trim
    if not isinstance(trim, list) or any(
            not isinstance(t, list) or len(t) != 3 or not all(isinstance(v, str) for v in t)
            or len(set(t)) != 3 or t[:2] not in pairs or [t[2], t[1]] not in pairs for t in trim):
        raise ValueError("Declare trim as [ornament, joint, support] and measure both pairs")
    if len({t[0] for t in trim}) != len(trim) or {t[0] for t in trim} & {t[2] for t in trim}:
        raise ValueError("Trim must have a unique, independent support")
    entries, hashes = _entries(model_dir, peer)
    root = Path(model_dir or ".")
    manifest = root / "build.json"
    if pairs and not manifest.is_file():
        raise FileNotFoundError("Named seams need the original build.json beside the six worn files")
    digest = _sha(manifest) if pairs else None
    models = json.loads(manifest.read_bytes())["models"] if pairs else {}
    from .motion_labs import require, check_identity
    cache = paths.get_rev239_cache_dir()
    if not cache:
        raise FileNotFoundError("Set OSRS_CACHE_239")
    if pairs:
        lab, tracking = require(cache, entries, SEQUENCES[0])
    else:
        lab = paths.get_w1b_lab_exe(require_eclipse_track=False)
        if not lab:
            raise FileNotFoundError("Set OSRS_W1B_LAB_EXE for visual controls")
        tracking = dict(status="visual_only", lab_sha256=_sha(lab))
    lengths = {s: _seq_lengths(lab, cache, s) for s in SEQUENCES}
    if any(not values or min(values) <= 0 for values in lengths.values()):
        raise ValueError("Expected classic frames with positive durations")
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=False)
    result = dict(mode="expected_contacts" if pairs else "visual_control", renderer="native_rev239_w1b_lab",
                  model_sha256s=hashes, manifest_sha256=digest, peer=peer, accessories=ACCESSORIES,
                  lens=520, aim=95, pitch=105, zoom=984, light=LIGHT, cell=[120, 150],
                  lengths=lengths, fits={}, tracking=tracking, acceptance_status="pending_owner_verdict")
    with tempfile.TemporaryDirectory() as tmp:
        for gender, fit in enumerate(FITS):
            entry = entries[gender]
            traces = [[] for _ in pairs]
            strips = {}
            if pairs:
                poses, _ = _capture(lab, cache, tmp, entry, gender, 0)
                _, skin, bind, faces = poses[0]
                groups = _groups(root, fit, models, skin, bind, faces)
                _resolve(groups, pairs)
            for seq, ticks in lengths.items():
                for yaw in (0, 512, 1536):
                    poses, strip = _capture(lab, cache, tmp, entry, gender, yaw, seq,
                                            len(ticks), track=bool(pairs) and yaw == 0)
                    strips[f"{seq}-{yaw}"] = _views(dest, fit, seq, yaw, strip)
                    for frame, labels, posed, triangles in poses:
                        if not np.array_equal(faces, triangles) or not np.array_equal(labels, skin):
                            raise ValueError(f"Native topology or labels changed in {fit}/{seq}/{frame}")
                        cache_rows = {}

                        def measure(a, b):
                            if (a, b) not in cache_rows:
                                cache_rows[a, b] = _measure(bind, posed, faces, skin, groups[a], groups[b])
                            return cache_rows[a, b]

                        for trace, (a, b) in zip(traces, pairs):
                            row = measure(a, b).copy()
                            if b in ("glove-", "glove+"):
                                _downstream(row, measure, a, b[-1])
                            trace.append(dict(sequence=seq, frame=frame, start_tick=sum(ticks[:frame]),
                                              duration=ticks[frame], **row))
            result["fits"][fit] = dict(joins=[_summary(p, r) for p, r in zip(pairs, traces)],
                                       edge_frames=sum(f["edge"] for s in strips.values() for f in s["frames"]))
            _trim_roles(result["fits"][fit]["joins"], trim)
            for summary in result["fits"][fit]["joins"]:
                for key in ("worst", "downstream_peak"):
                    if key in summary:
                        summary[key]["card"] = _card(dest, fit, summary[key])
            (dest / f"{fit}.json").write_text(json.dumps(dict(pairs=pairs, traces=traces, strips=strips),
                                                         indent=2), encoding="utf8")
    if hashes != _entries(model_dir, peer)[1] or (pairs and digest != _sha(manifest)):
        raise ValueError("Inputs changed during seam capture")
    check_identity(lab, tracking)
    result["report"] = str(dest / "seams.json")
    (dest / "seams.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    return result
