"""posthoc_palette.py: POST-HOC descriptions after the pre-registered test failed (labelled post hoc; nothing here counts).

Looks at the pattern seen in data/palette.json: real bosses put saturated accents on a muted / dark base; several of ours
are coloured all over (or grey all over). Per subject (mean of the two views): chroma median C50, chroma p95 C95, the
accent spread C95 - C50, the share of pixels that are 'vivid' (C* >= 40), and the real band (min..max) of each.
Writes data/palette-posthoc.json and prints a table.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import palette_study as P

data = json.loads((P.DATA / "palette.json").read_text())
rows = {}
for name, v in data.items():
    per = []
    for yaw in P.YAWS:
        im = np.asarray(Image.open(P.PICS / f"{P.slug(name)}-{yaw}.png").convert("RGB"))
        m = np.asarray(Image.open(P.PICS / f"{P.slug(name)}-{yaw}-mask.png")) > 0
        lab = P.lab_of(im[m]); C = np.hypot(lab[:, 1], lab[:, 2])
        per.append(dict(C50=np.percentile(C, 50), C95=np.percentile(C, 95), spread=np.percentile(C, 95) - np.percentile(C, 50),
                        vivid=(C >= 40).mean(), L50=np.median(lab[:, 0])))
    rows[name] = dict(group=v["group"], kind=v["kind"], **{k: float(np.mean([p[k] for p in per])) for k in per[0]})
keys = ["C50", "C95", "spread", "vivid", "L50"]
band = {k: [min(r[k] for r in rows.values() if r["group"] == "real" and r["kind"] == "boss"),
            float(np.median([r[k] for r in rows.values() if r["group"] == "real" and r["kind"] == "boss"])),
            max(r[k] for r in rows.values() if r["group"] == "real" and r["kind"] == "boss")] for k in keys}
out = dict(note="POST HOC, not tested; real band = 10 real bosses min / median / max", band=band, subjects=rows)
(P.DATA / "palette-posthoc.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print("real boss band (min/median/max):", {k: [round(x, 2) for x in b] for k, b in band.items()})
for n, r in rows.items():
    flag = " ".join(k + ("<" if r[k] < band[k][0] else ">" if r[k] > band[k][2] else "") for k in keys if not band[k][0] <= r[k] <= band[k][2])
    print(f"{r['group']:5s} {r['kind']:4s} {n:22s} " + " ".join(f"{k} {r[k]:6.2f}" for k in keys) + ("   OUTSIDE real boss band: " + flag if flag else ""))
