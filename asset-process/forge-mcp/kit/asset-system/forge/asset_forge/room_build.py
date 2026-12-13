"""Compile a small kit of original modular scenery from named solids and paving."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import time

import numpy as np
from PIL import Image

from .fable_craft.mesh_kit import pack_hsl
from .object_build import _sections, _sha
from .object_study import _integer
from .osrs_codec import decode_model, encode_model
from .profiles import resolve_profile
from .room_study import _label, _layouts


def _texture_planes(part, vertices, count, offset, planes):
    """Map named subsets of an explicit surface using its local vertex indices."""
    textures = [-1] * count
    mapping = [-1] * count
    if "texture_planes" not in part:
        return textures, mapping
    rows = part["texture_planes"]
    if "facets" not in part or not isinstance(rows, list) or not rows:
        raise ValueError("Texture planes need an explicit surface and a nonempty list")
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"texture", "basis", "faces"}:
            raise ValueError("Supply texture, basis and local faces")
        tex = _integer(row["texture"], 0, 32766)
        basis = row["basis"]
        if not isinstance(basis, list) or len(basis) != 3 or len(planes) >= 255:
            raise ValueError("Use three local vertices and at most 255 planes per piece")
        points = [_integer(i, 0, len(vertices) - 1) for i in basis]
        a, b, c = vertices[points].astype(np.int64)
        if not np.cross(b-a, c-a).any():
            raise ValueError("Texture plane collapsed after snapping")
        if not isinstance(row["faces"], list) or not row["faces"]:
            raise ValueError("A texture plane needs at least one face")
        for i in row["faces"]:
            _integer(i, 0, count - 1)
            if textures[i] >= 0:
                raise ValueError("Use a single mapping per face")
            textures[i] = tex
            mapping[i] = len(planes)
        planes.append([p + offset for p in points])
    return textures, mapping


def _piece(item, palette, tier, budget):
    vertices, faces, shades, colors = [], [], [], []
    tags = {}
    planes, textures, coords = [], [], []
    if not 1 <= len(item["parts"]) <= 700:
        raise ValueError("Use 1 to 700 named surfaces per architectural piece")
    for part in item["parts"]:
        tag = _label(part["name"])
        if tag in tags or type(part.get("flat")) is not bool:
            raise ValueError("Surface names must be unique and flat must be boolean")
        if "facets" in part:
            # Explicit open surfaces for grout, bevels and tessellated ground.
            v = np.asarray(part["points"], dtype=float)
            idx = np.asarray(part["facets"])
            if (idx.ndim != 2 or idx.shape[1] != 3 or idx.dtype.kind not in "iu"
                    or idx.size == 0 or idx.min() < 0 or idx.max() >= len(v)):
                raise ValueError(f"Invalid triangles on {tag}")
            roles = part["paint"]
            if isinstance(roles, str):
                roles = [roles]*len(idx)
        else:
            v, idx, roles = _sections(part, tier)
        if (v.ndim != 2 or v.shape[1] != 3 or not np.isfinite(v).all() or np.abs(v).max() > 2048
                or len(roles) != len(idx)):
            raise ValueError(f"Invalid coordinates or face colours on {tag}")
        v = np.rint(v).astype(int)
        a, b, c = v[idx].transpose(1, 0, 2)
        if np.any(~np.any(np.cross(b-a, c-a), axis=1)):
            raise ValueError(f"Collapsed face on {tag}")
        if len(faces)+len(idx) > budget:
            raise ValueError(f"Split {item['key']} before {tag} to meet the per-piece budget")
        tags[tag] = [len(faces), len(idx)]
        ids, mapping = _texture_planes(part, v, len(idx), len(vertices), planes)
        textures.extend(ids)
        coords.extend(mapping)
        faces.extend(idx+len(vertices))
        vertices.extend(v)
        shades.extend([int(part["flat"])]*len(idx))
        colors.extend(palette[k] for k in roles)
    xyz = np.asarray(vertices)
    if np.ptp(xyz[:, :2], axis=0).max() > 1024:
        raise ValueError("Split spans greater than eight tiles")
    model = dict(vertices=(xyz[:, [0,2,1]]*[1,-1,1]).tolist(),
                 faces=np.asarray(faces).tolist(), colors=colors, render_types=shades)
    if planes:
        model.update(face_textures=textures, texture_coords=coords, texture_triangles=planes,
                     texture_types=[0] * len(planes))
    blob = encode_model(model)
    result = decode_model(blob)
    if any(not np.array_equal(result[k], val) for k, val in model.items()):
        raise ValueError("Decoded kit piece differs")
    return blob, dict(first_face_and_count=tags, triangles=len(faces), bytes=len(blob),
                      min=xyz.min(axis=0).tolist(), max=xyz.max(axis=0).tolist(),
                      flat_share=sum(shades)/len(shades))


def build_room(source, out_dir, *, polygon_tier="balanced", creativity=8, rev_era="rev239_osrs"):
    src, dst = Path(source), Path(out_dir)
    if dst.exists():
        raise FileExistsError("Use a fresh directory for each kit")
    if rev_era != "rev239_osrs":
        raise ValueError("The arena kit needs revision 239")
    profile = resolve_profile("room_lair_hd", scale_tiles="room_chunk", creativity=creativity,
                              polygon_tier=polygon_tier, rev_era=rev_era)
    budget = profile["computed_budgets"]
    tier = ("classic_low", "balanced", "flagship_max").index(polygon_tier)
    data = json.loads(src.read_text(encoding="utf-8-sig"))
    ref = src.parent / data["reference_png"]
    with Image.open(ref) as im:
        if im.format != "PNG":
            raise ValueError("Use a native reference or an original concept")
        im.load()
    palette = {}
    for key, (h, s, l) in data["palette"].items():
        palette[key] = pack_hsl(_integer(h,0,63), _integer(s,0,7), _integer(l,0,127))
    if not 1 <= len(data["pieces"]) <= 96:
        raise ValueError("Give 1 to 96 modular pieces")
    report = dict(profile=profile, spec_sha256=_sha(src), reference_sha256=_sha(ref),
                  pieces={}, acceptance_status="pending_owner_verdict")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as folder:
        root = Path(folder)/"kit"
        root.mkdir()
        items = []
        for row in data["pieces"]:
            key = _label(row["key"])
            if key.lower() in {s.lower() for s in report["pieces"]}:
                raise ValueError("Duplicate kit key")
            blob, stats = _piece(row, palette, tier, budget["target_tris_per_part"])
            if len(blob) > budget["tsps_safe_packet_bytes"]:
                raise ValueError(f"Split {key} to meet the byte budget")
            f = root/(key+".bin")
            f.write_bytes(blob)
            if "model" in row:
                raise ValueError("Models must be built from the supplied surfaces")
            items.append(dict({k:v for k,v in row.items() if k != "parts"}, model=str(f)))
            report["pieces"][key] = stats
        layout = _layouts({"kit": items}, Path(folder), (0,0))[0]["kit"]["pieces"]
        for key, entry in layout.items():
            report["pieces"][key].update(entry)
        if "sightlines" in data:
            from .room_sightlines import inspect_sightlines
            report["sightlines"] = inspect_sightlines(root, report["pieces"], data["sightlines"])
        report["ok"] = True
        (root/"build.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        for delay in (0.05, 0.15, 0.4, None):
            try:
                root.rename(dst)
                break
            except PermissionError:
                if dst.exists() or delay is None:
                    raise
                time.sleep(delay)
    return report