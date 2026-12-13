"""Check explicit pose, travel, attachment and timing promises on decoded tracks."""
from pathlib import Path
import json
import numpy as np


def _entrance(v, row, start):
    """Look for an observed below-to-above change followed by a sustained excursion."""
    axis, direction, target = row["axis"], row["direction"], row["target"]
    level, dwell = row["level"], row["dwell"]
    loop = row.get("loop", False)
    n = len(v)
    if (type(axis) is not int or axis not in (0, 1, 2) or type(direction) is not int
            or direction not in (-1, 1) or type(target) is not int or not start <= target < start+n
            or type(level) not in (int, float) or not np.isfinite(float(level))
            or type(dwell) is not int or not 1 <= dwell < n or type(loop) is not bool):
        raise ValueError("Specify axis, direction, target sample, finite level, dwell in samples and optional loop")
    on = direction * v[:, axis] >= direction * level
    # Do not infer an entrance before the first observed sample on an open clock.
    edges = np.flatnonzero(on & ~np.roll(on, 1))
    runs = []
    for i in edges:
        if not loop and i == 0:
            continue
        length = 1
        while length < n and (loop or i+length < n) and on[(i+length) % n]:
            length += 1
        runs.append([int(i)+start, length])
    def distance(t):
        gap = abs(t-target)
        return min(gap, n-gap) if loop else gap
    valid = [t for t, length in runs if length >= dwell]
    details = dict(entrances=runs, required_dwell=dwell, target=target)
    hit = min(valid, key=distance) if valid else None
    if hit is not None and distance(hit) <= row["tolerance"]:
        return hit, distance(hit), "review", details
    # A boundary can hide an otherwise valid event, even when a later beat
    # qualifies. Only censor when the boundary could affect the requested beat.
    if not loop and ((on[0] and distance(start) <= row["tolerance"]) or
                     (on[-1] and runs and runs[-1][1] < dwell and
                      distance(runs[-1][0]) <= row["tolerance"])):
        return target, None, "uncertain", details
    if runs:
        nearest = min(runs, key=lambda q: distance(q[0]))
        if nearest[1] < dwell and (hit is None or distance(nearest[0]) < distance(hit)):
            # The nearest excursion never became a sustained event. Keep
            # its actual timing visible but locate the missing beat at target.
            details["short_excursion"] = nearest
        elif hit is not None:
            return hit, distance(hit), "review", details
    details["missing_entrance"] = True
    return target, None, "broken", details


