"""Compare sampled client observations to one supplied package. No host access."""
from hashlib import sha256
import json
import math
from pathlib import Path


def _load_schedule(folder, expected):
    root = Path(folder).resolve()
    sums = (root / "SHA256SUMS.txt").read_bytes()
    if sha256(sums).hexdigest() != expected:
        raise ValueError("Wrong mounted package digest")
    files = {}
    for line in sums.decode().splitlines():
        digest, name = line.split("  ", 1)
        path = (root / name).resolve()
        if not path.is_relative_to(root) or name in files:
            raise ValueError("Unsafe or repeated package path")
        files[name] = path.read_bytes()
        if sha256(files[name]).hexdigest() != digest:
            raise ValueError("Changed package member " + name)
    manifest = json.loads(files["tsps-manifest.json"])["motion"]
    model = files["anims/motion.json"]
    samples = files["anims/host-sampled.json"]
    if (sha256(model).hexdigest() != manifest["source_sha256"] or
            sha256(samples).hexdigest() != manifest["sampled_sha256"] or
            manifest["plugin"] not in files):
        raise ValueError("Unbound motion")
    rows = json.loads(samples)
    tracks = {}
    source = json.loads(model)
    for role, clip in source["clips"].items():
        seq = clip["sequence"]
        if type(seq) is not int or seq in tracks:
            raise ValueError("Invalid or repeated sequence")
        lengths = [r["frameLengths"] for r in rows if r["id"] == seq]
        if not lengths or any(x != lengths[0] for x in lengths):
            raise ValueError("Inconsistent frame durations")
        frames = []
        t = 0
        for length in lengths[0]:
            if type(length) is not int or length < 1:
                raise ValueError("Invalid duration")
            frames.append((t, t + length * 20))
            t += length * 20
        if [a // 20 for a, b in frames] != clip["sampled"]["keys"]:
            raise ValueError("Package does not preserve authored keys")
        tracks[seq] = (role, frames)
    end = manifest.get("terminal")
    terminal = _terminal_plan(end, source, rows, tracks) if end is not None else None
    return manifest["npc_id"], tracks, terminal


def schedule(folder, expected):
    """Retain the original two-value API for saved replay scripts."""
    npc, tracks, _ = _load_schedule(folder, expected)
    return npc, tracks


def _terminal_plan(end, source, rows, tracks):
    """Check the padded host stream separately from the scheduled removal tick."""
    from .motion_package import _check_bundle
    clip = source["clips"]["death"]
    seq = clip["sequence"]
    frames = tracks[seq][1]
    cycles = end["client_cycles"]
    vertices = source["rig"]["verts"]
    if (any(type(end[k]) is not int or end[k] < 1 for k in
            ("removal_ticks", "server_tick_cycles", "authored_cycles", "terminal_hold_cycles", "client_cycles"))
            or type(vertices) is not int or not 1 <= vertices <= 24000
            or end["authored_cycles"] != clip["cycles"]
            or cycles != end["authored_cycles"] + end["terminal_hold_cycles"]
            or not frames or frames[-1][0] != (end["authored_cycles"] - 1) * 20):
        raise ValueError("Invalid terminal schedule")
    release = end["removal_ticks"] * end["server_tick_cycles"] * 20
    if not frames[-1][0] < release <= frames[-1][1]:
        raise ValueError("Scheduled removal outside terminal sample")
    stream = [r for r in rows if r["id"] == seq]
    raw = _check_bundle(stream, source["model_id"], vertices, dict(clip, cycles=cycles), False)
    return dict(sequence=seq, release_ms=release, padded_end_ms=cycles * 20,
                final_key=len(frames)-1, settled_key=_settled_key(raw, vertices))


def _settled_key(raw, vertices):
    # Only the consecutive suffix qualifies. Earlier visits can have the same pose.
    width = vertices * 6
    key = len(raw) // width - 1
    last = raw[-width:]
    while key and raw[(key-1)*width:key*width] == last:
        key -= 1
    return key


def _terminal_read(rows, npc, tracks, plan):
    """Bracket entry to an exact pose and loss of the actor on the client clock."""
    seq = plan["sequence"]
    frames = tracks[seq][1]
    result = dict(plan)
    hits = []
    for i, row in enumerate(rows):
        actors = row["alive"]
        if any(a["id"] == npc and a["seq"] == seq for a in actors):
            if len(actors) != 1:
                return dict(result, status="ambiguous_actor")
            idx = actors[0]["frame"]
            if type(idx) is not int or not 0 <= idx < len(frames):
                return dict(result, status="invalid_key")
            hits.append((i, idx))
    if not hits:
        return dict(result, status="unobserved")
    if any(j != i+1 or b < a for (i, a), (j, b) in zip(hits, hits[1:])):
        return dict(result, status="interruption_or_restart")
    last = hits[-1][0]
    if last+1 == len(rows):
        return dict(result, status="capture_ended")
    if rows[last+1]["alive"]:
        return dict(result, status="actor_or_action_changed")
    if any(row["alive"] for row in rows[last+2:]):
        return dict(result, status="return_after_absence")

    def bracket(key):
        planned = plan["release_ms"] - frames[key][0]
        start = next((i for i, index in hits if index >= key), None)
        if start is None:
            return dict(status="not_sampled", planned_ms=planned)
        # An observed earlier key must bound entry. Never treat a recording
        # starting in the held pose as evidence of the full hold duration.
        if start == hits[0][0]:
            return dict(status="no_preceding_key", planned_ms=planned)
        lower = rows[last]["ms"] - rows[start]["ms"]
        upper = rows[last+1]["ms"] - rows[start-1]["ms"]
        if rows[start]["ms"] == rows[start-1]["ms"] or rows[last]["ms"] == rows[last+1]["ms"]:
            return dict(status="unresolved_clock", planned_ms=planned)
        status = "shorter" if upper < planned else "longer" if lower > planned else "compatible"
        return dict(status=status, planned_ms=planned, bounds_ms=[lower, upper],
                    entry_rows=[start-1, start], absence_rows=[last, last+1],
                    minimum_difference_ms=max(0, lower-planned, planned-upper))

    result.update(status="observed_absence", absence_samples=len(rows)-last-1,
                  final_key_hold=bracket(plan["final_key"]),
                  identical_pose_hold=bracket(plan["settled_key"]))
    return result


def compare(rows, npc, tracks, order):
    """Intersect frame-origin windows within uninterrupted monotone spans."""
    runs, gaps, issues = [], [], {}
    prev = start = current = None
    for i, row in enumerate(rows):
        t = row["ms"]
        if type(t) not in (int, float) or not math.isfinite(t) or (prev is not None and t < prev):
            raise ValueError("Invalid or reversed clock")
        if prev is not None:
            gaps.append(t - prev)
        else:
            start = t
        prev = t
        alive = row["alive"]
        reason = None
        if not alive:
            reason = "absent"
        elif len(alive) != 1 or alive[0]["id"] != npc:
            reason = "ambiguous"
        else:
            subject = alive[0]
            seq = subject["seq"]
            if type(seq) is not int:
                raise ValueError("Invalid sequence")
            if seq >= 0:
                idx = subject["frame"]
            else:
                seq, idx = subject["movement"], subject["step"]
            if type(seq) is not int or seq not in tracks:
                reason = "other_sequence"
            elif type(idx) is not int or not 0 <= idx < len(tracks[seq][1]):
                reason = "invalid_index"
        if reason:
            issues[reason] = issues.get(reason, 0) + 1
            current = None
            continue
        role, frames = tracks[seq]
        a, b = frames[idx]
        ms = t - start
        lo, hi = ms - b, ms - a
        if current is None or current["seq"] != seq or idx < current["last"]:
            edge = "start" if i == 0 else "gap" if current is None else "change"
            if current is not None and current["seq"] == seq:
                edge = "wrap_or_reset" if role in ("walk", "idle") else "reversal_or_restart"
            current = dict(seq=seq, role=role, edge=edge, first=idx, last=idx,
                           first_ms=ms, origin_open_ms=lo, origin_closed_ms=hi,
                           keys=1, expected=len(frames), observations=0)
            runs.append(current)
        current["observations"] += 1
        current["keys"] += int(idx != current["last"])
        current["last"] = idx
        current["last_ms"] = ms
        current["origin_open_ms"] = max(current["origin_open_ms"], lo)
        current["origin_closed_ms"] = min(current["origin_closed_ms"], hi)
    matched = 0
    for r in runs:
        r["nominal_possible"] = r["origin_open_ms"] < r["origin_closed_ms"]
        r["last_key_seen"] = r["last"] == r["expected"] - 1
        if matched < len(order) and r["role"] == order[matched]:
            matched += 1
    return dict(observations=len(rows), max_gap_ms=max(gaps, default=None), issues=issues,
                runs=runs, ordered_subsequence=order, missing_suffix=order[matched:],
                caveat="Sampled roles only. Gaps can hide transitions or different actors. Nominal timing assumes one constant 20 ms cycle clock per span. No inference of cause, visibility, contact, collision or removal.")


def inspect_trace(package, package_sha256, trace_file, order, out_file):
    npc, tracks, terminal = _load_schedule(package, package_sha256)
    if not order or any(role not in {v[0] for v in tracks.values()} for role in order):
        raise ValueError("Specify the intended role order")
    raw = Path(trace_file).read_bytes()
    rows = json.loads(raw)["log"]
    report = compare(rows, npc, tracks, order)
    if terminal is not None and "death" in order:
        report["terminal"] = _terminal_read(rows, npc, tracks, terminal)
    report.update(package_sha256=package_sha256, trace_sha256=sha256(raw).hexdigest())
    with Path(out_file).open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2)
    return dict(out_file=str(out_file), observations=report["observations"], issues=report["issues"],
                **({"terminal":report["terminal"]} if "terminal" in report else {}),
                missing_suffix=report["missing_suffix"], spans=len(report["runs"]),
                inconsistent_spans=sum(not v["nominal_possible"] for v in report["runs"]),
                caveat=report["caveat"])
