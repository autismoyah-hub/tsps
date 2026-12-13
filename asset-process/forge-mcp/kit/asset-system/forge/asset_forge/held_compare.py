"""Matched native markers give evidence of occlusion, not a recognition score."""
from pathlib import Path
import json


def compare_focus(before, after):
    def read(path):
        report = json.loads(Path(path).read_bytes())
        study = report["focus_study"]
        if study["scope"] != "native_repaint_diagnostic_only" or report["diagnostic_only"]:
            raise ValueError("Expected a native focus report with diagnostic paint disabled")
        start = study.get("start_yaw",300)
        pitch = study.get("pitch",105)
        if (type(start) is not int or not 0<=start<=2047
                or type(pitch) is not int or not 0<=pitch<=383):
            raise ValueError("Invalid study angle")
        views = {}
        for row in study["views"]:
            key = tuple(row[k] for k in ("fit","pose","sequence","frame","yaw"))
            if key in views or type(row["pixels"]) is not int or row["pixels"] < 0:
                raise ValueError("Invalid count or duplicate view")
            views[key] = row
        expected = {(fit,pose,yaw) for fit in ("male","female") for pose in ("stand","cast")
                    for yaw in [(start+512*i)%2048 for i in range(4)]}
        if len(views) != len(expected) or {(a,b,y) for a,b,_,_,y in views} != expected:
            raise ValueError("Use a complete native study")
        return report, study, views

    a, old, x = read(before)
    b, new, y = read(after)
    if (x.keys()!=y.keys() or old.get("pitch",105)!=new.get("pitch",105)
            or any(a[key]!=b[key] for key in ("reference_sha256","fit_sha256s","rev_era"))
            or any(old[key]!=new[key] for key in ("part","stance"))):
        raise ValueError("Compare the same reference, accent, fits, revision, poses and cameras")
    issues = []
    counts = []
    for key in x:
        fit,pose,seq,frame,yaw = key
        p,q = x[key], y[key]
        status = None
        if p["edge"] or q["edge"]:
            status = "clipped"
        elif not q["pixels"]:
            status = "lost" if p["pixels"] else "still_hidden"
        elif q["pixels"]*4 < p["pixels"]:
            status = "large_loss"
        elif not p["pixels"]:
            status = "exposed"
        if status:
            issues.append(dict(status=status,fit=fit,pose=pose,sequence=seq,frame=frame,yaw=yaw,
                               previous=p["pixels"],current=q["pixels"],region=p["box_xyxy"] or q["box_xyxy"]))
        if status!="clipped":
            counts.append((p["pixels"], q["pixels"]))
    slot = "unmatched"
    if old.get("icon") and new.get("icon") and old["icon"]["camera"]==new["icon"]["camera"]:
        u,v = old["icon"],new["icon"]
        slot = "clipped" if u["edge"] or v["edge"] else dict(previous=u["pixels"],current=v["pixels"])
    damage = {key: {k:d[k] for k in ("open_edges","nonmanifold_edges","dropped_degenerate") if d[k]}
              for key,d in b["forms"].items() if any(d[k] for k in ("open_edges","nonmanifold_edges","dropped_degenerate"))}
    advice = "Check the actual concept and player silhouette. Coverage alone cannot identify the object."
    if counts and all(p==q for p,q in counts):
        advice = "No measured change in uncut views. Keep the source. Check persistent occlusion separately."
    elif any(r["status"] in ("lost","large_loss") for r in issues):
        advice = "Pivot the supporting region around its contact alone. Check that the opposite opening stays clear."
    from .held_visibility import compare
    motion = compare(old.get("motion"), new.get("motion"))
    if motion:
        if any("clipped" in r["flags"] for r in motion):
            advice = "Repeat clipped motion views before deciding."
        elif any(r["flags"] for r in motion):
            advice = ("Inspect detail loss and wearer coverage at the flagged frames. "
                      "Reject a lost cue even if projected separation improved.")
        elif any(r["detail"][0] != r["detail"][1] or r["covered"][0] != r["covered"][1] for r in motion):
            advice = "Verify the motion change against the concept. Check the wearer's face and the reverse view."
    if len(counts) != len(x):
        advice = "Repeat clipped views with identical framing before editing."
    if damage:
        advice = "Fix lost faces first. Try sculpt_held_art with preserve on the original rail source and inspect remaining."
    return dict(part=new["part"],events=issues,usable_pairs=len(counts),slot=slot,
                minimum_pixels=[min(col) for col in zip(*counts)],mesh_damage=damage,
                **({"motion": motion} if motion else {}), next=advice,scope="Supplied reports only. Fourfold decline is exploratory. Identity, style, novelty and live use unknown.")
