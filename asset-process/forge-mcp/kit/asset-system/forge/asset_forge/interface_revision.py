"""Non-destructive UI edits. Recompile validating the same inputs in a fresh directory."""
from __future__ import annotations
import json
import tempfile
from pathlib import Path
from hashlib import sha256
from .interface_pack import compile_interface


def _hash(data):
    return sha256(data).hexdigest()


def _fit(spec, edit, folder):
    """Minimum horizontal enlargement within a clear flat row."""
    if "layout" in spec:
        raise ValueError("Adjust the layout tracks for a flow-based control")
    nodes=spec["nodes"]
    control=next((n for n in nodes if n["key"]==edit["control"]),None)
    if not control or control["kind"]!="control" or any(n.get("parent","root")!="root" for n in nodes):
        raise ValueError("Fit requires a flat layout with a named control")
    faces=[f for f in control["faces"].values() if f]
    if any("art" in f or ("sprite" in f and "plate" not in f) for f in faces):
        raise ValueError("Redraw fixed art at the new size before resizing")
    font=str(control.get("font",496))
    metric=spec.get("font_metrics",{}).get(font)
    if not metric:
        raise ValueError("Provide the control font metrics before fitting")
    raw=(folder/metric).read_bytes()
    if len(raw)!=257:
        raise ValueError("Fit needs compact font metrics")
    x,y,w,h=control["box"]
    needed=w
    for f in faces:
        padding={"primary":10,"quiet":5,"inset":5}.get(f.get("plate"),0)
        for k in ["text","hover_text"]:
            if k in f:
                needed=max(needed,sum(raw[v] for v in f[k].encode("ascii"))+padding*2)
    left,right=0,spec["width"]
    for row in nodes:
        if row is control:
            continue
        a,b,r,d=row["box"]
        if y+h<=b or y>=b+d:
            continue
        if a+r<=x:
            left=max(left,a+r)
        elif a>=x+w:
            right=min(right,a)
        elif row["kind"]!="sprite" or [a,b,r,d]!=[0,0,spec["width"],spec["height"]]:
            raise ValueError("Ambiguous overlapping graphic. Adjust this row manually.")
    if right-left<needed:
        raise ValueError(f"Need {needed}px, only {right-left}px available. Shorten the caption or change layout.")
    origin=max(left,min(right-needed,x-(needed-w)//2))
    return dict(kind="box",control=control["key"],before=control["box"],value=[origin,y,needed,h])


def _change(spec, edit):
    kind=edit["kind"]
    if kind == "confirm":
        ledger = spec.get("ledger")
        if not isinstance(ledger, dict) or "value" not in edit:
            raise ValueError("Confirm needs a ledger and a replacement map or null")
        old = ledger.get(kind)
        if "before" not in edit or json.dumps(edit["before"], sort_keys=True) != json.dumps(old, sort_keys=True):
            raise ValueError("Confirm needs the exact previous ledger.confirm or null")
        if edit["value"] == old:
            raise ValueError("Confirm must change the review map")
        if edit["value"] is None:
            ledger.pop(kind, None)
        else:
            ledger[kind] = edit["value"]
        return dict(kind=kind, before=edit["value"], value=old)
    if kind=="prime_art":
        if not spec.get("story"):
            raise ValueError("Priming needs a story")
        old = spec.get(kind, [])
        names = edit["value"]
        if edit.get("before", old) != old:
            raise ValueError("Stale prime_art edit")
        if names == []:
            spec.pop(kind, None)
        else:
            spec[kind] = names
        return dict(kind=kind, before=names, value=old)
    if kind=="tempo":
        durations = edit["value"]
        if not isinstance(durations, dict) or not durations:
            raise ValueError("Supply a nonempty map of timed states to milliseconds")
        original = {}
        for name, delay in durations.items():
            phase = spec.get("story", {}).get(name, {})
            if "after" not in phase or type(delay) is not int or not 100 <= delay <= 60000:
                raise ValueError(f"{name}: use an existing timer and 100..60000 ms")
            original[name] = phase["after"][0]
        if edit.get("before", original) != original:
            raise ValueError("Stale tempo edit")
        for name, delay in durations.items():
            spec["story"][name]["after"][0] = delay
        return dict(kind=kind, before=durations, value=original)
    if kind in ("fields", "rules", "labels", "balances", "scarcity"):
        parent=spec["ledger"][kind]
        key=edit["key"]
        if "before" not in edit or json.dumps(edit["before"],sort_keys=True)!=json.dumps(parent.get(key),sort_keys=True):
            raise ValueError("Ledger edits need the exact prior value")
    elif kind=="layout":
        parent=spec
        key="layout"
    elif kind=="layer":
        parent=spec["art"][edit["art"]]["layers"]
        key=edit["layer"]
    elif kind=="ink":
        parent=spec["palette"]
        key=edit["ink"]
    elif kind=="state":
        parent=spec["story"]
        key=edit["mode"]
    elif kind in ("box","face","label"):
        node=next((n for n in spec["nodes"] if n["key"]==edit["control"]),None)
        if node is None:
            raise ValueError("Unknown control")
        if kind=="face":
            parent=node["faces"]
            key=edit["mode"]
        else:
            parent=node
            key="box" if kind=="box" else "text"
    else:
        raise ValueError("Edit box, label, face, layer, ink, layout, state, tempo, prime_art, confirm or ledger fields, rules, labels, balances or scarcity")
    if key not in parent:
        raise ValueError("Edit existing keys only. For a default face use *")
    old=parent[key]
    if "before" in edit and edit["before"]!=old:
        raise ValueError("Stale edit. Re-read the current source.")
    parent[key]=edit["value"]
    return dict(edit, value=old, before=edit["value"])


def _reserve(spec, edit):
    """Protect both ends of an existing unit-step transfer without rewriting its effects."""
    from .interface_values import _integer
    fields = spec["ledger"]["fields"]
    rules = spec["ledger"]["rules"]
    src, dst, qty = (edit[k] for k in ("source", "destination", "amount"))
    more, review, commit = (edit[k] for k in ("increase", "review", "commit"))
    if len({src, dst, qty}) != 3 or len({more, review, commit}) != 3:
        raise ValueError("Use distinct amounts and distinct actions")
    for k, scope in ((src, "resource"), (dst, "resource"), (qty, "draft")):
        f = fields[k]
        if f["scope"] != scope or f["type"] != "int" or (k == qty and f["min"] < 1):
            raise ValueError("Transfer needs two integer resources and a positive draft")
    reserve = _integer(edit["value"], fields[src]["min"], fields[src]["max"])
    ceiling = fields[dst]["max"]
    effects = {more: {qty: [qty, "+", 1]}, review: {}, commit: {
        src: [src, "-", qty], dst: [dst, "+", qty]}}
    edits = []
    for k, expected in effects.items():
        old = rules[k]
        if json.dumps(old["set"], sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError("Reserve requires a one-step increase, review and balanced transfer")
        strict = k == more
        guards = [[[src, "-", qty], ">" if strict else ">=", reserve],
                  [[dst, "+", qty], "<" if strict else "<=", ceiling]]
        new = dict(old, when=old["when"] + [g for g in guards if g not in old["when"]])
        edits.append(dict(kind="rules", key=k, before=old, value=new))
    return edits


def revise_interface(spec_file, edit_file, out_dir):
    """Write the edited source, inverse and pack together or leave nothing behind."""
    src=Path(spec_file).resolve()
    dest=Path(out_dir).resolve()
    if dest.exists():
        raise FileExistsError("Use a fresh revision directory")
    raw=src.read_bytes()
    spec=json.loads(raw)
    request=json.loads(Path(edit_file).read_bytes())
    if request.get("sha256",_hash(raw))!=_hash(raw):
        raise ValueError("Stale source digest")
    edits=request["edits"]
    if not isinstance(edits,list) or len(edits)>128:
        raise ValueError("Supply a list of up to 128 edits")
    inverse=[]
    for e in edits:
        if e["kind"]=="fit":
            e=_fit(spec,e,src.parent)
        if e["kind"] in ("reserve", "confirm") and "sha256" not in request:
            raise ValueError(f"Supply source sha256 before a {e['kind']} edit")
        for change in (_reserve(spec, e) if e["kind"] == "reserve" else [e]):
            inverse.insert(0, _change(spec, change))
    # Rebase inputs, leaving private sources external to the deployable pack.
    def path(p):
        return str((src.parent/p).resolve())
    spec["reference_png"]=path(spec["reference_png"])
    for s in spec.get("sprites",[]):
        s["path"]=path(s["path"])
    if "font_metrics" in spec:
        spec["font_metrics"]={k:path(v) for k,v in spec["font_metrics"].items()}
    payload=(json.dumps(spec,indent=2)+"\n").encode()
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work=Path(tmp)/"revision"
        work.mkdir()
        (work/"spec.json").write_bytes(payload)
        (work/"undo.json").write_text(json.dumps(dict(sha256=_hash(payload),edits=inverse),indent=2))
        status=compile_interface(work/"spec.json",work/"pack")
        info=json.loads((work/"pack/interface.json").read_bytes())
        unchanged=[]
        if "compare_report" in request:
            prior=json.loads((src.parent/request["compare_report"]).read_bytes())
            if prior["definition_sha256"]!=_hash(raw):
                raise ValueError("Comparison report belongs to another source")
            if prior["reference_sha256"]!=info["reference_sha256"]:
                raise ValueError("Reference changed during the edit")
            unchanged=[k for k,v in prior["files"].items() if info["files"].get(k)==v]
            if set(request.get("protect",[]))-set(unchanged):
                raise ValueError("Protected file changed or missing")
        elif "protect" in request:
            raise ValueError("Protection requires compare_report")
        (work/"changes.json").write_text(json.dumps(dict(parent_sha256=_hash(raw),
            child_sha256=_hash(payload),unchanged=unchanged,edits=edits),indent=2))
        work.rename(dest)
    guidance = {k: status[k] for k in ("confirmations", "automatic_writes", "advice") if k in status}
    return dict(**guidance, spec_file=str(dest/"spec.json"),undo=str(dest/"undo.json"),
                report=str(dest/"pack/interface.json"),unchanged=len(unchanged),
                widget_count=status["widget_count"],sha256=_hash(payload))
