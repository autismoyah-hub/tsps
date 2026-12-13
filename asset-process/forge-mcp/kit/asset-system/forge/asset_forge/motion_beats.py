"""Native action studies with the same critical exposures in opposite views."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from .motion_output import publish
import json
import tempfile

from PIL import Image

from .motion_reel import _load, _sha


def beat_offsets(values, cycles):
    if (not isinstance(values, list) or not 1 <= len(values) <= 64
            or any(type(t) is not int or not 0 <= t <= cycles - 2 for t in values)
            or len(set(values)) != len(values)):
        raise ValueError("Give 1..64 distinct draw offsets from zero through cycles minus two")
    return sorted(values)


def locate(sample, cycles):
    """A dense Forge audit starts at key zero. The arena advances before drawing."""
    if (type(sample) is not int or type(cycles) is not int
            or not 2 <= cycles <= 400 or not 0 <= sample <= 2 * cycles):
        raise ValueError("Expected a dense 10 ms audit sample")
    offsets = sorted({k - 1 for k in (sample // 2, (sample + 1) // 2) if 1 <= k < cycles})
    status = "exact" if sample % 2 == 0 and offsets else "bracket" if len(offsets) == 2 else "unavailable"
    return dict(sample=sample, ms=10 * sample,
                offsets=[] if status == "unavailable" else offsets, status=status)


def select(grid, keep):
    """Preserve order and both ends. Minimize moved cells, then total time shift."""
    candidates = sorted(set(grid) | set(keep))
    required = set(keep) | {grid[0], grid[-1]}
    if len(required) > len(grid) or min(required) < grid[0] or max(required) > grid[-1]:
        raise ValueError("The requested beats cannot fit between the protected ends")

    @lru_cache(None)
    def solve(i, j):
        if i == len(candidates):
            return (0, 0, ()) if j == len(grid) else None
        options = []
        t = candidates[i]
        if t not in required:
            options.append(solve(i + 1, j))
        if j < len(grid):
            rest = solve(i + 1, j + 1)
            if rest is not None:
                options.append((rest[0] + (t != grid[j]), rest[1] + abs(t - grid[j]), (t,) + rest[2]))
        return min((x for x in options if x is not None), default=None)

    return list(solve(0, 0)[2])


def plan_exposures(track, vertices, cycles, keep, max_gap_ms=None):
    """Fit nine draws to decoded landmarks. A linear path is a sampling diagnostic."""
    import numpy as np

    if max_gap_ms is not None and (type(max_gap_ms) is not int or max_gap_ms < 20 or max_gap_ms % 20):
        raise ValueError("Use a positive multiple of 20 ms for the maximum gap")
    pins = beat_offsets(keep, cycles)
    n = cycles - 1
    if n < 9 or len({0, n-1, *pins}) > 9:
        raise ValueError("Fit the requested moments and both ends in nine distinct draws")
    if (not isinstance(vertices, dict) or set(vertices) != set(track) or not 1 <= len(track) <= 128
            or any(type(i) is not int or i < 0 for i in vertices.values())
            or len(set(vertices.values())) != len(vertices)):
        raise ValueError("Use distinct named native vertices with one trace per vertex")
    # The first visible key is sample two. Exclude any closing loop extension.
    x = np.stack([track[k][2:2*cycles-1] for k in sorted(track)], axis=1).astype(float)
    if x.shape != (2*n-1,len(track),3) or not np.isfinite(x).all() or np.max(np.abs(x)) > 1e9:
        raise ValueError("Use finite dense native positions over the drawable range")
    x = x.reshape(len(x), -1)
    cost = np.full((n,n), np.inf)
    # For each potential left endpoint, sum |delta(t) - t*slope|^2
    # for every possible right endpoint using three cumulative sums.
    for i in range(n-1):
        delta = x[2*i+1:] - x[2*i]
        t = np.arange(1, len(delta)+1, dtype=float)
        slope = delta[1::2] / t[1::2,None]
        energy = np.cumsum(np.einsum("ij,ij->i",delta,delta))[1::2]
        cross = np.cumsum(t[:,None]*delta,axis=0)[1::2]
        value = (energy - 2*np.einsum("ij,ij->i",slope,cross)
                 + np.cumsum(t*t)[1::2]*np.einsum("ij,ij->i",slope,slope))
        cost[i,i+1:] = np.maximum(0, value)
    grid = [round((n-1)*i/8) for i in range(9)]
    nearest = select(grid,pins)
    # A path crossing a required exposure must land on it.
    states = {0: (0.,0,(0,))}
    for k in range(1,9):
        following = {}
        for i,(err,shift,path) in states.items():
            stop = min(n-9+k, next((p for p in pins if p>i),n-1))
            if max_gap_ms is not None:
                stop = min(stop, i + max_gap_ms//20)
            for j in range(i+1,stop+1):
                candidate = (err+float(cost[i,j]), shift+abs(j-grid[k]), path+(j,))
                if j not in following or candidate < following[j]:
                    following[j] = candidate
        states = following
    if n-1 not in states:
        raise ValueError("The required draws cannot fit in nine panels at this maximum gap")
    selected = list(states[n-1][2])

    def describe(seq):
        pairs = list(zip(seq,seq[1:]))
        rms = (sum(float(cost[i,j]) for i,j in pairs)/(len(x)*len(track)))**.5
        return dict(offsets=seq,rms=rms,max_gap_ms=20*max(j-i for i,j in pairs))

    return dict(uniform=describe(grid), minimal_change=describe(nearest),
                fitted=describe(selected), keep=selected, required=pins, gap_limit_ms=max_gap_ms,
                scope="RMS XYZ error in model units at 10 ms over distinct named vertices. "
                      "Linear interpolation measures omitted movement. Inspect visibility and full playback separately.")


def _camera(folder):
    study = _load(folder)
    raw = (Path(folder) / "study.json").read_bytes()
    if _sha(raw) != study["sha256"]:
        raise ValueError("Study changed during review")
    manifest = json.loads(raw)
    scene = manifest["scene"]
    draws = sorted(manifest["frames"], key=int)
    if [s for s in scene if s.startswith("render ")] != ["render " + ",".join(draws) + " frame"]:
        raise ValueError("The render schedule does not match the declared exposures")
    npcs = [line.split() for line in scene if line.startswith("npc ")]
    yaw = study["yaw"]
    if (type(yaw) is not int or not 0 <= yaw < 2048 or len(npcs) != 1 or len(npcs[0]) < 6
            or npcs[0][4] != str(yaw)):
        raise ValueError("Use a native single-actor study with its original yaw")
    clock = [f"seq={study['clips'][r][0]}@{t}" for r, t in study["starts"].items()]
    if npcs[0][5:] != clock:
        raise ValueError("The actor schedule does not match the study clock")
    study["actor"] = npcs[0][1:4]
    return study


def _write_grid(study, panels, path):
    w, h = study["size"]
    board = Image.new("RGB", (3*w, 3*h))
    rows = []
    for i, (role, t) in enumerate(panels):
        file, digest = study["entries"][role][t]
        raw = file.read_bytes()
        if _sha(raw) != digest:
            raise ValueError("Study frame hash changed")
        with Image.open(BytesIO(raw)) as im:
            if im.format != "PNG" or im.mode != "RGB" or im.size != (w, h) or im.n_frames != 1:
                raise ValueError("Use original RGB arena captures")
            board.paste(im, (i % 3 * w, i // 3 * h))
            rows.append(dict(role=role, offset=t, scene_tick=study["starts"][role]+t,
                             source_sha256=digest, rgb_sha256=_sha(im.tobytes())))
    board.save(path)
    with Image.open(path) as check:
        for i, row in enumerate(rows):
            x, y = i % 3 * w, i // 3 * h
            if _sha(check.crop((x, y, x+w, y+h)).tobytes()) != row["rgb_sha256"]:
                raise ValueError("Decoded panel differs from source")
    return dict(file=path.name, sha256=_sha(path.read_bytes()), panels=rows)


def review_beats(study, opposite, role, keep, out_dir, panels=None):
    """Freeze the reference sheet and move the fewest possible cells in each view."""
    views = [_camera(study), _camera(opposite)]
    a, b = views
    if (abs(a["yaw"] - b["yaw"]) != 1024 or any(a[k] != b[k] for k in
            ("context", "size", "actor", "clips", "starts"))):
        raise ValueError("Use the opposite yaw and the same actor, clip schedule, player and camera")
    if role not in a["clips"]:
        raise ValueError("Select a captured role")
    cycles = a["clips"][role][1]
    anchors = beat_offsets(keep, cycles)
    if panels is None:
        panels = [[role, round((cycles-2)*i/8)] for i in range(9)]
    if (not isinstance(panels, list) or len(panels) != 9 or any(
            not isinstance(p, list) or len(p) != 2 or not isinstance(p[0], str)
            or p[0] not in a["clips"] or type(p[1]) is not int
            or not 0 <= p[1] <= a["clips"][p[0]][1]-2 for p in panels)):
        raise ValueError("Supply nine [role, draw offset] panels")
    indices = [i for i, p in enumerate(panels) if p[0] == role]
    grid = [panels[i][1] for i in indices]
    if (len(grid) < 3 or indices != list(range(indices[0], indices[-1]+1))
            or sorted(set(grid)) != grid):
        raise ValueError("Give at least three distinct consecutive panels in time order for the action")
    if any(r == s and t >= u for (r, t), (s, u) in zip(panels, panels[1:])):
        raise ValueError("Keep each contiguous group of context panels in time order")
    selected = select(grid, anchors)
    proposal = list(panels)
    for index, t in zip(indices, selected):
        proposal[index] = [role, t]
    needs = {}
    for r, t in panels + proposal:
        if any(t not in s["entries"][r] for s in views):
            needs.setdefault(r, set()).add(t)
    if needs:
        # A second render may use a different stride. Carry every panel forward.
        required = {}
        for r, t in panels + proposal:
            required.setdefault(r, set()).add(t)
        return dict(ok=False, missing={r: sorted(ts) for r, ts in needs.items()},
                    beats={r: sorted(ts) for r, ts in required.items()},
                    next="Re-render both studies with these extra beats in the same schedule. Keep prior samples.")
    moved = [i+1 for i in indices if panels[i] != proposal[i]]
    changes = [dict(panel=i, before=panels[i-1][1], after=proposal[i-1][1],
                    shift_ms=20*(proposal[i-1][1]-panels[i-1][1])) for i in moved]
    gaps = {key: [20*(v-u) for u,v in zip(ts, ts[1:])]
            for key,ts in (("original", grid), ("focused", selected))}
    out = Path(out_dir)
    if out.exists():
        raise FileExistsError("Use a fresh review directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    report = dict(role=role, keep=anchors, moved=moved, original=grid, focused=selected,
                  changes=changes, gaps_ms=gaps, omitted_draws=cycles-1-len(grid), views=[],
                  scope="Source pixels at selected draws. No retiming or motion interpolation. "
                        "Context panels may be assembled. Matching scene declarations cannot prove cache identity.")
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        root = Path(temp) / "sheets"
        root.mkdir()
        for j, view in enumerate(views):
            base = _write_grid(view, panels, root/f"{j}-base.png")
            edit = _write_grid(view, proposal, root/f"{j}-beats.png")
            visible = [i for i in moved if base["panels"][i-1]["rgb_sha256"] != edit["panels"][i-1]["rgb_sha256"]]
            report["views"].append(dict(yaw=view["yaw"], study_sha256=view["sha256"],
                                        base=base, beats=edit, changed_pixels_in_panels=visible))
        (root/"review.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        publish(root, out)
    return dict(ok=True, moved=moved, focused=selected, changes=changes,
                max_gap_ms={k:max(row) for k,row in gaps.items()}, report=str(out/"review.json"),
                sheets=[str(out/v[key]["file"]) for v in report["views"] for key in ("base","beats")],
                next="Inspect both original views and both alternatives at 1x. Check full-speed playback separately.")
