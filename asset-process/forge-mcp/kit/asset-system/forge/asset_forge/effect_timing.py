"""Inspect a tile-locked cast in a local, timestamped client probe."""
import json
import math
from pathlib import Path

from .classic_effects import ROLES, _vector
from .native_motion import _digest
from .object_study import _integer


def _number(value):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError("Expected a finite client timestamp or fine coordinate")
    return value


def _cycle(value):
    return _integer(value, 0, 2**53-1)


def _samples(data):
    rows = data.get("log") if isinstance(data, dict) else data
    if not isinstance(rows, list) or not rows:
        raise ValueError("Supply a nonempty client log")
    last = (-1, -1)
    for row in rows:
        c, ms = _cycle(row["cycle"]), _number(row["ms"])
        if c < last[0] or ms < last[1] or ms < 0:
            raise ValueError("Use one monotonic client cycle and ms clock")
        last = c, ms
        for name, n in (("spots", 8), ("flight", 10)):
            if not isinstance(row[name], list):
                raise ValueError("Expected arrays of spots and flight instances")
            for item in row[name]:
                if not isinstance(item, list) or len(item) < n:
                    raise ValueError("Short client instance row in "+name)
                _cycle(item[0])
                _cycle(item[1])
                if name == "flight":
                    if _cycle(item[2]) < item[1] or type(item[7]) is not bool:
                        raise ValueError("Invalid flight end cycle or moving flag")
                    _number(item[8])
                    _number(item[9])
                elif item[2] is not None:
                    _number(item[2])
    return rows


def _stamp(row, base):
    return dict(cycle=row["cycle"]-base, ms=row["ms"])


