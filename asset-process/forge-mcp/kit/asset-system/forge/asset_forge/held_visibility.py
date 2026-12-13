"""Counterfactual native views for the wearer and a named prop detail."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from .held_study import _actor_image, _sha

INK = ((69,220,255), (255,112,156), (255,221,72))

POSES = ("stand", "walk", "run", "cast")


def requested(cfg):
    if "motion_checks" not in cfg:
        return []
    checks = cfg["motion_checks"]
    if not isinstance(checks, list) or not 1 <= len(checks) <= 8:
        raise ValueError("Supply one to eight motion checks")
    seen = set()
    for row in checks:
        if (not isinstance(row, dict) or set(row) != {"pose", "frame", "yaw"}
                or row["pose"] not in POSES or type(row["frame"]) is not int or row["frame"] < 0
                or type(row["yaw"]) is not int or not 0 <= row["yaw"] < 2048):
            raise ValueError("Use a stance pose, a non-negative frame and a yaw from 0 to 2047")
        key = row["pose"], row["frame"], row["yaw"] % 1024
        if key in seen:
            raise ValueError("The opposite angle is already included")
        seen.add(key)
    return checks


def coverage(solo, detail, whole):
    """The two repaints identify visible surfaces. The solo view identifies the wearer."""
    actor = np.any(np.asarray(solo.convert("RGB")) != (76, 82, 87), axis=2)
    part = np.asarray(detail, dtype=bool)
    item = np.asarray(whole, dtype=bool)
    if actor.shape != item.shape or part.shape != item.shape or not actor.any():
        raise ValueError("Need matched masks and a visible wearer")
    if (part & ~item).any():
        raise ValueError("Detail paint changed pixels outside the complete prop mask")
    covered = actor & item
    proof = np.zeros((*actor.shape, 3), dtype=np.uint8)
    proof[actor] = (122, 129, 140)
    proof[covered] = (255, 174, 57)
    return dict(wearer_pixels=int(actor.sum()), covered_pixels=int(covered.sum()),
                item_pixels=int(item.sum()), detail_on_wearer=int((part & actor).sum()),
                solo_sha256=sha256(solo.convert("RGB").tobytes()).hexdigest()), Image.fromarray(proof)


def cue_image(masks, item):
    whole = np.asarray(item, bool)
    canvas = np.zeros((*whole.shape, 3), dtype=np.uint8)
    for i, mask in enumerate(masks):
        selected = np.asarray(mask, bool)
        if selected.shape != whole.shape or (selected & ~whole).any() or canvas[selected].any():
            raise ValueError("Require independent visible cue masks on the same prop")
        canvas[selected] = INK[i]
    return Image.fromarray(canvas)


def capture(root, tag, tmp, lab, cache, pose, cfg, stems, mesh, fit, ground):
    from .held_focus import _markers, _measure
    checks = requested(cfg)
    sequences = dict(zip(POSES, pose["seqs"], strict=True))
    sizes = {}
    for row in checks:
        seq = sequences[row["pose"]]
        if seq not in sizes:
            proc = subprocess.run([str(lab), str(cache), "info", str(seq)], capture_output=True,
                                  check=True, timeout=90)
            m = re.search(rb"\bframes=(\d+)", proc.stdout + proc.stderr)
            if not m or not 0 < int(m[1]) <= 400:
                raise ValueError("Could not confirm native sequence length")
            sizes[seq] = int(m[1])
        if row["frame"] >= sizes[seq]:
            raise ValueError(f"Frame outside sequence {seq} of length {sizes[seq]}")
    folder = tmp / "whole"
    folder.mkdir()
    all_stems = [*stems, *_markers(folder, mesh, fit, ground, None)]
    companions = cfg.get("companions", [])
    for i, name in enumerate(companions):
        child = tmp / f"attached{i}"
        child.mkdir()
        all_stems.extend(_markers(child, mesh, fit, ground, name))
    rows = []
    pitch = cfg.get("pitch", 105)
    sheets = []
    for index, check in enumerate(checks):
        label, frame = check["pose"], check["frame"]
        seq = sequences[label]
        sheet = Image.new("RGB", (750, 4 * 294 + 25), "#182129")
        draw = ImageDraw.Draw(sheet)
        draw.text((8, 5), "Native pixels                         Named detail                         Wearer, orange = covered", fill="white")
        if companions:
            sheet = Image.new("RGB", (750, 4 * 294 + 25), "#182129")
            draw = ImageDraw.Draw(sheet)
            draw.text((8, 5), "Native pixels", fill="white")
            for col, name in enumerate([cfg["part"], *companions]):
                draw.text((250 + col*84, 5), name[:12], fill=INK[col])
            draw.text((505, 5), "Wearer, orange = covered", fill="white")
        for g, form in enumerate(("male", "female")):
            entries = [f"model:{stem.resolve()}-{form}.bin@weapon" for stem in all_stems] + ["none"]
            for offset in (0, 1024):
                yaw = (check["yaw"] + offset) % 2048
                if companions:
                    from .held_row import actor_row
                    shots = actor_row(lab, cache, tmp / "row.bmp", entries, g, seq, frame, yaw, pitch)
                else:
                    shots = [_actor_image(lab, cache, tmp / f"w{j}.bmp", entry, g, seq, frame,
                                          yaw, 250, 264, 520, 142, pitch=pitch)
                             for j, entry in enumerate(entries)]
                original, a, b, c, d, *extra, solo = (im for im, _ in shots)
                data, detail = _measure(original, a, b)
                _, item = _measure(original, c, d)
                wearer, overlap = coverage(solo, detail, item)
                if companions:
                    masks = [detail]
                    counts = {}
                    for j, name in enumerate(companions):
                        observation, mask = _measure(original, *extra[j*2:j*2+2])
                        counts[name] = observation["pixels"]
                        masks.append(mask)
                    detail = cue_image(masks, item)
                    data["companions"] = counts
                edge = any(touch for _, touch in shots)
                y = 25 + (len(rows) % 4)*294
                title = (f"{form}   {label} {frame}   yaw {yaw}    {data['pixels']} detail pixels"
                         f"    {wearer['covered_pixels']} / {wearer['wearer_pixels']} wearer pixels covered")
                draw.text((8, y+4), title + ("    EDGE" if edge else ""), fill="white")
                for col, im in enumerate((original, detail.convert("RGB"), overlap)):
                    sheet.paste(im, (col*250, y+24))
                rows.append(dict(fit=form, pose=label, sequence=seq, frame=frame, yaw=yaw,
                                 edge=edge, **data, **wearer))
        out = Path(root) / f"{tag}-motion-{index}.png"
        sheet.save(out)
        sheets.append(dict(file=out.name, sha256=_sha(out)))
    return dict(views=rows, sheets=sheets, lab_sha256=_sha(lab),
                **({"companions": companions} if companions else {}),
                scope="Exact sampled rigid poses. Named pixels and overlap with the unadorned wearer. "
                      "Includes intended hand contact. Inspect face and motif by eye. No live or semantic verdict.")


def compare(old, new):
    def index(study):
        if (not isinstance(study, dict) or not isinstance(study.get("views"), list)
                or re.fullmatch(r"[a-f0-9]{64}", str(study.get("lab_sha256"))) is None):
            raise ValueError("Missing verified renderer identity or motion views")
        views = study["views"]
        result = {}
        if not 4 <= len(views) <= 32:
            raise ValueError("Missing motion observations")
        cues = study.get("companions", [])
        if (not isinstance(cues, list) or len(cues)>2 or not all(isinstance(n,str) and n for n in cues)
                or len(set(cues)) != len(cues)):
            raise ValueError("Invalid motion companions")
        for row in views:
            if (not isinstance(row, dict) or row.get("pose") not in POSES
                    or row.get("fit") not in ("male", "female")
                    or re.fullmatch(r"[a-f0-9]{64}", str(row.get("solo_sha256"))) is None
                    or any(type(row.get(k)) is not int or row[k] < 0 for k in ("sequence", "frame", "yaw"))
                    or row["yaw"] >= 2048):
                raise ValueError("Invalid pose, camera or solo image")
            key = tuple(row[k] for k in ("pose","sequence","frame","yaw","fit"))
            if key in result or type(row.get("edge")) is not bool:
                raise ValueError("Invalid motion view")
            if any(type(row.get(k)) is not int or not 0 <= row[k] <= 250 * 264
                   for k in ("pixels", "covered_pixels", "wearer_pixels", "item_pixels", "detail_on_wearer")):
                raise ValueError("Invalid pixel count")
            if (not row["wearer_pixels"] or row["pixels"] > row["item_pixels"]
                    or row["covered_pixels"] > min(row["wearer_pixels"], row["item_pixels"])
                    or row["detail_on_wearer"] > min(row["pixels"], row["covered_pixels"])):
                raise ValueError("Inconsistent coverage")
            named = row.get("companions", {})
            if (not isinstance(named, dict) or named.keys() != set(cues)
                    or any(type(n) is not int or n<0 for n in named.values())
                    or sum(named.values()) + row["pixels"] > row["item_pixels"]):
                raise ValueError("Inconsistent companion masks")
            result[key] = row
        for name,seq,frame,yaw,fit in result:
            for f in ("male", "female"):
                for y in (yaw,(yaw+1024)%2048):
                    if (name,seq,frame,y,f) not in result:
                        raise ValueError("Both fits and opposite yaws are required")
        return result

    if old is None and new is None:
        return None
    if not isinstance(old, dict) or not isinstance(new, dict) or old.get("lab_sha256") != new.get("lab_sha256"):
        raise ValueError("Match motion samples and renderer builds")
    left, right = index(old), index(new)
    if old.get("companions", []) != new.get("companions", []):
        raise ValueError("Use matching motion companions in the same order")
    if left.keys() != right.keys():
        raise ValueError("Use the same motion cameras and frames")
    differences = []
    for key, a in left.items():
        b = right[key]
        if any(a[f] != b[f] for f in ("solo_sha256","wearer_pixels")):
            raise ValueError("Different unadorned actor renders")
        row = {k:b[k] for k in ("fit","pose","frame","sequence","yaw")}
        detail, hidden = b["pixels"]-a["pixels"], b["covered_pixels"]-a["covered_pixels"]
        flags = []
        if a["edge"] or b["edge"]:
            flags.append("clipped")
        else:
            if not b["pixels"]:
                flags.append("lost" if a["pixels"] else "still_hidden")
            elif detail < 0:
                flags.append("fewer_detail_pixels")
            if hidden > 0:
                flags.append("more_wearer_covered")
        if old.get("companions"):
            row["companions"] = {n:[a["companions"][n], b["companions"][n]] for n in old["companions"]}
            if "clipped" not in flags:
                for n,(before,after) in row["companions"].items():
                    if not after:
                        flags.append(("lost " if before else "still hidden ") + n)
                    elif after < before:
                        flags.append("fewer pixels " + n)
        differences.append(dict(row, flags=flags, detail=[a["pixels"],b["pixels"]],
                                covered=[a["covered_pixels"],b["covered_pixels"]]))
    return differences
