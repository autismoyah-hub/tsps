"""Beat remapping and planted leg IK for authored rigid surface clips.

Builder axes, zero-based 20 ms keys. All corrections are applied before
Archive 22 encoding. Nothing here opens a cache or changes actor movement.
"""
import numpy as np


def _number(x):
    return type(x) in (float, int) and abs(x) <= 16000


def _unit(v, message):
    length = np.linalg.norm(v)
    if length < 1e-7:
        raise ValueError(message)
    return v / length


def _turn(a, b, message):
    """Shortest rotation between two directions; retain the authored twist."""
    a, b = _unit(a, message), _unit(b, message)
    x, y, z = np.cross(a, b)
    k = np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])
    if 1 + a @ b < 1e-8:
        raise ValueError(message)
    return np.eye(3) + k + k @ k / (1 + a @ b)


def _retime(source, parents, beats):
    # Blend orientations on SO(3) by polar projection. Rebuild each joint
    # from its parent-local translation so the intermediate arcs stay attached.
    timeline = np.arange(beats[-1][1] + 1)
    dst, src, *offsets = np.asarray([row[1:] for row in beats], float).T
    times = np.interp(timeline, dst, src)
    lo = np.floor(times).astype(int)
    hi = np.ceil(times).astype(int)
    f = (times - lo)[:, None, None, None]
    world = source[lo].copy()
    mid = np.flatnonzero(hi != lo)
    if len(mid):
        a, b, t = source[lo[mid]], source[hi[mid]], f[mid]
        ra, rb = a[..., :3], b[..., :3]
        if np.any((ra * rb).sum(axis=(-2, -1)) < -1 + 1e-8):
            raise ValueError("Ambiguous half turn. Author another intermediate rotation")
        u, _, vt = np.linalg.svd(ra + t * (rb - ra))
        rotation = u @ vt
        world[mid, :, :, :3] = rotation
        world[mid, 0, :, 3:] = a[:, 0, :, 3:] + t[:, 0] * (b[:, 0, :, 3:] - a[:, 0, :, 3:])
        for j, p in enumerate(parents[1:], 1):
            da = ra[:, p].transpose(0, 2, 1) @ (a[:, j, :, 3:] - a[:, p, :, 3:])
            db = rb[:, p].transpose(0, 2, 1) @ (b[:, j, :, 3:] - b[:, p, :, 3:])
            world[mid, j, :, 3:] = world[mid, p, :, 3:] + rotation[:, p] @ (da + t[:, 0] * (db - da))
    i = np.searchsorted(dst, timeline, side="right").clip(1, len(dst)-1)
    phase = (timeline - dst[i-1]) / (dst[i] - dst[i-1])
    ease = phase**2 * (3 - 2*phase)
    return world, [v[i-1] + ease * (v[i] - v[i-1]) for v in offsets]


def _target(sole, start, end, speed, loop):
    """Preserve loop entry for wrapped stances, otherwise anchor touchdown. Blend the correction away across the free arc."""
    n = len(sole)
    ticks = np.arange(start, end+1)
    delta = np.zeros_like(sole)
    anchor = n if end >= n else start
    delta[ticks % n] = sole[anchor % n] - sole[ticks % n]
    delta[ticks % n, 1] += (ticks-anchor) * speed
    delta[ticks % n, 2] -= sole[anchor % n, 2]
    if loop:
        span = start + n - end
        free = np.arange(end + 1, start + n)
        s = (free-end) / span
        # Match the slope of the displacement at lift and landing.
        d0 = delta[end % n] - delta[(end-1) % n]
        d1 = delta[(start+1) % n] - delta[start]
        delta[free % n] = ((1-s)**2*(1+2*s))[:, None]*delta[end % n] + (
            s*s*(3-2*s))[:, None]*delta[start] + span*(
            (s*(1-s)**2)[:, None]*d0 - (s*s*(1-s))[:, None]*d1)
    else:
        for first, last in ((0, start), (end, n-1)):
            if last > first:
                s = np.linspace(0, 1, last-first+1)[:, None]
                delta[first:last+1] = delta[first] + s*s*(3-2*s)*(delta[last]-delta[first])
    return delta


