"""Semantic layout compiler. Bounds and walks are integer tile coordinates."""
from __future__ import annotations

import hashlib
import json
import math
import tempfile
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw

from .room_journey import journey, effects
from .object_study import _integer
from .room_build import build_room
from .room_package import _clearance, _services
from .room_sightlines import _rectangles, _scene, _standing, _trace
from .room_study import _label


def _pair(a):
    if len(a) != 2:
        raise ValueError("Use a tile pair")
    return tuple(_integer(t, -31, 30) for t in a)


def _rows(area):
    # Scanline merge even where adjacent bands have different holes.
    rects = []
    for y in sorted({y for x,y in area}):
        xs = sorted(x for x,v in area if y == v)
        for i,x in enumerate(xs):
            if not i or xs[i-1]+1 != x:
                start = x
            if i+1 == len(xs) or x+1 != xs[i+1]:
                for rect in reversed(rects):
                    if rect[3] == y-1 and rect[0] == start and rect[2] == x:
                        rect[3] = y
                        break
                else:
                    rects.append([start,y,x,y])
    if _rectangles(rects) != area:
        raise ValueError("Terrain compression failed")
    return rects


def _path(free, start, end):
    if start not in free or end not in free:
        return []
    prev = {start:None}
    queue = deque([start])
    while queue:
        p = x,y = queue.popleft()
        if p == end:
            result = []
            while p is not None:
                result.append(p)
                p = prev[p]
            return result[::-1]
        for q in ((x,y+1),(x+1,y),(x,y-1),(x-1,y)):
            if q in free and q not in prev:
                queue.append(q)
                prev[q] = p
    return []


def _breach(terrain,free,start,end):
    """Fewest occupied tiles to revisit, then shortest distance, never cross a void."""
    from heapq import heappop, heappush
    if start not in terrain or end not in terrain:
        return None
    initial = int(start not in free)
    costs = {start:(initial,0)}
    prev = {start:None}
    queue = [(initial,0,start)]
    while queue:
        hits,d,p = heappop(queue)
        if costs[p] != (hits,d):
            continue
        if p == end:
            changes = []
            while p is not None:
                if p not in free:
                    changes.append(p)
                p = prev[p]
            return changes[::-1]
        x,y = p
        for q in ((x,y+1),(x+1,y),(x,y-1),(x-1,y)):
            if q not in terrain:
                continue
            cost = hits+int(q not in free),d+1
            if q not in costs or cost < costs[q]:
                prev[q] = p
                costs[q] = cost
                heappush(queue,(*cost,q))
    return None


def _expand(part):
    """Turn compact authored rectangle, spindle and folded strip profiles into editable geometry."""
    if "form" not in part:
        return part
    p = dict(part)
    form = p.pop("form")
    p.setdefault("flat", False)
    rows = p.pop("rows")
    if form == "terrace":
        # Corresponding samples on nested superellipses. Exponent zero means a rectangle.
        # These are open strips. There is no invisible cap across water, pits or passages.
        n = _integer(p.pop("sides",24),8,64)
        if n % 8 or not 2<=len(rows)<=16:
            raise ValueError("Use a multiple of eight sides and 2..16 nested terrace rows")
        cx,cy = p.pop("centre",[0,0])
        verts, triangles = [], []
        for j,(w,d,z,power) in enumerate(rows):
            if not (0<w<=2048 and 0<d<=2048 and (power==0 or 1<=power<=8)):
                raise ValueError("Terrace needs positive dimensions and power 1..8, or zero for a rectangle")
            for i in range(n):
                x,y = math.cos(math.tau*i/n),math.sin(math.tau*i/n)
                div = (abs(x)**power+abs(y)**power)**(1/power) if power else max(abs(x),abs(y))
                verts.append([round(cx+x*w/(2*div)),round(cy+y*d/(2*div)),round(z)])
        for j in range(len(rows)-1):
            for i in range(n):
                a,b = j*n+i,j*n+(i+1)%n
                for face in ([a,a+n,b+n],[a,b+n,b]):
                    (x,y,_),(u,v,_),(r,s,_) = (verts[h] for h in face)
                    if (u-x)*(s-y) <= (v-y)*(r-x):
                        raise ValueError("Terrace rings must stay nested after rounding. Widen the band or reduce sides")
                    triangles.append(face)
        p.update(points=verts,facets=triangles)
        if isinstance(p["paint"],list) and len(p["paint"])==len(rows)-1:
            p["paint"]=[c for c in p["paint"] for _ in range(2*n)]
        return p
    if form == "cloth":
        # Explicit left/right edges along a strip. Author reversed layer separately if needed.
        if not 2 <= len(rows) <= 128 or any(len(row)!=2 for row in rows):
            raise ValueError("Give 2..128 paired edge points")
        p["points"] = [a for row in rows for a in row]
        p["facets"] = [face for i in range(0,len(rows)*2-2,2)
                       for face in ([i,i+1,i+3],[i,i+3,i+2])]
        if p.pop("reverse",False):
            p["facets"] = [f[::-1] for f in p["facets"]]
        return p
    if form == "timber":
        ring = [(-1,-1),(1,-1),(1,1),(-1,1)]
    elif form == "lathe":
        n = _integer(p.pop("sides",8),3,32)
        ring = [(math.cos(math.tau*(i+.5)/n),math.sin(math.tau*(i+.5)/n)) for i in range(n)]
    else:
        raise ValueError("Use timber, lathe or cloth")
    if any(w<=0 or d<=0 for x,y,z,w,d in rows):
        raise ValueError("Give positive full widths and depths")
    p["sections"] = [[[x+a*w/2,y+b*d/2,z] for a,b in ring] for x,y,z,w,d in rows]
    if isinstance(p["paint"], str):
        p["paint"] = [p["paint"]] * (len(rows)-1)
    return p