def _motion(rows, base, target, contact, intent):
    """Only the controlled player's fine coordinates locate the tile crossing."""
    if not rows or any(not r.get("track") for r in rows):
        return dict(status="unknown", repair="Record controlled player id and fine x,y every sample. Camera and destination are insufficient.")
    if len({_cycle(r["track"]["id"]) for r in rows}) != 1:
        raise ValueError("Controlled player changed during the cast")
    samples = []
    for row in rows:
        xy = [_number(row["track"][axis]) for axis in ("x","y")]
        inside = [int(v//128) for v in xy] == target
        samples.append(dict(**_stamp(row, base), xy=xy, inside=inside))
    before = [s for s in samples if s["cycle"] < contact]
    after = [s for s in samples if s["cycle"] >= contact]
    info = dict(status="unknown", intent=intent, first=samples[0],
                last_before=before[-1] if before else None, at_or_after=after[0] if after else None)
    if not before or not after or not samples[0]["inside"]:
        return dict(**info, repair="Capture the player on the original tile before contact and keep recording through arrival.")
    moved = next((s for s in samples if s["xy"] != samples[0]["xy"]), None)
    exit_index = next((i for i,s in enumerate(samples) if not s["inside"]), None)
    info["first_move_sample"] = moved
    if exit_index is not None:
        info["exit_bracket"] = samples[exit_index-1:exit_index+1]
        info["exit_lead_cycles"] = contact-samples[exit_index]["cycle"]
    if before[-1]["cycle"] < contact-1 or after[0]["cycle"] > contact:
        info["contact_gap"] = True
    if samples[0]["cycle"] > 0:
        info["late_start"] = True
    if intent == "still":
        if moved and moved["cycle"] <= contact:
            info.update(status="moved", repair="Reset and hold the controlled player through the impact sample.")
        else:
            info.update(status="still_in_samples", repair="Inspect the stationary outline at this yaw and the opposing yaw.")
    elif not before[-1]["inside"] and not after[0]["inside"]:
        info.update(status="outside_both_samples", repair="Compare the locked tile and the moving silhouette at both bracket times.")
    elif any(not s["inside"] for s in before):
        info.update(status="reentry_or_uncertain", repair="Inspect the return across the edge and capture every cycle around contact.")
    elif not after[0]["inside"]:
        info.update(status="exit_straddles_contact", repair="Sample earlier and more densely. Pre-contact clearance is unresolved.")
    else:
        info.update(status="no_exit_seen_before_contact",
                    repair="Start walking while the warning is active, before travel ends. Recheck fine positions.")
    return info


def inspect_effect_trace(trace_file, scene_file, effects_file, intent, launch_cycle=None):
    """Compare one live cast with the authored schedule. No writes or client access."""
    if intent not in ("still", "leave"):
        raise ValueError("intent must be still or leave")
    raw = [Path(p).read_bytes() for p in (trace_file, scene_file, effects_file)]
    data, scene, report = map(json.loads, raw)
    rows = _samples(data)
    events = scene["events"]
    if set(events) != set(ROLES) or any("peer" in e for e in events.values()):
        raise ValueError("Trace comparison needs all five compiled stages")
    ids = {k:_integer(report["stages"][k]["graphic"], 0, 65534) for k in ROLES}
    if len(set(ids.values())) != len(ROLES):
        raise ValueError("Ambiguous graphic ids")
    target = list(_vector(scene["tile"], 2, 0, 16383))
    starts = {k:_cycle(v["start"]) for k,v in events.items()}
    end = _cycle(events["travel"]["end"])
    if not starts["travel"] < end or starts["warning"] >= starts["impact"]:
        raise ValueError("Check travel and warning intervals")
    launches = sorted({f[1] for r in rows for f in r["flight"] if f[0] == ids["travel"]})
    if launch_cycle is None and len(launches) == 1:
        launch_cycle = launches[0]
    if launch_cycle is None or _cycle(launch_cycle) not in launches:
        raise ValueError(f"Choose one recorded launch_cycle from {launches}")
    base = launch_cycle - starts["travel"]
    cast = []
    for r in rows:
        flights = [f for f in r["flight"] if f[0] == ids["travel"] and f[1] == launch_cycle]
        if len(flights) > 1:
            raise ValueError("Multiple matching flights at the same launch")
        if flights:
            cast.append((r, flights[0]))
    deadlines = {f[2] for _, f in cast}
    if len(deadlines) != 1:
        raise ValueError("Flight deadline changed within cast")
    actual_end = deadlines.pop()-base
    moving = [r for r,f in cast if f[7]]
    issues = []
    if actual_end != end:
        issues.append(f"Flight end {actual_end} differs from scene {end}. Check host duration and inclusive end.")
    if any([int(v//128) for v in f[8:10]] != target for _,f in cast):
        issues.append("Travel target differs from scene tile. Check the original lock before retiming.")
    stages = {"travel":dict(start=starts["travel"], end=actual_end,
                            first_moving=_stamp(moving[0],base) if moving else None,
                            last_moving=_stamp(moving[-1],base) if moving else None)}
    if not moving:
        issues.append("No moving flight sample. Record through the launch and path.")
    for role, gid in ids.items():
        if role == "travel":
            continue
        # Correlate by simultaneous registration with this flight, never by nearest time.
        keys = {s[1] for r,_ in cast for s in r["spots"] if s[0] == gid}
        if len(keys) != 1:
            stages[role] = None
            issues.append(f"{role} missing or ambiguous during flight. Isolate one cast and log queued instances.")
            continue
        key = keys.pop()
        matched = [(r,s) for r in rows for s in r["spots"] if s[:2] == [gid,key]]
        if len({id(r) for r,_ in matched}) != len(matched):
            raise ValueError("Duplicate instance for "+role)
        if role != "charge" and any(s[6:8] != target for _,s in matched):
            issues.append(f"{role} tile differs from scene. Keep the original tile across the cast.")
        if key-base != starts[role]:
            issues.append(f"{role} queued for {key-base}, expected {starts[role]}. Check host delay relative to launch.")
        active = [r for r,s in matched if s[2] is not None and s[2] <= r["ms"]]
        if not active:
            issues.append(f"{role} lacks an observed start. Extend capture and check registration.")
        stages[role] = dict(start=key-base, first_registered=_stamp(matched[0][0],base),
                            first_started=_stamp(active[0],base) if active else None,
                            last_started_sample=_stamp(active[-1],base) if active else None,
                            present_at_log_end=matched[-1][0] is rows[-1])
        if matched[-1][0] is rows[-1]:
            issues.append(f"Log ends with {role} registered. Continue until removal.")
    contact = stages["impact"]["start"] if stages["impact"] else None
    motion = dict(status="unknown", repair="Identify the scheduled impact before comparing positions.")
    if contact is not None:
        if contact != actual_end+1:
            issues.append(f"Impact is {contact-actual_end-1:+d} cycles from the first cycle after travel. Verify intended gap.")
        start = min(base, cast[0][0]["cycle"])
        next_launch = next((t for t in launches if t > launch_cycle), None)
        stop = next_launch-starts["travel"] if next_launch is not None else math.inf
        window = [r for r in rows if start <= r["cycle"] < stop]
        motion = _motion(window, base, target, contact, intent)
        if motion.get("late_start"):
            issues.append("Position recording started after cast zero. Earlier motion is unknown.")
        if motion.get("contact_gap"):
            issues.append("Contact bracket skips cycles. Inspect both timestamps and recapture more densely.")
    warning = stages["warning"]
    if warning and contact is not None and warning["first_started"]:
        lead = contact - warning["first_started"]["cycle"]
        warning["sampled_lead_cycles"] = lead
        if lead <= 0:
            issues.append("Warning first sampled at or after contact. Check activation and capture gaps.")
    return dict(trace_sha256=_digest(raw[0]),scene_sha256=_digest(raw[1]),effects_sha256=_digest(raw[2]),
                base_cycle=base, launch_cycle=launch_cycle, tile=target, stages=stages,
                contact_cycle=contact, motion=motion, diagnostics=issues,
                max_log_gap_ms=round(max((b["ms"]-a["ms"] for a,b in zip(rows,rows[1:])),default=0),3),
                limits="Cycles relative to scheduled launch minus scene travel start. Milliseconds use the client clock. "
                       "Sampled positions relative to scene tile, not collision. Started instances do not establish visible frames.")
