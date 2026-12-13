"""Evaluate a sparse local performance score in builder coordinates."""
from pathlib import Path
import copy
import json
import tempfile

import numpy as np

from .motion_edit import _solve
from .native_motion import CLIPS, LOOPS, _digest


def _curve(rows, count, loop):
    keys = np.asarray(rows, float)
    if (keys.ndim != 2 or keys.shape[1] != 4 or len(keys) < 2 or
            not np.isfinite(keys).all() or np.abs(keys).max() > 16000):
        raise ValueError("Use finite [cycle,x,y,z] keys")
    t = keys[:, 0]
    if (t[0] != 0 or t[-1] != count - (not loop) or
            np.any(t != np.rint(t)) or np.any(np.diff(t) <= 0)):
        raise ValueError("Start at zero and end at cycles for loops or cycles-1 for actions")
    if loop and not np.array_equal(keys[0,1:], keys[-1,1:]):
        raise ValueError("Match the closing loop value")
    # Monotone Hermite interpolation. Carry velocity through passing poses,
    # pause at changes of direction, and give both sides of the seam one slope.
    y = keys[:,1:]
    d = np.diff(y, axis=0) / np.diff(t)[:,None]
    a, b = np.vstack([d[-1], d]), np.vstack([d, d[0]])
    m = np.divide(2*a*b, a+b, where=a*b>0, out=np.zeros_like(a))
    if not loop:
        m[[0,-1]] = 0
    ticks = np.arange(count)
    i = np.searchsorted(t, ticks, side="right").clip(1,len(t)-1)
    h = (t[i]-t[i-1])[:,None]
    u = (ticks-t[i-1])[:,None]/h
    return ((1-u)**2*((1+2*u)*y[i-1]+h*u*m[i-1]) +
            u*u*((3-2*u)*y[i]-h*(1-u)*m[i]))


def _rotate(degrees):
    angles = np.deg2rad(degrees)
    result = np.broadcast_to(np.eye(3), (len(angles),3,3))
    for axis in (2,1,0):
        i, j = (axis+1)%3, (axis+2)%3
        a = angles[:,axis]
        r = np.broadcast_to(np.eye(3), result.shape).copy()
        r[:,i,i] = r[:,j,j] = np.cos(a)
        r[:,j,i], r[:,i,j] = np.sin(a), -np.sin(a)
        result = result @ r
    return result


def stride(count, start, stance, speed, lift, splay=0):
    """Foot offset relative to rest. Positive Y follows the receding ground."""
    if (type(start) is not int or type(stance) is not int or
            not 0 <= start < count or not 1 <= stance <= count-2 or
            not np.isfinite([speed,lift,splay]).all() or lift < 0):
        raise ValueError("Use an integer touchdown, stance and non-negative lift")
    phase = (np.arange(count)-start) % count
    u = np.maximum(phase-stance,0)/(count-stance)
    arc = (4*u*(1-u))**2
    y = speed*(phase-stance/2-count*u*u*(3-2*u))
    return np.column_stack([splay*arc, y, lift*arc])


def _waves(waves, names, parents, count, loop):
    """Propagate an authored local angular motif down one or more chains."""
    if not isinstance(waves,list):
        raise ValueError("waves must be an array of chain motions")
    offsets = {}
    for row in waves:
        if not isinstance(row,dict) or set(row)-{"join"}!={"chain","delay","gain","keys"}:
            raise ValueError("Each wave needs chain, delay, gain and keys, with optional loop join")
        join = row.get("join",0)
        if type(join) is not int or not 0<=join<=count//2 or (join and not loop):
            raise ValueError("Use join on a loop only, up to half its cycle count")
        chain,delay,gain = row["chain"],row["delay"],row["gain"]
        if (not isinstance(chain,list) or not 2<=len(chain)<=len(names) or
                any(k not in names for k in chain) or
                any(parents[names.index(b)]!=names.index(a) for a,b in zip(chain,chain[1:]))):
            raise ValueError("Use a contiguous parent-first wave chain")
        if (type(delay) is not int or not 0<=delay<count or
                type(gain) not in (int,float) or not 0<=gain<=2):
            raise ValueError("Use a nonnegative cycle delay and gain 0..2")
        motif = _curve(row["keys"],count,loop)
        for i,joint in enumerate(chain):
            shift = i*delay
            if loop:
                arc = np.roll(motif,shift,axis=0)
                if join:
                    # Fade the travelling offset at the cut. Keep the separately
                    # authored local posture on the opening and closing keys.
                    tick = np.arange(count)
                    u = np.minimum(1, np.minimum(tick,count-tick)/join)
                    arc *= (.5-.5*np.cos(np.pi*u))[:,None]
            else:
                if shift>=count or not np.allclose(motif[-1-shift:],motif[-1]):
                    raise ValueError(f"Leave {shift} settled cycles for {joint} to finish")
                arc = motif[np.maximum(np.arange(count)-shift,0)]
            offsets[joint] = offsets.get(joint,0.) + arc*(gain**i)
            if np.abs(offsets[joint]).max()>360:
                raise ValueError(f"Reduce accumulated wave angle at {joint}")
    return offsets