def _boardwalk(part):
    """Interpolate a rail past stepped, odd-width lanes. Preserve clearance at both sides of each turn."""
    allowed = {"name","form","offsets","width","boards","paint","post","rail","rise","flat","fasteners","rails"}
    if set(part)-allowed:
        raise ValueError("Unknown boardwalk field")
    stem = _label(part["name"])
    width = _integer(part.get("width",3),1,5)
    if width%2!=1:
        raise ValueError("Use an odd walking width")
    boards = _integer(part.get("boards",3),2,6)
    fasteners = _integer(part.get("fasteners",1),0,boards)
    rise = _integer(part.get("rise",100),45,168)
    offsets = [_integer(x,-3,3) for x in part["offsets"]]
    if not 2<=len(offsets)<=8 or any(abs(i-j)>1 for i,j in zip(offsets,offsets[1:])):
        raise ValueError("Give 2..8 row centres, shifting no more than one tile at a time")
    colours = part["paint"]
    if isinstance(colours,str):
        colours=[colours]
    if not colours:
        raise ValueError("Give a board colour")
    out=[]
    def beam(tag,x,y,z,w,d,h,c):
        out.append(_expand(dict(name=stem+tag+str(len(out)),paint=c,form="timber",
                                rows=[[x,y,z,w,d],[x,y,z+h,w,d]])))
    # Side samples run 48 units from each walking tile centre. The rail must also clear the
    # maximum lateral displacement of the interpolant over that half tile, plus its own radius.
    half = width*64 + (54 if len(set(offsets))>1 else 0)
    if (max(offsets)-min(offsets))*128+2*(half+16)>1024:
        raise ValueError("Split the deck at a straight row before this bend")
    nodes=[offsets[0]]+offsets+[offsets[-1]]
    def mid(q):
        u=q+.5
        i=int(u)
        return round(128*(nodes[i]+(u-i)*(nodes[i+1]-nodes[i])))
    n=len(offsets)
    for i in range(n*boards):
        a,b=round(i*128/boards)-64*n,round((i+1)*128/boards)-64*n
        x=mid((i+.5)/boards)
        beam("board",x,(a+b)/2,-14,2*half+18,b-a,18,colours[i%len(colours)])
        if fasteners and i % fasteners == 0:
            for side in [-1,1]:
                beam("plug",x+side*(half-45),(a+b)/2,4,8,8,3,part["post"])
    rails=part.get("rails","both")
    if rails not in ("both","none","left","right"):
        raise ValueError("Use both, none, left or right for boardwalk rails")
    for side in {"both":[-1,1],"none":[],"left":[-1],"right":[1]}[rails]:
        points=[]
        for i in range(2*n+1):
            x=mid(i/2)+side*half
            y=(i-n)*64
            points.append((x,y))
            if i%2==0:
                beam("pile",x,y,-123,18,18,123+rise,part["post"])
                beam("cap",x,y,rise,23,22,12,part["rail"])
        for z,r,c in [(rise,10,part["rail"]),(-24,20,part["post"])]:
            out.append(dict(name=stem+"run"+str(len(out)),paint=c,flat=False,
                            sweep=[[x,y,z,r,r] for x,y in points],axis=[0,0,1],sides=4,phase=math.pi/4))
    if type(part.get("flat",False)) is not bool:
        raise ValueError("Use a boolean flat shading option")
    for section in out:
        section["flat"]=part.get("flat",False)
    return out


