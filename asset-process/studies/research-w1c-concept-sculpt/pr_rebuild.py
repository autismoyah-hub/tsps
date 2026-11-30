"""pr_rebuild.py: D0.5 proof. Re-author two real inlaid features with every technique our kit has used, and compare
each, pixel by pixel, with the real item drawn by the client (craft_pose, the live priority painter).  UNTESTED rules.

Features (found by pr_groups.py: accent faces clustered in space):
  TORVA  Torva platebody 26384, the chest gem: 16 faces, priority 3, inlaid flush in the chest plate.
  DIZANA Dizana's quiver 28951, the sun emblem on the quiver body: 26 faces, priority 10, inlaid flush.

Variants (every one built from the real mesh through OUR encoder, so only the feature's construction differs):
  inlay        the feature as a coplanar split of the skin, painted (= the real construction, re-encoded)
  blank        the feature faces repainted with their border colour (what the feature contributes at all)
  decal1       blank + a separate copy of the feature 1 u off the skin (the smallest offset integer units allow), same priority
  decal1+p     the same with priority +1
  decal0+p     blank + a coplanar duplicate (0 u) with priority +1 (a pure priority overlay)
  proud2       blank + the feature extruded 2 u with side walls (a raised boss)
  inlay-nocollar  the inlay with its bordering faces repainted to the body colour
Views: 3x close (front/rear 3/4 and side), 1x game, stand frame 0 and walk 819 frames 0-5.
Writes data/inlay-rebuild.json and work/pr/rb-*.png (PRIVATE).
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pr_common as C

FEATURES = {
    "torva": dict(item=26384, slot="body+arms", group_centre=(0.0, -149.6, -17.5), views=[("front 3/4", 192), ("side", 512), ("front", 0)], aim=150),
    "dizana": dict(item=28951, slot="cape", group_centre=(3.7, -140.5, 23.7), views=[("rear 3/4", 1216), ("rear", 1024), ("side", 1536)], aim=140),
}


def feature_faces(g, centre, radius=7.0):
    H = np.array([C.PF.hsl(c) for c in g["colors"]]); V = np.array(g["vertices"], float); F = np.array(g["faces"])
    cen = V[F].mean(1); bodyL = float(np.median(H[:, 2]))
    acc = (H[:, 2] >= max(bodyL + 25, 62)) | ((H[:, 1] >= 5) & (H[:, 2] >= max(bodyL + 10, 40)))
    acc_idx = np.nonzero(acc)[0]
    seed = acc_idx[np.argmin(np.linalg.norm(cen[acc_idx] - centre, axis=1))]
    sel = {int(seed)}; grow = True
    while grow:
        grow = False
        for q in acc_idx:
            if q not in sel and min(np.linalg.norm(cen[q] - cen[j]) for j in sel) < radius:
                sel.add(int(q)); grow = True
    # the faces of the same plane run that the accent sits in (dark gem cores inside the bright ring)
    edges = C.PF.face_adjacency(F)
    nb = {i: set() for i in range(len(F))}
    for fl in edges.values():
        for i in fl:
            nb[i].update(j for j in fl if j != i)
    sel = sorted(sel)
    border = sorted({j for i in sel for j in nb[i] if j not in sel})
    return np.array(sel), np.array(border), H, V, F


def variant(g, kind, feat, border, H, V, F):
    g = {k: list(v) for k, v in g.items()}
    N, area = C.PF.tri_normals(V, F)
    # border colour: the most common colour among bordering faces, by area
    bc = {}
    for j in border:
        bc[g["colors"][j]] = bc.get(g["colors"][j], 0) + area[j]
    border_colour = max(bc, key=bc.get)
    if kind == "inlay":
        return g
    if kind == "inlay-nocollar":
        body = int(np.median([g["colors"][j] for j in range(len(F)) if j not in set(feat)]))
        # body colour: most common colour by area outside the feature
        ac = {}
        for j in range(len(F)):
            if j not in set(feat):
                ac[g["colors"][j]] = ac.get(g["colors"][j], 0) + area[j]
        body = max(ac, key=ac.get)
        for j in border:
            g["colors"][j] = body
        return g
    orig = [g["colors"][i] for i in feat]
    for i in feat:
        g["colors"][i] = border_colour
    if kind == "blank":
        return g
    off = {"decal1": 1.0, "decal1+p": 1.0, "decal0+p": 0.0, "proud2": 2.0}[kind]
    dp = 1 if kind.endswith("+p") else 0
    vids = np.unique(F[feat].ravel())
    vn = np.zeros((len(V), 3))
    for i in feat:
        for v in F[i]:
            vn[v] += N[i] * area[i]
    newv = {}
    for v in vids:
        n = vn[v] / max(np.linalg.norm(vn[v]), 1e-9)
        p = V[v] + n * off
        newv[v] = len(g["vertices"])
        g["vertices"].append(tuple(int(round(x)) for x in p))
        g["vertex_skins"].append(g["vertex_skins"][v])
    def add_face(tri, colour, src):
        g["faces"].append(tri); g["colors"].append(colour); g["priorities"].append(g["priorities"][src] + dp)
        g["face_skins"].append(g["face_skins"][src]); g["alpha"].append(g["alpha"][src]); g["render_types"].append(g["render_types"][src])
        g["depth_bias"].append(g["depth_bias"][src])
    for i, c in zip(feat, orig):
        a, b, cc = F[i]
        add_face((newv[a], newv[b], newv[cc]), c, i)
    if kind == "proud2":            # side walls along the feature's outer boundary edges
        fs = set(feat.tolist())
        edges = C.PF.face_adjacency(F)
        for (u, v), fl in edges.items():
            inside = [f for f in fl if f in fs]
            if len(inside) == 1 and len(fl) > 1:
                f = inside[0]
                tri = list(F[f])
                k = tri.index(u)
                if tri[(k + 1) % 3] != v:
                    u, v = v, u
                add_face((u, v, newv[v]), border_colour, f); add_face((u, newv[v], newv[u]), border_colour, f)
    # integer rounding can merge offset vertices into the skin (off < 0.5): keep decal0+p coplanar by construction
    return g


def main():
    rec = {}
    for name, ft in FEATURES.items():
        g = C.real(ft["item"])
        feat, border, H, V, F = feature_faces(g, np.array(ft["group_centre"]))
        rec[name] = dict(item=ft["item"], feature_faces=int(len(feat)), border_faces=int(len(border)),
                         feature_priority=sorted(set(np.array(g["priorities"])[feat].tolist())),
                         border_L=sorted(set(H[border, 2].tolist())), feature_L=sorted(set(H[feat, 2].tolist())), variants={})
        kinds = ["inlay", "blank", "decal1", "decal1+p", "decal0+p", "proud2", "inlay-nocollar"]
        paths = {k: C.encode(variant(g, k, feat, border, H, V, F), C.W / f"rb-{name}-{k.replace('+', 'P')}.bin") for k in kinds}
        entries = [f"item:{ft['item']}"] + [f"model:{paths[k].as_posix()}@{ft['slot']}" for k in kinds]
        shots = {}
        for vlabel, yaw in ft["views"]:
            shots[f"3x {vlabel}"] = C.pose(entries, yaw, 1344, (520, 420), ft["aim"])
        shots["1x front"] = C.pose(entries, ft["views"][0][1], 256, (150, 150), 100)
        walk = []
        for fr in range(6):
            p = C.W / "walk.bmp"
            import subprocess, os
            args = [C.R.E.POSE, C.R.E.CACHE, p, "draw=actor", "zoom=984", "pitch=128", f"aim={ft['aim']}", f"yaw={ft['views'][0][1]}",
                    "cell=520x420", "seq=819", f"frames={fr}", *entries]
            subprocess.run([str(a) for a in args], check=True, capture_output=True, env={**os.environ, "CRAFT_FOCAL": "1344"})
            im = np.asarray(Image.open(p).convert("RGB"))
            walk.append([im[:, k * 520:(k + 1) * 520] for k in range(len(entries))])
        for k_i, k in enumerate(kinds, start=1):
            diffs = {}
            for s, ims in shots.items():
                diffs[s] = int((ims[0] != ims[k_i]).any(2).sum())
            diffs["walk 0-5 (sum)"] = int(sum((w[0] != w[k_i]).any(2).sum() for w in walk))
            rec[name]["variants"][k] = diffs
            print(name, k, diffs, flush=True)
        # save the 3x first-view row and the walk frame with the largest decal difference for the board
        row = shots[f"3x {ft['views'][0][0]}"]
        np.save(C.W / f"rb-{name}-row.npy", np.stack(row))
        np.save(C.W / f"rb-{name}-row1x.npy", np.stack(shots["1x front"]))
        np.save(C.W / f"rb-{name}-walk.npy", np.stack([np.stack(w) for w in walk]))
        rec[name]["kinds"] = kinds
    (HERE / "data/inlay-rebuild.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
