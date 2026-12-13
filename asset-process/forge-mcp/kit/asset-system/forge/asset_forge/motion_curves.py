"""Read the compiler's dense, unit-span Archive 22 Hermite channels.

Only this fixed output profile is supported. Never use on arbitrary stock data.
"""
import struct

import numpy as np


def channels(raw, bones, count, loop):
    n = count + int(loop)
    record = np.dtype([("t",">i2"),("value",">f4"),("in_x",">f4"),
                       ("in_y",">f4"),("out_x",">f4"),("out_y",">f4")])
    curve = np.dtype([("kind","u1"),("target","u1"),("axis","u1"),("size",">u2"),
                      ("format",">u4"),("keys",record,n)])
    if (len(raw)!=10+curve.itemsize*6*bones or
            struct.unpack_from(">HHBH",raw,3)!=(0,count,0,6*bones)):
        raise ValueError("Expected a dense Forge curve set")
    curves = np.frombuffer(raw,curve,offset=10).reshape(bones,6)
    keys = curves["keys"].transpose(2,0,1)
    if (np.any(curves["kind"]!=1) or np.any(curves["format"]!=0)
            or np.any(curves["target"]!=64+np.arange(bones)[:,None])
            or np.any(curves["axis"]!=np.arange(1,7)) or np.any(curves["size"]!=n)
            or np.any(keys["t"]!=np.arange(n)[:,None,None])
            or np.any(keys["in_x"]!=1) or np.any(keys["out_x"]!=1)
            or any(not np.isfinite(keys[k]).all() for k in ("value","out_y","in_y"))):
        raise ValueError("Noncanonical key layout")
    return keys


def between(keys,u):
    a,b = keys[:-1],keys[1:]
    return ((1-u)**2*((1+2*u)*a["value"].astype(float)+u*a["out_y"].astype(float))+
            u*u*((3-2*u)*b["value"].astype(float)-(1-u)*b["in_y"].astype(float)))


def _handle_bound(coeff):
    """Enclose the vector cubic in the hulls of eight Bezier subcurves."""
    u=np.linspace(0.,1.,9)
    pos=np.column_stack([u*(1-u)**2,-(1-u)*u*u])
    step=np.column_stack([(1-u)*(1-3*u),u*(3*u-2)])/24
    hull=np.vstack([pos,(pos+step)[:-1],(pos-step)[1:]])
    return np.linalg.norm(np.einsum('pi,ijk->pjk',hull,coeff),axis=2).max(axis=0)


def seat_tangents(raw,parents,world,decoded,ids,feet,skin,rotations):
    """Fit a level, linearly travelling sole between two grounded endpoints."""
    data=bytearray(raw)
    keys=channels(data,len(parents),len(world),True)
    u=np.arange(1,8)/8
    basis=np.column_stack([u*(1-u)**2,-(1-u)*u*u])
    report,work={},{}
    for name,i in feet.items():
        if i in parents or parents[i]<0 or not np.any(ids==i):
            raise ValueError(f"{name} must be a terminal joint with a rigid sole")
        sole=ids==i
        ground=np.abs(decoded[:,sole,1].max(axis=1))<.0001
        intervals=np.flatnonzero(ground & np.roll(ground,-1))
        if not len(intervals):
            raise ValueError(f"{name} has no grounded walk interval")
        if np.max(np.abs(world[ground,i,:,:3]-np.eye(3)))>1.e-5:
            raise ValueError(f"{name} must stay level during stance")
        work[i]=(intervals,sole,np.zeros((len(u),len(world),3)),np.zeros((len(u),len(world))))
    # All selected bones are leaves, so a single skin pass serves all feet.
    for k,phase in enumerate(u):
        tracks=between(keys,phase)
        rot=rotations(tracks)
        for j,p in enumerate(parents[1:],1):
            rot[:,j]=rot[:,p]@rot[:,j]
        for left in range(0,len(tracks),12):
            idx=np.arange(left,min(left+12,len(tracks)))
            pos=skin(tracks[idx])
            for i,(_,sole,error,height) in work.items():
                expected=(1-phase)*decoded[idx][:,sole]+phase*decoded[(idx+1)%len(world)][:,sole]
                shift=(expected-pos[:,sole]).mean(axis=1)
                shift[:,1]=-pos[:,sole,1].max(axis=1)
                height[k,idx]=shift[:,1]
                # Cache to Maya, then world to parent at this exact probe time.
                error[k,idx]=np.einsum('ti,tij->tj',shift*[1.,-1.,-1.],rot[idx,parents[i]])
    for name,i in feet.items():
        intervals,_,error,height=work[i]
        coeff=np.linalg.lstsq(basis,error[:,intervals].reshape(len(u),-1),rcond=None)[0].reshape(2,-1,3)
        bound=_handle_bound(coeff)
        if bound.max()>1.5:
            raise ValueError(f"Repose the takeoff or landing of {name} near {intervals[bound.argmax()]}")
        keys["out_y"][intervals,i,3:]+=coeff[0]
        keys["in_y"][intervals+1,i,3:]+=coeff[1]
        report[name]=dict(intervals=intervals.tolist(),prior_height_error=float(np.abs(height[:,intervals]).max()),
                          prior_displacement=float(np.linalg.norm(error[:,intervals],axis=2).max()),
                          local_translation_bound=float(bound.max()))
    return bytes(data),report


def guard_floor(raw, parents, count, loop, skin):
    """Correct only subcycle tangents. No change to sampled positions.

    The root carries a small vertical correction. Its opposing tangent changes
    form 4u(1-u) over each interval. Check again after f32 serialization.
    """
    data = bytearray(raw)
    keys = channels(data,len(parents),count,loop)
    def probe():
        needed = np.zeros(len(keys)-1)
        for u in (.125,.25,.375,.5,.625,.75,.875):
            tracks = between(keys,u)
            for i in range(0,len(tracks),12):
                y = skin(tracks[i:i+12])[:,:,1].max(axis=1)
                end = i+len(y)
                needed[i:end] = np.maximum(needed[i:end],y/(4*u*(1-u)))
        return needed
    correction = probe()
    correction[correction<1.e-4] = 0.
    if correction.max() > .49:
        raise ValueError(f"Subcycle floor error near {correction.argmax()}. Repose before correction")
    correction[correction>0] += .0001
    keys["out_y"][:-1,0,4] += 4*correction
    keys["in_y"][1:,0,4] -= 4*correction
    remaining = probe()
    if remaining.max()>.00011:
        raise ValueError("Subcycle correction lost at float precision")
    return bytes(data),dict(max_lift=float(correction.max()),interval=int(correction.argmax()),
                            changed=int(np.count_nonzero(correction)),subdivisions=8,
                            residual_bound_at_probes=float(remaining.max()))
