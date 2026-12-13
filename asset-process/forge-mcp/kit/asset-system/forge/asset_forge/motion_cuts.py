"""Enumerate hard clip changes in the sampled body, without guessing host blends."""
import numpy as np


def cuts(streams, owner, names):
    """Measure switching a sampled clip at any cycle to the opening key of another."""
    result = {}
    for role, (sample, lengths) in streams.items():
        if role == "death":
            continue
        lengths = np.asarray(lengths, int)
        sample = np.asarray(sample, float)
        if len(sample) != len(lengths) or (lengths < 1).any():
            raise ValueError("Need one positive hold per sampled key")
        time = np.r_[0, np.cumsum(lengths)]
        ordinary = np.linalg.norm(np.diff(sample,axis=0),axis=2).max(axis=1)
        for dest, (other, _) in streams.items():
            if role == dest:
                continue
            target = np.asarray(other[0], float)
            dist = np.linalg.norm(sample-target,axis=2)
            worst = dist.max(axis=1)
            high = int(worst.argmax())
            low = int(worst.argmin())
            result[role+"->"+dest] = dict(
                largest=float(worst[high]), joint=names[owner[dist[high].argmax()]],
                window=[int(time[high]),int(time[high+1]-1)],
                best=float(worst[low]), best_window=[int(time[low]),int(time[low+1]-1)],
                last=float(worst[-1]), opening=float(worst[0]),
                normal_peak=float(ordinary.max(initial=0)),
                median=float(np.median(np.repeat(worst,lengths))))
    return result