def _solve(frame, chain, rest, ankle, where):
    hip, knee, foot = chain
    h, k, a = frame[hip], frame[knee], frame[foot]
    upper = h[:, :3] @ (rest[knee]-rest[hip])
    lower = k[:, :3] @ (rest[foot]-rest[knee])
    l1, l2 = np.linalg.norm(upper), np.linalg.norm(lower)
    d = ankle - h[:, 3]
    length = np.linalg.norm(d)
    if not abs(l1-l2) + 1e-7 < length < l1+l2 - 1e-7:
        raise ValueError(f"{where} reach {length:.4f} outside bent range "
                         f"({abs(l1-l2):.4f}, {l1+l2:.4f}). Reduce load or shorten stance")
    axis = d/length
    error = f"{where} ambiguous bend. Add a bent intermediate knee pose"
    pole = _turn(upper+lower, axis, error) @ upper
    pole = _unit(pole - axis*(axis @ pole), error)
    along = (l1*l1 - l2*l2 + length*length)/(2*length)
    bent = along*axis + np.sqrt(max(0., l1*l1-along*along))*pole
    h[:, :3] = _turn(upper, bent, error) @ h[:, :3]
    k[:, :3] = _turn(lower, d-bent, error) @ k[:, :3]
    k[:, 3] = h[:, 3] + bent
    a[:, 3] = ankle


def edit_clip(role, source, names, parents, rest, ids, relative, plan, loop):
    """Return revised matrices and the probes needed to check actual encoded keys."""
    if (not isinstance(plan, dict) or set(plan) - {"beats","feature","plants","speed","scale","seat"}
            or not {"feature","beats"} <= set(plan)):
        raise ValueError(f"{role} needs feature and beats. Optional plants, speed, scale and seat")
    feature = plan["feature"]
    if feature not in names or not np.any(ids == names.index(feature)):
        raise ValueError(f"{role} feature must own vertices")
    probe = names.index(feature)
    subtree = {probe}
    for j, p in enumerate(parents):
        if p in subtree:
            subtree.add(j)
    seat = plan.get("seat")
    if "seat" in plan and (seat not in names or names.index(seat) in subtree
                           or not np.any(ids == names.index(seat))):
        raise ValueError(f"{role} seat must own vertices outside the feature subtree")
    beats = plan["beats"]
    if not isinstance(beats, list) or not 2 <= len(beats) <= 400:
        raise ValueError(f"{role} needs 2..400 beats")
    labels = set()
    last = [-1, -1]
    for row in beats:
        if (not isinstance(row, list) or len(row) != 5 or not isinstance(row[0], str)
                or not row[0].strip() or row[0] in labels
                or any(type(x) is not int or not y < x < 400 for x,y in zip(row[1:3], last))
                or not all(map(_number, row[3:])) or (probe == 0 and row[4])):
            raise ValueError(f"{role} expected unique [label, increasing output, increasing source, "
                             "root dz, extra feature dz]. No extra lift on root")
        labels.add(row[0])
        last = row[1:3]
    if beats[0][1:3] != [0,0] or last[1] != len(source)-1:
        raise ValueError(f"{role} span the entire source starting at [0,0]")
    if loop and beats[0][3:] != beats[-1][3:]:
        raise ValueError(f"{role} match end offsets across loop")
    scale, speed = plan.get("scale", 1), plan.get("speed", 0)
    plants = plan.get("plants", {})
    if (not _number(scale) or scale < 1/128 or not _number(speed)
            or not isinstance(plants, dict) or (speed and not plants)):
        raise ValueError(f"{role} use a positive scale ratio, finite speed and named plants")
    world, (body, lift) = _retime(source, parents, beats)
    n = len(world)
    world[:, :, 2, 3] += body[:, None]
    world[:, sorted(subtree), 2, 3] += lift[:, None]
    contacts = {}
    for name, interval in plants.items():
        if (name not in names or not isinstance(interval,list) or len(interval) != 2
                or any(type(t) is not int for t in interval)
                or not 0 <= interval[0] < n or not interval[0] < interval[1] <
                (interval[0]+n if loop else n)):
            raise ValueError(f"{role} {name} needs inclusive [touchdown, release] within one stride")
        a = names.index(name)
        k = parents[a]
        h = parents[k]
        if (h <= 0 or list(parents).count(h) != 1 or list(parents).count(k) != 1
                or a in parents or not np.any(ids == a)
                or (np.any(lift) and a in subtree)):
            raise ValueError(f"{role} {name} needs a separate unbranched hip-knee-foot below root")
        vertices = np.flatnonzero(ids == a)
        start, end = interval
        vertex = int(vertices[np.argmin(relative[vertices] @ world[start,a,2,:3])])
        contacts[name] = (vertex, start, end)
        ankle = world[:,a,:,3].copy()
        ankle[:,2] -= body
        sole = ankle + world[:,a,:,:3] @ relative[vertex]
        targets = ankle + _target(sole, start, end, speed/scale, loop)
        for t, frame in enumerate(world):
            _solve(frame, (h,k,a), rest, targets[t], f"{role} {name} cycle {t}")
    return world, dict(beats=beats, feature=feature, probe=probe, contacts=contacts,
                       speed=speed, scale=scale, names=names, seat=seat,
                       root_z=world[:,0,2,3].copy())


