"""Read-only local font preview of a compiled one-line TSPS 242 panel."""
import bz2
import gzip
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import struct
import tempfile
from PIL import Image
from PIL.PngImagePlugin import PngInfo


def _read_group(root, index, group):
    """Single-file, unencrypted, small-id JS5 groups only."""
    with (root/f"main_file_cache.idx{index}").open("rb") as table:
        table.seek(group*6)
        entry=table.read(6)
    length,sector=int.from_bytes(entry[:3],"big"),int.from_bytes(entry[3:],"big")
    if not 5<=length<=1048576:
        raise ValueError("Missing or unsupported bitmap font group")
    raw=bytearray()
    with (root/"main_file_cache.dat2").open("rb") as data:
        while len(raw)<length:
            if not sector:
                raise ValueError("Truncated cache chain")
            data.seek(sector*520)
            header=data.read(8)
            if len(header)!=8 or struct.unpack(">HH",header[:4])!=(group,len(raw)//512) or header[7]!=index:
                raise ValueError("Cache font sector mismatch")
            sector=int.from_bytes(header[4:7],"big")
            count=min(512,length-len(raw))
            block=data.read(count)
            if len(block)!=count:
                raise ValueError("Short cache sector")
            raw.extend(block)
    method=raw[0]
    n=int.from_bytes(raw[1:5],"big")
    if not method:
        if n>len(raw)-5:
            raise ValueError("Short group")
        return bytes(raw[5:5+n])
    size=int.from_bytes(raw[5:9],"big")
    if size>4194304 or n>len(raw)-9 or method not in (1,2):
        raise ValueError("Unsupported font group compression")
    packed=bytes(raw[9:9+n])
    stream=bz2.BZ2File(BytesIO(b"BZh1"+packed)) if method==1 else gzip.GzipFile(fileobj=BytesIO(packed))
    with stream:
        payload=stream.read(size+1)
    if len(payload)!=size:
        raise ValueError("Bad font group length")
    return payload


def _font(root, font):
    table=_read_group(root,13,font)
    src=_read_group(root,8,font)
    if len(table)!=257 or src[-2:]!=b"\x01\x00" or len(src)<2055:
        raise ValueError("Preview requires 256 glyphs and compact advances")
    xs,ys,ws,hs=(struct.unpack_from(">256H",src,len(src)-2050+n*512) for n in range(4))
    end=len(src)-2055-3*src[-2051]
    cursor=0
    glyphs=[]
    for x,y,w,h in zip(xs,ys,ws,hs):
        if max(x,y,w,h)>256:
            raise ValueError("Oversize font glyph")
        flag=src[cursor]
        cursor+=1
        glyph=None
        if w*h:
            bits=bytes(255 if bit else 0 for bit in src[cursor:cursor+w*h])
            glyph=Image.frombytes("L",(h,w) if flag&1 else (w,h),bits)
            if flag&1:
                glyph=glyph.transpose(Image.Transpose.TRANSPOSE)
        glyphs.append((x,y,glyph))
        cursor+=w*h*(2 if flag&2 else 1)
    if cursor!=end:
        raise ValueError("Unexpected glyph encoding")
    top=min(y for y,h in zip(ys,hs) if h)
    bottom=max(y+h for y,h in zip(ys,hs) if h)
    return table,glyphs,top,bottom,sha256(table+src).hexdigest()


def preview_interface(pack_dir, cache_file, out_dir, mode, hover="", snapshot_file=""):
    return _preview(pack_dir, cache_file, Path(out_dir), mode, hover, None, snapshot_file)


def _preview(pack_dir, cache_file, out_dir, mode, hover, omit_sprite, snapshot_file="", snapshot=None):
    """Omit a single managed sprite only for a controlled whole-panel comparison."""
    manifest=Path(cache_file)
    config=json.loads(manifest.read_bytes())
    if config.get("revision")!=242:
        raise ValueError("Specify a matching 242 cache")
    cache=manifest.parent/config["root"]
    out=out_dir
    if out is not None and out.exists():
        raise FileExistsError("Choose a fresh preview directory")
    root=Path(pack_dir).resolve()
    report=json.loads((root/"interface.json").read_bytes())
    def load(key):
        p=(root/key).resolve()
        if not p.is_relative_to(root):
            raise ValueError("Path outside pack")
        b=p.read_bytes()
        if sha256(b).hexdigest()!=report["files"][key]:
            raise ValueError("Pack file changed")
        return b
    name=report["name"]
    data=json.loads(load(f"plugins/interface/{name}.widgets.json"))
    if mode not in data.get("modes",[]):
        raise ValueError("Specify a compiled mode")
    if "ledger" in data:
        from .interface_ledger import project
        project(data, mode, json.loads(Path(snapshot_file).read_bytes()) if snapshot_file else snapshot)
    elif snapshot_file:
        raise ValueError("Snapshots require a ledger")
    controls=data["controls"]
    targets={v[mode]["action"]:k for k,v in controls.items() if v[mode].get("action")}
    if hover and hover not in targets.values():
        raise ValueError("Hover must name an available control")
    managed={k for v in controls.values() for face in v.values() for k in face["show"]}
    shown={k for v in controls.values() for k in v[mode]["show"]}
    nodes=data["nodes"]
    panel=Image.new("RGB",(nodes[0]["rawWidth"],nodes[0]["rawHeight"]),"#29251f")
    base=panel.copy()
    mask=Image.new("L",panel.size)
    fonts,fields={},{}
    typography=[]
    spacing=[]
    pos={0:(0,0,False)}
    for i,n in enumerate(nodes[1:],1):
        key=n["key"]
        a,b,hidden=pos[n["parent"]]
        x,y=a+n["rawX"],b+n["rawY"]
        w,h=n["rawWidth"],n["rawHeight"]
        hidden=hidden or (key not in shown if key in managed else n.get("hidden",False))
        pos[i]=(x,y,hidden)
        if hidden or n["type"]==0:
            continue
        if n["type"]==5:
            if key == omit_sprite or (isinstance(omit_sprite, tuple) and key in omit_sprite):
                continue
            sid=n["spriteId"]
            if sid<30000:
                raise ValueError("Preview supports custom sprites only")
            sprite=Image.open(BytesIO(load(f"data/sprites/{sid}-{name.replace('_','-')}.png"))).convert("RGBA")
            alpha=sprite.getchannel("A")
            if alpha.histogram()[1:255].count(0)!=254:
                raise ValueError("Partial transparency requires client verification")
            for canvas in (panel,base):
                canvas.paste(sprite,(x,y),alpha)
            mask.paste(0,(x,y,x+w,y+h),alpha)
            continue
        font=n["fontId"]
        if font not in fonts:
            fonts[font]=_font(cache,font)
        advances,glyphs,top,bottom,_=fonts[font]
        focused=bool(hover) and targets.get(key)==hover
        text=n.get("text2",n["text"]) if focused else n["text"]
        if not text.isascii() or not text.isprintable() or set("<>")&set(text):
            raise ValueError("Preview supports plain single-line ASCII")
        if key in targets and "  " in text and text == text.strip():
            # A TSPS 242 one-line control collapses interior ASCII space runs.
            # Keep source intent distinct even where the final pixels coincide.
            source = text
            text = " ".join(text.split())
            spacing.append(dict(key=key, source=source, rendered=text))
        length=sum(advances[c] for c in text.encode())
        if length>w or len(fields)>=255:
            raise ValueError(f"{key} needs a single line and at most 255 visible labels")
        left=x+[0,(w-length)//2,w-length][n["xTextAlignment"]]
        start=y-top+int((h-bottom+top)/2)
        color=n.get("mouseOverColor",n["textColor"]) if focused else n["textColor"]
        typography.append((text, x, y, w, h, font, fonts[font][-1], n["xTextAlignment"],
                           n["textShadowed"], color))
        label=len(fields)+1
        fields[label]=dict(key=key,box=[x,y,w,h],text=text,advance=length)
        for code in text.encode():
            dx,dy,shape=glyphs[code]
            if shape:
                u,v=left+dx,start+dy
                for offset in ([1,0] if n["textShadowed"] else [0]):
                    target=(u+offset,v+offset,u+offset+shape.width,v+offset+shape.height)
                    panel.paste("black" if offset else f"#{color:06x}",target,shape)
                    mask.paste(0 if offset else label,target,shape)
            left+=advances[code]
    if out is None:
        return panel
    # Fingerprint the intended text pass separately from its rendered glyphs.
    # A real loss of rendered pixels must still be observable.
    if spacing:
        typography.append(spacing)
    intent=json.dumps([name,mode,hover,panel.size,typography,sha256(base.tobytes()).hexdigest()],
                      separators=(",",":")).encode()
    stamp=sha256(intent).hexdigest()
    # Native pixel probes. Do not call outside points safe until tested on the actual host.
    boxes = {targets[f["key"]]: f["box"] for f in fields.values() if f["key"] in targets}
    probes = {}
    for control, (x, y, w, h) in boxes.items():
        cx, cy = x + w//2, y + h//2
        outside = []
        for a,b in [(x-1,cy), (x+w,cy), (cx,y-1), (cx,y+h)]:
            if 0 <= a < panel.width and 0 <= b < panel.height and not any(
                    l <= a < l+r and t <= b < t+d for l,t,r,d in boxes.values()):
                outside.append([a,b])
        probes[control] = dict(center=[cx,cy], outside=outside, size=[w,h])
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/"frame"
        stage.mkdir()
        for key,image in [("reference",panel),("underpaint",base),("mask",mask)]:
            info=PngInfo()
            info.add_text("forge_ui_intent",stamp)
            info.add_text("forge_ui_role",key)
            image.save(stage/(key+".png"),pnginfo=info)
        (stage/"fields.json").write_text(json.dumps(dict(fields=fields,spacing=spacing,actions=targets,intent=stamp,probes=probes,
             font_digests={f:t[-1] for f,t in fonts.items()},declared_revision=242),indent=2))
        stage.rename(out)
    return dict(spacing=spacing,reference=str(out/"reference.png"),underpaint=str(out/"underpaint.png"),
                mask=str(out/"mask.png"),fields=str(out/"fields.json"),
                scope="Private 1x offline panel. Verify cache provenance and live inputs separately.")
