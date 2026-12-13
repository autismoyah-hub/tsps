"""Replace a run of loft stations and carry scenery attached to them."""
import copy
import numpy as np


def splice(parts, op):
    """Mutate only the working copy made by _reshape. Indices are zero based."""
    required = {"name", "span", "replace"}
    if not required <= op.keys() or op.keys() - required - {"bands", "carry"}:
        raise ValueError("Use name, span, replace and optional bands, carry")
    p = parts[op["name"]]
    key = next((k for k in ("rail", "sweep") if k in p), None)
    if key is None or "tips" in p:
        raise ValueError("Splice an ordinary rail or sweep without custom tips")
    old = p[key]
    span = op["span"]
    if (not isinstance(span, list) or len(span) != 2 or any(type(i) is not int for i in span)
            or not 0 <= span[0] < span[1] < len(old)):
        raise ValueError("Use an inclusive span [first,last] along the source")
    lo, hi = span
    rows = op["replace"]
    if not isinstance(rows, list) or not 2 <= len(rows) <= 128:
        raise ValueError("Supply 2..128 replacement stations")
    width = 6 if key == "rail" else 5
    if any(not isinstance(r, list) or len(r) != width or
           any(type(x) not in (float,int) or not np.isfinite(x) for x in r) for r in rows):
        raise ValueError("Use full numeric stations matching the path type")
    out = old[:lo] + copy.deepcopy(rows) + old[hi+1:]
    if len(out) > 128 or any(a[:3] == b[:3] for a,b in zip(out,out[1:])):
        raise ValueError("Too many stations or coincident neighbours")
    paint = p["paint"]
    if isinstance(paint, list) and len(paint) != len(old)-1:
        raise ValueError("Expected one colour per span")
    if "bands" in op:
        bands = op["bands"]
        if (not isinstance(bands, list) or len(bands) != len(rows)-1 or
                not all(isinstance(c, str) and c for c in bands)):
            raise ValueError("Give one paint role per new interval")
        colors = paint if isinstance(paint, list) else [paint]*(len(old)-1)
        p["paint"] = colors[:lo] + bands + colors[hi:]
    elif isinstance(paint, list) and len(out) != len(old):
        raise ValueError("Supply replacement bands when changing painted interval count")

    def at(path, j):
        if type(j) not in (float, int) or not 0 <= j <= len(path)-1:
            raise ValueError("Use a station index inside the whole path")
        i = int(j)
        a,b = path[i], path[min(i+1,len(path)-1)]
        return np.array(a[:3])*(1-j+i) + np.array(b[:3])*(j-i)

    seen = {op["name"]}
    carry = op.get("carry", [])
    if not isinstance(carry,list):
        raise ValueError("carry must be a list")
    for attachment in carry:
        if not isinstance(attachment,list) or len(attachment) != 3:
            raise ValueError("Use [part,old station,new station]")
        name, before, after = attachment
        if not isinstance(name,str) or name not in parts or name in seen:
            raise ValueError("Choose unique attached parts outside the edited path")
        seen.add(name)
        delta = at(out, after) - at(old, before)
        item = parts[name]
        path = next((k for k in ("rail","sweep","rim") if k in item), None)
        if path is None:
            raise ValueError("Carry a rail, sweep or folded panel")
        for row in item[path] + item.get("tips",[]) + item.get("peaks",[]):
            row[:3] = (np.asarray(row[:3]) + delta).tolist()
    p[key] = out
