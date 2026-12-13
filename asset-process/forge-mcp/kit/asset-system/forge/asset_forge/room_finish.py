"""Opt-in surface edits for explicit walk-1 parts. Operate on copies, before compilation."""
from __future__ import annotations
import math
from .object_study import _integer

def _convex(points):
    turns=[]
    for i,c in enumerate(points):
        a,b=points[i-2:i] if i>=2 else (points[i-2],points[i-1])
        turns.append((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))
    return min(turns)>0 or max(turns)<0

def _risk(points,faces):
    values=[]
    for a,b,c in faces:
        def dist(i,j):
            return sum((x-y)**2 for x,y in zip(points[i],points[j]))
        x,y,_=points[a]
        u,v,_=points[b]
        r,s,_=points[c]
        area=abs((u-x)*(s-y)-(v-y)*(r-x))
        edges=[dist(a,b),dist(b,c),dist(c,a)]
        if not area or not min(edges):
            raise ValueError("Collapsed surface")
        values.append(max(max(edges)/area/14,.08*math.sqrt(max(edges)/min(edges))))
    return max(values),sum(x>1 for x in values)

def finish(part):
    p=dict(part)
    opt=p.pop("surface_edit")
    if (not isinstance(opt,dict) or len(opt)!=1 or set(p)!={"name","flat","paint","points","facets"}
            or any(len(v)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>2048 for x in v) for v in p["points"])
            or any(len(t)!=3 or any(type(i)!=int for i in t) for t in p["facets"])):
        raise ValueError("Use a single edit on explicit untextured geometry")
    pts=p["points"]
    if "inset" in opt:
        n=_integer(opt["inset"],1,128)
        rim=[[4,5,6],[4,6,7]]+[f for i in range(4) for j in [(i+1)%4] for f in [[i,j,j+4],[i,j+4,i+4]]]
        if len(pts)!=8 or p["facets"]!=rim:
            raise ValueError("Use a rectangular paver with four base and four top corners")
        def rect(q):
            a,b,c,d=q
            if (len({v[2] for v in q})!=1 or a[1]!=b[1] or c[1]!=d[1] or a[0]!=d[0]
                    or b[0]!=c[0] or a[0]>=b[0] or a[1]>=d[1]):
                raise ValueError("Expected a rectangle starting at minimum x,y")
        rect(pts[:4])
        rect(pts[4:])
        if not (pts[0][0]<pts[4][0] and pts[0][1]<pts[4][1] and pts[2][0]>pts[6][0] and pts[2][1]>pts[6][1]):
            raise ValueError("Top must be inside base")
        top=[[x+dx*n,y+dy*n,pts[4][2]] for (x,y,z),(dx,dy) in zip(pts,[(1,1),(-1,1),(-1,-1),(1,-1)])]
        rect([list(map(round,v)) for v in top])
        p["points"]=pts[:4]+top
        return p
    if (p["facets"]!=[[0,1,2],[0,2,3]] or len(pts)!=4 or not isinstance(p["paint"],str)
            or len({v[2] for v in pts})!=1 or not _convex(pts)):
        raise ValueError("Use a convex level quad with one pigment")
    snapped=[list(map(round,v)) for v in pts]
    if not _convex(snapped):
        raise ValueError("Corner collapsed after snapping")
    if opt.get("diagonal") is True:
        alt=[[0,1,3],[1,2,3]]
        for q in (pts,snapped):
            old,count=_risk(q,p["facets"])
            new,remaining=_risk(q,alt)
            if new+1e-6>=old or remaining>count:
                raise ValueError("Keep the current diagonal")
        p["facets"]=alt
    elif "bands" in opt:
        n=_integer(opt["bands"],2,32)
        a,b,c,d=pts
        # Integer division is symmetric for opposite edge traversals.
        if any(int(x)!=x for v in pts for x in v):
            raise ValueError("Use integer strip corners")
        p["points"]=[[(x*(n-i)+y*i)//n for x,y in zip(u,v)] for i in range(n+1) for u,v in [(a,d),(b,c)]]
        p["facets"]=[tri for i in range(0,2*n,2) for tri in [[i,i+1,i+3],[i,i+3,i+2]]]
        for i in range(0,2*n,2):
            strip=[p["points"][i+j] for j in (0,1,3,2)]
            if not _convex(strip):
                raise ValueError("Reduce the number of bands")
    else:
        raise ValueError("Choose diagonal true, bands or inset")
    return p

def match_edges(parts, repeat=None, *, allow_fan=False):
    """Give both sides of every staggered joint the same snapped boundary vertices.

    Limit the operation to a layer of non-overlapping rectangular pavers with one
    rim colour. Keep the original top triangles. Reject multi-cut edges, which
    need a different triangulation. The enclosing build still enforces its budget.
    """
    if not 1 <= len(parts) <= 700:
        raise ValueError("Use a single paving layer of 1..700 stones")
    corners=set()
    rects=[]
    for p in parts:
        edit=p.get("surface_edit")
        if not isinstance(edit,dict) or set(edit)!={"inset"}:
            raise ValueError("Every stone needs a surface_edit inset")
        paint=p["paint"]
        if not (isinstance(paint,str) or (isinstance(paint,list) and len(paint)==10
                    and all(isinstance(x,str) for x in paint) and len(set(paint[2:]))==1)):
            raise ValueError("Use one rim pigment around the stone")
        # Validate before looking at corners.
        finish(p)
        base=p["points"][:4]
        if any(type(t)!=int for point in base for t in point):
            raise ValueError("Use integer base corners before matching edges")
        x,y,z=base[0]
        u,v,_=base[2]
        if any(z!=level or (x<b and u>a and y<d and v>c) for a,c,b,d,level in rects):
            raise ValueError("Use non-overlapping stones on the same level")
        rects.append((x,y,u,v,z))
        corners.update(map(tuple,base))
    if repeat is not None:
        w,h=[_integer(t,1,8)*64 for t in repeat]
        if (any(x < -w or y < -h or u > w or v > h for x,y,u,v,_ in rects)
                or sum((u-x)*(v-y) for x,y,u,v,_ in rects)!=4*w*h):
            raise ValueError("Use a centered full module before matching repeated joints")
        for x,y,z in tuple(corners):
            if abs(x)==w:
                corners.add((-x,y,z))
            if abs(y)==h:
                corners.add((x,-y,z))
    built=[]
    for part in parts:
        p=finish(part)
        pts=p["points"]
        faces=p["facets"][:2]
        paint=p["paint"]
        tones=paint[:2] if isinstance(paint,list) else paint
        for i in range(4):
            j=(i+1)%4
            a,b=pts[i],pts[j]
            mid=[q for q in corners if all(min(x,y)<=v<=max(x,y) for x,y,v in zip(a,b,q))
                 and q not in (tuple(a),tuple(b))]
            if len(mid)>1 and allow_fan:
                chain = [i]
                for q in sorted(mid, key=lambda q: math.dist(q,a)):
                    chain.append(len(pts))
                    pts.append(list(q))
                chain.append(j)
                tris = [[u,v,i+4] for u,v in zip(chain,chain[1:])] + [[j,j+4,i+4]]
            elif len(mid)>1:
                raise ValueError("Split a long stone first. Use at most one inner corner per edge")
            elif mid:
                m=len(pts)
                pts.append(list(mid[0]))
                tris=[[i,m,i+4],[m,j,j+4],[m,j+4,i+4]]
            else:
                tris=p["facets"][2+i*2:4+i*2]
            faces.extend(tris)
            if isinstance(tones,list):
                tones.extend([paint[2]]*len(tris))
        built.append(dict(p,points=pts,facets=faces,paint=tones))
    return built

def crossings(scene, walks):
    """Clip against the gap between consecutive standing probes on a cardinal walk."""
    import numpy as np
    from .room_package import _touches
    edges=set()
    for row in walks.values():
        for field in ("path","disjoint_return"):
            path=row.get(field) or []
            for a,b in zip(path,path[1:]):
                a,b=sorted([tuple(a),tuple(b)])
                if abs(b[0]-a[0])+abs(b[1]-a[1])!=1:
                    raise ValueError("Expected a single cardinal step")
                edges.add((a,b))
    contacts=[]
    for a,b in sorted(edges):
        # Along the changing axis, the untested strip is 32 units wide.
        low=np.array([128*a[i]+(48 if a[i]!=b[i] else -48) for i in range(2)]+[24])
        high=np.array([128*b[i]+(-48 if a[i]!=b[i] else 48) for i in range(2)]+[220])
        for obj in scene.overlapping(low,high):
            if not _touches(obj["faces"],low,high):
                continue
            tags=[name for name,(start,n) in obj["tags"].items()
                  if _touches(obj["faces"][start:start+n],low,high)]
            contacts.append(dict(edge=[a,b],piece=obj["piece"],at=obj["at"],parts=tags))
    return dict(inspected=len(edges),contacts=contacts,
                scope="Between-tile strips of planned cardinal paths and bypasses, +/-48 units across, height 24..220. Geometry only. Check standing contacts, alternative walks, animation and actual collision separately.")


def courses(spec, size, *, fitted=None):
    """Expand a full repeating module into named rectangular bedded stones."""
    if (not isinstance(spec, dict) or set(spec) != {"along","bed","rise","inset","rows"}
            or spec["along"] not in ("x","y")
            or not isinstance(size,list) or len(size)!=2):
        raise ValueError("Specify along x/y, bed, rise, inset and rows on a sized module")
    w,h=[128*_integer(t,1,8) for t in size]
    vertical=spec["along"]=="y"
    length,depth=(h,w) if vertical else (w,h)
    z=_integer(spec["bed"],-1024,1024)
    top=z+_integer(spec["rise"],1,16)
    bevel=_integer(spec["inset"],1,128)
    rows=spec["rows"]
    if not isinstance(rows,list) or not 1<=len(rows)<=32:
        raise ValueError("Use 1..32 named courses")
    names=set()
    inlays={}
    cross=-depth//2
    parts=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)-{"inlay"}!={"name","width","count","tones","rim"}:
            raise ValueError("Give each course a name, width, count, tones and rim")
        name=row["name"]
        if (not isinstance(name,str) or not name.isascii() or not name.isalpha()
                or len(name)>20 or name in names):
            raise ValueError("Use distinct course names of 1..20 ASCII letters")
        names.add(name)
        width=_integer(row["width"],2*bevel+1,depth)
        count=_integer(row["count"],1,32)
        paints=row["tones"]
        if (not isinstance(paints,list) or not 1<=len(paints)<=count
                or any(not isinstance(c,str) or not c for c in paints+[row["rim"]])):
            raise ValueError("Use a short repeating list of top pigments and one rim")
        if length//count<=2*bevel or len(parts)+count>700:
            raise ValueError("Reduce the stone count or inset")
        opt=row.get("inlay")
        if "inlay" in row:
            if (not isinstance(opt,dict) or set(opt)!={"tone","every","offset"}
                    or not isinstance(opt["tone"],str) or not opt["tone"]):
                raise ValueError("Specify an inlay tone, every and offset")
            step=_integer(opt["every"],1,count)
            phase=_integer(opt["offset"],0,step-1)
            for i in range(phase,count,step):
                inlays[name+str(i)]=opt["tone"]
        for i in range(count):
            lo=length*i//count-length//2
            hi=length*(i+1)//count-length//2
            inset = bevel
            if fitted and name == fitted[0]:
                lo,hi = (t-length//2 for t in fitted[1][i:i+2])
                inset = min(bevel,(hi-lo-1)//2)
                if inset < 1:
                    raise ValueError("Reduce the fitted border count")
            x,y,u,v=(cross,lo,cross+width,hi) if vertical else (lo,cross,hi,cross+width)
            pts=[[x,y,z],[u,y,z],[u,v,z],[x,v,z],
                 [x+inset,y+inset,top],[u-inset,y+inset,top],
                 [u-inset,v-inset,top],[x+inset,v-inset,top]]
            faces=[[4,5,6],[4,6,7]]
            for a in range(4):
                b=(a+1)%4
                faces.extend([[a,b,b+4],[a,b+4,a+4]])
            parts.append(dict(name=name+str(i),points=pts,facets=faces,flat=False,
                              paint=[paints[i%len(paints)]]*2+[row["rim"]]*8,
                              surface_edit={"inset":inset}))
        cross+=width
    if cross!=depth//2:
        raise ValueError("Course widths must fill the cross dimension exactly")
    built=match_edges(parts,size,allow_fan=bool(fitted))
    for part in built:
        if part["name"] in inlays:
            _inlay(part,inlays[part["name"]])
    return built


def _inlay(part, tone):
    """Replace two flat cap triangles with a continuous annulus and lozenge."""
    pts=part["points"]
    x,y,z=pts[4]
    u,v,_=pts[6]
    if min(u-x,v-y)<16 or max(u-x,v-y)>2*min(u-x,v-y):
        raise ValueError("Use inlays on near-square caps at least 16 units across")
    a,b=(x+u)//2,(y+v)//2
    radius=min(u-x,v-y)//3
    start=len(pts)
    pts.extend([[a,b-radius,z],[a+radius,b,z],[a,b+radius,z],[a-radius,b,z]])
    cap=[]
    for i in range(4):
        j=(i+1)%4
        cap.extend([[4+i,4+j,start+i],[4+j,start+j,start+i]])
    cap.extend([[start,start+1,start+2],[start,start+2,start+3]])
    part["facets"]=cap+part["facets"][2:]
    part["paint"]=[part["paint"][0]]*8+[tone,tone]+part["paint"][2:]


def service_mats(src, pieces, placements, occupied, terrain, solid):
    """Lay a directional threshold at a touch walk, leaving the centre clear of detail."""
    from .room_study import _label
    mats = src.get("mats", {})
    if not isinstance(mats, dict):
        raise ValueError("Give mats by action name")
    for name, spec in mats.items():
        if (name not in solid or name not in src.get("actions", {}) or not isinstance(spec, dict)
                or set(spec) - {"width", "point"} != {"bed", "cloth", "trim", "mark"}):
            raise ValueError("Give a solid action, bed, cloth, trim and mark for each mat")
        key = _label("mat_" + name)
        if key in pieces:
            raise ValueError(f"Reserve {key} for the service mat")
        action = src["actions"][name]
        if not isinstance(action, dict) or not isinstance(action.get("walk"), str):
            raise ValueError(f"Give {name} a named approach")
        walk = src["walks"].get(action["walk"], {})
        touch = walk.get("touch")
        if not isinstance(touch, list) or len(touch) != 2 or touch[0] != name:
            raise ValueError(f"Give {name} a walk ending with touch")
        target = pieces[name]
        index = _integer(touch[1], 0, len(target["at"]) - 1)
        x, y, r = target["at"][index]
        w, h = target.get("size", [1, 1])[::-1 if r % 2 else 1]
        a, b = walk["to"]
        if ((a, b) in occupied or (a, b) not in terrain or
                max(x-a, 0, a-x-w+1) + max(y-b, 0, b-y-h+1) != 1):
            raise ValueError(f"Free a floor anchor beside {name} at the service stop")
        for blocker in solid:
            row = pieces[blocker]
            for u, v, turn in row["at"]:
                dx, dy = row.get("size", [1, 1])[::-1 if turn % 2 else 1]
                if u <= a < u+dx and v <= b < v+dy:
                    raise ValueError(f"Move {blocker} off the mat for {name}")
        turn = 0 if b < y else 1 if a < x else 2 if b >= y+h else 3
        half = _integer(spec.get("width", 112), 80, 124) // 2
        if spec.get("width", 112) != 2 * half:
            raise ValueError("Use an even mat width")
        point = _integer(spec.get("point", 18), 0, 24)
        z = _integer(spec["bed"], 0, 16)
        cloth, trim, mark = [spec[k] for k in ("cloth", "trim", "mark")]
        if any(not isinstance(t, str) or t not in src["palette"] for t in (cloth, trim, mark)):
            raise ValueError("Choose mat pigments from the scene palette")
        # The tip reaches the object edge. Keep both stripes visible around the feet.
        # Adjacent panels share snapped edges. No decal or duplicate coplanar faces.
        cols = (-half, 6-half, 16-half, 0, half-16, half-6, half)
        rows = ((-62, 0), (-54, 0), (-44, point), (-32, point),
                (14, point), (26, point), (64-point, point))
        pts, faces, paint = [], [], []
        for j, (v, lift) in enumerate(rows):
            for i, u in enumerate(cols):
                rim = i in (0, 6) or j == 0
                pts.append([u, v + (lift if i == 3 else 0), z if rim else z+4])
                if i and j:
                    k = len(pts)-1
                    faces.extend([[k-8,k-7,k], [k-8,k,k-1]])
                    tone = (trim if i in (1,6) or j == 1 else
                            mark if (i in (2,5) and j in (2,4,6)) or
                                    (i in (3,4) and j in (3,5)) else cloth)
                    paint.extend([tone, tone])
        part = dict(name="weave", points=pts, facets=faces, flat=False, paint=paint)
        pieces[key] = dict(key=key, size=[1,1], at=[[a,b,turn]], parts=[part], ambient=16, contrast=12)
        placements[key,0] = placements[name,index]
        occupied[a,b] = key


def _world_cell(at, size, x, y):
    """Rotate a local tile (including an exterior neighbour) around the occupied box."""
    east, north, turn = at
    w, h = size
    for _ in range(turn):
        x, y, w, h = y, w - 1 - x, h, w
    return east + x, north + y


def _paint_join(parts, row, donor, indices):
    """Keep boundary vertices, matched corner triangles and highlights intact."""
    paints = {row["name"] + str(i): donor["tones"][i % len(donor["tones"])] for i in indices}
    built = []
    for part in parts:
        if part["name"] in paints:
            colors = [paints[part["name"]]] * 2 + [donor["rim"]] * (len(part["facets"]) - 2)
            part = dict(part, paint=colors)
        built.append(part)
    return built


def _intervals(length, count, tiles):
    """Redistribute whole stones within contiguous runs, retaining the total.
    Rounded cumulative counts keep at least one stone per tile when count >= length.
    """
    boundaries = [0] + [i for i in range(1,length) if (i in tiles) != (i-1 in tiles)] + [length]
    cuts, indices = [0], []
    for a,b in zip(boundaries,boundaries[1:]):
        first,last = ((2*i*count+length)//(2*length) for i in (a,b))
        if a in tiles:
            indices.extend(range(first,last))
        n = last-first
        cuts.extend(128*a + 128*(b-a)*j//n for j in range(1,n+1))
    return cuts, tuple(indices)


def join_courses(src, pieces, groups, records, terrain):
    """Break a repeated border only at an adjoining, non-solid footprint."""
    from .room_study import _label

    # Resolve every target before splitting placements, even for reciprocal joins.
    free = terrain.copy()
    for key, module in src["modules"].items():
        if module["solid"]:
            size = pieces[key].get("size", [1,1])
            w,h = [_integer(t,1,16) for t in size]
            free.difference_update(_world_cell(at,size,x,y) for at in pieces[key]["at"]
                                   for x in range(w) for y in range(h))
    footprints = {}
    for key, module in src["modules"].items():
        if "join" not in module:
            continue
        directive = module["join"]
        if (not isinstance(directive, dict) or set(directive)-{"fit"} != {"edge", "to", "like"}
                or directive.get("fit","exact") != "exact"
                or not all(isinstance(v, str) for v in directive.values())):
            raise ValueError("Give a join edge, target module (to) and matching course (like)")
        target = directive["to"]
        other = src["modules"].get(target)
        if not other or other["solid"] or target == key:
            raise ValueError("Join to a different non-solid module")
        if target not in footprints:
            size = pieces[target].get("size", [1, 1])
            w, h = [_integer(t, 1, 16) for t in size]
            footprints[target] = {_world_cell(at, size, x, y) for at in pieces[target]["at"]
                                  for x in range(w) for y in range(h)}

    for key, module in src["modules"].items():
        if "join" not in module:
            continue
        spec, rule = module["courses"], module["join"]
        rows = spec["rows"]
        edge, target = rule["edge"], rule["to"]
        by_name = {r["name"]: r for r in rows}
        row, donor = by_name.get(edge), by_name.get(rule["like"])
        if (not row or not donor or row is donor or "inlay" in row
                or edge not in (rows[0]["name"], rows[-1]["name"])):
            raise ValueError("Join an outer course without inlays to a different course palette")
        piece = pieces[key]
        w, h = piece["size"]
        along_x = spec["along"] == "x"
        length, depth = (w, h) if along_x else (h, w)
        if row["count"] < length:
            raise ValueError("Join needs at least one edge stone per tile")
        cross = -1 if row is rows[0] else depth
        # Whole stones are assigned by the midpoint of the integer base.
        cuts = [j * length * 128 // row["count"] for j in range(row["count"] + 1)]
        tile_of = [(a + b) // 256 for a, b in zip(cuts, cuts[1:])]
        exact = "fit" in rule
        variants = {}
        for i, at in enumerate(piece["at"]):
            def cell(j, k):
                return _world_cell(at, (w, h), j, k) if along_x else _world_cell(at, (w, h), k, j)
            if any(cell(j, k) in footprints[target] for j in range(length) for k in range(depth)):
                raise ValueError(f"{key} and {target} overlap. Join at an outside edge")
            cells = {j: cell(j, cross) for j in range(length) if cell(j, cross) in footprints[target]}
            mask = tuple(j for j, tile in enumerate(tile_of) if tile in cells)
            if exact:
                inside = 0 if cross < 0 else depth-1
                cells = {j:t for j,t in cells.items() if t in free and cell(j,inside) in free}
                _,mask = _intervals(length,row["count"],cells)
            if mask and row["rim"] == donor["rim"] and all(
                    row["tones"][j % len(row["tones"])] == donor["tones"][j % len(donor["tones"])]
                    for j in mask):
                raise ValueError("The selected stones already have the requested pigments")
            variants.setdefault(mask, []).append((i, at, groups[key, i], cells))
        if not any(variants.keys()):
            raise ValueError(f"No {target} touches the outside of {key}.{edge}. Check the edge and rotation")
        if len(variants) > 1 and any(
                walk.get("touch", [None])[0] == key for walk in src["walks"].values()):
            raise ValueError("Join would change a numbered walk target. Name its floor separately")
        if len(pieces) + len(variants) - 1 > 96:
            raise ValueError("Too many paving variants for one room")
        for i in range(len(piece["at"])):
            del groups[key, i]
        for n, mask in enumerate(sorted(variants)):
            name = key if n == 0 else _label(f"{key}_join{n}")
            if n and any(name.lower() == k.lower() for k in pieces):
                raise ValueError(f"Join name {name} is in use")
            parts = piece["parts"]
            detail = {}
            if mask and exact:
                cuts, _ = _intervals(length,row["count"],variants[mask][0][3])
                parts = courses(spec, [w,h], fitted=(edge,cuts))
                detail["local_spans"] = [[cuts[j], cuts[j+1]] for j in mask]
            if mask:
                parts = _paint_join(parts,row,donor,mask)
            locations = []
            for pos, (index, at, group, cells) in enumerate(variants[mask]):
                locations.append(at)
                groups[name, pos] = group
                if mask and records is not None:
                    records.append(dict(source=key, index=index, at=at, group=group, piece=name,
                                        **detail, edge=edge, to=target, tiles=list(cells.values()),
                                        stones=[row["name"] + str(j) for j in mask]))
            pieces[name] = dict(piece, key=name, parts=parts, at=locations)
