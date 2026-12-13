"""Scan every authored keyframe for actor contact using the configured native pose dump."""
from collections import Counter
from pathlib import Path
import json
import os
import re
import subprocess
import tempfile

import numpy as np

from . import paths
from .held_study import _sha, build_held_item
from .osrs_codec import decode_model


def _face_map(model, vertices, faces):
    def key(tri):
        return tuple(sorted(map(tuple,tri)))
    source = np.asarray(model["vertices"])[np.asarray(model["faces"])]
    indices = {key(tri):i for i,tri in enumerate(source)}
    lookup = np.array([indices.get(key(tri),-1) for tri in vertices[faces]])
    if sorted(lookup[lookup>=0]) != list(range(len(source))):
        raise ValueError("Ambiguous actor face correspondence. Inspect the unposed assembly.")
    return lookup


def span_gap(a, b):
    """Signed separation of projected convex supports along their centre line."""
    axis = b.mean(0)-a.mean(0)
    length = np.linalg.norm(axis)
    if length < 1e-8:
        return -float(max(np.ptp(a,axis=0).max(),np.ptp(b,axis=0).max()))
    axis /= length
    return float((b@axis).min()-(a@axis).max())


def relation_frames(posed, regions, pairs, frame):
    """Low-cost inspection leads. Orthographic bearings in pose coordinates."""
    result = []
    for bearing in range(0,360,45):
        angle, tilt = np.radians([bearing,34])
        ca, sa, ct, st = np.cos(angle), np.sin(angle), np.cos(tilt), np.sin(tilt)
        basis = np.array([[ca,sa*st],[0,ct],[-sa,ca*st]])
        points = {k:posed[v]@basis for k,v in regions.items()}
        for a,b in pairs:
            result.append((a,b,bearing,frame,round(span_gap(points[a],points[b]),3)))
    return result


def summarize_pairs(samples, pairs):
    rows = []
    for a,b in pairs:
        cells = [t for t in samples if t[:2] == (a,b)]
        worst = min(cells, key=lambda t:t[-1])
        best = max(cells, key=lambda t:t[-1])
        rows.append(dict(pair=[a,b], sampled=len(cells), clear=sum(t[-1]>0 for t in cells),
                         tightest=dict(frame=worst[3],bearing=worst[2],gap=worst[4]),
                         widest=dict(frame=best[3],bearing=best[2],gap=best[4])))
    return rows