def _joinery(part):
    """Frame a vertical opening in the local x/z plane with individually named rails."""
    if part.get("form") == "boardwalk":
        return _boardwalk(part)
    if part.get("form") != "frame":
        return [_expand(part)]
    name = _label(part["name"])
    x,y,z = part["base"]
    w,h = part["span"]
    t = part["gauge"]
    if not (4 <= t < min(w,h)/3 and max(w,h) <= 1024):
        raise ValueError("Keep the frame within eight tiles with an open centre")
    if set(part)-{"form","name","base","span","gauge","paint","brace"}:
        raise ValueError("Unknown frame field")
    a,b = x-w/2+t/2,x+w/2-t/2
    def bar(label,cx,start,width,height):
        return _expand(dict(name=name+label,form="timber",paint=part["paint"],
                            rows=[[cx,y,v,width,t] for v in (start,start+height)]))
    rows = [bar("West",a,z,t,h),bar("East",b,z,t,h),
            bar("Sill",x,z,w-2*t,t),bar("Crown",x,z+h-t,w-2*t,t)]
    if "brace" in part:
        for idx,(left,right) in enumerate(((a,b),(b,a))):
            depth = y + (idx*2-1)*t*.3
            rows.append(dict(name=name+"Tie"+str(idx),flat=False,paint=part["brace"],
                             sweep=[[u,depth,v,t*.32,t*.48] for u,v in
                                    ((left,z+t*.5),(right,z+h-t*.5))],sides=4,axis=[0,1,0],phase=45))
    return rows


def _landscape(field, tiles, z):
    """World-space value noise. All chunks share corners, including displaced anchors."""
    spec = field.get("landscape")
    if spec is None:
        return None
    if not isinstance(spec,dict) or set(spec)-{"seed","range","scale","low","high","edge"}:
        raise ValueError("Landscape uses seed, range, scale, low, high and edge")
    seed = _integer(spec["seed"],0,65535)
    height = _integer(spec.get("range",0),0,128)
    scale = _integer(spec.get("scale",4),2,12)
    if z+height>23 or z-height < -256:
        raise ValueError("Keep landscape height within -256..23, including range")
    def noise(x,y):
        i,u = divmod(x,scale)
        j,v = divmod(y,scale)
        def value(a,b):
            blob = f"{seed}-{a}-{b}".encode()
            return int.from_bytes(hashlib.sha256(blob).digest()[:2],"big")/32767.5-1
        return sum(value(a,b)*w*h for a,w in ((i,scale-u),(i+1,u))
                   for b,h in ((j,scale-v),(j+1,v)))/(scale*scale)
    def corner(x,y):
        if any((x+i,y+j) not in tiles for i in (-1,0) for j in (-1,0)):
            return z
        return z+round(noise(x,y)*height)
    def paint(x,y):
        if "edge" in spec and any((x+i,y+j) not in tiles for i,j in ((1,0),(-1,0),(0,1),(0,-1))):
            return spec["edge"]
        n = sum(noise(x+i,y+j) for i in (0,1) for j in (0,1))/4
        return spec.get("low" if n<-.23 else "high",field["paint"]) if abs(n)>.23 else field["paint"]
    return corner,paint


