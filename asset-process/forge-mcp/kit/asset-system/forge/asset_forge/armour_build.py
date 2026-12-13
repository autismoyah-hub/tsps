"""Compile an original fitted costume from labelled ring sections and rigid reliefs.

Artist coordinates are (x, depth, height). The two fits are independently authored.
Fit references supply the valid animation labels and the ground orientation only.
"""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import tempfile
import time

import numpy as np
from PIL import Image

from .armour_study import SLOTS, FITS, _sha
from .boss_surfaces import _surface
from .fable_craft.armour_kit import Piece, layout_donor_inventory_model
from .fable_craft.mesh_kit import pack_hsl
from .osrs_codec import decode_model, encode_model
from .profiles import resolve_profile


def _loft(part):
    rings = np.asarray(part["sections"], dtype=float)
    if rings.ndim != 3 or rings.shape[2] != 3 or not (
            2 <= len(rings) <= 64 and 3 <= rings.shape[1] <= 32):
        raise ValueError("Give 2..64 sections with matching rings of 3..32 points")
    if not np.isfinite(rings).all() or np.abs(rings).max() > 1024:
        raise ValueError("Ring data outside costume space")
    count, n, _ = rings.shape
    coords = np.rint(rings).reshape(-1, 3)
    if len(np.unique(coords, axis=0)) != len(coords):
        raise ValueError("Coincident points on the rounded rings")
    bands = part["paint"]
    if len(bands) != count-1:
        raise ValueError("Each space between sections requires a paint band")
    faces, roles = [], []
    for i, band in enumerate(bands):
        if isinstance(band, str):
            band = [band]*n
        if len(band) != n:
            raise ValueError("Paint one colour per ring edge")
        for j, paint in enumerate(band):
            a, b = i*n+j, i*n+(j+1) % n
            faces.extend(((a, b, b+n), (a, b+n, a+n)))
            roles.extend([paint]*2)
    # Centre fans let stepped, non-planar hems keep all of their corners.
    caps = [roles[0], roles[-1]]
    for k, s in enumerate((0, count-1)):
        for j in range(n):
            a, b = s*n+j, s*n+(j+1) % n
            faces.append((b, a, count*n+k) if not k else (a, b, count*n+k))
            roles.append(caps[k])
    coords = np.vstack((coords, np.rint(rings[[0, -1]].mean(axis=1))))
    faces = np.asarray(faces)
    a, b, c = coords[faces].transpose(1, 0, 2)
    cross = np.cross(b-a, c-a)
    if (np.linalg.norm(cross, axis=1) < .5).any():
        raise ValueError("A section collapsed after snapping")
    volume = (a*cross).sum()
    if not volume:
        raise ValueError("Sections enclose no volume")
    labels = part["skin"]
    if len(labels) != count:
        raise ValueError("Give one skin label or vector per section")
    skin = []
    for row in labels:
        row = [row]*n if type(row) is int else row
        if len(row) != n:
            raise ValueError("Match skin labels to the vertex count")
        skin.extend(row)
    skin.extend([skin[0], skin[-n]])
    return coords, faces if volume > 0 else faces[:, ::-1], roles, skin


def _piece(parts, palette, fit_ref, level, budget):
    actual = set(fit_ref.VS.tolist())
    vertices, faces, paint, skin, prios, tags = [], [], [], [], [], []
    spans = {}
    if not 1 <= len(parts) <= 200:
        raise ValueError("Use 1..200 named parts per slot")
    for part in parts:
        name = part["name"]
        if not isinstance(name, str) or not name.strip() or name in spans:
            raise ValueError("Give every part a unique name")
        try:
            if "sections" in part:
                if any(k in part for k in ("sweep", "panel", "rim")):
                    raise ValueError("Choose one surface type")
                v, f, roles, lab = _loft(part)
            else:
                v, f, roles = _surface(part, level)
                lab = [part["skin"]]*len(v)
            cols = [palette[r] for r in roles]
            if any(type(i) is not int or i not in actual for i in lab):
                raise ValueError("Skin labels must exist on the matching reference")
            prio = part["priority"]
            if type(prio) is not int or prio not in range(12):
                raise ValueError("Use a priority in 0..11")
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{name} • {exc}") from exc
        spans[name] = dict(first_face=len(faces), face_count=len(f), paint=dict(Counter(roles)))
        faces.extend(f + len(vertices))
        vertices.extend(v[:, [0, 2, 1]] * [1, -1, 1])
        skin.extend(lab)
        paint.extend(cols)
        tags.extend([name]*len(f))
        prios.extend([prio]*len(f))
        if len(faces) > budget:
            raise ValueError(f"{name} exceeds the slot budget of {budget}")
    obj = Piece(vertices, faces, paint, prios, skin, [0]*len(faces), TAG=tags)
    return obj, spans, sorted(actual - set(skin))


