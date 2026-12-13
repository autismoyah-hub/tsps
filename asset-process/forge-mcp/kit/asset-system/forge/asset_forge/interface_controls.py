"""Expand mutually exclusive native control faces into ordinary IF3 widgets."""
from io import BytesIO
from hashlib import sha256

from PIL import Image, ImageDraw

from .interface_values import _integer


def _plate(style, w, h):
    """Draw at 1x. A primary face has inward pointing brass ends."""
    if style not in ("primary", "quiet", "inset"):
        raise ValueError("Use primary, quiet or inset for plate")
    _integer(w, 32, 512)
    _integer(h, 16, 334)
    image = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(image)
    light, shade, fill = {
        "primary": ("#f6b64a", "#75401e", "#50311e"),
        "quiet": ("#9b8460", "#473321", "#392f26"),
        "inset": ("#211911", "#725d45", "#2b231e"),
    }[style]
    for i, colour in enumerate(("#130f0b", shade, "#20160f", fill)):
        r, b, k = w-1-i, h-1-i, 5-i
        points = [(i, i+k), (i+k, i), (r-k, i), (r, i+k),
                  (r, b-k), (r-k, b), (i+k, b), (i, b-k)]
        draw.polygon(points, colour)
        if i == 1:
            draw.line([points[-1], *points[:3]], light)
    if style != "inset":
        # Break the rim into folded ends. Keep interior clear for bitmap text.
        rim = "#b67632" if style == "primary" else "#71624e"
        draw.line([(5, 2), (w-6, 2)], rim)
        draw.line([(2, 5), (2, h-6)], rim)
        for x, dx in ((1, 1), (w-2, -1)):
            for y, dy in ((1, 1), (h-2, -1)):
                for offset, tone in ((4, light), (5, rim), (6, shade), (7, "#18110c")):
                    draw.line([(x+dx, y+dy*(offset-1)), (x+dx*(offset-1), y+dy)], tone)
                draw.point((x+dx*2, y+dy*2), "#ffdf8c" if style == "primary" else "#bda87f")
    if style == "primary":
        for x, d in ((3, 1), (w-4, -1)):
            y = h//2
            draw.polygon([(x, y-5), (x+5*d, y), (x, y+5)], light, "#261509")
            draw.line([(x+d, y+2), (x+3*d, y)], "#bf7223")
    buf = BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def _label(value, where):
    if (not isinstance(value, str) or not value.strip() or len(value) > 64
            or not value.isprintable() or not value.isascii() or set("<>") & set(value)):
        raise ValueError(f"{where}: use a short plain ASCII label without markup")
    return value


