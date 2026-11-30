"""pr_forensics.py: how real Jagex meshes make crisp inlays, emblems, eyes, straps, rivets and glowing cores.  (W1-C D0.5)

For each real model (worn male item via tools/reencode_item.worn, or an NPC's combined models + recolours) it
records, from the cache bytes alone:
  priorities      per-face priority histogram (0-11) and whether the model carries per-face priorities at all
  depth offsets   faces with a non-zero per-face depth offset (decode_model depth_bias; encoder face_flags)
  alpha           translucent faces
  shells          connected parts (shared vertex index after the client's coordinate de-duplication)
  ACCENT CLUSTERS connected faces painted far brighter or more saturated than the body (emblems, eyes, gems,
                  glowing cores, trim). For each:
     construction  INLAID-FLUSH   welded into the skin, dihedral to its neighbours < 8 deg (a coplanar split)
                   INLAID-BEVEL   welded, 8-60 deg to its neighbours (a fold / bevelled step in one skin)
                   SHELL-PROUD    a separate part standing > 1.5 u off the nearest other surface
                   SHELL-DECAL    a separate part within 1.5 u of another surface (a sticker)
     collar        share of the faces bordering it (across shared edges) painted DARK (L <= 30 and >= 20 below it)
     relief        signed offset of the cluster from the plane of its bordering ring (u, + = outward)
     priority      cluster priority vs bordering faces (higher / equal / lower)
  DECAL PAIRS     faces of a small part lying within 1 u of, parallel to, another part's face: how priority and
                  depth offset order them.
Writes data/priority-inlay.json (PRIVATE: cache-derived) and prints a summary.
usage: P -I pr_forensics.py
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, math, sys, collections
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.path.insert(0, str(TF / "tools"))
import reencode_item as RI      # read-only use
import osrscache as OC

ARCH = Path(_AP.fix(r"<REFERENCE_ARCHIVE>"))

ITEMS = {  # family: [(name, id)]
    "shield": [("Avernic defender", 22322), ("Elidinis' ward (f)", 27251), ("Dragonfire shield", 11283), ("Dragonfire ward", 22002),
               ("Ancient wyvern shield", 21633), ("Twisted buckler", 21000), ("Spectral spirit shield", 12821),
               ("Arcane spirit shield", 12825), ("Elysian spirit shield", 12817), ("Malediction ward", 11924),
               ("Crystal shield", 23991), ("Toktz-ket-xil", 6524), ("Dragon defender", 12954)],
    "helm": [("Torva full helm", 26382), ("Justiciar faceguard", 22326), ("Oathplate helm", 30750), ("Radiant oathplate helm", 30777),
             ("Inquisitor's great helm", 24419), ("Masori mask (f)", 27235), ("Virtus mask", 26241), ("Ancestral hat", 21018),
             ("Neitiznot faceguard", 24271), ("Serpentine helm", 12931), ("Crystal helm", 23971), ("Armadyl helmet", 11826),
             ("Slayer helmet", 11864), ("Rune full helm", 1163)],
    "body": [("Torva platebody", 26384), ("Oathplate chest", 30753), ("Justiciar chestguard", 22327), ("Bandos chestplate", 11832),
             ("Armadyl chestplate", 11828), ("Masori body (f)", 27238), ("Inquisitor's hauberk", 24420), ("Virtus robe top", 26243),
             ("Ancestral robe top", 21021)],
    "back": [("Dizana's quiver", 28951), ("Infernal cape", 21295), ("Fire cape", 6570), ("Max cape", 13342), ("Ava's assembler", 22109),
             ("Mythical cape", 22114), ("Imbued saradomin cape", 21791)],
    "weapon": [("Twisted bow", 20997), ("Scythe of vitur", 22325), ("Tumeken's shadow", 27275), ("Osmumten's fang", 26219),
               ("Zaryte crossbow", 26374), ("Blade of saeldor", 23995), ("Voidwaker", 27690), ("Soulreaper axe", 28338),
               ("Elder maul", 21003), ("Emberlight", 29589), ("Sunlight spear", 30369), ("Dual macuahuitl", 28997)],
}
NPCS = [("Sol Heredit", 12821), ("Vorkath", 8061), ("Araxxor", 13668), ("Kree'arra", 3162), ("Vardorvis", 12223),
        ("Duke Sucellus", 12191), ("The Leviathan", 12214), ("The Whisperer", 12204), ("Nex", 11278), ("Zebak", 11730),
        ("Akkha", 11789), ("Kephri", 11719), ("Ba-Ba", 11778), ("Phantom Muspah", 12077), ("Yama", 14176),
        ("Corporeal Beast", 319), ("Zulrah", 2042), ("Tekton", 7540), ("Amoxliatl", 13685), ("Scurrius", 7221),
        ("Doom of Mokhaiotl", 14707), ("Tumeken's Warden", 11756), ("Branda the Fire Queen", 12596),
        ("Alchemical Hydra", 8615), ("Vet'ion", 6611), ("General Graardor", 2215), ("Cerberus", 5862), ("Abyssal Sire", 5886)]


def npc_mesh(nid):
    import glob
    f = glob.glob(str(ARCH / "npcs" / "*" / f"{nid}.json"))
    d = json.loads(Path(f[0]).read_text(encoding="utf-8"))
    parts = [OC.model(i) for i in d["model_ids"]]
    g = RI.combine(parts)
    rc = d.get("recolors") or d.get("recolours") or []
    for pair in rc:
        a, b = (pair[0], pair[1]) if isinstance(pair, (list, tuple)) else (pair["from"], pair["to"])
        g["colors"] = [b if c == a else c for c in g["colors"]]
    tex = sum(1 for m in parts for t in m["face_textures"] if t != -1)
    return d, g, tex


def item_mesh(iid):
    d = RI.definition(iid)
    ids = d["wear_models"][0]
    ids = ids[:1] if ids[1] == -1 else [i for i in ids if i != -1]
    parts = [OC.model(i) for i in ids]
    g = RI.combine(parts)
    for a, b in d.get("recolors", []):
        g["colors"] = [b if c == a else c for c in g["colors"]]
    tex = sum(1 for m in parts for t in m["face_textures"] if t != -1)
    return d, g, tex


def hsl(c):
    return (c >> 10) & 63, (c >> 7) & 7, c & 127


def tri_normals(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(n, axis=1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), area


def components(nv, F, sel=None):
    parent = list(range(nv))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    idx = range(len(F)) if sel is None else sel
    for i in idx:
        a, b, c = F[i]
        for u, v in ((a, b), (b, c)):
            ru, rv = find(u), find(v)
            if ru != rv:
                parent[ru] = rv
    return find


def face_adjacency(F):
    edges = collections.defaultdict(list)
    for i, (a, b, c) in enumerate(F):
        for u, v in ((a, b), (b, c), (c, a)):
            edges[(min(u, v), max(u, v))].append(i)
    return edges


def point_tri_dist(P, A, B, C):
    """distance from each point P (n,3) to triangles (m,3 each) -> (n,m). Ericson's closest point, vectorised."""
    P = P[:, None, :]
    ab, ac, ap = B - A, C - A, P - A
    d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
    bp = P - B; d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1)
    cp = P - C; d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    denom = np.where(np.abs(va + vb + vc) < 1e-9, 1e-9, va + vb + vc)
    v = vb / denom; w = vc / denom
    Q = A + ab * v[..., None] + ac * w[..., None]
    # clamp crudely by falling back to vertex distances where outside
    inside = (va >= 0) & (vb >= 0) & (vc >= 0)
    dv = np.minimum(np.minimum(np.linalg.norm(P - A, axis=-1), np.linalg.norm(P - B, axis=-1)), np.linalg.norm(P - C, axis=-1))
    # edge distances
    def seg(P, X, Y):
        XY = Y - X; t = np.clip(((P - X) * XY).sum(-1) / np.maximum((XY * XY).sum(-1), 1e-9), 0, 1)
        return np.linalg.norm(P - (X + XY * t[..., None]), axis=-1)
    de = np.minimum(np.minimum(seg(P, A, B), seg(P, B, C)), seg(P, C, A))
    return np.where(inside, np.linalg.norm(P - Q, axis=-1), np.minimum(dv, de))