def motion_contact(held_spec, report, stance, contact_parts, inspect_pairs=None):
    from .a22_rig_builder import measure_tri_tri_crossings
    from .boss_surfaces import _compile
    from .fable_craft.weapon_kit import REAL_WEAPON_SPECS
    from .motion_labs import require, check_identity
    cache = paths.get_rev239_cache_dir()
    if not cache:
        raise FileNotFoundError("Configure OSRS_CACHE_239")
    if stance not in REAL_WEAPON_SPECS:
        raise ValueError("Choose the deployed stance")
    src, receipt = Path(held_spec).resolve(), Path(report).resolve()
    data = json.loads(receipt.read_bytes())
    if data["spec_sha256"] != _sha(src) or data["diagnostic_only"] or data["rev_era"] != "rev239_osrs":
        raise ValueError("Supply the exact production drawing used to build these forms")
    doc = json.loads(src.read_bytes())
    doc.pop("focus_study",None)
    tier = data["polygon_tier"]
    level = ("classic_low","balanced","flagship_max").index(tier)
    _,parts = _compile(doc, level, data["triangle_budget"])
    if not isinstance(contact_parts,list) or not set(contact_parts)<=parts.keys():
        raise ValueError("List known parts that may touch the actor")
    names = np.asarray([name for name,p in parts.items() for _ in range(p["face_count"])])
    if inspect_pairs is None:
        inspect_pairs = []
    if not isinstance(inspect_pairs,list) or len(inspect_pairs)>8 or any(
            not isinstance(p,list) or len(p)!=2 or not all(isinstance(n,str) and n in parts for n in p)
            or p[0]==p[1] for p in inspect_pairs):
        raise ValueError("Supply up to eight pairs of distinct region names")
    if len({tuple(sorted(p)) for p in inspect_pairs}) != len(inspect_pairs):
        raise ValueError("Each unordered region pair may appear only once")
    seqs = REAL_WEAPON_SPECS[stance]["seqs"]

    entries = []
    for fit in ("male", "female"):
        details = data["forms"][fit]
        model = receipt.parent / Path(details["path"]).name
        if _sha(model) != details["sha256"] or any(c in str(model) for c in "+@"):
            raise ValueError("Need the original fitted file in a viewer-compatible directory")
        entries.append(f"model:{model}@weapon")
    lab, tracking = require(cache, entries, seqs[0])

    def invoke(*args):
        r = subprocess.run([str(lab),str(cache),*map(str,args)],stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT,env=dict(os.environ,ECLIPSE_TRACK="1"),
                           check=True,timeout=300)
        return r.stdout.decode("utf8",errors="replace")

    lengths = {}
    for seq in seqs:
        m = re.search(r"frames=(\d+)",invoke("info",seq))
        if not m or not 1 <= int(m[1]) <= 400:
            raise ValueError("Missing native sequence or unsupported length")
        lengths[seq] = int(m[1])
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for key in ("reference_png","male_fit","female_fit"):
            doc[key] = str(src.parent / doc[key])
        local = root/"source.json"
        local.write_text(json.dumps(doc),encoding="utf8")
        check = build_held_item(local,root/"check-master.bin",polygon_tier=tier,creativity=data["creativity"])
        for g,fit in enumerate(("male","female")):
            path = root/f"check-{fit}.bin"
            actual = receipt.parent / Path(data["forms"][fit]["path"]).name
            if _sha(actual) != _sha(path) or _sha(path)!=data["forms"][fit]["sha256"]:
                raise ValueError("Model bytes differ from the receipt or fresh rebuild")
            if check["forms"][fit]["dropped_degenerate"]:
                raise ValueError("Repair quantized faces before tracking parts")
            def frames(seq=None):
                n = lengths[seq] if seq is not None else 1
                args = [] if seq is None else [f"seq={seq}","frames="+",".join(map(str,range(n)))]
                log = invoke(root/"actor.bmp","zoom=984","yaw=300","pitch=105",f"gender={g}",
                             "cell=24x24","aim=118","draw=actor",*args,f"model:{path}@weapon")
                rows = [[np.array(json.loads(a)) for a in re.findall(r"\[\[.*?\]\]|\[[^\[\]]+\]",line.split(" ",2)[2])]
                        for line in log.splitlines() if line.startswith("pose ")]
                stamps = [line.split()[1] for line in log.splitlines() if line.startswith("pose ")]
                expected = ["bind"] if seq is None else list(map(str, range(n)))
                if stamps!=expected or len(rows)!=n or any(len(row)<3 for row in rows):
                    raise ValueError("Incomplete native pose dump. Use an ECLIPSE_TRACK capable lab.")
                return rows
            _,v,f,*_ = frames()[0]
            idx = _face_map(decode_model(path.read_bytes()),v,f)
            held,body = f[idx>=0], f[idx<0]
            labels = names[idx[idx>=0]]
            regions = {k:np.unique(held[labels==k]) for pair in inspect_pairs for k in pair}
            result[fit] = dict(sha256=_sha(path),sequences={})
            for seq in lengths:
                samples = []
                hits, alerts, lows = Counter(), [], []
                for j,(_,posed,tri,*_) in enumerate(frames(seq)):
                    if not np.array_equal(f,tri):
                        raise ValueError("Actor assembly changed during motion")
                    if regions:
                        samples.extend(relation_frames(posed,regions,inspect_pairs,j))
                    crossed = np.unique(measure_tri_tri_crossings(posed.astype(float),held,body)[0]).astype(int)
                    counts = Counter(map(str,labels[crossed]))
                    hits.update(counts)
                    alerts.append({k:n for k,n in counts.items() if k not in contact_parts})
                    lows.append(int(-posed[held,1].max()))
                peak = max(range(len(alerts)),key=lambda j:sum(alerts[j].values()))
                result[fit]["sequences"][str(seq)] = dict(frames=len(lows),lowest=min(lows),
                    lowest_frame=lows.index(min(lows)),face_frames=dict(hits),flagged_frames=sum(map(bool,alerts)),
                    peak_frame=peak if alerts[peak] else None,peak=alerts[peak])
                if inspect_pairs:
                    result[fit]["sequences"][str(seq)]["relationships"] = summarize_pairs(samples,inspect_pairs)
    check_identity(lab, tracking)
    return dict(stance=stance,forms=result,contact_parts=contact_parts,tracking=tracking,
                projection="Optional orthographic bearings in pose coordinates, 34 degree elevation. Positive support gap proves separation in that projection only. Zero or negative is inconclusive. Verify frame in native renders. No occlusion or live yaw inference.",
                next="Inspect peak frames. Move ornaments away from hand travel, rebuild and repeat.",
                scope="Rigid native keyframes only. Contacts include intended intersections. No interpolation or live proof.")