def _follow(rows, turn, names, count, loop):
    """Local rotation response to one authored turn axis, sampled every 20 ms.

    The input is held across each interval. Solve a periodic initial state
    for loops. For actions ease away the residual at the final authored pose.
    """
    if not isinstance(rows, list) or len(rows)>len(names):
        raise ValueError("Use at most one follow per receiving joint")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or set(row)!={"joint","driver","axis","gain","period","damping"}:
            raise ValueError("Follow requires joint, driver, axis, gain, period and damping")
        joint, driver, axis = row["joint"], row["driver"], row["axis"]
        gain, period, damping = row["gain"], row["period"], row["damping"]
        if (joint not in names or joint in result or not isinstance(driver,str) or
                driver not in turn or driver==joint or axis not in ("x","y","z")):
            raise ValueError("Use a distinct keyed driver axis x/y/z and a unique receiver")
        if (not isinstance(gain,list) or len(gain)!=3 or
                any(type(g) not in (int,float) or not abs(g)<=4 for g in gain) or
                type(period) not in (int,float) or not 4<=period<=200 or
                type(damping) not in (int,float) or not .15<=damping<=.99):
            raise ValueError("Use three gains within +/-4, period 4..200 cycles and damping 0.15 to 0.99")
        drive = _curve(turn[driver],count,loop)[:, "xyz".index(axis)]
        drive = drive - drive[0]
        omega = 2*np.pi/period
        d = damping*omega
        b = omega*np.sqrt(1-damping**2)
        step = np.exp(-d)*(np.eye(2)*np.cos(b) +
                           np.array([[d,1],[-omega**2,-d]])*(np.sin(b)/b))
        push = np.array([1.,0.])-step[:,0]
        def run(state):
            out = np.empty(count)
            for i,angle in enumerate(drive):
                out[i] = state[0]
                state = step @ state + push*angle
            return out,state
        raw,end = run(np.zeros(2))
        if loop:
            initial = np.linalg.solve(np.eye(2)-np.linalg.matrix_power(step,count),end)
            raw,_ = run(initial)
        else:
            span = min(period,(count-1)/2)
            u = np.minimum(1,np.arange(count-1,-1,-1)/span)
            raw -= (1-u)**2*(1+2*u)*(raw[-1]-drive[-1])
        result[joint] = raw[:,None]*gain
        if np.abs(result[joint]).max()>90:
            raise ValueError(f"Reduce follow gain at {joint} to stay within 90 degrees")
    return result


