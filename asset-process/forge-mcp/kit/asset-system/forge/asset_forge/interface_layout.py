"""Slicing floorplans and local functional peer retrieval. No game files bundled."""
import json
from pathlib import Path
from hashlib import sha256
import re
from .interface_values import _integer


def arrange(tree, box):
    """Place a leaf key, or partition along x/y into fixed pixels and weighted shares."""
    if isinstance(tree, str):
        return {tree:list(box)}
    direction = tree["axis"]
    if direction == "compass":
        return _compass(tree, box)
    if direction not in ("x", "y"):
        raise ValueError("Use x for a row, y for a column")
    axis = int(direction=="y")
    parts = tree["parts"]
    if not 1<=len(parts)<=64:
        raise ValueError("Provide 1..64 parts per split")
    gap = _integer(tree.get("gap",0),0,512)
    inset = _integer(tree.get("inset",0),0,256)
    x,y,w,h=box
    rect=[x+inset,y+inset,w-2*inset,h-2*inset]
    if min(rect[2:])<1:
        raise ValueError("Inset leaves no space")
    available=rect[2+axis]-(len(parts)-1)*gap
    fixed=sum(_integer(p.get("px",0),0,512) for p in parts)
    weights=[0 if "px" in p else _integer(p.get("weight",1),1,1000) for p in parts]
    if any("px" in p and "weight" in p for p in parts):
        raise ValueError("A track takes pixels or a weight")
    if available<fixed or (not sum(weights) and available!=fixed):
        raise ValueError("Tracks do not fill their parent")
    remainder=available-fixed
    placed={}
    cursor=rect[axis]
    count=0
    for i,p in enumerate(parts):
        if "px" in p:
            size=p["px"]
        else:
            size=(count+weights[i])*remainder//sum(weights)-count*remainder//sum(weights)
            count+=weights[i]
        if size<1:
            raise ValueError("Empty track")
        child=rect.copy()
        child[axis]=cursor
        child[axis+2]=size
        cursor+=size+gap
        if p.get("slot") is None:
            continue
        leaves=arrange(p["slot"],child)
        if placed.keys() & leaves.keys():
            raise ValueError("Repeated slot")
        placed.update(leaves)
    return placed


def _compass(tree, box):
    """Put real action boxes on the side of the focused object that they affect."""
    x, y, w, h = box
    size = _integer(tree["diameter"], 1, 334)
    aw, ah = tree["button"]
    _integer(aw, 1, 512)
    _integer(ah, 1, 334)
    gap = _integer(tree.get("gap", 0), 0, 256)
    if size+2*(aw+gap) > w or size+2*(ah+gap) > h:
        raise ValueError("Compass buttons and centre do not fit this slot")
    u, v = x+(w-size)//2, y+(h-size)//2
    cx, cy = x+(w-aw)//2, y+(h-ah)//2
    slots = {
        "center": [u, v, size, size],
        "north": [cx, v-gap-ah, aw, ah], "south": [cx, v+size+gap, aw, ah],
        "west": [u-gap-aw, cy, aw, ah], "east": [u+size+gap, cy, aw, ah],
    }
    keys = tree["slots"]
    if (not isinstance(keys, dict) or set(keys) != set(slots)
            or not all(isinstance(k, str) and k for k in keys.values())
            or len(set(keys.values())) != len(slots)):
        raise ValueError("Name five distinct slots for center, north, south, west and east")
    return {keys[k]:rect for k, rect in slots.items()}


def resolve_layout(spec):
    slots=arrange(spec["layout"],[0,0,spec["width"],spec["height"]])
    rows=[]
    for original in spec["nodes"]:
        row=original.copy()
        if row["key"] in slots:
            if "box" in row or row.get("parent","root")!="root":
                raise ValueError("A layout slot replaces a root box")
            row["box"]=slots.pop(row["key"])
        rows.append(row)
    if slots:
        raise ValueError("No matching nodes for "+", ".join(slots))
    return dict(spec,nodes=rows)


def plan_interface(brief, library_file):
    """Select same-function evidence by job and described actions, with visible limits."""
    src=Path(library_file)
    lib=json.loads(src.read_bytes())
    if not isinstance(brief,str) or not brief.strip():
        raise ValueError("Give a decision or action to design")
    terms=set(re.findall(r"[a-z]+",brief.lower()))-set("a an and the use do this you with for to on of in".split())
    choices=[]
    for entry in lib:
        overlap=terms & set(re.findall(r"[a-z]+"," ".join([entry["job"],*entry["verbs"]]).lower()))
        if overlap:
            choices.append((len(overlap),entry,sorted(overlap)))
    choices.sort(key=lambda row:-row[0])
    selected={}
    used=set()
    for role in ["functional","craft","contrast","caution"]:
        for weight,entry,matched in choices:
            if role not in entry["roles"] or entry["family"] in used:
                continue
            path=(src.parent/entry["png"]).resolve()
            if path.suffix.lower()!=".png" or not path.is_file():
                continue
            used.add(entry["family"])
            selected[role]=dict(family=entry["family"],png=str(path),matched=matched,
                                lesson=entry["lesson"],limit=entry["limit"],
                                sha256=sha256(path.read_bytes()).hexdigest())
            break
    return dict(brief=brief,peers=selected,
                gaps=[r for r in ("functional","craft","contrast","caution") if r not in selected],
                next_step="Inspect actual 1x states. Supply missing functional evidence before making a concept. "
                          "Explore a row, a split view and a spatial control. Keep the option whose operation reads without colour.",
                limit="Local author annotations and exact word matches only. Inspect fit and quality yourself.")
