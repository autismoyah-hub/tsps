"""n5lib.py: TRELLIS.2 master -> OSRS native model, the numeric half of the N5 pipeline.  STATUS: UNTESTED.
Venv Python 3.13 (numpy, scipy, Pillow, OpenCV).  Run scripts with -I -B.
Coordinates: Blender axes in game units (x across, y depth with the front at -y, z up, ground z=0)."""
import json, math, heapq, colorsys, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
HERE = Path(__file__).resolve().parent
WORK = HERE / 'work'
Image.MAX_IMAGE_PIXELS = None

# ------------------------------------------------------------------ geometry helpers
def face_geom(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a); ar = np.linalg.norm(n, axis=1) / 2
    nn = n / np.maximum(2 * ar, 1e-12)[:, None]
    return (a + b + c) / 3, nn, ar

def edges_of(F):
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    fid = np.tile(np.arange(len(F)), 3)
    return E, fid

def face_adjacency(F):
    """pairs of faces sharing an (undirected) edge -> (fa, fb, va, vb) arrays (edges with exactly two faces)."""
    E, fid = edges_of(F); Es = np.sort(E, 1)
    key = Es[:, 0].astype(np.int64) * (int(F.max()) + 1) + Es[:, 1]
    o = np.argsort(key, kind='stable'); k = key[o]
    _, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
    first = np.r_[True, k[1:] != k[:-1]]
    j = np.nonzero(first & (cnt[inv] == 2))[0]
    return fid[o][j], fid[o][j + 1], Es[o][j, 0], Es[o][j, 1]

def topo(V, F):
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    _, cnt = np.unique(E, axis=0, return_counts=True)
    n = len(V); g = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n))
    lab = connected_components(g, directed=False)[1][F[:, 0]]
    sizes = np.sort(np.bincount(lab)[np.unique(lab)])[::-1]
    c, nrm, ar = face_geom(V, F)
    a, b, cc = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    L = np.stack([np.linalg.norm(a - b, axis=1), np.linalg.norm(b - cc, axis=1), np.linalg.norm(cc - a, axis=1)], 1)
    h = 2 * ar / np.maximum(L.max(1), 1e-9)
    sliver = (L.max(1) / np.maximum(h, 1e-9)) > 6          # HEAVY-RESEARCH-SYNTHESIS definition: edge/height > 6
    return dict(verts=int(len(np.unique(F))), tris=int(len(F)), open_edges=int((cnt == 1).sum()),
                nonmanifold_edges=int((cnt > 2).sum()), shells=int(len(sizes)), biggest_shells=sizes[:5].tolist(),
                sliver_share=float(sliver.mean()), degenerate=int((ar < 1e-6).sum()),
                area_ratio_p95_p5=float(np.percentile(ar, 95) / max(np.percentile(ar, 5), 1e-9)))

# ------------------------------------------------------------------ texture sampling
def load_tex(boss):
    W = WORK / boss
    A = np.asarray(Image.open(W / 'Image_0.png').convert('RGB'), np.float32) / 255
    M = np.asarray(Image.open(W / 'Image_1.png').convert('RGB'), np.float32) / 255
    return A, M

def bilinear(img, uv):
    h, w = img.shape[:2]
    x = np.clip(uv[:, 0] % 1.0 * w - .5, 0, w - 1.001); y = np.clip((1 - uv[:, 1] % 1.0) * h - .5, 0, h - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy
            + img[y0 + 1, x0 + 1] * fx * fy)

BARY = np.array([[1/3, 1/3, 1/3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6]])
def sample_faces(UV, A, M):
    """mean base colour (sRGB 0..1) and ORM of each face from 4 barycentric UV samples."""
    rgb = np.zeros((len(UV), 3)); orm = np.zeros((len(UV), 3))
    for b in BARY:
        uv = (UV * b[None, :, None]).sum(1)
        rgb += bilinear(A, uv); orm += bilinear(M, uv)
    return rgb / len(BARY), orm / len(BARY)

def surface_points(V, F, per=4):
    pts = []; fid = []
    for b in BARY[:per]:
        pts.append((V[F] * b[None, :, None]).sum(1)); fid.append(np.arange(len(F)))
    return np.concatenate(pts), np.concatenate(fid)

def transfer(Vs, Fs, Vt, Ft, *attrs, k=4):
    """per target face: area-free mean of the attribute over the k nearest source surface samples of 4 target points."""
    pts, fid = surface_points(Vs, Fs); tree = cKDTree(pts)
    q, qf = surface_points(Vt, Ft)
    _, j = tree.query(q, k=k)
    src = fid[j]                                     # (nq, k)
    out = []
    for a in attrs:
        val = a[src].mean(1)
        acc = np.zeros((len(Ft),) + a.shape[1:]); np.add.at(acc, qf, val)
        out.append(acc / 4)
    return out, src, qf

def transfer_label(Vs, Fs, Ls, Vt, Ft, nlab, k=4):
    pts, fid = surface_points(Vs, Fs); tree = cKDTree(pts)
    q, qf = surface_points(Vt, Ft); _, j = tree.query(q, k=k)
    votes = np.zeros((len(Ft), nlab)); np.add.at(votes, (np.repeat(qf, k), Ls[fid[j]].ravel()), 1)
    return votes.argmax(1), votes

# ------------------------------------------------------------------ colour
def srgb_to_lab(rgb):
    import cv2
    return cv2.cvtColor(rgb.reshape(-1, 1, 3).astype(np.float32), cv2.COLOR_RGB2Lab).reshape(-1, 3)

