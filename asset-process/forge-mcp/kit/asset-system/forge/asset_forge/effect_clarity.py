"""Matched native rerenders. A pixel difference is a review cue, never a verdict."""
import json

import numpy as np
from PIL import Image


def _rgb(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"), dtype=np.int16)


def _change(a, b):
    return np.max(np.abs(a - b), axis=2) > 12


def _zones(mask):
    y, x = np.nonzero(mask)
    if not len(y):
        return {}, None
    box = [int(x.min()), int(y.min()), int(x.max()), int(y.max())]
    top = np.arange(mask.shape[0])[:, None] < y.min() + .44 * (y.max() - y.min())
    band = np.zeros_like(mask)
    # Exact six-pixel Euclidean neighbourhood without a SciPy dependency.
    h, w = mask.shape
    for dy in range(-6, 7):
        for dx in range(-6, 7):
            if dx*dx + dy*dy <= 36:
                band[np.clip(y+dy, 0, h-1), np.clip(x+dx, 0, w-1)] = True
    return {"upper_gap": band & ~mask & top, "upper": mask & top,
            "lower": mask & ~top, "body": mask}, box


def _measure(folder, tick, roles):
    file = f"f{tick:03d}.png"
    full = _rgb(folder/file)
    clean = _rgb(folder/"clean"/file)
    zones, box = _zones(_change(clean, _rgb(folder/"empty"/file)))
    changed = _change(full, clean)
    h, w = changed.shape
    result = dict(cycle=tick, player_box=box, changed_px=int(changed.sum()),
                  player_at_edge=bool(box and (min(box[:2]) == 0 or
                                      box[2] == w-1 or box[3] == h-1)),
                  areas={}, omissions={})
    for name, mask in zones.items():
        size, count = int(mask.sum()), int((mask & changed).sum())
        result["areas"][name] = dict(pixels=size, changed=count,
                                     percent=round(100*count/size, 2) if size else None)
    for role in roles:
        without = _rgb(folder/("without_"+role)/file)
        restored = changed & ~_change(without, clean)
        result["omissions"][role] = dict(
            delta_px=int(_change(full, without).sum()),
            restored_px={name: int((mask & restored).sum()) for name, mask in zones.items()})
    return result


def analyze_clarity(folder, req, roles, controls):
    rows = [_measure(folder, tick, roles) for tick in req["ticks"]]
    peaks, stages = {}, {}
    for role in roles:
        visible = [r for r in rows if r["omissions"][role]["delta_px"]]
        peak = max(visible, key=lambda r: r["omissions"][role]["delta_px"], default=None)
        start = req["events"][role]["start"]
        stages[role] = dict(start=start, first_delta=visible[0]["cycle"] if visible else None,
                            last_delta=visible[-1]["cycle"] if visible else None,
                            peak_cycle=peak["cycle"] if peak else None,
                            peak_px=peak["omissions"][role]["delta_px"] if peak else 0,
                            through_last_sample=bool(visible and visible[-1] is rows[-1]))
    for zone in ("upper_gap", "upper", "lower", "body"):
        valid = [r for r in rows if r["areas"].get(zone, {}).get("pixels")]
        if not valid:
            continue
        worst = max(valid, key=lambda r: r["areas"][zone]["percent"])
        counts = {k: v["restored_px"][zone] for k,v in worst["omissions"].items()}
        leaders = [k for k,v in counts.items() if v and v == max(counts.values())]
        peaks[zone] = dict(cycle=worst["cycle"], percent=worst["areas"][zone]["percent"],
                           restored_px=counts, most_restored_by_omitting=leaders)
    cues = []
    for zone, change in (("upper_gap", "stagger high tips or shorten the upper hold"),
                         ("upper", "open the centre or fade the near arc earlier"),
                         ("lower", "narrow the base or delay the spreading edge")):
        peak = peaks.get(zone)
        if not peak or not peak["percent"]:
            continue
        names = ", ".join(peak["most_restored_by_omitting"])
        action = f"test {names} alone, then {change}" if names else "inspect combined layers and omit other roles"
        cues.append(f"Cycle {peak['cycle']}, {zone} {peak['percent']}% changed. {action}.")
    if any(not r["player_box"] or r["player_at_edge"] for r in rows):
        cues.append("Player missing or clipped in at least one sample. Widen the view and repeat.")
    for role, stage in stages.items():
        if not stage["peak_px"]:
            cues.append(f"No {role} difference sampled. Isolate it and sample densely near {stage['start']} before editing.")
        elif role == "residue" and stage["through_last_sample"]:
            cues.append("Extend sampling beyond residue before inferring clearance.")
    summary = dict(camera=req["camera"], tile=req["tile"], peaks=peaks, stages=stages, inspect=cues,
                   limits="Stationary. RGB delta >12, upper 44%, 6px gap. Sampled changes include "
                          "transparency and sorting. Omission counts can overlap. Review at speed and another yaw.")
    data = dict(summary=summary, samples=rows, controls=controls)
    (folder/"clarity.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    return summary