def conflicting_joints(pieces):
    """Find coincident points which the actor merges across different joints."""
    labels = {}
    for piece in pieces:
        for vertex, joint in zip(piece.V, piece.VS):
            labels.setdefault(tuple(int(x) for x in vertex), set()).add(int(joint))
    return [dict(at=list(position), labels=sorted(ids)) for position, ids in labels.items() if len(ids) > 1]


def build_armour(spec_path, out_dir, *, polygon_tier="balanced", creativity=8, rev_era="rev239_osrs"):
    """Use an empty output directory. Keep the rig measurements outside the package."""
    if rev_era != "rev239_osrs":
        raise ValueError("The costume compiler targets revision 239")
    prof = resolve_profile("armour_tweak", polygon_tier=polygon_tier, creativity=creativity,
                           scale_tiles="1x1", rev_era=rev_era)
    level = ("classic_low", "balanced", "flagship_max").index(polygon_tier)
    src, dst = Path(spec_path), Path(out_dir)
    if dst.exists():
        raise FileExistsError("Choose a new costume directory")
    spec = json.loads(src.read_text(encoding="utf-8-sig"))
    ref = src.parent / spec["reference_png"]
    with Image.open(ref) as image:
        if image.format != "PNG":
            raise ValueError("Provide a local PNG reference")
        image.load()
    palette = {}
    for k, hsl in spec["palette"].items():
        if len(hsl) != 3 or any(type(i) is not int or not 0 <= i < cap
                                for i, cap in zip(hsl, (64, 8, 128))):
            raise ValueError(f"Invalid HSL for {k}")
        palette[k] = pack_hsl(*hsl)
    ground_map = {}
    for role, hsl in spec.get("ground_palette", {}).items():
        if role not in palette or len(hsl) != 3 or any(
                type(i) is not int or not 0 <= i < cap for i, cap in zip(hsl, (64, 8, 128))):
            raise ValueError("Invalid ground palette override")
        if list(palette.values()).count(palette[role]) != 1:
            raise ValueError("A ground override must have a unique source colour")
        ground_map[palette[role]] = pack_hsl(*hsl)
    report = dict(reference_sha256=_sha(ref), source_sha256=_sha(src), models={}, fits={},
                  acceptance_status="pending_owner_verdict", profile=prof)
    dst.parent.mkdir(parents=True, exist_ok=True)
    # Avoid leaving a partial set if one fit fails a seam or skin constraint.
    with tempfile.TemporaryDirectory(dir=dst.parent) as td:
        root = Path(td) / "set"
        for slot in SLOTS:
            refs = {k: src.parent / spec["fit"][slot][k] for k in (*FITS, "inventory")}
            report["fits"][slot] = {k: _sha(p) for k, p in refs.items()}
            for fit in FITS:
                key = f"{slot}-{fit}"
                piece, spans, missing = _piece(spec[fit][slot], palette, Piece.from_bin(refs[fit]),
                                            level, prof["computed_budgets"]["target_tris_per_part"])
                path = root / (key + ".bin")
                info = piece.save(path, write_new_npz=False)
                if info["dropped"]:
                    raise ValueError(f"{key} lost triangles during integer export")
                check = Piece.from_bin(path)
                if len(check.F) != len(piece.F) or not np.array_equal(check.VS, piece.VS):
                    raise ValueError(f"{key} lost topology or animation labels")
                info.update(path=path.name, sha256=_sha(path), parts=spans, unused_fit_labels=missing)
                report["models"][key] = info
            floor = root / f"{slot}-ground.bin"
            alignment = layout_donor_inventory_model(
                root / f"{slot}-male.bin", None, floor,
                donor_worn_bin=refs["male"], donor_inv_bin=refs["inventory"], slot_hint=slot)
            if not alignment.get("ok") or alignment["mode"] != "principal_axes_similarity":
                raise ValueError("Ground pose requires valid local measurements")
            for name in ("worn_bin", "out_inv_bin"):
                alignment[name] = Path(alignment[name]).name
            if ground_map:
                model = decode_model(floor.read_bytes())
                model["colors"] = [ground_map.get(c, c) for c in model["colors"]]
                floor.write_bytes(encode_model(model))
                alignment["bytes"] = floor.stat().st_size
            ground = Piece.from_bin(floor)
            report["models"][f"{slot}-ground"] = dict(alignment, sha256=_sha(floor), **ground.topo())
        report["conflicting_joints"] = {
            fit: conflicting_joints(Piece.from_bin(root / f"{slot}-{fit}.bin") for slot in SLOTS)
            for fit in FITS
        }
        report["ok"] = not any(report["conflicting_joints"].values()) and all(
            not (v["nonmanifold_edges"] or v["open_edges"]) for v in report["models"].values())
        (root / "build.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        (root / "slots.json").write_text(json.dumps(SLOTS), encoding="utf8")
        # A reader indexing a just-written file can briefly prevent a Windows
        # directory rename. Preserve the all-or-nothing publication semantics.
        for delay in (0.05, 0.15, 0.4, None):
            try:
                root.rename(dst)
                break
            except PermissionError:
                if dst.exists() or delay is None:
                    raise
                time.sleep(delay)
    return report