def rgb_to_osrs(rgb):
    """nearest packed OSRS HSL (h 0..63, s 0..7, l 0..127) of sRGB 0..1 colours, via the client's own HSL->RGB."""
    out = np.zeros(len(rgb), int)
    for i, (r, g, b) in enumerate(rgb):
        h, l, s = colorsys.rgb_to_hls(float(r), float(g), float(b))
        out[i] = (int(h * 64) % 64 << 10) | (min(7, int(round(s * 7))) << 7) | min(127, max(0, int(round(l * 127))))
    return out

def osrs_to_rgb(c):
    c = np.asarray(c); h, s, l = (c >> 10) & 63, (c >> 7) & 7, c & 127
    return np.array([colorsys.hls_to_rgb((hh + .5) / 64, ll / 127, ss / 7) for hh, ss, ll in zip(h, s, l)])

def pack(h, s, l):
    return (np.asarray(h, int) << 10) | (np.asarray(s, int) << 7) | np.clip(np.asarray(l, int), 0, 127)

# ------------------------------------------------------------------ diagnostic rasteriser (NOT the game client)
def view_matrix(yaw_deg, pitch_deg):
    """camera looking at the model from yaw (0 = from the front, -y side; +90 = from +x) and pitch above horizon."""
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    fwd = np.array([-math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), -math.sin(p)])   # view direction
    right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    return np.stack([right, up, fwd])

def raster(V, F, rgb, yaw=-35, pitch=18, size=600, wire=None, shade=True, box=None, bg=(40, 42, 44), pad=0.06):
    """painter's-algorithm orthographic picture: per-face colour, simple top light; optional wire colour."""
    from PIL import ImageDraw
    R = view_matrix(yaw, pitch); P = V @ R.T
    sel = np.unique(F) if box is None else None
    lo = P[np.unique(F), :2].min(0) if box is None else np.array(box[:2]); hi = P[np.unique(F), :2].max(0) if box is None else np.array(box[2:])
    span = (hi - lo).max() * (1 + 2 * pad); ctr = (lo + hi) / 2
    s = size / span
    XY = np.stack([(P[:, 0] - ctr[0]) * s + size / 2, size / 2 - (P[:, 1] - ctr[1]) * s], 1)
    c, n, ar = face_geom(V, F); nv = n @ R.T
    front = nv[:, 2] < 0
    depth = (P[F, 2]).mean(1)
    order = np.argsort(-depth)
    col = np.clip(np.asarray(rgb, float), 0, 1)
    if shade:
        k = 0.55 + 0.45 * np.clip(-nv[:, 2], 0, 1) * 0.6 + 0.4 * np.clip(n[:, 2], -1, 1) * 0.25
        col = np.clip(col * k[:, None] * 1.25, 0, 1)
    im = Image.new('RGB', (size, size), bg); d = ImageDraw.Draw(im)
    for i in order:
        if not front[i] and wire is None: continue
        pts = [tuple(XY[j]) for j in F[i]]
        d.polygon(pts, fill=tuple(int(255 * x) for x in col[i]), outline=wire if wire else None)
    return im

# ------------------------------------------------------------------ role classification
def lab_feats(rgb):
    lab = srgb_to_lab(np.asarray(rgb, np.float32))
    L, a, b = lab[:, 0], lab[:, 1], lab[:, 2]
    return L, np.hypot(a, b), np.degrees(np.arctan2(b, a)) % 360

def classify(rgb, rules, roles):
    """first matching rule wins; rule = (role, dict of bounds on L, C, H (degrees, may wrap: Hlo > Hhi))."""
    L, C, H = lab_feats(rgb); out = np.full(len(rgb), roles.index(rules[-1][0]))
    done = np.zeros(len(rgb), bool)
    for role, b in rules:
        m = ~done
        if 'L' in b: m &= (L >= b['L'][0]) & (L < b['L'][1])
        if 'C' in b: m &= (C >= b['C'][0]) & (C < b['C'][1])
        if 'H' in b:
            lo, hi = b['H']; m &= ((H >= lo) & (H < hi)) if lo <= hi else ((H >= lo) | (H < hi))
        out[m] = roles.index(role); done |= m
    return out

def smooth_labels(V, F, lab, nlab, iters=4, min_area=0.0, keep_small=(), small_frac=0.25):
    """area-weighted majority vote over edge neighbours, then dissolve connected label islands below min_area
    (roles in keep_small use a quarter of min_area: eyes and visor slits are small on purpose)."""
    fa, fb, _, _ = face_adjacency(F)
    _, _, ar = face_geom(V, F); lab = lab.copy()
    for _ in range(iters):
        votes = np.zeros((len(F), nlab)); np.add.at(votes, (np.arange(len(F)), lab), ar * 1.5)
        np.add.at(votes, (fa, lab[fb]), ar[fb]); np.add.at(votes, (fb, lab[fa]), ar[fa])
        lab = votes.argmax(1)
    for _ in range(6):
        same = lab[fa] == lab[fb]
        g = coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F)))
        nc, comp = connected_components(g, directed=False)
        carea = np.bincount(comp, ar, minlength=nc)
        lim = np.array([min_area * (small_frac if r in keep_small else 1) for r in range(nlab)])
        small = carea[comp] < lim[lab]
        if not small.any(): break
        # each small island takes the label that borders it most (by shared-edge count)
        votes = np.zeros((nc, nlab))
        d = lab[fa] != lab[fb]
        np.add.at(votes, (comp[fa[d]], lab[fb[d]]), 1); np.add.at(votes, (comp[fb[d]], lab[fa[d]]), 1)
        new = votes.argmax(1); ok = small & (votes[comp].sum(1) > 0)
        lab[ok] = new[comp[ok]]
    return lab
