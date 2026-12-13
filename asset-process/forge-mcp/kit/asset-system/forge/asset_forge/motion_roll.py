"""A grounded roll on posed geometry with contact transfer at each sample."""
import numpy as np


def roll_fall(world, posed, spec, ids, names):
    """Apply a side roll in builder space after stance release."""
    if not isinstance(spec,dict) or set(spec)!={"keys","support"}:
        raise ValueError("roll needs keys and support")
    keys = np.asarray(spec["keys"],float)
    if (keys.ndim!=2 or keys.shape[1]!=2 or len(keys)<2 or not np.isfinite(keys).all()
            or np.any(np.diff(keys[:,0])<=0) or np.any(keys[:,0]%1!=0)
            or keys[0,0]<0 or keys[-1,0]>=len(world)
            or keys[0,1]!=0 or np.abs(keys[:,1]).max()>150):
        raise ValueError("Use ordered [cycle, signed degrees] from zero angle, at most 150 degrees")
    support = spec["support"]
    if not isinstance(support,list) or not support or any(j not in names for j in support):
        raise ValueError("Name the permitted final bearing joints")
    first,last = keys[[0,-1],0].astype(int)
    if abs(posed[first,:,2].min())>.01:
        raise ValueError("Start the roll on the ground")
    phase = np.zeros(len(world))
    phase[last:] = keys[-1,1]
    for (a,start),(b,end) in zip(keys,keys[1:]):
        u = np.arange(b-a)/(b-a)
        phase[int(a):int(b)] = start+(end-start)*u*u*(3-2*u)
    if np.abs(np.diff(phase)).max()>9:
        raise ValueError("Give the roll more cycles to transfer its weight")
    rotations = np.deg2rad(phase)
    bearings,offsets = [],[]
    offset = 0.
    prior = posed[first].copy()
    for t in range(first,len(world)):
        angle = rotations[t]
        c,s = np.cos(angle),np.sin(angle)
        r = np.array([[c,0,s],[0,1,0],[-s,0,c]])
        raw = posed[t]@r.T
        floor = raw[:,2].min()
        # Select the vertex nearest contact across both frames. Keep its
        # lateral coordinate fixed as the load transfers from toe to flank.
        pivot = (prior[:,2]+raw[:,2]).argmin()
        offset = prior[pivot,0]-raw[pivot,0]
        delta = np.array([offset,0.,-floor])
        posed[t] = prior = raw+delta
        world[t,:,:,:3] = r@world[t,:,:,:3]
        world[t,:,:,3] = world[t,:,:,3]@r.T+delta
        lowest = int(raw[:,2].argmin())
        joint = names[ids[lowest]]
        if t>=last and joint not in support:
            raise ValueError(f"death cycle {t} finishes on {joint}. Check the side and load-bearing surface")
        bearings.append(joint)
        offsets.append([float(offset),float(-floor)])
    return dict(begin=int(first),settle=int(last),bearings=bearings,offsets=offsets)
