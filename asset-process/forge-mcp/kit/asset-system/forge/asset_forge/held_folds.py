"""Locate folded interiors in held exports using face ranges, without guessing after loss."""
from pathlib import Path
from .osrs_codec import decode_model
from .surface_contacts import inspect_contacts


def _stations(region, part, faces):
    """Plain lofts emit interval strips first, then the two fan caps."""
    rings = region.get("loft")
    tips = region.get("tips", [])
    if not rings or region.get("sockets") or len(tips) != 2 or any(isinstance(t, dict) for t in tips):
        return None
    width = len(rings[0])
    half_size = len(rings) * 2 * width
    if half_size * (2 if part["mirrored"] else 1) != part["face_count"]:
        return None
    stations = []
    for index in faces:
        local = index % half_size
        interval = local // (2 * width)
        if interval < len(rings)-1:
            stations.append([interval, interval+1])
        else:
            stations.append([0 if local % (2*width) < width else len(rings)-1])
    return stations


def exported_folds(forms, parts, source):
    by_name = {p["name"]:p for p in source}
    count = sum(p['face_count'] for p in parts.values())
    findings = {}
    for form, info in forms.items():
        decoded = decode_model(Path(info['path']).read_bytes())
        if info.get("dropped_degenerate") or len(decoded['faces']) != count:
            findings[form] = dict(status="face_loss", next="Recover dropped faces before locating folds.")
            continue
        result = inspect_contacts(decoded, parts)
        issues = {}
        for name, sample in result["examples"].items():
            first = parts[name]["first_face"]
            issues[name] = dict(kind=sample["kind"], faces=sample["faces"],
                                relative_faces=[i-first for i in sample["faces"]],
                                mirrored_half=sample["mirrored_half"])
            stations = _stations(by_name[name], parts[name], issues[name]["relative_faces"])
            if stations is not None:
                issues[name]["stations"] = stations
        findings[form] = dict(status="examined", regions=issues)
    return dict(forms=findings, scope="Triangle interiors within each authored half only. Joins and appearance untested.",
                next=("Redraw the bend in each named region. Space the stations apart, or narrow the inner turn. "
                      "Check the tips, paint and opposite view after exporting again."
                      if any(row.get("regions") for row in findings.values())
                      else "Inspect joins and the silhouette in both fits. Resolve any face loss first."))
