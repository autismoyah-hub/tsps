"""Read-only local NPC catalogue. Decode only fields used for reference selection."""
from __future__ import annotations

import hashlib
import importlib.util
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from .highrev_flow import _group


class _Reader:
    def __init__(self, data):
        self.data = data
        self.pos = 0

    def take(self, n):
        pos = self.pos
        self.pos += n
        if self.pos > len(self.data):
            raise ValueError("short field")
        return self.data[pos:self.pos]

    def number(self, n=1, signed=False):
        return int.from_bytes(self.take(n), "big", signed=signed)

    def string(self):
        n = self.data.index(0, self.pos) - self.pos
        return self.take(n + 1)[:-1].decode("cp1252", "replace")


def decode_npc(data):
    r = _Reader(data)
    row = dict(name="null", size=1, combat=-1, models=[], idle=-1, walk=-1,
               scale=[128, 128], ambient=0, contrast=0, variants=[], recolor=[],
               transforms=False, follower=False, interactable=True)
    while True:
        op = r.number()
        if op == 0:
            if r.pos != len(data):
                raise ValueError("trailing bytes")
            return row
        if op == 2:
            row["name"] = r.string()
        elif op == 12:
            row["size"] = r.number()
        elif op in (13, 14, 17):
            row["idle" if op == 13 else "walk"] = r.number(2)
            if op == 17:
                r.take(6)
        elif op in (15, 16, 18, 74, 75, 76, 77, 78, 79, 103, 114, 116, 124, 126, 146):
            r.take(2)
        elif 30 <= op <= 34:
            r.string()
        elif op == 40:
            row["recolor"] = [(r.number(2), r.number(2)) for _ in range(r.number())]
        elif op in (41, 62):
            r.take(4 * r.number())
        elif op == 61:
            row["models"] = [r.number(4) for _ in range(r.number())]
        elif op == 95:
            row["combat"] = r.number(2)
        elif op in (97, 98):
            row["scale"][op - 97] = r.number(2)
        elif op == 100:
            row["ambient"] = r.number(signed=True)
        elif op == 101:
            row["contrast"] = 5 * r.number(signed=True)
        elif op == 102:
            for _ in range(r.number().bit_count()):
                r.take(3 if r.number() & 128 else 1)
                if r.number() & 128:
                    r.take(1)
        elif op in (106, 118):
            r.take(4)
            ids = [r.number(2)] if op == 118 else []
            ids.extend(r.number(2) for _ in range(r.number() + 1))
            row.update(transforms=True, variants=[i for i in ids if i != 65535])
        elif op == 107:
            row["interactable"] = False
        elif op == 122:
            row["follower"] = True
        elif op in (115, 117):
            r.take(8)
        elif op == 148:
            r.take(4)
        elif op in (149, 151):
            r.take(1)
        elif op == 150:
            r.take(6)
        elif op == 152:
            r.take(6)
            r.take(2 * r.number())
        elif op == 249:
            for _ in range(r.number()):
                kind = r.number()
                r.take(3)
                if kind == 1:
                    r.string()
                else:
                    r.take(8 if kind == 2 else 4)
        elif op in (251, 252, 253):
            r.take({251: 2, 252: 13, 253: 15}[op])
            r.string()
        elif op not in (93, 99, 109, 111, 123, 130, 145, 147):
            raise ValueError(f"unknown opcode {op}")


