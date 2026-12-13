"""Retrieve references from an author's local, annotated library of native room studies."""
from pathlib import Path
import hashlib
import json
import re

from PIL import Image


def _words(text):
    return {w for w in re.findall("[a-z0-9]+",text.lower()) if len(w)>2}


def find_room_peers(library, brief, job):
    """Do not infer craft or usability from a file, palette, date or frequency."""
    src = Path(library).resolve(strict=True)
    rows = json.loads(src.read_bytes())
    if not isinstance(rows,list) or len(rows)>1000:
        raise ValueError("Supply up to 1000 local study annotations")
    if not brief.strip() or not job.strip():
        raise ValueError("Supply a brief and the intended job")
    roles = ("function","craft","contrast","caution")
    tokens = _words(brief)
    excluded = []
    options = []
    for index, row in enumerate(rows):
        try:
            if not set(row["roles"])<=set(roles) or not row["family"].strip():
                raise ValueError("Name the family and use function, craft, contrast or caution")
            if not row["lesson"].strip() or not row["limit"].strip():
                raise ValueError("Record both a lesson and an exception")
            study = (src.parent/row["study"]).resolve(strict=True)
            data = json.loads(study.read_bytes())
            if (not data["ok"] or data["renderer"]!="native_rev239_arena_view" or data.get("layouts")):
                raise ValueError("Use a successful unmodified cache room study")
            seen = []
            frame_hashes = []
            for key in ("behind","opposite","diag","reverse","side","high"):
                frame = data["frames"].get("room-"+key)
                if not frame:
                    continue
                path = (study.parent/frame["file"]).resolve(strict=True)
                if path.parent!=study.parent or hashlib.sha256(path.read_bytes()).hexdigest()!=frame["sha256"]:
                    raise ValueError("Changed study image")
                with Image.open(path) as im:
                    if im.size!=(512,334) or im.format!="PNG":
                        raise ValueError("Use native 512 by 334 PNGs")
                seen.append(dict(view=key,file=str(path)))
                frame_hashes.append(frame["sha256"])
                if len(seen)==2:
                    break
            if len(set(frame_hashes))!=2:
                raise ValueError("Supply two distinct occupied game angles")
            same = job.casefold()==row["job"].casefold()
            overlap = sorted(tokens&_words(row["lesson"]+" "+row["job"]+" "+row.get("tags","")))
            options.append((same,len(overlap),index,row,seen,set(frame_hashes),overlap))
        except (OSError,KeyError,AttributeError,ValueError,TypeError) as error:
            excluded.append(dict(row=index,reason=str(error)[:130]))
    # Give scarce roles first choice, while preserving the exact job constraint on functional peers.
    buckets={r:[item for item in options if r in item[3]["roles"] and (r!="function" or item[0])]
             for r in roles}
    for group in buckets.values():
        group.sort(key=lambda x:(not x[0],-x[1],x[2]))
    chosen = {}
    budget = 30000
    def visit(need, selection, families, pixels):
        nonlocal chosen, budget
        score = lambda a:(len(a),"function" in a)
        if score(selection)>score(chosen):
            chosen = selection.copy()
        if not need or len(selection)+len(need)<len(chosen) or len(chosen)==4:
            return
        role, *rest = need
        for same,_,i,row,views,digests,terms in buckets[role]:
            if not budget or len(chosen)==4:
                return
            budget -= 1
            family = row["family"].strip().casefold()
            if family in families or digests & pixels:
                continue
            selection[role] = dict(family=row["family"],job=row["job"],exact_job=same,
                                   matching_terms=terms,views=views,lesson=row["lesson"],limit=row["limit"])
            visit(rest,selection,families|{family},pixels|digests)
            del selection[role]
        visit(rest,selection,families,pixels)
    visit(sorted(roles,key=lambda r:len(buckets[r])),{},set(),set())
    missing=[role for role in roles if role not in chosen]
    return dict(ok=not missing,search_limited=bool(missing and not budget),peers=chosen,missing=missing,excluded=excluded[:8],excluded_count=len(excluded),
                scope="Roles are local annotations. Two matching image hashes establish file integrity only. Confirm the function, camera and family by inspection.",
                next="Narrow the library to fewer independent families and retry." if missing and not budget else
                     "Render another relevant peer with render_native_fortis and extend the library." if missing else
                     "Inspect all selected views in context. Attach relevant same-job examples to an original concept and name one protected feature.")
