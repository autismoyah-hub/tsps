"""Private cache survey and two-axis material studies on original room surfaces."""
from __future__ import annotations

import bz2
import copy
import hashlib
import json
import math
from pathlib import Path
import struct
import tempfile
import zlib

import numpy as np

from .osrs_codec import decode_model
from .room_build import build_room

from .authoring_schema import FLOW_TOOL, REVISIONS


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _group(root, archive, group):
    """Read a small, unencrypted JS5 group. No cache writes, external tools or keys."""
    if group > 65535:
        raise ValueError("Unsupported group number")
    with (root / f"main_file_cache.idx{archive}").open("rb") as index:
        index.seek(group * 6)
        entry = index.read(6)
    size = int.from_bytes(entry[:3], "big")
    sector = int.from_bytes(entry[3:], "big")
    if len(entry) != 6 or not 5 <= size <= 1 << 20:
        raise ValueError(f"Missing or oversized JS5 group {archive}/{group}")
    data = bytearray()
    with (root / "main_file_cache.dat2").open("rb") as disk:
        while len(data) < size:
            disk.seek(520 * sector)
            n = min(512, size - len(data))
            block = disk.read(8 + n)
            if (not sector or len(block) != 8+n or block[7] != archive or
                    block[:4] != struct.pack(">HH", group, len(data)//512)):
                raise ValueError(f"Broken sector chain in {archive}/{group}")
            data.extend(block[8:])
            sector = int.from_bytes(block[4:7], "big")
    mode, length = struct.unpack_from(">BI", data)
    end = (9 if mode else 5) + length
    if size - end not in (0, 2, 4):
        raise ValueError("Unexpected container length")
    crc = zlib.crc32(data[:end])
    if mode == 0:
        return bytes(data[5:end]), crc
    expanded = int.from_bytes(data[5:9], "big")
    if not 0 < expanded <= 4 << 20:
        raise ValueError("Invalid expanded length")
    if mode == 1:
        stream = bz2.BZ2Decompressor()
        result = stream.decompress(b"BZh1" + data[9:end], expanded + 1)
    elif mode == 2:
        stream = zlib.decompressobj(31)
        result = stream.decompress(data[9:end], expanded + 1)
    else:
        raise ValueError("Unsupported JS5 compression")
    if len(result) != expanded or not stream.eof or stream.unused_data:
        raise ValueError("Broken compressed group")
    return result, crc


def _materials(raw, rev):
    # Sparse flags followed by field-major columns. Average HSL occupies two bytes.
    if rev not in REVISIONS or len(raw) < 2:
        raise ValueError("Supply a supported revision and complete material group")
    count = int.from_bytes(raw[:2], "big")
    flags = raw[2:2+count]
    n = sum(flags)
    if (not n or len(flags) != count or max(flags) > 1 or
            len(raw) != 2 + count + (18 if rev == "r561" else 24)*n):
        raise ValueError("Unsupported material layout or wrong source revision")
    values = memoryview(raw)[2+count:].cast("b")
    rows = {}
    for j, key in enumerate(i for i, present in enumerate(flags) if present):
        u, v = values[10*n+j], values[11*n+j]
        if not (u or v):
            continue
        eligible = (u and v and values[j] == 1 and not values[3*n+j]
                    and not values[6*n+j] and not values[13*n+j]
                    and values[15*n+j] == values[16*n+j] == 1 and not values[17*n+j])
        rows[key] = dict(vector=[u, v], eligible=bool(eligible))
    return n, rows


def _clocks(index, raw, crc):
    # Narrow rev239 layout only. Check file IDs and sizes instead of assuming
    # contiguous texture indices or treating unknown formats as stationary.
    if (len(index) < 28 or index[0] != 7 or index[5:10] != b"\x04\0\1\0\0"
            or int.from_bytes(index[10:14], "big") != crc
            or int.from_bytes(index[18:22], "big") != len(raw)):
        raise ValueError("Need a matching rev239 texture index and group")
    count = int.from_bytes(index[26:28], "big")
    if (not count or len(index) != 28+2*count or len(raw) != 11*count+1
            or raw[7*count:] != struct.pack(">I", 7) + bytes(4*(count-1)) + b"\1"):
        raise ValueError("Unsupported texture table. Need one chunk of seven-byte definitions")
    key = 0
    result = {}
    for i, (delta,) in enumerate(struct.iter_unpack(">H", index[28:])):
        if delta >= 32768 or (i and not delta):
            raise ValueError("Unexpected texture ID delta")
        key += delta
        direction, speed = raw[i*7+5:i*7+7]
        if direction:
            result[key] = dict(direction=direction, speed=speed, eligible=direction == 1 and speed > 0)
    return result


def _read(source_cache, source_rev, native_cache):
    if not source_cache or not native_cache:
        raise ValueError("Give explicit local source and native cache directories")
    if source_rev not in REVISIONS:
        raise ValueError("Supported material studies use r561, r601 or r614")
    src = Path(source_cache)
    native = Path(native_cache)
    materials, _ = _group(src, 26, 0)
    index, _ = _group(native, 255, 9)
    textures, crc = _group(native, 9, 0)
    count, moving = _materials(materials, source_rev)
    return dict(source_rev_declared=source_rev, material_count=count, moving=moving,
                native_clocks=_clocks(index, textures, crc), material_sha256=_sha(materials),
                native_texture_table_sha256=_sha(textures), native_index_sha256=_sha(index))


def _integer(x, upper):
    if type(x) is not int or not 0 <= x < upper:
        raise ValueError(f"Expected an integer in 0..{upper-1}")
    return x


def _unit(v):
    norm = np.linalg.norm(v)
    if norm < 1e-6:
        raise ValueError("Separate the origin, across and along points into two independent axes")
    return v / norm


def _paint(piece, patch, vector, clock, texture, mode, folded=False):
    if set(patch) != {"part", "axes", "faces", "pitch", "width"}:
        raise ValueError("Each patch needs part, axes, faces, pitch and width")
    part = next((p for p in piece["parts"] if p["name"] == patch["part"]), None)
    if not part or "facets" not in part:
        raise ValueError(f"Need an explicit indexed surface for {patch['part']}")
    pts = np.rint(np.asarray(part["points"], dtype=float))
    axes, faces = patch["axes"], patch["faces"]
    if not isinstance(axes, list) or len(axes) != 3 or not isinstance(faces, list) or not faces:
        raise ValueError("Use three local axes indices and a nonempty local face list")
    a, b, c = pts[[_integer(i, len(pts)) for i in axes]]
    along = _unit(c-a)
    across = _unit((b-a) - (b-a).dot(along)*along)
    if folded:
        across = -across
    u, v = vector
    if mode == "axial":
        u, v = 0, math.copysign(math.hypot(u, v), v)
    pitch, width = (_integer(patch[k], 2049) for k in ("pitch", "width"))
    if not pitch or not width:
        raise ValueError("Use positive pitch and width in game units")
    # One host scroll along B. Reorient the material frame so B follows
    # both authored components. A remains perpendicular, with its own scale.
    B = (u*across + v*along)*pitch / clock["speed"]
    A = _unit(v*across - u*along)*width
    if mode == "reverse":
        B = -B
    sa, sb = np.rint(A), np.rint(B)
    normal = _unit(np.cross(sa, sb))
    selected = np.asarray(part["facets"])[[_integer(i, len(part["facets"])) for i in faces]]
    x, y, z = pts[selected].transpose(1, 0, 2)
    normals = np.cross(y-x, z-x)
    lengths = np.linalg.norm(normals, axis=1)
    if not np.all(lengths > 0):
        raise ValueError(f"Collapsed face in {part['name']}. Separate the rows before mapping")
    alignment = np.abs(normals @ normal) / lengths
    worst = int(np.argmin(alignment))
    if alignment[worst] < 1e-6:
        raise ValueError(f"{part['name']} face {faces[worst]} projects to a line. Give the return its own axes")
    # Keep the two auxiliary mapping vertices inside the original bounds.
    bounds = np.concatenate([np.rint(p["points"]) for p in piece["parts"]])
    if not np.all(np.isfinite(bounds)):
        raise ValueError("Invalid coordinates")
    for offset in (sa, sb):
        if np.any(a+offset < bounds.min(0)) or np.any(a+offset > bounds.max(0)):
            raise ValueError(f"{part['name']} {mode} mapping leaves the piece bounds. Centre axes or shorten pitch/width")
    start = len(pts)
    part["points"].extend([(a+sa).tolist(), (a+sb).tolist()])
    part.setdefault("texture_planes", []).append(dict(
        texture=texture, basis=[axes[0], start, start+1], faces=faces))
    return dict(part=part["name"], faces=len(faces), origin=a.tolist(),
                cross_basis=sa.tolist(), scroll_basis=sb.tolist(),
                requested_step=(B*clock["speed"]/128).tolist(),
                step_at_128=(sb*clock["speed"]/128).tolist(),
                foreshortening_face=faces[worst], min_normal_dot=round(float(alignment[worst]), 4),
                advice="Split the return and give it local axes" if alignment[worst] < .5 else
                       "Inspect this patch at play scale and from the reverse approach")


def _channel(part, patch, vector):
    """Replace four connected quads per span. Keep every outer boundary edge intact."""
    if set(patch) != {"part", "rails", "roles", "pitch", "width", "band"}:
        raise ValueError("Supply part, rails, roles, pitch, width and band")
    points = part["points"]
    xyz = np.rint(np.asarray(points, dtype=float))
    rails = patch["rails"]
    if not isinstance(rails, list) or len(rails) < 3 or any(
            not isinstance(r, list) or len(r) != 5 for r in rails):
        raise ValueError("Give at least three ordered rows of five local point indices")
    indices = [_integer(i, len(points)) for r in rails for i in r]
    if len(set(indices)) != len(indices):
        raise ValueError("Rail indices must be distinct")
    roles = patch["roles"]
    if not isinstance(roles, list) or len(roles) != 2 or roles[0] == roles[1]:
        raise ValueError("Choose two distinct palette roles for the bed and crest")
    band = _integer(patch["band"], 101)
    if not band:
        raise ValueError("Use a positive crest thickness in game units")
    old = part["facets"]
    paint = part["paint"]
    if isinstance(paint, str):
        paint = [paint]*len(old)
    if len(old) != len(paint):
        raise ValueError("Provide one role per original triangle")
    keep = set(range(len(old)))
    incident = {}
    for j, face in enumerate(old):
        for index in face:
            incident.setdefault(index, set()).add(j)
    fresh, colours = [], []
    masks = [[], []]
    u, v = vector
    for span, (a, b) in enumerate(zip(rails, rails[1:])):
        delta = xyz[b] - xyz[a]
        length = np.linalg.norm(delta, axis=1)
        # A wave front is perpendicular to the source velocity. With +U
        # running inward on each bank, outward rise is u/v per unit.
        side = np.mean([np.linalg.norm(xyz[r[2]]-xyz[r[k]]) for r in (a,b) for k in (1,3)])
        shear = u/v * side
        if min(length) < 1 or abs(shear)+band+2 > min(length[1:4]):
            raise ValueError(f"{part['name']} span {span}: lengthen rows or narrow bed/band to fit the crest")
        cuts = []
        for offset in (-band/2, band/2):
            ids = []
            for k in (1, 2, 3):
                distance = (shear/2 if k != 2 else -shear/2) + offset
                pt = np.rint(xyz[a[k]] + delta[k]*(.5+distance/length[k]))
                ids.append(len(points))
                points.append(pt.tolist())
            cuts.append(ids)
        lo, hi = cuts
        for k in range(4):
            q = [a[k], a[k+1], b[k+1], b[k]]
            candidates = set().union(*(incident.get(i, set()) for i in q))
            pair = [i for i in candidates if set(old[i]) <= set(q)]
            edges = [(f[t], f[(t+1)%3]) for i in pair for f in [old[i]] for t in range(3)]
            forward = all((q[t], q[(t+1)%4]) in edges for t in range(4))
            backward = all((q[(t+1)%4], q[t]) in edges for t in range(4))
            if len(pair) != 2 or forward == backward or not set(pair) <= keep:
                raise ValueError(f"{part['name']} span {span} column {k}: need two consistently wound triangles")
            keep.difference_update(pair)

            # Reject folded-back or collapsed triangles after snapping.
            corners = xyz[q]
            reference = np.cross(corners[2]-corners[0], corners[3]-corners[1])

            def emit(face, role, bank=None):
                x, y, z = np.rint([points[i] for i in face])
                if np.cross(y-x, z-x).dot(reference) <= 0:
                    raise ValueError(f"{part['name']} span {span} column {k}: untwist or widen the rails")
                if bank is not None:
                    masks[bank].append(len(fresh))
                fresh.append(face if forward else face[::-1])
                colours.append(role)

            if k == 0 or k == 3:
                # A fan at each bank avoids splitting neighbouring parts' edges.
                chain = ([q[1], lo[0], hi[0], q[2]] if k == 0 else
                         [q[3], hi[2], lo[2], q[0]])
                left, right = (q[0], q[3]) if k == 0 else (q[2], q[1])
                for start, end in zip(chain, chain[1:]):
                    emit([left, start, end], roles[0])
                emit([left, chain[-1], right], roles[0])
            else:
                j = k-1
                rows = [[q[0], q[1]], lo[j:j+2], hi[j:j+2], [q[3], q[2]]]
                for t, ((x,y), (z,w)) in enumerate(zip(rows, rows[1:])):
                    crest = t == 1
                    for face in ([x,y,w], [x,w,z]):
                        emit(face, roles[int(crest)], j if crest else None)
    keep = sorted(keep)
    part["facets"] = fresh + [old[i] for i in keep]
    part["paint"] = colours + [paint[i] for i in keep]
    middle = rails[len(rails)//2]
    return [dict(part=part["name"], axes=[middle[2], middle[k], rails[-1][2]],
                 faces=mask, pitch=patch["pitch"], width=patch["width"])
            for k, mask in zip((1,3), masks)]


def _variants(piece, patches, vector, clock, texture):
    if not isinstance(patches, list) or not 1 <= len(patches) <= 255:
        raise ValueError("Use 1 to 255 planes, two per folded channel")
    if not piece["parts"] or any("facets" not in p or "texture_planes" in p for p in piece["parts"]):
        raise ValueError("Start with an untextured piece of explicit indexed parts")
    sizes = {p["name"]: len(p["points"]) for p in piece["parts"]}
    folded = set()
    for patch in patches:
        if not isinstance(patch, dict) or not isinstance(patch.get("part"), str) or patch["part"] not in sizes:
            raise ValueError("Use a named part of the source piece")
        if "rails" in patch:
            folded.add(patch["part"])
        else:
            for i in patch.get("axes", []):
                _integer(i, sizes[patch["part"]])
    if folded and (len(folded) != len(patches) or 2*len(folded) > 255):
        raise ValueError("Use one folded channel per part, separately from direct planes")
    rows, diagnostics = [], {}
    modes = ["plain", "straight", "still", "axial", "vector", "reverse"] if folded else [
        "plain", "axial", "vector", "reverse"]
    for mode in modes:
        item = copy.deepcopy(piece)
        item.update(key=mode, at=[[4*len(rows), 0, 0]])
        planes = patches
        if folded and mode != "plain":
            parts = {p["name"]: p for p in item["parts"]}
            slope = (0, vector[1]) if mode == "straight" else vector
            planes = [plane for patch in patches for plane in _channel(parts[patch["part"]], patch, slope)]
        if mode not in ("plain", "still"):
            basis = "axial" if mode == "straight" else mode
            diagnostics[mode] = [_paint(item, p, vector, clock, texture, basis, bool(folded)) for p in planes]
        rows.append(item)
    return rows, diagnostics


def _study(job, root, survey, dst):
    if set(job) != {"room_spec", "piece", "material", "texture", "patches"}:
        raise ValueError("Supply room_spec, piece, material, texture and patches")
    tex = _integer(job["texture"], 32767)
    mat = _integer(job["material"], 65536)
    row = survey["moving"].get(mat)
    clock = survey["native_clocks"].get(tex)
    if not row or not row["eligible"] or not clock or not clock["eligible"]:
        raise ValueError("Select eligible dual-axis and native direction-one entries from the survey")
    src = Path(job["room_spec"]).resolve()
    raw = src.read_bytes()
    data = json.loads(raw)
    data["reference_png"] = str((src.parent / data["reference_png"]).resolve())
    pieces = [p for p in data["pieces"] if p["key"] == job["piece"]]
    if len(pieces) != 1:
        raise ValueError("Select exactly one original piece")
    for part in pieces[0]["parts"]:
        pts = np.asarray(part.get("points", []), dtype=float)
        tri = np.asarray(part.get("facets", []))
        if (pts.ndim != 2 or pts.shape[1] != 3 or not np.isfinite(pts).all()
                or np.any(np.abs(pts) > 2048) or tri.ndim != 2 or tri.shape[1] != 3
                or tri.dtype.kind not in "iu" or np.any(tri < 0) or np.any(tri >= len(pts))):
            raise ValueError(f"Check explicit points and triangle indices on {part['name']}")
    data["pieces"], diagnostics = _variants(pieces[0], job["patches"], row["vector"], clock, tex)
    spec = root / "study.json"
    spec.write_text(json.dumps(data), encoding="utf8")
    kit = root / "kit"
    report = build_room(spec, kit, polygon_tier="flagship_max")
    # The shared builder verifies exact decoded streams. Check matched shape
    # independently of vertex numbering (mapping vertices can change offsets).
    models = {}
    baseline = "still" if "still" in report["pieces"] else "plain"
    for key, stats in report["pieces"].items():
        model = decode_model((kit / (key+".bin")).read_bytes())
        shape = np.asarray(model["vertices"])[model["faces"]]
        if key == baseline:
            control = shape
        elif key in ("axial", "vector", "reverse") and not np.array_equal(control, shape):
            raise ValueError(f"Unmatched geometry on {key}")
        models[key] = {k: stats[k] for k in ("bytes", "sha256", "triangles", "min", "max")}
    if models["axial"]["sha256"] == models["vector"]["sha256"]:
        raise ValueError("The signed vector vanished after snapping. Increase pitch")
    result = dict(ok=True, status="study_only", version=1, survey=survey, job=job,
                  input_sha256=_sha(raw), reference_sha256=report["reference_sha256"],
                  patches=diagnostics, models=models, out_dir=str(dst),
                  limit="Reoriented native scroll. No shader, texture, source timing or live playback conversion.",
                  next="Render axial, vector and reverse at identical ticks and scale. Inspect both returns.")
    spec.rename(kit / "study.json")
    (kit / "flow.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    kit.rename(dst)
    return result


def highrev_flow_study(source_cache, source_rev, native_cache, job=None, out_dir=None):
    """Survey local material tables or compile a private matched set from one original piece."""
    try:
        survey = _read(source_cache, source_rev, native_cache)
    except FileNotFoundError as exc:
        return dict(ok=None, status="needs_cache", missing=str(exc.filename),
                    next="Point both cache arguments at directories holding dat2 and index files")
    except (ValueError, OSError, EOFError, zlib.error) as exc:
        return dict(ok=False, status="unsupported_cache", reason=str(exc))
    if job is None and out_dir is None:
        return dict(ok=True, status="survey_only", **survey,
                    next="Choose eligible material and texture IDs. Supply job and a fresh out_dir.")
    if not isinstance(job, dict) or not out_dir:
        raise ValueError("Supply job and out_dir together")
    dst = Path(out_dir).resolve()
    if dst.exists():
        raise FileExistsError("Use a fresh directory for each comparison")
    if any(dst.is_relative_to(Path(p).resolve()) for p in (native_cache, source_cache)):
        raise ValueError("Write studies outside both caches")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as folder:
        return _study(job, Path(folder), survey, dst)
