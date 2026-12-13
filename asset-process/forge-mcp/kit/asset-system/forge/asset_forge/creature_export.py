"""Replay a local controlled static export against the author's original inputs."""
from pathlib import Path
import hashlib
import json
import tempfile


_STRINGS = ("pack_dir", "pack_sha256", "target_revision", "model_bin", "boss_spec", "native_study")
EXPORT_TOOL = {
    "name": "verify_creature_export",
    "description": ("Rebuild a controlled static NPC package offline before a test mount. Use pack_sha256 "
                    "from the saved package_for_tsps reply and the original local files. No client or art verdict."),
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "required": list(_STRINGS),
        "properties": {key: {"type": "string", "minLength": 1} for key in _STRINGS},
    },
}


def _sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _inventory(root):
    # Only visit paths found on disk. Never follow a path supplied by the checksum list.
    found = {}
    def visit(path):
        if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise ValueError("Export contains a link")
        if path.is_dir():
            for entry in path.iterdir():
                visit(entry)
        elif path.is_file():
            found[path.relative_to(root).as_posix()] = _sha(path)
        else:
            raise ValueError("Unexpected export entry")
    visit(root)
    return found


def _checked(root, expected):
    files = _inventory(root)
    if files.pop("SHA256SUMS.txt", None) != expected:
        raise ValueError("Checksum receipt differs from saved package_for_tsps reply")
    lines = (root / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    if sorted(lines) != sorted(f"{digest}  {name}" for name, digest in files.items()):
        raise ValueError("Changed, missing or additional file in export")
    return files


def _require_ok(doc):
    for field in ("tsps_wire_ok", "roundtrip_ok", "all_audits_ok"):
        if doc.get(field) is not True:
            raise ValueError(f"Blocked by {field}. Inspect the failed package audit before rebuilding.")
    if not doc.get("audits") or any(a.get("ok") is not True for a in doc["audits"]):
        raise ValueError("Missing or failed mesh audit")


def verify_creature_export(pack_dir, pack_sha256, target_revision, model_bin, boss_spec, native_study):
    from .tsps_packager import package_for_tsps

    if target_revision != "rev-239":
        raise ValueError("Only rev-239 is supported for this static export check")
    root = Path(pack_dir)
    files = _checked(root, pack_sha256)
    name = "tsps-manifest.json"
    fragment = "custom-definitions.fragment.json"
    if not {name, fragment} <= files.keys():
        raise ValueError("Missing static package manifest or import fragment")
    old = json.loads((root / name).read_bytes())
    if old.get("domain_id") != "boss_hd_static" or old.get("target_revision") != target_revision:
        raise ValueError("Wrong domain or target revision")
    _require_ok(old)
    row, = json.loads((root / fragment).read_bytes())["rows"]
    model, = old["models"]
    binding = old["native_study"]
    size = binding["size_tiles"]
    with tempfile.TemporaryDirectory(prefix="creature-replay-") as td:
        dest = Path(td)
        result = package_for_tsps(
            domain_id="boss_hd_static", asset_name=old["asset_name"], out_dir=dest,
            model_bins=[model_bin], native_study=native_study, boss_spec=boss_spec,
            polygon_tier=old["polygon_tier"], palette_guard=old["palette_guard"],
            creativity=old["creativity"], rev_era=old["rev_era"], scale_tiles=f"{size}x{size}",
            base_model_id=model["model_id"], static_npc_id=row["id"], npc_scale=binding["npc_scale"],
            ambient=binding["ambient"], contrast_stored=binding["contrast"])
        current = _checked(dest, result["pack_sha256"])
        replay = json.loads((dest / name).read_bytes())
        _require_ok(replay)
        # Timestamps and absolute diagnostic output paths vary with the extraction directory.
        for key in ("packaged_at", "audits", "renders"):
            old.pop(key)
            replay.pop(key)
        if old != replay:
            raise ValueError("Manifest metadata differs from rebuild")
        if ({k: v for k, v in files.items() if k != name} !=
                {k: v for k, v in current.items() if k != name}):
            raise ValueError("Definition, render, fragment or model differs from rebuild")
    if files != _checked(root, pack_sha256):
        raise ValueError("Package changed during verification")
    return dict(ok=True, status="static_export_replayed", target_revision=target_revision,
                pack_sha256=pack_sha256, model_sha256=binding["model_sha256s"][0],
                npc_id=row["id"], model_id=model["model_id"], files_checked=len(files),
                study_sha256=binding["study_sha256"], packet_bytes=result["total_packet_bytes"],
                lighting_advisories=result.get("lighting_advisories", []),
                acceptance_status="pending_owner_verdict", client_verified=False,
                next_action="Check free IDs, both profiles, adjacent player views and real input in a leased client.")