def inspect_edit(source, relative, decoded, ids, keys, edit, loop):
    """Compare f32 skin keys and linear playback of quantized samples, in builder axes."""
    scale = edit["scale"]
    mask = ids == edit["probe"]
    def heights(z):
        return (z.max(1)+z.min(1))*.5
    bone = source[:,edit["probe"]]
    pre = heights(bone[:,2,:3] @ relative[mask].T + bone[:,2,3:])
    post = heights(-decoded[:,mask,1])
    snapped = heights(-np.rint(decoded[:,mask,1]))
    report = dict(feature=edit["feature"], scale=scale, speed=edit["speed"], beats=[], plants={})
    for label, dst, src, root, extra in edit["beats"]:
        rise = float(post[dst]-post[0])
        report["beats"].append(dict(label=label, source=src, cycle=dst, ms=dst*20,
            root_dz=root, extra_dz=extra, root_rise=float(edit["root_z"][dst]-edit["root_z"][0]),
            source_rise=float(pre[src]-pre[0]),
            rise=rise, sampled_rise=float(snapped[dst]-snapped[0]),
            sampled_key=dst in keys))
    def peak(data):
        i = int(data.argmax())
        return dict(cycle=i, value=float(data[i]))
    report["feature_peak"] = peak(post-post[0])
    if edit["seat"] is not None:
        seat = ids == edit["names"].index(edit["seat"])
        gap = decoded[:,seat,1].min(1) - decoded[:,mask,1].max(1)
        report["seat"] = dict(joint=edit["seat"], max_vertical_gap=peak(gap),
                              sampled_max_vertical_gap=peak(np.rint(decoded[:,seat,1].min(1)) -
                                                            np.rint(decoded[:,mask,1].max(1))))
        if gap.max() > 0:
            report["seat"]["advice"] = "Separated vertically. Reduce extra lift or extend the sliding support."
    steps = np.zeros(len(decoded))
    worst = np.zeros(len(decoded), dtype=int)
    for i in range(0 if loop else 1, len(decoded)):
        distances = np.linalg.norm(decoded[i]-decoded[i-1], axis=1)
        worst[i] = distances.argmax()
        steps[i] = distances[worst[i]]
    report["max_vertex_step"] = peak(steps)
    vertex = int(worst[steps.argmax()])
    report["max_vertex_step"].update(vertex=vertex, joint=edit["names"][ids[vertex]])
    if not loop:
        report["last_key"] = len(decoded)-1
    report["end_to_start_max"] = float(np.linalg.norm(decoded[-1]-decoded[0],axis=1).max())
    for name,(vertex,start,end) in edit["contacts"].items():
        ticks = np.arange(start, end+1)
        index = ticks % len(decoded)
        def drift(p):
            path = p*scale
            path[:,1] -= edit["speed"] * (ticks-start)
            slip = np.linalg.norm(path[:,:2]-path[0,:2],axis=1)
            i, j = int(slip.argmax()), int(np.abs(path[:,2]).argmax())
            return dict(slip=float(slip[i]), cycle=int(index[i]),
                        floor_z=float(path[j,2]), floor_cycle=int(index[j]))
        # Same output clock as the correction. A different source duration is
        # not directly comparable, so omit the unwarped contact comparison.
        bone = source[:,ids[vertex]]
        before = bone[:,:,:3] @ relative[vertex] + bone[:,:,3]
        values = decoded[:,vertex][:,[0,2,1]] * [1.,1.,-1.]
        xp = keys + ([len(values)] if loop else [])
        samples = np.rint(values[np.array(xp)%len(values)])
        lerp = np.column_stack([np.interp(index, xp, axis) for axis in samples.T])
        report["plants"][name] = dict(vertex=vertex, interval=[start,end],
            anchor=0 if end >= len(values) else start,
            native=drift(values[index]), sampled_linear=drift(lerp),
            source=drift(before[index]) if len(source)==len(values) else None)
    return report