def _fields(src, pieces, occupied, placements):
    """Tessellate at tile boundaries, leaving real openings under decks and platforms."""
    for key,field in src.get("fields",{}).items():
        _label(key)
        if key in src["groups"] or set(field)-{"rects","except","paint","height","holes","landscape"}:
            raise ValueError("Use a unique field name, rects, except, paint, height, holes or landscape")
        tiles = _rectangles(field["rects"])
        if field.get("holes"):
            tiles -= _rectangles(field["holes"])
        for k in field.get("except",[]):
            module = pieces[k]
            for x,y,r in module["at"]:
                w,h = module.get("size",[1,1])[::(-1 if r%2 else 1)]
                tiles.difference_update((x+i,y+j) for i in range(w) for j in range(h))
        z = _integer(field.get("height",1),-256,23)
        landscape = _landscape(field,tiles,z)
        if not tiles:  # Optional ground cover can be entirely occupied by placed paving.
            continue
        for a,b,c,d in _rows(tiles):
            for x in range(a,c+1,8):
                for y in range(b,d+1,8):
                    w,h = min(8,c-x+1),min(8,d-y+1)
                    name = _label(f"{key}_{w}x{h}")
                    if name in src["modules"]:
                        raise ValueError("Field key collides with an authored module")
                    # A nonblocking tile surface can use a nearby unoccupied anchor.
                    # Translate the geometry back by the displacement.
                    anchor = next(((x+i,y+j) for i,j in ((0,0),(1,0),(0,1),(-1,0),(0,-1))
                                   if (x+i,y+j) not in occupied and -30<=x+i<=30 and -30<=y+j<=30
                                   and x+i+w<=32 and y+j+h<=32),None)
                    if anchor is None:
                        raise ValueError(f"Free an anchor near {(x,y)}")
                    u,v = anchor
                    if (x,y)!=anchor:
                        name = _label(f"{name}_{u-x}_{v-y}")
                    if landscape:
                        name = _label(f"{name}_{x}_{y}")
                    if name in src["modules"]:
                        raise ValueError("Displaced field collides with an authored module")
                    if name not in pieces:
                        if len(pieces)>=96:
                            raise ValueError("Too many chunks. Simplify field cuts")
                        coords = [[128*(i+x-u)-64*w,128*(j+y-v)-64*h,
                                   landscape[0](x+i,y+j) if landscape else z]
                                  for i in range(w+1) for j in range(h+1)]
                        triangles = []
                        for i in range(w):
                            for j in range(h):
                                f = i*(h+1)+j
                                triangles.extend([[f,f+h+1,f+h+2],[f,f+h+2,f+1]])
                        colour = field["paint"]
                        if landscape:
                            colour = [landscape[1](x+i,y+j) for i in range(w)
                                      for j in range(h) for _ in range(2)]
                        part = dict(name="sheet",paint=colour,flat=False,points=coords,facets=triangles)
                        pieces[name] = dict(key=name,size=[w,h],at=[],parts=[part],ambient=16,contrast=12)
                    occupied[anchor] = key
                    placements[name,len(pieces[name]["at"])] = key
                    pieces[name]["at"].append([u,v,0])


def _fit(parts, fit):
    """Resize the built surfaces together about a shared local point, before final rounding."""
    from .object_build import _sections
    if not isinstance(fit,dict) or set(fit)-{"pivot","percent","keep"}:
        raise ValueError("Use pivot, percent and optional keep for fit")
    pivot = [_integer(n,-2048,2048) for n in fit.get("pivot",[0,0,0])]
    scale = [_integer(n,25,200) for n in fit["percent"]]
    keep = fit.get("keep",[])
    if (len(pivot)!=3 or len(scale)!=3 or not isinstance(keep,list)
            or not set(keep)<={x["name"] for x in parts}):
        raise ValueError("Use three coordinates, three percentages and known expanded surface names")
    output = []
    for part in parts:
        if part["name"] in keep:
            output.append(part)
            continue
        if "facets" in part:
            built = dict(part)
        else:
            vertices,faces,paint = _sections(part,1)  # compose_room always uses balanced
            built = dict(name=part["name"],flat=part["flat"],points=vertices.tolist(),
                         facets=faces.tolist(),paint=list(paint))
            if "texture_planes" in part:
                raise ValueError("Give explicit facets for textured surfaces")
        built["points"] = [[anchor+(value-anchor)*pct/100
                            for value,anchor,pct in zip(pt,pivot,scale,strict=True)]
                           for pt in built["points"]]
        output.append(built)
    return output