def perform(joints, role, clip):
    names = list(joints)
    if not 1 <= len(names) <= 48:
        raise ValueError("Use 1..48 joints")
    rest = np.asarray([joints[j]["origin"] for j in names],float)
    if rest.shape != (len(names),3) or not np.isfinite(rest).all():
        raise ValueError("Expected finite joint origins")
    parents = []
    for i,j in enumerate(names):
        p = joints[j]["parent"]
        if (i == 0 and p is not None) or (i and p not in names[:i]):
            raise ValueError("Order joints from one root to tips")
        parents.append(names.index(p) if i else -1)
    n = clip["cycles"]
    loop = role in LOOPS
    if type(n) is not int or not 2 <= n <= 400:
        raise ValueError("Use 2..400 cycles")
    if set(clip)-{"cycles","turn","move","feet","speed","scale","waves","follow"}:
        raise ValueError("Unknown clip field")
    turn, move = clip.get("turn",{}), clip.get("move",{})
    feet = clip.get("feet",{})
    if (turn.keys()|move.keys()|feet.keys())-set(names):
        raise ValueError("Unknown joint in score")
    waves = _waves(clip.get("waves",[]),names,parents,n,loop)
    follow = _follow(clip.get("follow",[]),turn,names,n,loop)
    if follow.keys() & feet.keys():
        raise ValueError("A constrained level foot cannot also follow a turn")
    if waves.keys() & feet.keys():
        raise ValueError("A constrained level foot cannot also follow a wave")
    world = np.empty((n,len(names),3,4))
    for i,j in enumerate(names):
        angles = _curve(turn[j],n,loop) if j in turn else np.zeros((n,3))
        r = _rotate(angles + waves.get(j,0.) + follow.get(j,0.))
        v = _curve(move[j],n,loop) if j in move else np.zeros((n,3))
        p = parents[i]
        if p<0:
            world[:,i,:,:3], world[:,i,:,3] = r, rest[i]+v
        else:
            parent = world[:,p]
            world[:,i,:,:3] = parent[:,:,:3] @ r
            world[:,i,:,3] = parent[:,:,3]+np.einsum("tij,tj->ti",parent[:,:,:3],rest[i]-rest[p]+v)
    speed, scale = clip.get("speed",0), clip.get("scale",1)
    if not np.isfinite([speed,scale]).all() or scale<=0:
        raise ValueError("Invalid ground speed or scale")
    contacts = {}
    for j,spec in feet.items():
        a = names.index(j)
        k = parents[a]
        h = parents[k]
        if (h<=0 or k<=0 or a in parents or parents.count(h)!=1 or parents.count(k)!=1
                or {j,names[k],names[h]} & move.keys() or j in turn):
            raise ValueError(f"{j} needs an unbranched bent chain and a level foot")
        if spec == "lock":
            if speed:
                raise ValueError("Stationary lock with moving ground")
            offsets = np.zeros((n,3))
            contacts[j] = [0,n-1]
        elif isinstance(spec,list):
            offsets = _curve(spec,n,loop)
        else:
            if not loop:
                raise ValueError("Use ankle offset keys for non-looping steps")
            offsets = stride(n,speed=speed/scale,**spec)
            contacts[j] = [spec["start"], spec["start"]+spec["stance"]]
        world[:,a,:,:3] = np.eye(3)
        for t,frame in enumerate(world):
            _solve(frame,(h,k,a),rest,rest[a]+offsets[t],f"{role} {j} cycle {t}")
    return world, contacts


def retime_travel(walk,speed):
    """Match a measured steady ground speed while preserving distance per stride."""
    old=walk.get("speed",0)
    if (type(speed) not in (int,float) or not 0<abs(speed)<=64 or
            type(old) not in (int,float) or not 0<abs(old)<=64 or speed*old<=0):
        raise ValueError("Use nonzero speeds in the same direction, up to 64 units per cycle")
    before=walk["cycles"]
    if type(before) is not int or not 2<=before<=400:
        raise ValueError("Use a 2..400 cycle walk")
    count=round(before*old/speed)
    if not 4<=count<=400:
        raise ValueError("Redesign the stride for this speed and clock")
    if (not walk.get("feet") or any(not isinstance(x,dict) for x in walk["feet"].values())
            or walk.get("waves")):
        raise ValueError("Retiming requires generated strides with no keyed feet or travelling waves")
    take=copy.deepcopy(walk)
    def scale(t):
        if type(t) not in (int,float) or not 0<=t<=before or t!=int(t):
            raise ValueError("Invalid original walk mark")
        return round(count*t/before)
    for key in ("move","turn"):
        for rows in take.get(key,{}).values():
            _curve(rows,before,True)
            for row in rows:
                row[0]=scale(row[0])
            if any(a[0]>=b[0] for a,b in zip(rows,rows[1:])):
                raise ValueError("Walk marks collide. Remove a passing key or choose a longer stride")
    for foot in take["feet"].values():
        start,length=foot["start"],foot["stance"]
        if type(start) is not int or type(length) is not int or not 0<=start<before or not 1<=length<=before-2:
            raise ValueError("Invalid source foot phase")
        foot["start"]=scale(start)%count
        foot["stance"]=scale(length)
        if not 1<=foot["stance"]<=count-2:
            raise ValueError("The new stance leaves no time for toe clearance")
    take.update(speed=speed,cycles=count)
    return take