@lru_cache(maxsize=1)
def _codec():
    # Always use the packaged reader, independent of working directory or local cache contents.
    path = Path(__file__).resolve().parents[2] / "builds" / "research-animation" / "animlib.py"
    if not path.is_file():
        raise FileNotFoundError("Reinstall the Forge bundle including research-animation/animlib.py")
    spec = importlib.util.spec_from_file_location("_forge_tables", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def read_catalog(cache):
    codec = _codec()
    config, _ = _group(cache, 255, 2)
    info = codec.parse_reference(config)["groups"][9]
    raw, crc = _group(cache, 2, 9)
    if crc != info["crc"]:
        raise ValueError("NPC container does not match the local reference table")
    ids = info["files"]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Invalid definition directory")
    files = codec.split_files(raw, len(ids))
    index, _ = _group(cache, 255, 7)
    models = codec.parse_reference(index)["groups"]
    rows, errors = {}, {}
    for i, data in zip(ids, files, strict=True):
        try:
            rows[i] = dict(decode_npc(data), id=i, digest=_sha(data))
        except (IndexError, ValueError) as exc:
            errors[i] = str(exc)
    summary = dict(total=len(ids), decoded=len(rows), unsupported=len(errors),
                   error_examples=list(errors.items())[:8], npc_sha256=_sha(raw),
                   model_table_sha256=_sha(index), config_sha256=_sha(config))
    return rows, models, summary


def _clean(name):
    return " ".join(re.findall(r"\w+", name.casefold()))


def lineage(rows, models, known_relatives=(), *, conservative=True):
    """Conservative transitive components over all rows, including unrendered switches."""
    parent = {i: i for i in rows}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def join(a, b):
        x, y = find(a), find(b)
        parent[max(x, y)] = min(x, y)

    seen = {}
    for i, row in rows.items():
        tokens = []
        name = _clean(row["name"])
        if name and name != "null":
            tokens.append(("name", name))
        if conservative and row["idle"] not in (-1, 65535) and row["walk"] not in (-1, 65535):
            tokens.append(("motion", row["idle"], row["walk"]))
        mids = sorted(m for m in row["models"] if m != 0xffffffff)
        if mids:
            if conservative:
                tokens.extend(("model", m) for m in mids)
                tokens.extend(("crc", models[m]["crc"]) for m in mids if m in models)
            else:
                tokens.append(("assembly", tuple(mids)))
                if all(m in models for m in mids):
                    tokens.append(("bytes", tuple(sorted(models[m]["crc"] for m in mids))))
        for token in tokens:
            join(i, seen.setdefault(token, i))
        for b in row["variants"]:
            if b in rows:
                join(i, b)
    for group in known_relatives:
        if not isinstance(group, list) or len(group) < 2:
            raise ValueError("A lineage override needs two or more NPC IDs")
        for i in group:
            if type(i) is not int or i not in rows:
                raise ValueError("Unknown relative")
            join(i, group[0])
    return {i: find(i) for i in rows}


def _part(cache, models, mid):
    from .osrs_codec import decode_model
    if mid not in models or len(models[mid]["files"]) != 1:
        raise ValueError(f"Unavailable model {mid}")
    raw, crc = _group(cache, 7, mid)
    if crc != models[mid]["crc"]:
        raise ValueError(f"Model CRC mismatch {mid}")
    mesh = decode_model(raw)
    return mesh, _sha(raw)


def describe(row, load):
    """Definition-adjusted rest geometry. Keep the real palette, exclude transparent faces."""
    import numpy as np
    points, palette, hashes = [], set(), []
    tris = smooth = textured = 0
    for mid in row["models"]:
        model, digest = load(mid)
        hashes.append(digest)
        points.extend(model["vertices"])
        for i, color in enumerate(model["colors"]):
            if model["alphas"] and model["alphas"][i] == 255:
                continue
            tris += 1
            smooth += not model["render_types"] or model["render_types"][i] == 0
            if model["face_textures"] and model["face_textures"][i] >= 0:
                textured += 1
                continue
            for src, dst in row["recolor"]:
                if color == src:
                    color = dst
            palette.add(color)
    if not points or not tris:
        raise ValueError("Empty rest assembly")
    xz, y = row["scale"]
    p = np.trunc(np.asarray(points) * [xz, y, xz] / 128).astype(int)
    spans = np.ptp(p, axis=0).tolist()
    if min(spans) <= 0:
        raise ValueError("No measurable body volume")
    points = np.unique(np.asarray(points, dtype=np.int32), axis=0)
    stamp = _sha((points - points.min(axis=0)).astype(">i4").tobytes())
    return dict(model_sha256=hashes, point_stamp=stamp, rest_width_height_depth=spans,
                rest_colours=len(palette), textured_faces=textured, faces=tris,
                smooth_fraction=round(smooth / tris, 4))


def shortlist(rows, models, *, terms, anchors, exclude, relatives, size_tiles, limit):
    if type(limit) is not int or not 1 <= limit <= 8 or type(size_tiles) is not int or not 1 <= size_tiles <= 16:
        raise ValueError("Choose 1 to 8 peers and a 1 to 16 tile footprint")
    if not all(isinstance(x, list) for x in (terms, anchors, exclude, relatives)):
        raise ValueError("Use arrays for names, anchors, excluded NPCs and relative groups")
    if any(not isinstance(t, str) or not _clean(t) for t in terms):
        raise ValueError("Names must contain searchable words")
    if not terms and not anchors:
        raise ValueError("Supply at least one known NPC ID or name fragment")
    if any(type(i) is not int or i not in rows for i in anchors + exclude):
        raise ValueError("Unknown NPC or excluded ID. Verify the revision and catalogue coverage")
    # Equipment and motion sharing can connect huge parts of a cache. Apply the
    # conservative union to exclusions, but keep different looks browsable.
    groups_strict = lineage(rows, models, relatives)
    families = lineage(rows, models, relatives, conservative=False)
    blocked = {groups_strict[i] for i in exclude}
    if blocked.intersection(groups_strict[i] for i in anchors):
        raise ValueError("Anchor is related to an excluded family")
    groups = defaultdict(list)
    keys = [_clean(t) for t in terms]
    for i, row in rows.items():
        if groups_strict[i] in blocked or not row["models"] or row["transforms"] or row["follower"]:
            continue
        if not 1 <= row["size"] <= 16 or any(m not in models for m in row["models"]):
            continue
        name = _clean(row["name"])
        if i not in anchors and (name == "null" or row["combat"] <= 0 or
                                 not any(f" {k} " in f" {name} " for k in keys)):
            continue
        # Name relevance first. Do not equate combat level, recency or polygon count with quality.
        order = (anchors.index(i) if i in anchors else len(anchors),
                 abs(size_tiles - row["size"]), name not in keys, i)
        groups[families[i]].append((order, i))
    missing = set(anchors) - {i for candidates in groups.values() for _, i in candidates}
    if missing:
        raise ValueError(f"Anchors need an available, explicit, non-transforming body: {sorted(missing)}")
    choices = sorted((min(group)[0], family, min(group)[1]) for family, group in groups.items())
    members = defaultdict(list)
    for i, family in families.items():
        members[family].append(i)
    selected = [(dict(rows[i], exclusion_group=groups_strict[i]), members[family])
                for _, family, i in choices[:limit]]
    return selected, dict(available_looks=len(groups), excluded_members=sum(
        k in blocked for k in groups_strict.values()), distinct_looks=len(members),
        exclusion_groups=len(set(groups_strict.values())), matched_rows=sum(map(len, groups.values())))