def _layout(src, joins=None):
    terrain = _rectangles(src["ground"])
    if src.get("voids"):
        terrain -= _rectangles(src["voids"])
    rects = _rows(terrain)
    pieces, solid, placements = {}, [], {}
    occupied = {}
    for key, module in src["modules"].items():
        _label(key)
        row = dict(module)
        if type(row.get("solid")) is not bool:
            raise ValueError("Declare solid on every module")
        if row.pop("solid"):
            solid.append(key)
        if "join" in row and "courses" not in row:
            raise ValueError("Use join on a courses module")
        if "courses" in row:
            from .room_finish import courses
            if key in solid or any(option in row for option in ("parts","fit","match_edges")):
                raise ValueError("Use courses alone on non-solid paving")
            row["parts"]=courses(row.pop("courses"),row.get("size"))
            row.pop("join", None)  # Resolve alongside the placed neighbours, after field exclusions.
        elif "match_edges" in row:
            from .room_finish import match_edges
            if "fit" in row:
                raise ValueError("Check fitted geometry separately before editing surfaces")
            mode=row.pop("match_edges")
            if mode not in ("inside","repeat"):
                raise ValueError("Use inside or repeat to match stone edges")
            row["parts"]=match_edges(row["parts"], row["size"] if mode=="repeat" else None)
        elif any("surface_edit" in p for p in row["parts"]):
            from .room_finish import finish
            if "fit" in row:
                raise ValueError("Check fitted geometry separately before editing surfaces")
            row["parts"] = [finish(p) if "surface_edit" in p else p for p in row["parts"]]
        if row.get("fit",{}).get("keep") and any(p.get("form")=="boardwalk" and (p.get("fasteners",1)!=1 or p.get("rails","both")!="both") for p in row["parts"]):
            raise ValueError("Customized rail or fastener counts change names. Remove keep or use the defaults")
        row["parts"] = [surface for p in row["parts"] for surface in _joinery(p)]
        if "fit" in row:
            row["parts"] = _fit(row["parts"],row.pop("fit"))
        if set(row) - {"parts","ambient","contrast","size"}:
            raise ValueError("Place modules through groups")
        pieces[key] = dict(row,key=key,at=[])
    for group, entries in src["groups"].items():
        _label(group)
        for item in entries:
            if set(item)-{"piece","at","step","count","turn"}:
                raise ValueError("Use piece, at, step, count and turn")
            k = item["piece"]
            x,y,r = item["at"]
            _integer(r,0,3)
            dx,dy = _pair(item.get("step",[0,0]))
            turn = _integer(item.get("turn",0),-3,3)
            for j in range(_integer(item.get("count",1),1,512)):
                a,b = _pair([x+j*dx,y+j*dy])
                if (a,b) in occupied:
                    raise ValueError(f"Anchor {(a,b)} already used by {occupied[a,b]}")
                occupied[a,b] = group
                placements[k,len(pieces[k]["at"])] = group
                pieces[k]["at"].append([a,b,(r+turn*j)%4])
    if "mats" in src:
        from .room_finish import service_mats
        service_mats(src, pieces, placements, occupied, terrain, solid)
    _fields(src,pieces,occupied,placements)
    if any(not row["at"] for row in pieces.values()):
        raise ValueError("Remove unused modules")
    if any("join" in mod for mod in src["modules"].values()):
        from .room_finish import join_courses
        join_courses(src, pieces, placements, joins, terrain)
    return rects,solid,placements,list(pieces.values())


def _ground_layers(scene, tile):
    """Locate overlapping projected surfaces. Probe only low scenery at a walked tile."""
    import numpy as np
    from .room_sightlines import _intersections

    xy = np.array([128*tile[0], 128*tile[1]])
    offsets = np.array([[0,0],[-40,-40],[-40,40],[40,-40],[40,40]])
    start = np.column_stack([xy + offsets, np.full(len(offsets), 24.)])
    end = start.copy()
    end[:,2] = -257
    candidates = [obj for obj in scene.overlapping(end.min(0),start.max(0))
                  if obj["high"][2] < 24]
    if len(candidates) < 2:
        return []
    marked = []
    for obj in candidates:
        rays, _ = _intersections(obj["faces"], start, end-start)
        reverse, _ = _intersections(obj["faces"], end, start-end)
        samples = set(rays.tolist()) | set(reverse.tolist())
        if samples:
            marked.append((obj, samples))
    return [dict(piece=obj["piece"], index=obj["index"], at=obj["at"],
                 z=[int(obj["low"][2]),int(obj["high"][2])], samples=sorted(samples))
            for obj,samples in marked
            if any(samples & other for candidate,other in marked if candidate is not obj)]