def blend_turns(clip, role, edit):
    """Keep source turns outside the envelope and bake only the chosen channels."""
    if set(edit) != {"role", "window", "turn"} or edit["role"] != role:
        raise ValueError("Give a role, four window marks and replacement turn keys")
    n = clip["cycles"]
    loop = role in LOOPS
    marks = edit["window"]
    if (type(n) is not int or not 2 <= n <= 400 or not isinstance(marks, list)
            or len(marks) != 4 or any(type(i) is not int for i in marks)
            or not 0 <= marks[0] < marks[1] <= marks[2] < marks[3] < n):
        raise ValueError("Use start < full <= release < end inside the clip")
    turn = edit["turn"]
    if not isinstance(turn, dict) or not turn or not turn.keys() <= clip.get("turn", {}).keys():
        raise ValueError("Replace one or more existing turn channels")
    if any(row["driver"] in turn for row in clip.get("follow", [])):
        raise ValueError("A follow driver can change poses outside the protected window")
    result = copy.deepcopy(clip)
    w = np.interp(np.arange(n), marks, [0, 1, 1, 0])[:, None]
    ease = w*w*(3-2*w)
    for joint, keys in turn.items():
        a = _curve(clip["turn"][joint], n, loop)
        b = _curve(keys, n, loop)
        if np.any((np.abs(b - a) >= 180) & (ease > 0)):
            raise ValueError("Resolve half turns in the local angles before blending")
        x = a + ease*(b - a)
        result["turn"][joint] = [[i, *x[i % n].tolist()] for i in range(n + int(loop))]
    return result


def _peak_rotation(poses, names, loop):
    """Largest world joint orientation step. A long tip can amplify a small step."""
    r = poses[..., :3]
    if loop:
        r = np.concatenate((r, r[:1]), axis=0)
    cosine = ((r[1:] * r[:-1]).sum(axis=(-2, -1)) - 1) / 2
    angle = np.rad2deg(np.arccos(np.clip(cosine, -1, 1)))
    i, j = np.unravel_index(angle.argmax(), angle.shape)
    return dict(joint=names[j], from_cycle=int(i), degrees=float(angle[i, j]))


def seat_turn(joints, clip, edit):
    """Hold a local point fixed relative to the parent through an action's last rock."""
    if (not isinstance(edit, dict) or set(edit) != {"role", "joint", "start", "offset"}
            or edit["role"] not in ("attack", "death")):
        raise ValueError("Give an attack or death bearing with joint, start and offset")
    joint, start, offset = edit["joint"], edit["start"], edit["offset"]
    n = clip["cycles"]
    if (type(start) is not int or not 0 <= start < n - 1
            or not isinstance(offset, list) or len(offset) != 3
            or any(type(x) not in (int, float) or not abs(x) <= 16000 for x in offset)):
        raise ValueError("Use a cycle before the last and three finite local offsets")
    if (not isinstance(joint, str) or joint not in joints or joints[joint]["parent"] is None
            or joint not in clip.get("turn", {}) or joint in clip.get("move", {})
            or any(joint in row["chain"] for row in clip.get("waves", []))
            or any(joint == row["joint"] for row in clip.get("follow", []))):
        raise ValueError("Choose a keyed child with no translation, wave or received follow")
    r = _rotate(_curve(clip["turn"][joint], n, False))
    delta = (r[start] - r) @ offset
    delta[:start] = 0
    if np.max(np.abs(delta)) < 1e-8:
        raise ValueError("This bearing leaves the turn unchanged")
    result = copy.deepcopy(clip)
    result.setdefault("move", {})[joint] = [[i, *v.tolist()] for i, v in enumerate(delta)]
    return result


def _smooth_response(signal, width, alignment):
    """Sampled box filter with constant extension, centred even widths use half end taps."""
    if alignment not in ("trailing", "centered"):
        raise ValueError("Use trailing or centered alignment")
    if type(width) is not int or not 1 <= width <= min(len(signal), 32):
        raise ValueError("Use a smoothing width of 1..32 cycles within this clip")
    if width == 1:
        return signal
    if alignment == "trailing":
        return np.convolve(np.pad(signal, (width-1, 0), mode="edge"),
                           np.ones(width)/width, mode="valid")
    radius = width // 2
    taps = np.ones(2*radius+1)
    if width % 2 == 0:
        taps[[0, -1]] = .5
    return np.convolve(np.pad(signal, radius, mode="edge"), taps/width, mode="valid")


