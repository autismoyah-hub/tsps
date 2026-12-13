"""Bind mutually exclusive hinged scenery definitions to the exact native study."""
import json
from pathlib import Path

from PIL import Image

from .object_study import CAMERAS, STANDARD, _integer, _sha256_file


STATES = ("closed", "open")


def bind_pair(models, pair, tiles, ambient, contrast):
    if not isinstance(pair, dict) or set(pair) != {"loc_ids", "study", *STATES}:
        raise ValueError("Supply loc_ids, study and the closed and open camera keys")
    ids = pair["loc_ids"]
    if (not isinstance(ids, list) or len(ids) != 2 or
            _integer(ids[0], 50000, 65534) == _integer(ids[1], 50000, 65534)):
        raise ValueError("Reserve two distinct local scenery IDs")
    paths = [Path(p) for p in models]
    if [p.name for p in paths] != ["closed.bin", "open.bin"] or paths[0].parent != paths[1].parent:
        raise ValueError("Supply closed.bin then open.bin from the same hinged build")
    build = paths[0].parent / "build.json"
    report = json.loads(build.read_bytes())
    path = Path(pair["study"])
    data = json.loads(path.read_bytes())
    if (report.get("ok") is not True or report["profile"]["scale"]["tiles"] != list(tiles)
            or data.get("ok") is not True or data.get("renderer") != "native_rev239_arena_view"
            or data.get("footprint") != list(tiles) or data.get("focal") != 256
            or data.get("show_player") is not True or data.get("focus_height", 80) != 80
            or not set(STANDARD).issubset(data["views"])):
        raise ValueError("Both states need an unclipped four-view play study at their authored footprint")
    digests = [_sha256_file(p) for p in paths]
    if len(set(digests)) != 2:
        raise ValueError("Closed and open models must differ")
    images = {}
    for state, digest in zip(STATES, digests):
        key = pair[state]
        record = data["subjects"][key]
        if ("peer_id" in record or record["model_sha256"] != digest
                or report["models"][state]["sha256"] != digest
                or record["size"] != list(tiles) or record["rotation"] != 0 or record["scale"] != 128
                or record["ambient"] != ambient or record["contrast"] != contrast):
            raise ValueError("Model, size, orientation or lighting differs from the build and study")
        images[state] = {}
        for view in STANDARD:
            frame = data["views"][view]
            shot = frame["frames"][key]
            file = shot["file"]
            if (Path(file).name != file or file != f"{key}-{view}.png"
                    or (frame["yaw"], frame["pitch"]) != CAMERAS[view] or frame["size"] != [512, 334]
                    or shot["touches_edge"] is not False or shot["changed_pixels"] <= 0):
                raise ValueError("Missing, clipped or mislabelled camera")
            source = path.parent / file
            if _sha256_file(source) != shot["sha256"]:
                raise ValueError("Native scenery frame changed")
            with Image.open(source) as im:
                if im.format != "PNG" or im.size != (512, 334):
                    raise ValueError("Unexpected native frame")
                im.load()
            images[state][view] = shot["sha256"]
    if any(images["closed"][v] == images["open"][v] for v in STANDARD):
        raise ValueError("Repeated images across states")
    return dict(model_sha256s=digests, loc_ids=ids, study_sha256=_sha256_file(path),
                build_sha256=_sha256_file(build), frames=images, ambient=ambient,
                contrast_stored=contrast, scope="local_file_consistency_only")


def scenery_rows(name, models, binding, tiles):
    # Live overrides receive the lighting delta directly. The native study
    # reads a stored loc contrast byte and applies a factor of five.
    rows = []
    for loc, model, action in zip(binding["loc_ids"], models, ("Open", "Close")):
        fields = dict(name=name, models=[[model]], types=[10], isInteractive=1,
                      sizeX=tiles[0], sizeY=tiles[1], actions=[action, None, None, None, None],
                      ambient=binding["ambient"], contrast=5*binding["contrast_stored"])
        rows.append(dict(kind="loc", id=loc, baseId=None, fields=fields))
    return rows