def _routes(root,src,rects,solid,groups,report):
    scene,blocked = _scene(root,report["pieces"],solid)
    floor = _rectangles(rects)
    free = floor - blocked
    if not free:
        raise ValueError("Give the player at least one free tile")
    clear = _clearance([root/(k+".bin") for k in report["pieces"]],report["pieces"],solid,free,{})
    eyes = src["eyes"]
    if not 1<=len(eyes)<=8 or not 1<=len(src["walks"])<=32:
        raise ValueError("Use 1..8 eyes and 1..32 walks")
    for k,eye in eyes.items():
        _label(k)
        if len(eye)!=3 or any(_integer(v,-8192,8192)!=v for v in eye) or not any(eye[:2]) or eye[2]<=0:
            raise ValueError("Use [east,north,positive height] eye offsets")
    walks,issues,layered = {},{},{}
    im = Image.new("RGB",(62*12,62*12),"#19222d")
    pen = ImageDraw.Draw(im)
    def point(t):
        return (t[0]+31)*12+6,(30-t[1])*12+6
    for t in floor|blocked:
        x,y = point(t)
        pen.rectangle((x-5,y-5,x+5,y+5),"#884d38" if t in blocked else "#788980")
    for name,w in src["walks"].items():
        _label(name)
        if set(w)-{"from","to","via","avoid","touch","bind"}:
            raise ValueError("Unknown walk field")
        usable = free - {_pair(t) for t in w.get("avoid",[])}
        stops = [_pair(w["from"]),*map(_pair,w.get("via",[])),_pair(w["to"])]
        if len(stops)>34:
            raise ValueError("Use at most 32 intermediate waypoints")
        path = [stops[0]]
        walk = walks[name] = {}
        for a,b in zip(stops,stops[1:]):
            leg = _path(usable,a,b)
            if not leg:
                walk["unreachable"] = [a,b]
                allowed = floor - {_pair(t) for t in w.get("avoid",[])}
                gap = _breach(allowed,usable,a,b)
                if gap is None:
                    walk["repair"] = dict(reason="Terrain break or excluded waypoint. Verify the ground and stop. Do not fill deliberate gaps.")
                else:
                    suspects = []
                    for key in solid:
                        module = report["pieces"][key]
                        for index,(x,y,r) in enumerate(module["at"]):
                            width,height = module["size"][::(-1 if r%2 else 1)]
                            conflict = [q for q in gap if x<=q[0]<x+width and y<=q[1]<y+height]
                            if conflict:
                                suspects.append(dict(group=groups[key,index],piece=key,index=index,at=[x,y,r],tiles=conflict))
                    walk["repair"] = dict(reason="Consider moving the listed placements. Preserve stop, action and alternate route, then rebuild.",minimum_occupied_tiles=gap,placements=suspects)
                path = []
                break
            path.extend(leg[1:])
        walk["path"] = path
        if not path:
            continue
        if "touch" in w:
            k,i = w["touch"]
            obj = report["pieces"][k]
            x,y,r = obj["at"][_integer(i,0,len(obj["at"])-1)]
            width,height = obj["size"][::(-1 if r%2 else 1)]
            a,b = path[-1]
            walk["adjacent"] = max(x-a,0,a-x-width+1)+max(y-b,0,b-y-height+1)==1
        if len(path)>2:
            walk["disjoint_return"] = _path(usable-set(path[1:-1]),path[-1],path[0])
        if walk.get("disjoint_return"):
            pen.line(list(map(point,walk["disjoint_return"])),"#50e3dc",4)
        pen.line(list(map(point,path)),"#ffd885",5)
        for t in path+walk.get("disjoint_return",[]):
            tag = f"{t[0]},{t[1]}"
            if tag in issues:
                continue
            layers = _ground_layers(scene,t)
            if layers:
                layered[tag] = layers
            risk = issues[tag] = {}
            if not _standing(scene,t):
                risk["contact"] = True
            for v,eye in eyes.items():
                view = _trace(scene,t,eye)
                if view["blockers"]:
                    for obj in view["blockers"]:
                        obj["group"] = groups[obj["piece"],obj["at_index"]]
                    risk.setdefault("views",{})[v] = view
            if risk:
                x,y = point(t)
                pen.ellipse((x-4,y-4,x+4,y+4),"#ff425e")
    if layered:
        clear["ground_layers"] = dict(tiles=layered, scope=(
            "Five vertical samples at each walked tile, centre then SW, NW, SE, NE. "
            "Separate placements entirely below height 24. Projected overlap can be intentional. "
            "Check for draw order changes in both directions before cutting a hole."))
    im.save(root/"walk.png")
    from .room_finish import crossings
    return dict(crossings=crossings(scene,walks),clearance=clear, walks=walks, inspected_tiles=len(issues),
                warnings={k:v for k,v in issues.items() if v},solid=solid,walkable_rects=rects,
                scope="Cardinal terrain paths, sampled static eyes and contact. Empty return means no bypass of this path. Verify real collision, click and action in play.")