def _response_peak(weights):
    """First maximum within roundoff, or no witness if the window cut the signal out."""
    top = float(weights.max())
    if top == 0:
        return None
    key = int(np.flatnonzero(weights >= top*(1-1e-12))[0])
    return dict(cycle=key, draw=key-1 if key else None, weight=top)


def accent_action(rig, clips, edit):
    """Layer timed local turns, carrying each pivot on its original parent-space path."""
    if (not isinstance(edit, dict) or set(edit) - {"role", "beats", "pivots", "keep"}
            or edit.get("role") not in ("attack", "death")):
        raise ValueError("Give attack or death beats with optional pivots and keep cycles")
    role = edit["role"]
    if rig.get("motion_edit", {}).get(role):
        raise ValueError("Remove subsequent beat remapping first")
    joints, clip = rig["joints"], clips[role]
    before, _ = perform(joints, role, clip)
    n, names = len(before), list(joints)
    beats, pivots, keep = edit.get("beats"), edit.get("pivots", {}), edit.get("keep", [])
    if (not isinstance(beats, list) or not 1 <= len(beats) <= 32 or not isinstance(pivots, dict)
            or not isinstance(keep, list) or any(type(t) is not int or not 0 <= t < n for t in keep)):
        raise ValueError("Use 1..32 beats, a pivot map and in-range integer keep cycles")

    def vector(v, limit):
        if (not isinstance(v, list) or len(v) != 3
                or any(type(x) not in (int, float) or not abs(x) <= limit for x in v)):
            raise ValueError(f"Use three finite components within +/-{limit}")
        return np.asarray(v, float)

    blocked = {names[0]}
    for foot in clip.get("feet", {}):
        for _ in range(3):
            blocked.add(foot)
            foot = joints[foot]["parent"]
    for row in clip.get("follow", []):
        blocked.update((row["joint"], row["driver"]))
    for wave in clip.get("waves", []):
        blocked.update(wave["chain"])
    delta = {}
    tick = np.arange(n)
    protected = np.ones(n, bool)
    drivers = set()
    responses = []
    for index, beat in enumerate(beats):
        if not isinstance(beat, dict) or set(beat) - {"drive"} != {"window", "turn"}:
            raise ValueError("Give each beat a window and turn map")
        marks, turns = beat["window"], beat["turn"]
        if (not isinstance(marks, list) or len(marks) != 4 or any(type(t) is not int for t in marks)
                or not 0 <= marks[0] < marks[1] <= marks[2] < marks[3] < n):
            raise ValueError("Use start < full <= release < end inside the action")
        if not isinstance(turns, dict) or not turns or not turns.keys() <= joints.keys() - blocked:
            raise ValueError("Choose children outside waves, follow and solved leg chains")
        a, b, c, d = marks
        u = np.clip(np.minimum((tick-a)/(b-a), (d-tick)/(d-c)), 0, 1)
        weight = u*u*(3-2*u)
        if "drive" in beat:
            # Separate signed lobes keep an asymmetric wind-up and release editable.
            drive = beat["drive"]
            if not isinstance(drive, dict) or set(drive) - {"smooth", "alignment"} != {"joint", "axis", "rest", "full", "lag"}:
                raise ValueError("Drive needs joint, axis, rest, full and lag")
            source, axis = drive["joint"], drive["axis"]
            rest, full, lag = drive["rest"], drive["full"], drive["lag"]
            if (not isinstance(source, str) or source not in clip.get("turn", {})
                    or source in blocked or axis not in ("x", "y", "z")
                    or any(type(v) not in (int, float) or not abs(v) <= 16000 for v in (rest, full))
                    or abs(full-rest) < 1e-6 or type(lag) is not int or not 0 <= lag < n):
                raise ValueError("Use a keyed child axis, distinct finite angles and an in-range cycle lag")
            drivers.add(source)
            values = _curve(clip["turn"][source], n, False)[:, "xyz".index(axis)]
            signal = np.clip((values-rest)/(full-rest), 0, 1)
            signal = signal*signal*(3-2*signal)
            source_peak = _response_peak(weight*signal)
            width = drive.get("smooth", 1)
            alignment = drive.get("alignment", "trailing")
            filtered = _smooth_response(signal, width, alignment)
            weight *= filtered[np.maximum(0, tick-lag)]
            applied = _response_peak(weight)
            if applied is None:
                raise ValueError("The driving turn never enters this beat")
            responses.append(dict(beat=index, driver=source, receivers=list(turns),
                                  source=source_peak, response=applied, alignment=alignment,
                                  smooth=width, lag=lag,
                                  shift_cycles=(applied["cycle"] - source_peak["cycle"]
                                                if source_peak else None)))
        protected &= weight == 0
        for joint, degrees in turns.items():
            delta.setdefault(joint, np.zeros((n, 3)))[:] += weight[:, None]*vector(degrees, 90)
    for source in drivers:
        while source is not None:
            if source in delta:
                raise ValueError("Keep the driver and all its parents unchanged")
            source = joints[source]["parent"]
    if not pivots.keys() <= delta.keys():
        raise ValueError("Use pivots only on accented joints")
    result = copy.deepcopy(clip)
    for joint, change in delta.items():
        if np.abs(change).max() > 90 or not change.any():
            raise ValueError(f"Use a nonzero combined accent within +/-90 degrees on {joint}")
        def bake(channel, offset):
            rows = result.setdefault(channel, {})
            old = _curve(rows[joint], n, False) if joint in rows else np.zeros((n, 3))
            rows[joint] = [[i, *v.tolist()] for i, v in enumerate(old + offset)]
            return old
        old = bake("turn", change)
        if joint in pivots:
            bake("move", (_rotate(old) - _rotate(old + change)) @ vector(pivots[joint], 16000))
    after, _ = perform(joints, role, result)
    protected[keep] = True
    if not np.array_equal(before[protected], after[protected]):
        raise ValueError("Protected pose changed. Split the beat around contact")
    for foot in clip.get("feet", {}):
        j = names.index(foot)
        if not np.allclose(before[:, j], after[:, j], atol=1e-7, rtol=0):
            raise ValueError(f"Foot path changed at {foot}")
    if np.allclose(before, after, atol=1e-8, rtol=0):
        raise ValueError("No effective accent")
    clips[role] = result
    return dict(accent_role=role, responses=responses, protected_score_poses=int(protected.sum()),
                peak_rotation_before=_peak_rotation(before, names, False),
                peak_rotation_after=_peak_rotation(after, names, False),
                caution="Parent-local pivots. Peaks are individual beat weights, before combining turns. Check decoded support, half steps and both profiles.")


