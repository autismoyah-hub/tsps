"""Compile a fixed-pane widget group and named actions for a TSPS host.

Only local declarative data enters the build. The host owns state, persistence,
op validation, widget updates and the command that opens the interface.
"""
from __future__ import annotations

import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import tempfile
import time

from PIL import Image

from .interface_values import _integer


def _key(name):
    if not isinstance(name, str) or not re.fullmatch("[a-z][a-z0-9_]{0,47}", name):
        raise ValueError("Use short lowercase widget keys")
    return name


def _png(path):
    raw = path.read_bytes()
    with Image.open(BytesIO(raw)) as im:
        if im.format != "PNG" or max(im.size) > 4096 or im.n_frames != 1:
            raise ValueError("Supply a single PNG up to 4096 pixels on each axis")
        im.load()
        if not im.convert("RGBA").getchannel("A").getbbox():
            raise ValueError("Empty artwork")
        return raw, list(im.size)


def _encode(data):
    return (json.dumps(data, indent=2, ensure_ascii=True) + "\n").encode()


def _hash(raw):
    return hashlib.sha256(raw).hexdigest()


def compile_interface(spec_file, out_dir):
    src = Path(spec_file)
    dest = Path(out_dir)
    if dest.exists():
        raise FileExistsError("Use a fresh widget pack directory")
    raw = src.read_bytes()
    spec = json.loads(raw)
    name = _key(spec["name"])
    group = _integer(spec["group"], 30000, 32767)
    reference, _ = _png(src.parent / spec["reference_png"])
    width = _integer(spec["width"], 1, 512)
    height = _integer(spec["height"], 1, 334)
    files, sprites, bindings, widgets, hitboxes = {}, {}, {}, [], []
    if "layout" in spec:
        from .interface_layout import resolve_layout
        spec = resolve_layout(spec)
    story = "story" in spec
    if "ledger" in spec and not story:
        raise ValueError("Ledger requires story")
    confirmations = {}
    if story and isinstance(spec.get("ledger"), dict) and "confirm" in spec["ledger"]:
        from .interface_scarcity import confirm_writes
        confirmations = confirm_writes(spec, _key)
    if story:
        from .interface_story import expand_story, compact, PLUGIN
        spec, art, ids = expand_story(spec, _key)
        for sid, (image, size) in art.items():
            sprites[sid] = size
            files[f"data/sprites/{sid}-{name.replace('_', '-')}.png"] = image
    rows = spec["nodes"]
    owners, state, host = {}, {}, ""
    if "modes" in spec or "font_metrics" in spec or any(row.get("kind") == "control" for row in rows):
        from .interface_controls import HOST, expand_controls
        rows, generated, owners, state = expand_controls(spec, src.parent, _key)
        host = HOST
        if story:
            rows = compact(rows, state)
            if confirmations:
                from .interface_scarcity import bind_reviews
                bind_reviews(spec["story"], state, confirmations)
            if generated.keys() & sprites.keys():
                raise ValueError("Duplicate generated sprite ID")
        for sid, (image, size) in generated.items():
            sprites[sid] = size
            files[f"data/sprites/{sid}-{name.replace('_', '-')}.png"] = image
    for row in spec.get("sprites", []):
        sid = _integer(row["id"], 30000, 65534)
        if sid in sprites:
            raise ValueError("Duplicate sprite id")
        image, sprites[sid] = _png(src.parent / row["path"])
        files[f"data/sprites/{sid}-{name.replace('_', '-')}.png"] = image
    if not 1 <= len(rows) <= 2000:
        raise ValueError("Supply 1..2000 child widgets")
    widgets.append(dict(key="root", type=0, rawWidth=width, rawHeight=height,
                        xPositionMode=1, yPositionMode=1))
    bindings["root"] = 0
    sizes = {"root": (width, height)}
    corners = {"root": (0, 0)}
    used = set()
    for item in rows:
        key = _key(item["key"])
        parent = item.get("parent", "root")
        if key in bindings or key in state.get("controls", {}) or parent not in bindings:
            raise ValueError("Use unique keys and declare each parent before its children")
        if widgets[bindings[parent]]["type"] != 0:
            raise ValueError("Parent must be a layer")
        x, y, w, h = item["box"]
        pw, ph = sizes[parent]
        _integer(x, 0, pw - 1)
        _integer(y, 0, ph - 1)
        _integer(w, 1, pw - x)
        _integer(h, 1, ph - y)
        ox, oy = corners[parent]
        sizes[key], corners[key] = (w, h), (x + ox, y + oy)
        bindings[key] = len(widgets)
        node = dict(key=key, parent=bindings[parent], rawX=x, rawY=y, rawWidth=w, rawHeight=h)
        kind = item["kind"]
        if kind == "sprite":
            sid = _integer(item["sprite"], 0, 65534)
            if sid >= 30000:
                if sprites.get(sid) != [w, h]:
                    raise ValueError("Custom sprites must exist and display at 1x")
                used.add(sid)
            node.update(type=5, spriteId=sid, spriteTiling=False)
        elif kind == "text":
            font = _integer(item.get("font", 495), 494, 497)
            colour = _integer(item.get("colour", 0xff981f), 0, 0xffffff)
            text = item["text"]
            if not isinstance(text, str) or len(text) > 512:
                raise ValueError("Expected a short text field")
            shadow = item.get("shadow", True)
            if type(shadow) is not bool:
                raise ValueError("Expected boolean shadow")
            node.update(type=4, fontId=font, text=text, textShadowed=shadow, textColor=colour,
                        xTextAlignment=_integer(item.get("align", 1), 0, 2), yTextAlignment=1)
        elif kind == "layer":
            node.update(type=0)
        else:
            raise ValueError("Expected layer, sprite or text")
        if "hover_colour" in item or "hover_text" in item:
            if kind != "text" or "op" not in item:
                raise ValueError("Hover labels require a text action")
            if "hover_colour" in item:
                node["mouseOverColor"] = _integer(item["hover_colour"], 0, 0xffffff)
            if "hover_text" in item:
                hover = item["hover_text"]
                if not isinstance(hover, str) or not hover.strip() or len(hover) > 64:
                    raise ValueError("Use a short nonempty hover label")
                node["text2"] = hover
        if "hidden" in item:
            if type(item["hidden"]) is not bool:
                raise ValueError("Expected boolean visibility")
            node["isHidden"] = node["hidden"] = node["cachedHidden"] = item["hidden"]
        if "op" in item:
            op = item["op"]
            if not isinstance(op, str) or not 1 <= len(op) <= 48 or not op.strip():
                raise ValueError("An action needs a menu label")
            rect = (x + ox, y + oy, x + ox + w, y + oy + h)
            # Only alternate faces of the very same control may share a target.
            owner = owners.get(key, key)
            if any(owner != other and a < rect[2] and c > rect[0] and b < rect[3] and d > rect[1]
                   for other, (a, b, c, d) in hitboxes):
                raise ValueError("Overlapping action targets")
            hitboxes.append((owner, rect))
            node.update(actions=[op], flags=2)
        widgets.append(node)
    if used != set(sprites) or not hitboxes:
        raise ValueError("Connect all custom sprites and provide an action")
    data = dict(group=group, components=bindings, nodes=widgets)
    if state:
        data.update(modes=state["modes"], controls=state["controls"])
    if story:
        data.update(story=spec["story"], art=ids, revision=242)
        if "ledger" in spec:
            from .interface_ledger import prepare
            PLUGIN = prepare(spec, data, _key, src.parent)
        files[f"plugins/interface/{name}.plugin.js"] = PLUGIN.replace("NAME", name).encode()
    guidance = {}
    if "ledger" in spec:
        from .interface_scarcity import automatic_writes
        automatic = automatic_writes(data)
        guidance.update(confirmations=confirmations, automatic_writes=automatic)
        if automatic:
            guidance["advice"] = ("Opening or refreshing these modes may spend one-use IDs without input. "
                                  "Use ledger.confirm or an explicit review before each write.")
    module = f"plugins/interface/{name}.widgets.json"
    files[module] = _encode(data)
    files[f"plugins/interface/{name}.widgets.cjs"] = (
        '"use strict";\nconst {createWidgetGroup}=require("./widgetGroup");\n'
        f'const data=require("./{name}.widgets.json");\n'
        'const {group,components,nodes}=data;\n'
        'const uid=key=>(group<<16)|components[key];\n'
        'function register(api){\n'
        '  const {widgets,add}=createWidgetGroup(group);\n'
        '  for(const {key,parent,...props} of nodes){\n'
        '    add(components[key],parent===undefined?-1:(group<<16)|parent,\n'
        '        {...props,width:props.rawWidth,height:props.rawHeight});\n'
        '  }\n'
        '  api.registerCustomInterface({groupId:group,widgets});\n'
        '}\nmodule.exports={register,uid,group,components};\n'
        + host
    ).encode()
    report = dict(group=group, name=name, widget_count=len(widgets), action_count=len(hitboxes),
                  sprites=sorted(sprites), definition_sha256=_hash(raw), reference_sha256=_hash(reference),
                  files={k: _hash(v) for k, v in files.items()}, requires_host_logic=not story,
                  acceptance_status="pending_owner_verdict")
    if story:
        report.update(revision=242, command=name, states=len(data["story"]),
                      requires=["widgetGroup.js", "FORGE_UI_SAVES (existing absolute directory)"])
    if "ledger" in spec:
        report.update(requires=["widgetGroup.js", "Node 20+ (player memory only)"],
                      action_count=sum("actions" in n for n in widgets), ledger=spec["ledger"])
    if story and generated:
        report["generated_plates"] = sorted(generated)
    if story and any("after" in s for s in data["story"].values()):
        from .interface_story import timeline
        report["timeline"] = timeline(dict(data, name=name), files)
    if state:
        report["control_plan"] = state
    files["interface.json"] = _encode(report)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/"pack"
        for key, content in files.items():
            p = stage/key
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_bytes(content)
        # A Windows file scanner may temporarily hold a newly written PNG.
        for attempt in range(6):
            try:
                stage.rename(dest)
                break
            except PermissionError as exc:
                if (getattr(exc, "winerror", None) not in (5, 32)
                        or attempt == 5 or dest.exists()):
                    raise
                time.sleep(0.05 * 2**attempt)
    if story:
        return dict(ok=True, **guidance, out_dir=str(dest), report_path=str(dest/"interface.json"),
                    plugin=str(dest/f"plugins/interface/{name}.plugin.js"),
                    group=group, command=name, widget_count=len(widgets), states=len(data["story"]),
                    sprite_count=len(sprites), requires=report["requires"],
                    next_step="Check the report, then test the plugin on an isolated TSPS 242 host.")
    return dict(ok=True, out_dir=str(dest), **report)
