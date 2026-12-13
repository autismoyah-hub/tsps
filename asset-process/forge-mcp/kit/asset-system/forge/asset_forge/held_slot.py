"""Native overscan at unchanged projection, with an exact 36x32 consistency check."""
import math
import hashlib
from pathlib import Path
import struct
import tempfile

import numpy as np
from PIL import Image

from . import paths
from .held_focus import _CAMERA
from .held_study import _sha
from .native_renderer import _run_cmd


def _definition(camera, width):
    if (not isinstance(camera,dict) or camera.keys()!=_CAMERA.keys()
            or any(type(camera[k]) is not int or not lo<=camera[k]<=hi for k,(lo,hi) in _CAMERA.items())
            or camera["contrast"]%5):
        raise ValueError("Use the complete integer camera from an exact native icon receipt")
    zoom=camera["zoom2d"]
    if width!=36:
        # Non-standard widths scale the definition zoom by 32/width with integer division.
        zoom=math.ceil(zoom*width/32)
        if zoom>65535 or zoom*32//width!=camera["zoom2d"]:
            raise ValueError("Unsupported overscan zoom")
    def op(code,val):
        return struct.pack(">BH",code,val%65536)
    return (op(1,501)+op(4,zoom)+op(5,camera["xan2d"])+op(6,camera["yan2d"])+
            op(95,camera["zan2d"])+op(7,camera["offsetX2d"])+op(8,camera["offsetY2d"])+
            struct.pack(">BbBbB",113,camera["ambient"],114,camera["contrast"]//5,0))


def _diagnose(small,wide):
    if small.shape!=(32,36,3) or wide.shape!=(64,72,3):
        raise ValueError("Unexpected native screen size")
    if not np.array_equal(small,wide[16:48,16:52]):
        return dict(state="unknown",reason="Native crop did not reproduce the original projection")
    mask=np.any(wide!=[0,0,0],axis=2)
    y,x=np.where(mask)
    if not len(x):
        return dict(state="unknown",reason="Empty enlarged view")
    outside=mask.copy()
    outside[16:48,16:52]=False
    edges=dict(left=int(mask[:,:16].sum()),right=int(mask[:,52:].sum()),
               top=int(mask[:16].sum()),bottom=int(mask[48:].sum()))
    reaches=bool(x.min()==0 or y.min()==0 or x.max()==71 or y.max()==63)
    return dict(state="clipped" if outside.any() else "inside",outside_pixels=int(outside.sum()),
                edges=edges,lower_bound=reaches,visible_pixels=int(mask.sum()-outside.sum()),
                bounds_xyxy=[int(x.min()-16),int(y.min()-16),int(x.max()-16),int(y.max()-16)])


def recenter(camera,view):
    """Return a candidate camera only. Do not silently change the definition."""
    if view["state"]!="clipped" or view.get("lower_bound"):
        return None
    x0,y0,x1,y1=view["bounds_xyxy"]
    if x1-x0>=36 or y1-y0>=32:
        return None
    scale=camera["zoom2d"]/512
    dx=round((17.5-(x0+x1)/2)*scale)
    dy=round(((y0+y1)/2-15.5)*scale)
    new=dict(camera,offsetX2d=camera["offsetX2d"]+dx,offsetY2d=camera["offsetY2d"]+dy)
    if any(not -32768<=new[k]<=32767 for k in ("offsetX2d","offsetY2d")):
        return None
    return new


def _components(mask, diagonal):
    """Return silhouette island sizes, including legitimate detached ornaments."""
    remaining = set(zip(*np.nonzero(mask)))
    sizes = []
    directions = [(1,0),(-1,0),(0,1),(0,-1)]
    if diagonal:
        directions.extend([(1,1),(1,-1),(-1,1),(-1,-1)])
    while remaining:
        queue = [remaining.pop()]
        size = 0
        while queue:
            x,y = queue.pop()
            size += 1
            for dx,dy in directions:
                point = x+dx, y+dy
                if point in remaining:
                    remaining.remove(point)
                    queue.append(point)
        sizes.append(size)
    return sorted(sizes, reverse=True)


def _finish(bare, rgba):
    if bare.shape != (32,36,3) or rgba.shape != (32,36,4):
        raise ValueError("Expected one native 36 by 32 slot")
    shape = np.any(bare != 0, axis=2)
    mask = rgba[:,:,3] != 0
    y,x = np.where(mask)
    margins = [int(x.min()),35-int(x.max()),int(y.min()),31-int(y.max())] if len(x) else []
    if not len(x) or not shape.any() or (shape & ~mask).any():
        state = "unknown"
    else:
        state = "touch" if 0 in margins else "clear"
    return dict(state=state, margins_lrtb=margins, rgba_sha256=hashlib.sha256(rgba.tobytes()).hexdigest(),
                bare_4=_components(shape,False), bare_8=_components(shape,True),
                outlined_8=_components(mask,True))


def _camera_sheet(path, images, views, outlined=None):
    """Preserve the exact model view beside the game finish at the same camera."""
    from PIL import ImageDraw
    path = Path(path)
    if path.suffix.lower() != ".png":
        raise ValueError("Use a new PNG for the camera study")
    cols = min(4, len(images))
    width = 160 if outlined is None else 320
    board = Image.new("RGB", (width*cols, 190*math.ceil(len(images)/cols)), "#242a31")
    draw = ImageDraw.Draw(board)
    checks = []
    for i, (rgb, view) in enumerate(zip(images, views, strict=True)):
        x, y = (i%cols)*width, (i//cols)*190
        def panel(slot, left, label):
            board.paste(slot, (left+8, y+6))
            board.paste(slot.resize((144,128), Image.Resampling.NEAREST), (left+8, y+44))
            draw.text((left+52, y+13), label, fill="white")
        panel(Image.fromarray(rgb), x, f"{i}  bare {view['state']}")
        if outlined is not None:
            rgba = outlined[i]
            checks.append(_finish(rgb, rgba))
            slot = Image.new("RGB",(36,32),"#483b2c")
            icon = Image.fromarray(rgba)
            slot.paste(icon, mask=icon.getchannel("A"))
            state = checks[-1]["state"]
            label = {"clear":"inset","touch":"edge","unknown":"?"}[state]
            panel(slot, x+160, f"{i}  final {label}")
            islands = checks[-1]["outlined_8"]
            if len(islands)>1:
                draw.text((x+168,y+172),f"{len(islands)} islands",fill="#ffd27d")
    with path.open("xb") as f:
        board.save(f, format="PNG")
    return dict(file=str(path.resolve()), sha256=_sha(path), outlined=checks,
                scope="Zero-based input order, native 36x32 and nearest 4x. Final includes outline and shadow. "
                      "Touch means zero margin, regardless of bare pixel loss. Island sizes use 4 or 8 neighbours. "
                      "Inspect deliberate gaps and diagonal joins. Confirm the selected item definition separately.")


def _render_slot(model_bin,cameras, sheet_png=None):
    if not isinstance(cameras,list) or not 1<=len(cameras)<=12:
        raise ValueError("Use one to twelve cameras for one ground model")
    cache,exe=paths.get_rev239_cache_dir(),paths.get_research_items_exe()
    if not exe or not cache:
        raise FileNotFoundError("Configure the rev239 cache and research_items")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        model=root/"ground.bin"
        model.write_bytes(Path(model_bin).read_bytes())
        digest=_sha(model)
        layers=[]
        passes = [(36,32,False), (72,64,False)]
        if sheet_png is not None:
            passes.append((36,32,True))
        for width,height,finish in passes:
            entries=[]
            for i,camera in enumerate(cameras):
                d=root/f"{i}.def"
                d.write_bytes(_definition(camera,width))
                entries.append(f"def:{d}+model:{model}")
            screens=[]
            for background in ["664422","ffffff"]:
                bmp=root/"result.bmp"
                _run_cmd([str(exe),str(cache),"icons",str(bmp),f"size={width}x{height}",
                          f"outline={int(finish)}","shadow=333333" if finish else "shadow=0",f"bg={background}",*entries])
                with Image.open(bmp) as im:
                    screens.append(np.array(im.convert("RGB")))
            rgb=screens[0]
            bg=np.any(rgb!=screens[1],axis=2)
            if finish:
                # Match render_native_item_icon's two-background alpha and near-black outline.
                rgb[np.all(rgb==[0,0,1],axis=2)]=1
                rgb[bg]=0
                rgba=np.dstack((rgb,(~bg).astype(np.uint8)*255))
                outlined=np.split(rgba,len(cameras),axis=1)
                continue
            # Reserve zero for the background, even when the model includes black.
            rgb[~bg & np.all(rgb==0,axis=2)]=1
            rgb[bg]=0
            layers.append(np.split(rgb,len(cameras),axis=1))
        views=[_diagnose(a,b) for a,b in zip(*layers)]
        for cam,view in zip(cameras,views):
            view["trial_camera"]=recenter(cam,view)
        return dict(ground_sha256=digest,views=views,
                    **({"sheet":_camera_sheet(sheet_png,layers[0],views,outlined)} if sheet_png is not None else {}),
                    scope="Views measure bare rev239 pixels. Corners count on both edges. Supply sheet_png to inspect final margins and islands.",
                    next="For a clipped side, adjust one offset and compare again. Verify the exact model receipt and drop.")

def inspect_slot(model_bin,cameras,repair=False,sheet_png=None):
    if type(repair) is not bool or (repair and len(cameras)!=1):
        raise ValueError("Use one camera and a boolean repair request")
    result=(_render_slot(model_bin,cameras) if sheet_png is None
            else _render_slot(model_bin,cameras,sheet_png))
    if not repair:
        return result
    view=result["views"][0]
    if view["state"]!="clipped":
        result["repair"]=dict(status="no_measured_loss" if view["state"]=="inside" else "unknown")
        return result
    c=cameras[0]
    candidates=[dict(c,offsetX2d=0,offsetY2d=0)]
    if view["trial_camera"]:
        trial=view["trial_camera"]
        candidates.extend([trial,dict(trial,offsetY2d=2*c["offsetY2d"]-trial["offsetY2d"]),
                           dict(trial,offsetY2d=c["offsetY2d"]),dict(trial,offsetX2d=c["offsetX2d"])])
    candidates=[v for i,v in enumerate(candidates) if v not in candidates[:i] and
                -32768<=v["offsetY2d"]<=32767]
    shots=_render_slot(model_bin,candidates)
    if shots["ground_sha256"]!=result["ground_sha256"]:
        raise ValueError("Ground model changed during the trial")
    options=[]
    for cam,v in zip(candidates,shots["views"]):
        if v["state"]!="inside":
            continue
        x0,y0,x1,y1=v["bounds_xyxy"]
        options.append((min(x0,y0,35-x1,31-y1),v["visible_pixels"],cam))
    winner=max(options,key=lambda item:item[:2]) if options else None
    result["repair"]=dict(status="candidate" if winner else "reframe_manually",
        camera=winner[2] if winner else None,
        trials=[dict(camera=cam,state=v["state"],bounds=v.get("bounds_xyxy"))
                for cam,v in zip(candidates,shots["views"])])
    result["next"]="Check the proposed view with render_native_item_icon, exact_model true and auto_fit false. Keep the pose and verify the outlined slot. Do not deploy a trial automatically."
    return result
