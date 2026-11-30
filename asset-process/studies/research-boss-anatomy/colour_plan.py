"""Question 4's colour triad, measured: on the opaque body, how much surface is the quiet MASS (the largest hue family's
mid tones), the DARK ANCHOR (lightness under 20 of 127, any hue), and the ACCENT (saturation 5+ and lightness 30+, outside
the main family, or the main family's brightest saturated tones), and WHERE (by region) each lives.
usage: colour_plan.py -> data/colour-plan.json"""
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import *
from segment import segment
BODY = ['head', 'torso', 'arms', 'legs', 'props']

def plan(key):
    s = segment(key); m = s['m']; ok = s['drawn'] & np.isin(s['region'], BODY)
    area, _, _ = face_geometry(m['V'], m['F'])
    C = m['C'][ok]; a = area[ok]; reg = s['region'][ok]; T = a.sum()
    H = np.array([hsl(c)[0] for c in C]); S = np.array([hsl(c)[1] for c in C]); L = np.array([hsl(c)[2] for c in C])
    # hue families: 8 sectors of 8 hue steps, unsaturated (s <= 1) apart
    fam = np.where(S <= 1, -1, H // 8)
    fs = collections.Counter(); [fs.update({int(f): float(x)}) for f, x in zip(fam, a)]
    main = max((f for f in fs if f >= 0), key=lambda f: fs[f], default=-1)
    dark = L < 20
    accent = (~dark) & (S >= 5) & (L >= 30) & ((fam != main) | (L >= np.quantile(L[fam == main], .9) if (fam == main).any() else True))
    mass = (~dark) & (~accent)
    def where(mask):
        tot = a[mask].sum()
        return {r: float(a[mask & (reg == r)].sum() / tot) for r in BODY if tot and (mask & (reg == r)).any()}
    # accent concentration: share of a region's surface that is accent, relative to the body average
    conc = {r: float((a[accent & (reg == r)].sum() / max(a[reg == r].sum(), 1e-9)) / max(a[accent].sum() / T, 1e-9)) for r in BODY if (reg == r).any() and a[accent].sum() > 0}
    return dict(mass=float(a[mass].sum() / T), dark=float(a[dark].sum() / T), accent=float(a[accent].sum() / T),
                main_family_share=float(fs[main] / T) if main >= 0 else 0.0, grey_share=float(fs[-1] / T),
                light_med=float(np.median(np.repeat(L, 1))), accent_where=where(accent), dark_where=where(dark), accent_concentration=conc)

if __name__ == '__main__':
    out = {k: plan(k) for k in list(BOSSES) + list(OURS)}
    jdump(DATA / 'colour-plan.json', out)
    for k, v in out.items():
        top = max(v['accent_concentration'], key=v['accent_concentration'].get) if v['accent_concentration'] else '-'
        print(f"{k:10s} mass {v['mass']:.2f} dark {v['dark']:.2f} accent {v['accent']:.2f} main fam {v['main_family_share']:.2f} accent densest on {top} x{v['accent_concentration'].get(top, 0):.1f}")
