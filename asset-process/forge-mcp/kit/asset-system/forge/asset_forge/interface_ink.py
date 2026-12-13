"""Matched-frame text regression check. Masks use a nonzero byte per field."""
from pathlib import Path
from PIL import Image


def _read(path, size=None, mask=False):
    with Image.open(path) as image:
        if image.format != "PNG" or max(image.size)>4096 or (size and image.size!=size):
            raise ValueError("Use matched PNG captures up to 4096 pixels per axis")
        if mask and image.mode!="L":
            raise ValueError("Mask must use L mode, zero background and one byte ID per label")
        return image.convert("L" if mask else "RGB")


def _dist(a,b):
    return max(abs(x-y) for x,y in zip(a,b))


def inspect_ink(reference, underpaint, mask, capture):
    """Test loss against a known-good glyph pass, allowing 1px registration error."""
    ref=_read(reference)
    bg=_read(underpaint,ref.size)
    labels=_read(mask,ref.size,True)
    actual=_read(capture,ref.size)
    sources=(ref,bg,labels,actual)
    stamps=[im.info.get("forge_ui_intent") for im in sources]
    roles=[im.info.get("forge_ui_role") for im in sources]
    if any(v is not None for v in stamps[:3]+roles[:3]):
        if (not stamps[0] or stamps[:3]!=[stamps[0]]*3 or
                roles[:3]!=["reference","underpaint","mask"]):
            raise ValueError("Use the reference, underpaint and mask from the same preview")
    if stamps[3] is not None or roles[3] is not None:
        if not stamps[0] or stamps[3]!=stamps[0] or roles[3]!="reference":
            return dict(status="unknown",fields=[],alignment="incompatible",
                        scope="Preview inputs differ. Rebuild a reference for the intended state, style and hover.")
    alignment="same preview intent" if stamps[3] else "unverified capture"
    fields={}
    counts={}
    bounds=labels.getbbox()
    if not bounds:
        raise ValueError("No labelled pixels")
    a,b,r,d=bounds
    for y in range(b,d):
        for x in range(a,r):
            key=labels.getpixel((x,y))
            if key:
                pixel=ref.getpixel((x,y))
                span=_dist(pixel,bg.getpixel((x,y)))
                counts[key]=counts.get(key,0)+1
                fields.setdefault(key,[])
                if span>=16:
                    fields[key].append((x,y,pixel,span))
    findings=[]
    w,h=ref.size
    for key,points in sorted(fields.items()):
        if len(points)<24:
            # A six-pixel minus must not be scored on a percentage. In a matched
            # digital preview we can check exact bytes, including a one-pixel
            # guard for translations. Keep ambiguous changes and raw captures open.
            if stamps[3] and len(points)>=4 and counts[key]==len(points):
                xs,ys=zip(*((x,y) for x,y,_,_ in points))
                guard=(max(0,min(xs)-1), max(0,min(ys)-1), min(w,max(xs)+2), min(h,max(ys)+2))
                observed=actual.crop(guard).tobytes()
                proof=dict(field=key, samples=len(points), region=list(guard),
                           method="exact small glyph neighbourhood")
                if observed==ref.crop(guard).tobytes():
                    findings.append(dict(proof,status="stable",loss=0.0,offset=[0,0]))
                    continue
                if observed==bg.crop(guard).tobytes():
                    findings.append(dict(proof,status="loss",loss=1.0,offset=[0,0],
                        repair="The glyph area matches the empty background. Verify state, layering and focus."))
                    continue
            findings.append(dict(field=key,status="unknown",reason="Insufficient separable ink"))
            continue
        best=None
        for dx,dy in ((0,0),(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
            missing=[]
            for x,y,pixel,span in points:
                if (not 0<=x+dx<w or not 0<=y+dy<h or
                    _dist(pixel,actual.getpixel((x+dx,y+dy)))>.46*span):
                    missing.append((x,y))
            if best is None or len(missing)<len(best[0]):
                best=missing,[dx,dy]
            if not missing:
                break
        missing,delta=best
        loss=len(missing)/len(points)
        finding=dict(field=key,status="loss" if loss>=.10 else "stable" if loss<.04 else "unknown",
                     loss=round(loss,4),samples=len(points),offset=delta)
        if missing:
            xs,ys=zip(*missing)
            finding["region"]=[min(xs),min(ys),max(xs)+1,max(ys)+1]
        if finding["status"]=="loss":
            x0=min(p[0] for p in points)
            x1=max(p[0] for p in points)
            if min(xs)>x0+(x1-x0)*.5:
                advice="Check the right clip and hover advance. Widen the label or shorten its wording."
            elif loss>.8:
                advice="Verify active mode, font, position and foreground against the original background."
            else:
                advice="Inspect the marked area for an overlay or wrapping. Restore clearance."
            finding["repair"]=advice+" Replay this state and the longest neighbouring label."
        findings.append(finding)
    statuses={row["status"] for row in findings}
    status="loss" if "loss" in statuses else "unknown" if "unknown" in statuses else "stable"
    # Compare graphics separately. Equal ink cannot establish sprite delivery.
    from PIL import ImageChops
    delta=ImageChops.difference(ref,actual)
    box=delta.getbbox()
    image_check=dict(exact=not box, region=list(box) if box else None)
    if box:
        planes=delta.split()
        changed=ImageChops.lighter(planes[0],ImageChops.lighter(planes[1],planes[2]))
        image_check.update(changed_pixels=ref.width*ref.height-changed.histogram()[0],
                           next_step="Compare this area at 1x against the same state and hover. "
                                     "For first-use blanks test prime_art, then repeat from cold.")
    return dict(status=status,fields=findings,alignment=alignment,panel=image_check,
                scope="Matched ink only. Restyles and different backgrounds need a fresh reference.")