def review(track, promises):
    """track is a dict of named xyz samples in one coordinate system and clock."""
    if not isinstance(track,dict) or not track or len(track)>128:
        raise ValueError("Supply 1 to 128 named probes")
    if not isinstance(promises,list) or not 1<=len(promises)<=1024:
        raise ValueError("Supply 1 to 1024 explicit promises")
    data={k:np.asarray(v,float) for k,v in track.items()}
    n=len(next(iter(data.values())))
    if not 2<=n<=3201 or any(v.shape!=(n,3) or not np.isfinite(v).all() for v in data.values()):
        raise ValueError("Use a common 2..3201 sample clock and finite XYZ values")
    reports=[]
    remedy={
        "pose":"Inspect the key at the stated instant. Adjust the responsible hinge before adding root displacement.",
        "seat":"Move the hinge to the support or repaint the affected band. Inspect the neighbouring bend.",
        "plant":"Match scale and travel speed, solve the bent chain, and check entry and release.",
        "hold":"Extend the final settled pose. Verify the server removal tick and last client sample.",
        "seam":"Match loop posture and velocity, then inspect the next cycle and action entry.",
        "step":"Inspect both neighbours. Check rotation branches before lengthening a deliberate accent.",
        "cue":"Move the anticipation beat while preserving the contact and the return.",
        "entrance":"Inspect the first threshold crossing and how long it lasts. Retain the peak and protected contacts."
    }
    for row in promises:
        kind,probe=row["kind"],row["probe"]
        if kind not in remedy or probe not in data:
            raise ValueError("Unknown promise or probe")
        start,end=row["window"]
        limit=row["tolerance"]
        if (type(start) is not int or type(end) is not int or not 0<=start<=end<n or
                type(limit) not in (int,float) or not 0<limit<1.e6):
            raise ValueError("Give inclusive sample bounds and positive tolerance")
        v=data[probe][start:end+1]
        if kind=="seat":
            v=v-data[row["parent"]][start:end+1]
        outcome="review"
        extra={}
        if kind=="entrance":
            t,value,outcome,extra=_entrance(v,row,start)
        elif kind=="cue":
            axis=row["axis"]
            if axis not in (0,1,2) or row["direction"] not in (1,-1) or type(row["target"])is not int or not start<=row["target"]<=end:
                raise ValueError("Specify cue axis, direction and an in-window target sample")
            x=v[:,axis]*row["direction"]
            peaks=np.flatnonzero(x==x.max())+start
            t=int(peaks[np.argmin(np.abs(peaks-row["target"]))])
            value=abs(t-row["target"])
            spans=np.split(peaks,np.flatnonzero(np.diff(peaks)>1)+1)
            extra["peak_windows"]=[[int(g[0]),int(g[-1])] for g in spans]
            if np.ptp(x)<=1.e-6:
                outcome="uncertain"
        elif kind=="seam":
            t=end
            value=float(np.linalg.norm(v[-1]-v[0]))
        else:
            samples=np.arange(start,end+1)
            if kind=="step":
                if start==end:
                    raise ValueError("A step needs adjacent samples")
                d=np.diff(v,axis=0)
                samples=samples[1:]
            else:
                if kind=="hold":
                    target=v[0]
                elif kind=="plant":
                    velocity=np.array(row["velocity"],float)
                    if velocity.shape!=(3,) or not np.isfinite(velocity).all():
                        raise ValueError("Use XYZ velocity per sample")
                    target=v[0]+np.arange(len(v))[:,None]*velocity
                else:
                    target=np.array(row["target"],float)
                    if target.shape!=(3,) or not np.isfinite(target).all():
                        raise ValueError("Use a finite three-coordinate target")
                d=v-target
            distance=np.linalg.norm(d,axis=1)
            i=int(distance.argmax())
            value=float(distance[i])
            t=int(samples[i])
        if outcome=="review":
            outcome="broken" if value>limit else "within"
        # A missing event has no measured displacement. Give it lowest
        # priority among breaches without inventing a sample or a distance.
        ratio=value/limit if value is not None else (1.0 if outcome=="broken" else 0.0)
        reports.append(dict(kind=kind,probe=probe,sample=t,value=value,limit=limit,ratio=ratio,**extra,
                            outcome=outcome,advice=remedy[kind] if outcome=="broken" else None))
    issues=sorted([r for r in reports if r["outcome"]=="broken"],key=lambda r:-r["ratio"])
    return dict(reports=reports,first=issues[0] if issues else None,broken=len(issues),
                uncertain=sum(r["outcome"]=="uncertain" for r in reports))


def check_promises(track_file,promise_file,out_file,role=None,stream="native",plan_beats=False,max_gap_ms=None):
    source=json.loads(Path(track_file).read_bytes())
    if type(plan_beats) is not bool:
        raise ValueError("plan_beats must be boolean")
    if max_gap_ms is not None and not plan_beats:
        raise ValueError("Enable plan_beats to constrain the maximum gap")
    vertices = source.get("vertices") if isinstance(source, dict) else None
    clock = None
    if role is not None:
        if role not in ("idle","walk","attack","death") or stream not in ("native","sampled"):
            raise ValueError("Name an audited clip and the native or sampled stream")
        clip = source["clips"][role]
        if stream == "native" and source.get("sample_ms") == 10:
            clock = clip.get("cycles")
        source = clip["probes"][stream]
    result=review(source,json.loads(Path(promise_file).read_bytes()))
    hints = {}
    if type(clock) is int and 2 <= clock <= 400:
        from .native_motion import LOOPS
        from .motion_beats import locate
        expected = 2*clock + (1 if role in LOOPS else -1)
        if len(next(iter(source.values()))) == expected:
            offsets = set()
            for row in result["reports"]:
                if (row["kind"] not in ("cue", "entrance") or row["outcome"] == "uncertain"
                        or row["value"] is None):
                    continue
                mark = row["capture"] = locate(row["sample"], clock)
                if mark["status"] != "unavailable":
                    offsets.update(mark["offsets"])
            if 0 < len(offsets) <= 64:
                hints["beats"] = {role: sorted(offsets)}
            elif offsets:
                hints["capture_limit"] = "Choose fewer moments for one capture"
    if plan_beats:
        if "beats" not in hints:
            raise ValueError("Use a dense native audit with a measurable cue or entrance")
        from .motion_beats import plan_exposures
        plan = plan_exposures(source,vertices,clock,hints["beats"][role],max_gap_ms)
        hints.update(plan=plan, beats={role:plan["keep"]})
    result.update(hints)
    out=Path(out_file)
    out.parent.mkdir(exist_ok=True,parents=True)
    with out.open("x",encoding="utf8") as f:
        json.dump(result,f,indent=2,allow_nan=False)
    return dict(ok=True,report=str(out),**hints,first=result["first"],broken=result["broken"],
                uncertain=result["uncertain"],scope="Input probes and declared limits only. Verify their source against the actual decoded animation.")