def _shift(src,moves,protected):
    # Bind named endpoints only. A coincident point on another walk need not be the same stop.
    for walk in src["walks"].values():
        bind = walk.get("bind",{})
        if not isinstance(bind,dict) or set(bind)-{"from","to"}:
            raise ValueError("Bind only from and to endpoints to placement groups")
        for point,group in bind.items():
            if group not in src["groups"]:
                raise ValueError(f"Unknown binding {group}")
            if group in (moves or {}):
                dx,dy = _pair(moves[group])
                x,y = _pair(walk[point])
                walk[point] = [x+dx,y+dy]
    for key,delta in (moves or {}).items():
        if key in protected:
            raise ValueError(f"{key} is protected")
        dx,dy = _pair(delta)
        for row in src["groups"][key]:
            row["at"][0] += dx
            row["at"][1] += dy


def _explore(src, group, protected, nav):
    """Try small reversible blockout changes before spending a render."""
    from copy import deepcopy
    if group not in src["groups"] or group in protected:
        raise ValueError("Explore an existing unlocked group")
    candidates, omitted = [], []
    for distance in (1,2):
        for dx,dy in ((0,distance),(0,-distance),(-distance,0),(distance,0)):
            probe = deepcopy(src)
            move = {group:[dx,dy]}
            try:
                _shift(probe,move,protected)
                rects,solid,_,items = _layout(probe)
                modules = {item["key"]:item for item in items}
                floor = _rectangles(rects)
                used = set()
                def cells(name,index):
                    mod = modules[name]
                    x,y,r = mod["at"][index]
                    w,h = mod.get("size",[1,1])[::(-1 if r%2 else 1)]
                    return {(x+i,y+j) for i in range(w) for j in range(h)}
                for name in solid:
                    for index in range(len(modules[name]["at"])):
                        taken = cells(name,index)
                        if taken & used:
                            raise ValueError(f"Overlapping solid at {name}")
                        used.update(taken)
                steps = {}
                for key,walk in probe["walks"].items():
                    stops = [_pair(walk["from"]),*map(_pair,walk.get("via",[])),_pair(walk["to"])]
                    free = floor-used-set(map(tuple,walk.get("avoid",[])))
                    path = [stops[0]]
                    for a,b in zip(stops,stops[1:]):
                        part = _path(free,a,b)
                        if not part:
                            raise ValueError(f"Blocked {key} at {a} to {b}")
                        path.extend(part[1:])
                    if "touch" in walk:
                        u,v = path[-1]
                        if min(abs(x-u)+abs(y-v) for x,y in cells(*walk["touch"]))!=1:
                            raise ValueError(f"Lost service contact on {key}")
                    if nav["walks"][key].get("disjoint_return") and not _path(
                            free-set(path[1:-1]),path[-1],path[0]):
                        raise ValueError(f"Lost separate return on {key}")
                    steps[key] = len(path)-1
                candidates.append(dict(moves=move,steps=steps,undo={group:[-dx,-dy]}))
            except ValueError as e:
                omitted.append(dict(moves=move,reason=str(e)))
    return dict(options=candidates,rejected=omitted,
                scope="Provisional cardinal footprint screen. Choose by intended view. Rebuild using moves and the same locks, then inspect overhangs, cameras, object bounds and live actions.")