def analyse(g, tex):
    V = np.array(g["vertices"], float); F = np.array(g["faces"], int)
    nf = len(F)
    pr = np.array(g["priorities"], int); db = np.array(g["depth_bias"], int)
    al = np.array([a if a is not None else 0 for a in g["alpha"]], int) if g["alpha"] else np.zeros(nf, int)
    rt = np.array([r if r is not None else 0 for r in g["render_types"]], int) if g["render_types"] else np.zeros(nf, int)
    H = np.array([hsl(c) for c in g["colors"]])
    L, S = H[:, 2], H[:, 1]
    N, area = tri_normals(V, F)
    body_L = float(np.median(np.repeat(L, np.maximum(1, (area / max(area.mean(), 1e-9) * 4).astype(int)))))
    accent = ((L >= max(body_L + 25, 62)) | ((S >= 5) & (L >= max(body_L + 10, 40)))) & (area > 0)
    dark = L <= 30
    find = components(len(V), F)
    shell_of = np.array([find(F[i, 0]) for i in range(nf)])
    shells = collections.Counter(shell_of)
    edges = face_adjacency(F)
    nb = [[] for _ in range(nf)]
    for fl in edges.values():
        for i in fl:
            for j in fl:
                if i != j:
                    nb[i].append(j)
    # accent clusters
    seen = np.zeros(nf, bool); clusters = []
    for i in np.nonzero(accent)[0]:
        if seen[i]:
            continue
        stack = [i]; cl = []; seen[i] = True
        while stack:
            k = stack.pop(); cl.append(k)
            for j in nb[k]:
                if accent[j] and not seen[j] and abs(int(L[j]) - int(L[k])) <= 40:
                    seen[j] = True; stack.append(j)
        clusters.append(cl)
    out_clusters = []
    for cl in clusters:
        cl = np.array(cl); cset = set(cl.tolist())
        border = sorted({j for k in cl for j in nb[k] if j not in cset})
        a_cl = float(area[cl].sum())
        if a_cl < 4:            # sub-pixel specks
            continue
        whole_shell = all(shell_of[k] == shell_of[cl[0]] for k in cl) and shells[shell_of[cl[0]]] == len(cl)
        rec = dict(faces=int(len(cl)), area=round(a_cl, 1), L=int(np.median(L[cl])), S=int(np.median(S[cl])),
                   hue=int(np.median(H[cl, 0])), priority=sorted(set(pr[cl].tolist())), depth_bias=sorted(set(db[cl].tolist())),
                   alpha=int((al[cl] > 0).sum()))
        if border:
            border = np.array(border)
            dih = []
            for k in cl:
                for j in nb[k]:
                    if j not in cset:
                        dih.append(math.degrees(math.acos(float(np.clip(N[k] @ N[j], -1, 1)))))
            rec["dihedral_med"] = round(float(np.median(dih)), 1)
            rec["collar_dark"] = round(float(((L[border] <= 30) & (L[border] <= rec["L"] - 20)).mean()), 2)
            rec["collar_darker20"] = round(float((L[border] <= rec["L"] - 20).mean()), 2)
            darkb = L <= body_L - 12
            rec["collar_vs_body"] = round(float(darkb[border].mean()), 2)          # border darker than the body
            rec["collar_baseline"] = round(float(area[darkb].sum() / area.sum()), 2)  # the same share over the model
            bp = pr[border]
            cp = int(pr[cl].max())
            rec["prio_vs_border"] = "higher" if cp > bp.max() else ("equal" if cp == bp.max() and cp == bp.min() else ("lower" if cp < bp.min() else "mixed"))
            ring = np.unique(F[border].ravel())
            cv = np.unique(F[cl].ravel())
            c0 = V[ring].mean(0)
            u, s_, vt = np.linalg.svd(V[ring] - c0)
            n = vt[2]
            outward = (N[cl] * area[cl, None]).sum(0)
            if n @ outward < 0:
                n = -n
            rec["relief"] = round(float(((V[cv] - c0) @ n).mean()), 2)
            rec["construction"] = "INLAID-FLUSH" if rec["dihedral_med"] < 8 else "INLAID-BEVEL"
        else:
            # a separate part: stand-off from the nearest other part
            others = np.array([k for k in range(nf) if shell_of[k] != shell_of[cl[0]]])
            if len(others):
                cv = np.unique(F[cl].ravel())
                Dm = point_tri_dist(V[cv], V[F[others, 0]][None], V[F[others, 1]][None], V[F[others, 2]][None]).min(1)
                rec["standoff"] = round(float(np.median(Dm)), 2)
                j = others[np.argmin(point_tri_dist(V[cv].mean(0, keepdims=True), V[F[others, 0]][None], V[F[others, 1]][None], V[F[others, 2]][None])[0])]
                rec["under_priority"] = int(pr[j]); rec["under_L"] = int(L[j])
                rec["prio_vs_border"] = "higher" if pr[cl].max() > pr[j] else ("equal" if pr[cl].max() == pr[j] else "lower")
                rec["construction"] = "SHELL-DECAL" if rec["standoff"] <= 1.5 else "SHELL-PROUD"
            else:
                rec["construction"] = "SHELL-ALONE"
        out_clusters.append(rec)
    # decal pairs: faces of small shells within 1u of and parallel to another shell's face
    small = [s for s, n in shells.items() if n <= max(40, 0.05 * nf)]
    pairs = []
    if len(small) < 80:
        for s in small:
            fs = np.nonzero(shell_of == s)[0]
            others = np.nonzero(shell_of != s)[0]
            if not len(others):
                continue
            cen = V[F[fs]].mean(1)
            D = point_tri_dist(cen, V[F[others, 0]][None], V[F[others, 1]][None], V[F[others, 2]][None])
            jj = others[D.argmin(1)]
            for f, j, dd in zip(fs, jj, D.min(1)):
                if dd <= 1.0 and abs(N[f] @ N[j]) > 0.95:
                    pairs.append(dict(d=round(float(dd), 2), prio=[int(pr[f]), int(pr[j])], bias=[int(db[f]), int(db[j])],
                                      L=[int(L[f]), int(L[j])], alpha=[int(al[f]), int(al[j])]))
    lo, hi = V.min(0), V.max(0)
    preg = {}
    for p_ in sorted(set(pr.tolist())):
        sel = pr == p_
        c = (V[F[sel]].mean(1) * area[sel, None]).sum(0) / max(area[sel].sum(), 1e-9)
        preg[int(p_)] = dict(area_share=round(float(area[sel].sum() / area.sum()), 3),
                             centre=[round(float(v), 2) for v in (c - lo) / np.maximum(hi - lo, 1e-9)],
                             mean_abs_x=round(float((np.abs(V[F[sel]].mean(1)[:, 0]) * area[sel]).sum() / max(area[sel].sum(), 1e-9)), 1),
                             normal_z=round(float((N[sel, 2] * area[sel]).sum() / max(area[sel].sum(), 1e-9)), 2),
                             median_L=int(np.median(L[sel])))
    return dict(faces=nf, vertices=len(V), textured_faces=tex, body_L=round(body_L, 1), priority_regions=preg,
                per_face_priority=len(set(pr.tolist())) > 1, priority_hist={int(k): int(v) for k, v in sorted(collections.Counter(pr.tolist()).items())},
                depth_bias_faces=int((db != 0).sum()), depth_bias_hist={int(k): int(v) for k, v in collections.Counter(db.tolist()).items() if k},
                alpha_faces=int((al > 0).sum()), shells=len(shells), small_shells=len(small),
                largest_shell_share=round(max(shells.values()) / nf, 3),
                dark_face_share=round(float(area[dark].sum() / area.sum()), 3), accent_face_share=round(float(area[accent].sum() / area.sum()), 3),
                clusters=sorted(out_clusters, key=lambda r: -r["area"])[:40], decal_pairs=pairs[:400], decal_pair_count=len(pairs))


