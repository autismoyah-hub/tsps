"""tipspeed.py : peak 3-D tip step per 20 ms cycle (% of idle top) for every attack in choreo.ATTACKS -> data/tipspeed.json.
Tip = the vertex with the longest path over the attack. Classic rigs move in held steps, so one displayed step can carry
several cycles of motion; that is what the player sees."""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R, choreo as C
out = {}
for key, atks in C.ATTACKS.items():
    P0, _ = R.pose(key, R.stand_sid(key), 0); top = P0[:, 1].max()
    for name, sid in atks:
        r = R.M.track(key, sid); pc = R.M.per_cycle(r); Ps = np.array([r['poses'][k] for k in pc])
        tip = int(np.argmax(np.linalg.norm(np.diff(Ps, axis=0), axis=2).sum(0)))
        st = np.linalg.norm(np.diff(Ps[:, tip], axis=0), axis=1) / top * 100
        # speed over the 3 cycles around the peak (smooths classic holds): what the eye integrates
        w3 = np.convolve(st, np.ones(3), 'valid') / 3
        out[f'{key}|{name}'] = dict(peak_step=round(float(st.max()), 1), peak_3c=round(float(w3.max()), 1))
        print(f'{key:9s} {name:30s} peak step {st.max():6.1f}%/c   3-cycle mean at peak {w3.max():5.1f}%/c')
R.jdump(R.DATA / 'tipspeed.json', out)