def compose_room(source,out_dir,moves=None,tones=None,locked=None,explore=None):
    file = Path(source).resolve(strict=True)
    dst = Path(out_dir).resolve()
    if dst.exists():
        raise FileExistsError("Use a fresh scene directory")
    src = json.loads(file.read_bytes())
    if src.get("format")!="walk-1":
        raise ValueError("Expected walk-1 source")
    if set(src)-{"format","ground","fields","voids","eyes","walks","actions","journey","mats","palette","modules","groups","reference_png"}:
        raise ValueError("Unknown field in walk-1")
    protected = set(locked or [])
    if not protected <= set(src["groups"]):
        raise ValueError("Unknown protected group")
    _shift(src,moves,protected)
    for key,val in (tones or {}).items():
        if key not in src["palette"]:
            raise ValueError(f"Unknown pigment {key}")
        src["palette"][key] = val
    joins = []
    rects,solid,groups,pieces = _layout(src, joins)
    dst.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        root = Path(tmp)/"order"
        root.mkdir()
        (root/"reference.png").write_bytes((file.parent/src["reference_png"]).read_bytes())
        src["reference_png"] = "reference.png"
        def save(f,data):
            (root/f).write_text(json.dumps(data,indent=2),encoding="utf8")
        save("scene.json",src)
        save("kit.json",dict(reference_png="reference.png",palette=src["palette"],pieces=pieces))
        report = build_room(root/"kit.json",root/"kit")
        nav = _routes(root/"kit",src,rects,solid,groups,report)
        if joins:
            nav["joins"] = joins
        proposals = _explore(src,explore,protected,nav) if explore is not None else None
        if proposals is not None:
            save("options.json",proposals)
        save("routes.json",nav)
        report["scene_sha256"] = hashlib.sha256((root/"scene.json").read_bytes()).hexdigest()
        report["route_sha256"] = hashlib.sha256((root/"routes.json").read_bytes()).hexdigest()
        if "actions" in src:
            report.update(service_points=_services(src, nav), service_solid=nav["solid"],
                          service_ground=nav["walkable_rects"])
        if "journey" in src:
            report.update(journey(src, report.get("service_points", {}), report["pieces"], nav))
        save("kit/build.json",report)
        save("edit.json",dict(parent_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                              moves=moves,tones=tones,locked_positions=sorted(protected)))
        root.rename(dst)
    layers = nav["clearance"].get("ground_layers",{}).get("tiles",{})
    return dict(**({"journey": report["journey"]} if "journey" in report else {}),
                effects=effects(report.get("service_points", {}), report.get("journey")),
                ok=True,options=proposals,joined=len(joins),first_join=next(iter(joins),None),
                edge_contacts=len(nav["crossings"]["contacts"]),
                first_edge_contact=next(iter(nav["crossings"]["contacts"]),None),
                ground_layers=dict(walked_tiles=len(layers),first=next(iter(layers.items()),None),
                    check="Compare unchanged stops both ways. For paving over turf try fields.except on the turf and check the seams." if layers else None),
                service_points=report.get("service_points",{}),source=str(dst/"scene.json"),kit=str(dst/"kit/build.json"),
                routes=str(dst/"routes.json"),map=str(dst/"kit/walk.png"),
                floor_contacts=sum(len(nav["clearance"][k]) for k in ("solid_overhangs","non_solid_intrusions")),warnings=len(nav["warnings"]),first_warning=next(iter(nav["warnings"].items()),None),
                walks={k:dict(steps=len(w["path"])-1 if w["path"] else None,
                              adjacent=w.get("adjacent"),bypass=bool(w.get("disjoint_return")))
                       for k,w in nav["walks"].items()},
                next="Inspect crossings and standing contacts in routes.json. Move a group via moves or revise the named surfaces in scene.json, rebuild into a new folder. Use stage_room for both directions.")