def expand_controls(spec, folder, key_of):
    modes = spec.get("modes")
    if not isinstance(modes, list) or not modes or len(set(map(key_of, modes))) != len(modes):
        raise ValueError("Supply distinct modes, starting with the opening mode")
    metrics = {}
    for font, path in spec.get("font_metrics", {}).items():
        raw = (folder / path).read_bytes()
        if font not in ("494", "495", "496", "497") or len(raw) != 257:
            raise ValueError("Supply compact 257-byte font metrics keyed by font ID")
        metrics[int(font)] = raw
    rows, generated, owners, controls, widths = [], {}, {}, {}, []
    plate_recipes = {}
    keys = {key_of(item["key"]) for item in spec["nodes"]}
    if len(keys) != len(spec["nodes"]) or "root" in keys:
        raise ValueError("Use unique child keys")
    hidden = set()
    for item in spec["nodes"]:
        if item.get("hidden") or item.get("parent") in hidden:
            hidden.add(item["key"])
        if item["kind"] != "control":
            rows.append(item)
            continue
        key = item["key"]
        if set(item) - {"key", "kind", "box", "parent", "faces", "font"}:
            raise ValueError(f"{key}: put appearance and op inside faces")
        if key in hidden:
            raise ValueError(f"{key}: control parents must be visible")
        faces = item["faces"]
        if not isinstance(faces, dict) or set(faces) != set(modes) or not any(faces.values()):
            raise ValueError(f"{key}: supply one face per mode, null for absent")
        font = _integer(item.get("font", 496), 494, 497)
        box = item["box"]
        w, h = box[2:]
        parent = item.get("parent", "root")
        controls[key] = {}
        for index, mode in enumerate(modes):
            face = faces[mode]
            entry = controls[key][mode] = {"show": []}
            if face is None:
                continue
            where = f"{key}/{mode}"
            if (not isinstance(face, dict) or not face or set(face) - {
                    "plate", "sprite", "text", "colour", "op", "hover_colour", "hover_text", "align", "shadow"}):
                raise ValueError(f"{where}: invalid control face")
            if len(rows) >= 2000:
                raise ValueError("Supply at most 2000 expanded child widgets")
            base = dict(parent=parent, box=box, hidden=index != 0)
            if "plate" in face:
                sid = _integer(face.get("sprite"), 30000, 65534)
                # A story wildcard expands to several faces of one control.
                # Only the passive art can be shared. Each action still gets its own ID.
                recipe = (key, face["plate"], w, h)
                if sid in generated and ("story" not in spec or plate_recipes[sid] != recipe):
                    raise ValueError(f"{where}: reserve a unique generated sprite ID per control and style")
                if ("op" in face) == (face["plate"] == "inset"):
                    raise ValueError(f"{where}: use inset for noninteractive status only")
                if sid not in generated:
                    generated[sid] = (_plate(face["plate"], w, h), [w, h])
                    plate_recipes[sid] = recipe
            if "sprite" in face:
                plate = key_of(f"{key}_{mode}_plate")
                rows.append(dict(base, key=plate, kind="sprite", sprite=face["sprite"]))
                entry["show"].append(plate)
            if "text" not in face:
                if set(face) - {"plate", "sprite"}:
                    raise ValueError(f"{where}: a control action requires text")
                continue
            label = key_of(f"{key}_{mode}_label")
            node = dict(base, key=label, kind="text", font=font,
                        text=_label(face["text"], where), colour=face.get("colour", 0xffcf61))
            if "shadow" in face:
                node["shadow"] = face["shadow"]
            if "align" in face:
                node["align"] = face["align"]
            if "op" in face:
                node.update(op=_label(face["op"], where), hover_colour=face.get("hover_colour", 0xffffff))
                if "hover_text" in face:
                    node["hover_text"] = _label(face["hover_text"], where)
                if node["hover_colour"] == node["colour"] and node.get("hover_text", node["text"]) == node["text"]:
                    raise ValueError(f"{where}: give hover a visible change")
                entry["action"] = label
                owners[label] = key
            elif "hover_colour" in face or "hover_text" in face:
                raise ValueError(f"{where}: hover requires op")
            rows.append(node)
            entry["show"].append(label)
            pad = {"primary": 10, "quiet": 5, "inset": 5}.get(face.get("plate"), 0)
            for field in ("text", "hover_text"):
                if field not in node:
                    continue
                span = None
                if font in metrics:
                    span = sum(metrics[font][ord(c)] for c in node[field])
                    if span > w - 2*pad:
                        raise ValueError(f"{where} {field}: {span}px exceeds {w-2*pad}px interior. "
                                         f"Shorten it or widen the slot to {span+2*pad}px")
                widths.append(dict(control=key, mode=mode, field=field, font=font,
                                   advance_px=span, available_px=w-2*pad))
    if not controls:
        raise ValueError("modes require control nodes")
    report = dict(modes=modes, controls=controls, label_widths=widths,
                  metrics_sha256={str(k): sha256(v).hexdigest() for k, v in metrics.items()})
    return rows, generated, owners, report


HOST = """
const faces = Object.entries(data.controls).flatMap(([key,states]) =>
  Object.entries(states).map(([mode,face]) => ({key,mode,...face})));
const controlIds = faces.filter(f=>f.action).map(f=>uid(f.action));
function presentMode(sender, mode) {
  if (!data.modes.includes(mode)) throw new RangeError("Unknown interface mode");
  const active=new Set(faces.filter(f=>f.mode===mode).flatMap(f=>f.show));
  for (const k of new Set(faces.flatMap(f=>f.show))) {
    if (!active.has(k)) sender.sendInterfaceDisplayState(uid(k),true);
  }
  for (const k of active) sender.sendInterfaceDisplayState(uid(k),false);
}
function controlAction(player, mode, buttonId) {
  if (player.getInterfaceId()!==group) return null;
  const face=faces.find(f=>f.mode===mode && f.action && uid(f.action)===buttonId);
  return face ? face.key : null;
}
Object.assign(module.exports,{controlIds,presentMode,controlAction});
"""