def score_motion(rig_file, score_file, out_dir, travel_speed=None, clearance=None, blend=None, bearing=None, accent=None):
    """Write reversible, inspectable input for compile_native_motion."""
    raw, score = (Path(f).read_bytes() for f in (rig_file,score_file))
    rig, clips = json.loads(raw), json.loads(score)
    if set(clips)!=set(CLIPS):
        raise ValueError("Score idle, walk, attack and death")
    source=score
    if accent is not None:
        if any(x is not None for x in (blend, travel_speed, clearance, bearing)):
            raise ValueError("Inspect one edit at a time")
        summary = accent_action(rig, clips, accent)
    if bearing is not None:
        if any(x is not None for x in (blend, travel_speed, clearance)):
            raise ValueError("Inspect one edit at a time")
        role = bearing.get("role") if isinstance(bearing, dict) else None
        if role not in ("attack", "death") or rig.get("motion_edit", {}).get(role):
            raise ValueError("Select an action without a subsequent beat remap")
        before, _ = perform(rig["joints"], role, clips[role])
        clips[role] = seat_turn(rig["joints"], clips[role], bearing)
        after, _ = perform(rig["joints"], role, clips[role])
        protected = bearing["start"] + 1
        if not np.array_equal(before[:protected], after[:protected]):
            raise ValueError("Protected score poses changed")
        names = list(rig["joints"])
        j = names.index(bearing["joint"])
        p = names.index(rig["joints"][names[j]]["parent"])
        def drift(world):
            point = world[:, j, :, 3] + world[:, j, :, :3] @ bearing["offset"]
            local = np.einsum("tji,tj->ti", world[:, p, :, :3], point - world[:, p, :, 3])
            tail = local[protected-1:]
            return float(np.linalg.norm(tail - tail[0], axis=1).max())
        residual = drift(after)
        if residual > 1e-6:
            raise ValueError("The bearing did not stay fixed in parent space")
    if blend is not None:
        if travel_speed is not None or clearance is not None:
            raise ValueError("Inspect one edit at a time")
        role = blend["role"]
        if role not in CLIPS or rig.get("motion_edit", {}).get(role):
            raise ValueError("Select one clip without a subsequent beat remap")
        before, _ = perform(rig["joints"], role, clips[role])
        clips[role] = blend_turns(clips[role], role, blend)
        after, _ = perform(rig["joints"], role, clips[role])
        first, _, _, last = blend["window"]
        keep = np.r_[0:first+1, last:len(before)]
        if not np.array_equal(before[keep], after[keep]):
            raise ValueError("Protected score poses changed")
        if np.array_equal(before, after):
            raise ValueError("No pose changed inside the window")
        protected = len(keep)
        names = list(rig["joints"])
        peaks = [_peak_rotation(x, names, role in LOOPS) for x in (before, after)]
    if travel_speed is not None:
        if rig.get("motion_edit",{}).get("walk"):
            raise ValueError("Remove the previous walk edit or remap its beats manually")
        clips["walk"]=retime_travel(clips["walk"],travel_speed)
    if clearance is not None:
        from .motion_crossings import resolve
        inspection=resolve(clearance,rig,clips)
    if travel_speed is not None or clearance is not None or blend is not None or bearing is not None or accent is not None:
        score=json.dumps(clips,indent=2,allow_nan=False).encode()
    out = Path(out_dir)
    if out.exists():
        raise FileExistsError("Use a fresh score directory")
    poses, contacts = {}, {}
    for role in CLIPS:
        frames,contacts[role] = perform(rig["joints"],role,clips[role])
        poses[role] = frames.tolist()
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        src = Path(tmp)/"score"
        src.mkdir()
        (src/"rig.json").write_bytes(raw)
        (src/"score.json").write_bytes(score)
        if travel_speed is not None or clearance is not None or blend is not None or bearing is not None or accent is not None:
            (src/"source-score.json").write_bytes(source)
        (src/"poses.json").write_text(json.dumps(poses,separators=(",",":"),allow_nan=False))
        receipt = dict(rig_sha256=_digest(raw),score_sha256=_digest(score),contacts=contacts,
                       poses_sha256=_digest((src/"poses.json").read_bytes()))
        if accent is not None:
            (src/"accent.json").write_text(json.dumps(accent, indent=2, allow_nan=False))
            receipt.update(source_score_sha256=_digest(source), **summary)
        if bearing is not None:
            (src/"bearing.json").write_text(json.dumps(bearing, indent=2, allow_nan=False))
            receipt.update(source_score_sha256=_digest(source), protected_score_poses=protected,
                           bearing_drift_before=drift(before), bearing_drift_after=residual,
                           caution="Local score only. Recheck encoded support, crossings and opposite profiles.")
        if blend is not None:
            (src/"blend.json").write_text(json.dumps(blend, indent=2, allow_nan=False))
            receipt.update(source_score_sha256=_digest(source), protected_score_poses=protected,
                           blend_role=blend["role"], blend_window=blend["window"],
                           peak_rotation_before=peaks[0], peak_rotation_after=peaks[1],
                           caution="Check tip speed, floor, compression and seam after encoding")
        if clearance is not None:
            receipt.update(clearance=inspection,source_score_sha256=_digest(source))
        if travel_speed is not None:
            old=json.loads(source)["walk"]
            receipt.update(source_score_sha256=_digest(source),walk_cycles=clips["walk"]["cycles"],
                           distance_delta=clips["walk"]["cycles"]*travel_speed-old["cycles"]*old["speed"])
        (src/"receipt.json").write_text(json.dumps(receipt,indent=2))
        src.rename(out)
    return dict(ok=True,poses_file=str(out/"poses.json"),rig_file=str(out/"rig.json"),
                next="compile_native_motion",**receipt)