def summarise(models):
    cons = collections.Counter(); collar = []; base = []; prio_rel = collections.Counter(); relief = collections.defaultdict(list)
    for m in models:
        for c in m["clusters"]:
            cons[c["construction"]] += 1
            prio_rel[(c["construction"], c.get("prio_vs_border"))] += 1
            if "collar_vs_body" in c:
                collar.append(c["collar_vs_body"]); base.append(c["collar_baseline"])
            if "relief" in c:
                relief[c["construction"]].append(c["relief"])
            if "standoff" in c:
                relief[c["construction"] + "-standoff"].append(c["standoff"])
    return dict(constructions=dict(cons), prio_relation={f"{a}|{b}": n for (a, b), n in prio_rel.items()},
                collar_vs_body_mean=round(float(np.mean(collar)), 3) if collar else None,
                collar_baseline_mean=round(float(np.mean(base)), 3) if base else None,
                collar_share_ge_half=round(float(np.mean(np.array(collar) >= 0.5)), 2) if collar else None,
                relief={k: dict(n=len(v), median=round(float(np.median(v)), 2), p90=round(float(np.percentile(v, 90)), 2)) for k, v in relief.items()})


def main():
    res = []
    for fam, lst in ITEMS.items():
        for name, iid in lst:
            try:
                d, g, tex = item_mesh(iid)
            except SystemExit as e:
                print("skip", name, e); continue
            r = analyse(g, tex); r.update(name=name, kind="item", id=iid, family=fam); res.append(r)
            print(f"{name:28s} f={r['faces']:5d} prio={r['priority_hist']} bias={r['depth_bias_faces']} alpha={r['alpha_faces']} shells={r['shells']} "
                  f"clusters={collections.Counter(c['construction'] for c in r['clusters'])}", flush=True)
    for name, nid in NPCS:
        try:
            d, g, tex = npc_mesh(nid)
        except Exception as e:
            print("skip", name, repr(e)); continue
        r = analyse(g, tex); r.update(name=name, kind="npc", id=nid, family="boss"); res.append(r)
        print(f"{name:28s} f={r['faces']:5d} prio={r['priority_hist']} bias={r['depth_bias_faces']} alpha={r['alpha_faces']} shells={r['shells']} "
              f"clusters={collections.Counter(c['construction'] for c in r['clusters'])}", flush=True)
    fams = collections.defaultdict(list)
    for r in res:
        fams[r["family"]].append(r)
    summary = {f: summarise(v) for f, v in fams.items()}
    summary["ALL"] = summarise(res)
    (HERE / "data/priority-inlay.json").write_text(json.dumps(dict(models=res, summary=summary), indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
