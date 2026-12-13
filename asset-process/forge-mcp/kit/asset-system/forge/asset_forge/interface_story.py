"""Graph and native pixel artwork for compile_native_interface. No user code."""
from io import BytesIO
import re
from PIL import Image, ImageDraw

from .interface_values import _integer


def _sign(draw, kind, color, xy, w, h):
    """Draw in an odd square. Keep the terminal and main stroke optically distinct."""
    if len(xy) != 3:
        raise ValueError("Signs take centre x, centre y and radius")
    x, y, r = xy
    _integer(r, 4, 32)
    _integer(x, r, w-1-r)
    _integer(y, r, h-1-r)
    t = max(1, r//4)
    if kind in ("plus", "minus"):
        draw.rectangle((x-r, y-t, x+r, y+t), fill=color)
        if kind == "plus":
            draw.rectangle((x-t, y-r, x+t, y+r), fill=color)
        return
    direction = {"east": 0, "south": 1, "west": 2, "north": 3}[kind]
    points = []
    for a,b in [(-r,-t),(0,-t),(0,-r),(r,0),(0,r),(0,t),(-r,t)]:
        for _ in range(direction):
            a,b = -b,a
        points.append((x+a,y+b))
    draw.polygon(points, fill=color)


def paint(recipe, palette, key_of):
    """Named layers with integer vertices. Reject clipping and invisible colours."""
    w, h = recipe["size"]
    image = Image.new("RGBA", (_integer(w, 1, 512), _integer(h, 1, 334)))
    draw = ImageDraw.Draw(image)
    for name, marks in recipe["layers"].items():
        key_of(name)
        for kind, ink, *xy in marks:
            color = palette.get(ink, ink)
            if not re.fullmatch("#[0-9a-fA-F]{6}", color):
                raise ValueError(f"{name}: expected palette key or #rrggbb")
            if kind in ("plus", "minus", "east", "south", "west", "north"):
                _sign(draw, kind, color, xy, w, h)
                continue
            if kind not in ("line", "polygon", "rectangle", "ellipse", "point"):
                raise ValueError(f"{name}: unknown drawing primitive")
            if len(xy) % 2 or not xy:
                raise ValueError(f"{name}: expected x,y pairs")
            for i, x in enumerate(xy):
                _integer(x, 0, (h if i % 2 else w)-1)
            getattr(draw, kind)(xy, fill=color)
    if not image.getbbox():
        raise ValueError("Empty drawing")
    out = BytesIO()
    image.save(out, format="PNG")
    return out.getvalue(), [w, h]


def expand_story(spec, key_of):
    if spec.get("revision") != 242:
        raise ValueError("Story host targets TSPS 242 only")
    graph = spec["story"]
    if not isinstance(graph, dict) or not 1 <= len(graph) <= 192:
        raise ValueError("Supply 1..192 story states, opening state first")
    modes = list(map(key_of, graph))
    if "modes" in spec:
        raise ValueError("Story declares modes")
    art, ids = {}, {}
    base = _integer(spec.get("sprite_start", 30000), 30000, 65534)
    for index, (name, recipe) in enumerate(spec.get("art", {}).items()):
        sid = ids[key_of(name)] = _integer(base+index, 30000, 65534)
        art[sid] = paint(recipe, spec.get("palette", {}), key_of)
    rows, buttons = [], {m: set() for m in modes}
    for item in spec["nodes"]:
        row = dict(item)
        if "art" in row:
            if row["kind"] != "sprite" or "sprite" in row:
                raise ValueError("Use art on a sprite instead of sprite ID")
            row["sprite"] = ids[row.pop("art")]
        if row["kind"] == "control":
            faces = row["faces"]
            if set(faces) - set(modes) - {"*"}:
                raise ValueError("Unknown face state")
            row["faces"] = {}
            for mode in modes:
                face = faces.get(mode, faces.get("*"))
                if not face:
                    if face is not None or (mode not in faces and "*" not in faces):
                        raise ValueError(f"{row['key']}/{mode}: declare face or null")
                    row["faces"][mode] = None
                    continue
                face = dict(face)
                if "art" in face:
                    if "sprite" in face or "plate" in face:
                        raise ValueError("Choose one graphic")
                    face["sprite"] = ids[face.pop("art")]
                if "op" in face:
                    buttons[mode].add(row["key"])
                row["faces"][mode] = face
        elif "op" in row:
            raise ValueError("Story actions require control faces")
        rows.append(row)
    visited = {modes[0]}
    if "ledger" in spec:
        changed = spec["ledger"]["changed"]
        if changed not in graph:
            raise ValueError("Unknown resource change mode")
        visited.add(changed)
    for mode, state in graph.items():
        if set(state) - {"on", "after", "save"} or type(state.get("save", False)) is not bool:
            raise ValueError(f"{mode}: expected on, optional save or after")
        edges = state["on"]
        if set(edges) != buttons[mode] or "close" not in edges or edges["close"] != "@close":
            raise ValueError(f"{mode}: action/transition mismatch or missing close")
        if "after" in state:
            delay, target = state["after"]
            _integer(delay, 100, 60000)
            if target not in graph:
                raise ValueError("Unknown timer target")
        if any(t != "@close" and t not in graph for t in edges.values()):
            raise ValueError(f"{mode}: missing destination")
    for _ in graph:
        for mode in list(visited):
            state = graph[mode]
            visited.update(set(state["on"].values()) - {"@close"})
            if "after" in state:
                visited.add(state["after"][1])
    if visited != set(graph):
        raise ValueError(f"Unreachable modes {set(graph)-visited}")
    if "prime_art" in spec:
        # Ask for deferred sprites on the opening draw. The shield must cover
        # every texel, including corners. No extra op, timer or stored state.
        names = spec["prime_art"]
        plates = {r["key"]: {f["sprite"]: r["box"][2:] for f in r["faces"].values()
                            if f and "plate" in f and "sprite" in f}
                  for r in rows if r["kind"] == "control"}
        if (not isinstance(names, list) or not 1 <= len(names) <= 32
                or not all(isinstance(k,str) and (k in ids or
                    (k.startswith("plate:") and plates.get(k[6:]))) for k in names)
                or len(set(names)) != len(names)):
            raise ValueError("prime_art needs 1..32 distinct local art keys")
        if not rows:
            raise ValueError("Priming requires the first sprite to cover the panel")
        shield = rows[0]
        cover = shield.get("sprite")
        if (shield.get("kind") != "sprite" or cover not in art or shield.get("hidden")
                or shield.get("parent", "root") != "root" or "op" in shield
                or shield.get("box") != [0,0,spec["width"],spec["height"]]
                or Image.open(BytesIO(art[cover][0])).getchannel("A").getextrema() != (255,255)):
            raise ValueError("Draw an opaque full-panel art sprite first to prime art")
        used = {f.get("sprite") for row in rows if row["kind"] == "control"
                for f in row["faces"].values() if f}
        under = []
        for name in names:
            if name.startswith("plate:"):
                for sid, (w, h) in plates[name[6:]].items():
                    under.append(dict(key=f"prime_{len(under)}", kind="sprite", sprite=sid,
                                      box=[(spec["width"]-w)//2, (spec["height"]-h)//2, w, h]))
                continue
            sid = ids[name]
            if sid not in used or sid == cover:
                raise ValueError("Prime a control graphic used in this story")
            w, h = art[sid][1]
            under.append(dict(key=f"prime_{len(under)}", kind="sprite", sprite=sid,
                              box=[(spec["width"]-w)//2, (spec["height"]-h)//2, w, h]))
        if len(under) > 32:
            raise ValueError("Use at most 32 preload graphics including plate styles")
        rows = under + rows
    return dict(spec, nodes=rows, modes=modes), art, ids


def timeline(data, files):
    """Describe each deadline independently of client delivery or a particular path."""
    graph = data["story"]
    nodes = {n["key"]: n for n in data["nodes"]}
    def appearance(face):
        result = []
        for key in face["show"]:
            n = nodes[key]
            if n["type"] == 5:
                path = "data/sprites/{}-{}.png".format(n["spriteId"], data["name"].replace("_", "-"))
                result.append(files.get(path, n["spriteId"]))
            else:
                result.append(tuple(n.get(k) for k in ("text","textColor","fontId","xTextAlignment","textShadowed")))
        return result
    rows = []
    for mode, state in graph.items():
        if "after" not in state:
            continue
        delay, target = state["after"]
        changed = [k for k,c in data["controls"].items()
                   if appearance(c[mode]) != appearance(c[target])]
        def actions(m):
            return {k:data["components"][data["controls"][k][m]["action"]] for k in graph[m]["on"]}
        before, after = actions(mode), actions(target)
        rows.append(dict(mode=mode, duration_ms=delay, target=target, cues=changed,
                         active=before, next_active=after,
                         warning=None if changed else "No base face change. Add a visible cue or document the intentional hold."))
    return rows


def compact(rows, state):
    """Reuse identical passive faces only. Operations retain mode-specific ids."""
    by_key = {r["key"]: r for r in rows}
    omit = set()
    for modes in state["controls"].values():
        seen = {}
        for face in modes.values():
            for i, key in enumerate(face["show"]):
                if key == face.get("action"):
                    continue
                signature = tuple((k, v) for k, v in by_key[key].items()
                                  if k not in ("key", "hidden", "box"))
                if signature in seen:
                    omit.add(key)
                    face["show"][i] = seen[signature]
                else:
                    seen[signature] = key
    return [r for r in rows if r["key"] not in omit]


# Generated plugin has no authority over money, inventory or account progression.
PLUGIN = r"""
"use strict";
const fs=require("node:fs"), path=require("node:path"), crypto=require("node:crypto");
const ui=require("./NAME.widgets.cjs"), {group,uid}=ui;
const data=require("./NAME.widgets.json"), graph=data.story;
const sessions=new WeakMap();
const all=new Set(Object.values(data.controls).flatMap(v=>Object.values(v).flatMap(f=>f.show)));
const views=new Map(data.modes.map(m=>[m,new Set(Object.values(data.controls).flatMap(v=>v[m].show))]));
const digest=s=>crypto.createHash("sha256").update(s).digest("hex");
const version=digest(JSON.stringify(graph));
function file(player){
  const dir=process.env.FORGE_UI_SAVES;
  if(!dir || !path.isAbsolute(dir)) throw Error("Set FORGE_UI_SAVES to an isolated absolute directory");
  const user=player.getUsername();
  if(!user) throw Error("Missing player identity");
  return path.join(dir,"NAME-"+digest(String(user).toLowerCase())+".json");
}
function read(player){
  let raw;
  try {raw=fs.readFileSync(file(player),"utf8");}
  catch(e){if(e.code==="ENOENT")return data.modes[0];throw e;}
  const {mode,v}=JSON.parse(raw);
  if(v!==version || !views.has(mode) || !graph[mode].save) throw Error("Incompatible UI save");
  return mode;
}
function persist(player,mode){
  const dest=file(player), temp=dest+"."+crypto.randomUUID();
  fs.writeFileSync(temp, JSON.stringify({mode,v:version}),{flag:"wx"});
  try {fs.renameSync(temp,dest);} finally {fs.rmSync(temp,{force:true});}
}
function enter(player,mode,prev){
  const sender=player.getPacketSender(), next=views.get(mode);
  if(graph[mode].save && prev) persist(player,mode);
  const session={mode};
  sessions.set(player,session);
  const old=prev && views.get(prev.mode);
  for(const k of old||all) if(!next.has(k)) sender.sendInterfaceDisplayState(uid(k),true);
  for(const k of next) if(!old || !old.has(k)) sender.sendInterfaceDisplayState(uid(k),false);
  if(process.env.FORGE_UI_TRACE==="1")console.log("FORGE_UI",group,mode);
  if(graph[mode].after){
    const [delay,dest]=graph[mode].after;
    setTimeout(()=>{
      if(player.getInterfaceId()===group && sessions.get(player)===session)enter(player,dest,session);
    },delay);
  }
}
function open({player}){
  const mode=read(player);
  player.setInterfaceId(group);
  player.getPacketSender().sendSubInterface((161<<16)|16,group,0);
  enter(player,mode,null);
  return true;
}
function click({player,buttonId}){
  const prev=sessions.get(player);
  if(!prev)return true;
  const key=ui.controlAction(player,prev.mode,buttonId);
  if(!key)return true;
  const dest=graph[prev.mode].on[key];
  if(dest==="@close"){
    sessions.delete(player);
    player.getPacketSender().closeInterface(group);
  } else enter(player,dest,prev);
  return true;
}
module.exports={name:"NAME",description:"Native interaction",register(api){
  ui.register(api);
  api.registerCommand("NAME",open,api.core.PlayerRights.OWNER,"Open NAME");
  api.onInterfaceActionButton(ui.controlIds,click);
},_test:{open,click,sessions,read}};
"""
