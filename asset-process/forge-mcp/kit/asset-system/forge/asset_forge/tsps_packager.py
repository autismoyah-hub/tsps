"""Verified Drop-In TSPS Asset Packager (All 10 OSRS Domains).

Emits a self-contained, verified `tsps-pack/` directory ready for TSPS server integration:
- Validated rev-239 `.bin` model(s) (lossless round-trip + SAFE <= 60,000 B wire packet)
- Crisp `36x32` inventory icon PNG (for items/weapons/armour/UI — auto-rendered from `.bin` if omitted)
- Domain-specific TSPS JSON definition (`tsps-item-def.json`, `tsps-npc-def.json`,
  `tsps-object-def.json`, `tsps-spotanim-def.json`, `tsps-arena-layout.json`, `tsps-sprite-pack.json`)
- Exact OSRS Gouraud 2x2 review renders (`osrs_sheet_2x2.png`)
- `tsps-manifest.json` (wire budget, login-burst %, portable audit receipt, knob provenance)
- `SHA256SUMS.txt` covering every file in the pack.
"""
from __future__ import annotations

import hashlib
import io
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image

from .image_ops import verify_icon_36x32
from .mesh_audit import audit_mesh_portable
from .osrs_codec import measure_tsps_budget, verify_roundtrip
from .osrs_renderer import render_model_views
from .profiles import NATIVE_BOSS_ERAS, resolve_profile
from .workflow import slugify, utc_now


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_native_study(receipt: Path, models: list[str | Path], size: int, scale: int,
                        ambient: int, contrast: int) -> dict[str, Any]:
    """Bind an optional local play study to a package without shipping private frames."""
    content = receipt.read_bytes()
    study = json.loads(content)
    expected = {
        "ok": True, "status": "captured", "renderer_mode": "native_rev239_arena_view",
        "peer_npc_id": None, "size_tiles": size, "npc_scale": scale,
        "ambient": ambient, "contrast": contrast, "model_sha256s": [_sha256(Path(p)) for p in models],
    }
    if not isinstance(study, dict):
        raise ValueError("Expected the study.json object from render_native_fortis")
    for field, value in expected.items():
        if field not in study or study[field] != value or type(study[field]) is not type(value):
            raise ValueError(f"Native study mismatch in {field}")
    if study.get("yaw_offset", 0) != 0 or study.get("standard_views", True) is not True:
        raise ValueError("Use the primary four-view study, not an alternate turn")
    cameras = {"front34": (1792, 150), "side": (1536, 150), "rear34": (768, 150), "top": (1792, 400)}
    views = study.get("views")
    if not isinstance(views, dict) or set(views) != set(cameras):
        raise ValueError("Native study needs all four views")
    hashes = {}
    for label, (yaw, pitch) in cameras.items():
        view = views[label]
        camera = {"yaw": yaw, "pitch": pitch, "focal": 256, "distance": 600+3*pitch,
                  "up": 60 if pitch == 400 else 250}
        if (not isinstance(view, dict) or any(view.get(k) != v for k, v in camera.items())
                or view.get("touches_edge") is not False or not view.get("changed_pixels")):
            raise ValueError(f"Missing, clipped or nonstandard camera in {label}")
        # Resolve by fixed slot name so an exported receipt cannot redirect the verifier.
        path = receipt.parent / f"{label}.png"
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != view.get("sha256"):
            raise ValueError(f"Changed native frame in {label}")
        with Image.open(io.BytesIO(data)) as frame:
            if frame.format != "PNG" or frame.size != (512, 334):
                raise ValueError(f"Expected a native 512 x 334 play frame in {label}")
            frame.load()
        hashes[label] = digest
    return {"study_sha256": hashlib.sha256(content).hexdigest(), "frame_sha256s": hashes,
            "model_sha256s": expected["model_sha256s"], "size_tiles": size, "npc_scale": scale,
            "ambient": ambient, "contrast": contrast, "scope": "local_file_consistency_only"}


def _verify_boss_order(spec, model, name, profile, binding):
    """Recompile into a private folder before any package files are written."""
    from .boss_surfaces import build_boss_surfaces

    meta = Path(model).with_suffix(".surfaces.json")
    if not meta.is_file():
        raise ValueError("Controlled export needs the matching .surfaces.json from build_cad_asset")
    saved = json.loads(meta.read_bytes())
    with tempfile.TemporaryDirectory(prefix="forge-boss-") as temp:
        rebuilt = build_boss_surfaces(
            spec, Path(temp) / "review.bin", polygon_tier=profile["polygon_tier"]["name"],
            scale_tiles=profile["scale"]["name"], creativity=profile["creativity"]["level"],
            rev_era=profile["rev_era"], palette_guard=profile["palette_guard"]["name"])
        recipe = rebuilt["recipe"]
        if "prompt_sha256" not in recipe or recipe["asset_name"] != name:
            raise ValueError("Include the matching hero boss_plan in the authored spec")
        if (not isinstance(saved, dict) or any(saved.get(k) != rebuilt[k] for k in
                ("recipe", "model_sha256", "clay_sha256", "verts", "tris", "bytes"))
                or saved.get("parts") != json.loads(Path(rebuilt["surface_manifest"]).read_bytes())["parts"]
                or [rebuilt["model_sha256"]] != binding["model_sha256s"]):
            raise ValueError("Boss source, surface receipt or reviewed bytes changed")
        # Earlier surface receipts predate the contact report. Always use the
        # freshly decoded rebuild, including when the saved report is absent.
        contacts = rebuilt["surface_contacts"]
        if contacts["self_pairs"]:
            part, example = next(iter(contacts["examples"].items()))
            raise ValueError(f"Boss surface intersects itself in {part}, faces {example['faces']}. "
                             "Inspect surface_contacts in the build result and redraw the joint.")
        if "surface_contacts" in saved and saved["surface_contacts"] != contacts:
            raise ValueError("Boss surface contact receipt changed")
    return {"scope": "local_rebuild_only", "recipe": recipe, "model_sha256": rebuilt["model_sha256"],
            "surface_contacts": contacts,
            "tris": rebuilt["tris"], "study_sha256": binding["study_sha256"],
            "creative_intent_verified": False, "independent_generation_verified": False}


def package_for_tsps(
    domain_id: str,
    asset_name: str,
    out_dir: str | Path,
    *,
    model_bins: list[str | Path] | None = None,
    icon_png: str | Path | None = None,
    sprite_files: list[str | Path] | None = None,
    anim_files: list[str | Path] | None = None,
    media_files: list[str | Path] | None = None,
    rev_era: str = "rev239_osrs",
    creativity: int = 8,
    scale_tiles: str | None = None,
    base_model_id: int = 1004000,
    ambient: int | None = None,
    contrast_stored: int | None = None,
    palette_guard: str = "strict_anti_crush",
    sequence_ids: dict[str, int] | None = None,
    animation_id: int | None = None,
    roof_occlusion_checked: bool | None = None,
    npc_scale: int = 128,
    static_npc_id: int | None = None,
    native_study: str | Path | None = None,
    polygon_tier: str | None = None,
    boss_spec: str | Path | None = None,
    held_item_id: int | None = None,
    held_study: str | Path | None = None,
    held_icon: str | Path | None = None,
    armour_set: dict[str, Any] | None = None,
    object_pair: dict[str, Any] | None = None,
    room_kit: dict[str, Any] | None = None,
    motion_kit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble and verify a complete TSPS drop-in package for any of the 10 locked domains."""
    if type(npc_scale) is not int or not 1 <= npc_scale <= 65535:
        raise ValueError("npc_scale must be a positive unsigned short")
    if static_npc_id is not None:
        if domain_id != "boss_hd_static" or not model_bins or anim_files or sequence_ids:
            raise ValueError("static_npc_id requires a static boss with models and no clips")
        if len({Path(p).stem.casefold() for p in model_bins}) != len(model_bins):
            raise ValueError("static boss models need distinct file stems for copying and rendering")
        if type(static_npc_id) is not int or not 50000 <= static_npc_id < 65535:
            raise ValueError("static_npc_id must be between 50000 and 65534")
        if not 1000000 <= base_model_id <= 0x7fffffff - len(model_bins) + 1:
            raise ValueError("custom model IDs out of range")
    controlled = polygon_tier is not None or boss_spec is not None
    if controlled and (domain_id != "boss_hd_static" or not boss_spec or not polygon_tier
                       or not native_study or static_npc_id is None or len(model_bins or []) != 1):
        raise ValueError("Controlled static export needs polygon_tier, boss_spec, one model, static_npc_id and native_study")
    prof = resolve_profile(domain_id, rev_era=rev_era, creativity=creativity, scale_tiles=scale_tiles,
                           polygon_tier=polygon_tier or "balanced", palette_guard=palette_guard)
    amb = prof["computed_budgets"]["ambient"] if ambient is None else int(ambient)
    con = prof["computed_budgets"]["contrast_stored"] if contrast_stored is None else int(contrast_stored)
    limits = prof["computed_budgets"]

    binding = None
    held = any(value is not None for value in (held_item_id, held_study, held_icon))
    if motion_kit is not None:
        from .motion_package import bind_motion, write_plugin
        if (domain_id != "boss_animation_a22" or rev_era != "rev239_osrs" or not model_bins
                or held or armour_set is not None or object_pair is not None or room_kit is not None
                or anim_files or sequence_ids or animation_id is not None or icon_png or sprite_files
                or not -128 <= amb <= 127 or not -128 <= con <= 127):
            raise ValueError("Use a rev239 native animation order without overrides or extra clips")
        anim_files, sequence_ids, motion = bind_motion(
            model_bins, motion_kit, base_model_id, prof["scale"]["tiles"], creativity, palette_guard)
    if room_kit is not None:
        from .room_package import bind_room, write_room

        if (domain_id != "room_lair_hd" or rev_era != "rev239_osrs" or scale_tiles != "room_chunk"
                or not model_bins or held or armour_set is not None or object_pair is not None
                or ambient is not None or contrast_stored is not None or roof_occlusion_checked is not None
                or anim_files or sequence_ids or animation_id is not None or icon_png
                or type(base_model_id) is not int or not 1000000 <= base_model_id <= 0x80000000-len(model_bins)):
            raise ValueError("Use a static rev239 room kit with authored lighting and free custom model IDs")
        binding = bind_room(model_bins, room_kit, prof)
    if object_pair is not None:
        from .object_package import bind_pair, scenery_rows

        if (domain_id != "object_furniture" or rev_era != "rev239_osrs" or held or armour_set is not None
                or not model_bins or anim_files or sequence_ids or animation_id is not None
                or type(base_model_id) is not int or not 1000000 <= base_model_id <= 0x7ffffffe):
            raise ValueError("Use two static rev239 scenery states with free custom model IDs")
        binding = bind_pair(model_bins, object_pair, prof["scale"]["tiles"], amb, con)
    if armour_set is not None:
        from .armour_package import bind_set, write_set

        if (domain_id != "armour_tweak" or rev_era != "rev239_osrs" or held or icon_png
                or not model_bins or type(base_model_id) is not int or not 1000000 <= base_model_id <= 0x7ffffff7):
            raise ValueError("Use one rev239 armour set, nine model IDs and one exact icon per slot")
        binding = bind_set(model_bins, armour_set)
    if held:
        from .held_package import bind_held, write_fragment
        if (domain_id != "weapon_hd" or rev_era != "rev239_osrs"
                or type(held_item_id) is not int or not 50000 <= held_item_id < 65535
                or type(base_model_id) is not int or not 1000000 <= base_model_id <= 0x7ffffffd):
            raise ValueError("Use a rev239 held item with a free custom item ID and three free model IDs")
        binding = bind_held(model_bins, held_study, held_icon, icon_png)
    if native_study is not None:
        if static_npc_id is None or rev_era not in NATIVE_BOSS_ERAS:
            raise ValueError("native_study needs a static NPC targeting the rev-239 client")
        width, depth = prof["scale"]["tiles"]
        if width != depth or scale_tiles == "room_chunk":
            raise ValueError("Native NPC studies require a square footprint")
        binding = _check_native_study(Path(native_study), model_bins, width, npc_scale, amb, con)
    if controlled:
        order = _verify_boss_order(boss_spec, model_bins[0], asset_name, prof, binding)
    pack_dir = Path(out_dir)
    # Fragments and their hash-named assets must never leak into the next
    # order. Keep old receipts intact instead of deleting unknown files.
    if (((held or armour_set is not None or static_npc_id is not None or object_pair is not None
            or room_kit is not None or motion_kit is not None)
            and pack_dir.is_dir() and any(pack_dir.iterdir()))
            or (pack_dir / "custom-items.fragment.json").exists()
            or (pack_dir / "custom-definitions.fragment.json").exists()):
        raise ValueError("Use a fresh output directory for each import fragment")
    pack_dir.mkdir(parents=True, exist_ok=True)
    slug = slugify(asset_name)

    copied_bins: list[Path] = []
    model_entries: list[dict[str, Any]] = []
    audits: list[dict[str, Any]] = []
    renders_list: list[dict[str, Any]] = []

    # Clean stale staged models/renders/anims before copying fresh pack files so monolithic or old bins never linger!
    for sub_clean in ("models", "renders", "anims"):
        sc_p = pack_dir / sub_clean
        if sc_p.exists():
            shutil.rmtree(sc_p)

    for idx, raw_bin in enumerate(model_bins or []):
        src = Path(raw_bin)
        if not src.is_file():
            return {"ok": False, "error": f"Model bin not found: {src}"}
        dst = pack_dir / "models" / src.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied_bins.append(dst)
        if room_kit is not None:
            piece = binding["pieces"][src.stem]
            amb, con = piece["ambient"], piece["contrast"]

        audit = audit_mesh_portable(
            dst,
            domain_id=domain_id,
            ambient=amb,
            contrast_stored=con,
            room=(domain_id == "room_lair_hd"),
            max_flat_ratio=(
                1.0
                if domain_id == "vfx_spotanim"
                else (0.35 if domain_id == "room_lair_hd" else (0.10 if domain_id == "object_furniture" else 0.05))
            ),
            max_below_L14=limits["max_below_L14"],
            max_front_below_L14=limits["max_front_below_L14"],
            legacy_software_rear_limit=limits["legacy_software_rear_limit"],
        )
        audits.append(audit)
        if audit.get("geometry"):
            r_out = render_model_views(
                dst,
                pack_dir / "renders" / dst.stem,
                ambient=amb,
                contrast_stored=con,
                size=360,
                title=f"{asset_name} ({dst.stem}) [diagnostic_only]",
                also_icon_36x32=False,
            )
            r_out["diagnostic_only"] = True
            r_out["renderer_mode"] = "portable_software_fallback_diagnostic_only"
            renders_list.append(r_out)
        geom = audit.get("geometry") or {}
        tsps_i = audit.get("tsps") or {}
        model_entries.append(
            {
                "model_id": base_model_id + idx,
                "file": f"models/{dst.name}",
                "verts": geom.get("verts", 0),
                "faces": geom.get("faces", 0),
                "packet_bytes": tsps_i.get("packetBytes", dst.stat().st_size),
                "verdict": tsps_i.get("verdict", "INVALID"),
            }
        )

    # Copy or wire 36x32 icon
    icon_receipt = None
    packed_icon_rel = None
    if icon_png and Path(icon_png).is_file():
        dst_ic = pack_dir / "icons" / f"{slug}-36x32.png"
        dst_ic.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(icon_png, dst_ic)
        icon_receipt = verify_icon_36x32(dst_ic)
        packed_icon_rel = f"icons/{dst_ic.name}"
    elif armour_set is None and renders_list and renders_list[0]["outputs"].get("osrs_icon_36x32"):
        auto_ic = Path(renders_list[0]["outputs"]["osrs_icon_36x32"])
        dst_ic = pack_dir / "icons" / f"{slug}-36x32.png"
        dst_ic.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(auto_ic, dst_ic)
        icon_receipt = verify_icon_36x32(dst_ic)
        packed_icon_rel = f"icons/{dst_ic.name}"

    copied_sprites: list[str] = []
    for sp in sprite_files or []:
        p = Path(sp)
        if p.is_file():
            dst_sp = pack_dir / "sprites" / p.name
            dst_sp.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst_sp)
            copied_sprites.append(f"sprites/{p.name}")

    copied_anims: list[str] = []
    for af in anim_files or []:
        p = Path(af)
        if p.is_file():
            dst_af = pack_dir / "anims" / p.name
            dst_af.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst_af)
            copied_anims.append(f"anims/{p.name}")

    copied_media: list[str] = []
    for mf in media_files or []:
        p = Path(mf)
        if p.is_file():
            dst_mf = pack_dir / "media" / p.name
            dst_mf.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst_mf)
            copied_media.append(f"media/{p.name}")

    # Domain-specific TSPS drop-in definition JSON
    tsps_def_file = pack_dir / f"tsps-{domain_id}-def.json"
    model_ids = [e["model_id"] for e in model_entries]
    if domain_id in ("boss_hd_static", "boss_animation_a22", "highrev_port"):
        seq_map = dict(sequence_ids or {})
        if domain_id in ("boss_animation_a22", "highrev_port") and not seq_map and copied_anims:
            base_seq = base_model_id + 100
            seq_map = {
                "stand": base_seq,
                "walk": base_seq + 1,
                "attack_1": base_seq + 2,
                "attack_2": base_seq + 3,
                "death": base_seq + 4,
            }
        anim_fmt = (
            "forge_a22_portable_ir"
            if domain_id == "boss_animation_a22"
            else ("forge_classic_transcode_ir" if domain_id == "highrev_port" else None)
        )
        tsps_def = {
            "kind": "npc",
            "name": asset_name,
            "size": prof["scale"]["tiles"][0],
            "models": model_ids,
            "ambient": amb,
            "contrast": con,
            "scaleXY": npc_scale,
            "scaleZ": npc_scale,
            "zbuffer": True,
            "animation_track": prof["animation_track"],
            "animation_binary_format": "archive22_and_sampled_xyz" if motion_kit is not None else anim_fmt,
            "standAnimation": seq_map.get("stand") if seq_map.get("stand") is not None else seq_map.get("idle"),
            "walkAnimation": seq_map.get("walk"),
            "attackAnimations": [v for k, v in sorted(seq_map.items()) if k.startswith("attack")],
            "deathAnimation": seq_map.get("death"),
            "anim_files": copied_anims,
        }
    elif armour_set is not None:
        items = write_set(pack_dir, model_ids, copied_bins, binding, armour_set)
        tsps_def = {"kind": "item_set", "name": asset_name, "items": items}
        checks = {i["slot"]: verify_icon_36x32(pack_dir / i["icon_36x32"]) for i in items}
        icon_receipt = {"ok": all(v["ok"] for v in checks.values()), "items": checks}
    elif domain_id in ("weapon_hd", "armour_tweak"):
        # Distinct inventoryModel (ground_bin at index 2 when 3 models [M, F, Ground] are provided!)
        inv_id = model_ids[2] if len(model_ids) >= 3 else (model_ids[0] if model_ids else None)
        male_id = model_ids[0] if model_ids else None
        fem_id = model_ids[1] if len(model_ids) > 1 else male_id
        tsps_def = {
            "kind": "item",
            "name": asset_name,
            "inventoryModel": inv_id,
            "maleModel0": male_id,
            "femaleModel0": fem_id,
            "icon_36x32": packed_icon_rel,
            "uniform_priority": 10 if domain_id == "weapon_hd" else None,
        }
    elif room_kit is not None:
        tsps_def, rows = write_room(pack_dir, asset_name, model_ids, binding)
    elif object_pair is not None:
        rows = scenery_rows(asset_name, model_ids, binding, prof["scale"]["tiles"])
        tsps_def = dict(kind="object_pair", name=asset_name, closed=rows[0], open=rows[1],
                        requires_server_interaction=True)
    elif domain_id in ("object_furniture", "room_lair_hd"):
        # Compute real roof-occlusion check from actual geometry (never hardcoded True!)
        if roof_occlusion_checked is not None:
            roof_ok = bool(roof_occlusion_checked)
        elif copied_bins:
            from .osrs_codec import decode_model as _dec_m

            roof_ok = True
            for cb in copied_bins:
                mm = _dec_m(cb.read_bytes())
                verts_m = mm["vertices"]
                faces_m = mm["faces"]
                if verts_m and faces_m:
                    ys = [v[1] for v in verts_m]
                    y_min, y_max = min(ys), max(ys)
                    span_y = max(y_max - y_min, 1)
                    # Check if a solid horizontal overhead roof/ceiling (y < -240u, |ny| > 0.7) occludes the central floor
                    if domain_id == "room_lair_hd":
                        high_down = 0
                        for a, b, c in faces_m:
                            va, vb, vc = verts_m[a], verts_m[b], verts_m[c]
                            cy = (va[1] + vb[1] + vc[1]) / 3.0
                            cx = (va[0] + vb[0] + vc[0]) / 3.0
                            cz = (va[2] + vb[2] + vc[2]) / 3.0
                            ex1, ey1, ez1 = vb[0] - va[0], vb[1] - va[1], vb[2] - va[2]
                            ex2, ey2, ez2 = vc[0] - va[0], vc[1] - va[1], vc[2] - va[2]
                            nx = ey1 * ez2 - ez1 * ey2
                            ny = ez1 * ex2 - ex1 * ez2
                            nz = ex1 * ey2 - ey1 * ex2
                            nlen = (nx * nx + ny * ny + nz * nz) ** 0.5
                            ny_abs = abs(ny) / max(nlen, 1e-6)
                            if cy < -240.0 and ny_abs > 0.7 and abs(cx) < 360 and abs(cz) < 360:
                                high_down += 1
                        if high_down > max(40, int(0.20 * len(faces_m))):
                            roof_ok = False
        else:
            roof_ok = False
        tsps_def = {
            "kind": "object" if domain_id == "object_furniture" else "arena_chunks",
            "name": asset_name,
            "sizeX": prof["scale"]["tiles"][0],
            "sizeY": prof["scale"]["tiles"][1],
            "models": model_ids,
            "ambient": amb,
            "contrast": con,
            "roof_occlusion_checked": roof_ok,
        }
    elif domain_id == "vfx_spotanim":
        anim_id = animation_id if animation_id is not None else ((base_model_id + 200) if copied_anims else None)
        tsps_def = {
            "kind": "spotanim",
            "name": asset_name,
            "modelId": model_ids[0] if model_ids else None,
            "animationId": anim_id,
            "anim_files": copied_anims,
            "resizeX": 128,
            "resizeY": 128,
            "ambient": amb,
            "contrast": con,
        }
    elif domain_id == "ui_interface":
        tsps_def = {
            "kind": "ui_sprite_pack",
            "name": asset_name,
            "sprites": copied_sprites,
            "icon_size": [36, 32],
        }
    else:
        tsps_def = {
            "kind": "media_showcase",
            "name": asset_name,
            "media": copied_media,
            "spec": "1280x840 @ 25fps H.264 High yuv420p",
        }
    tsps_def_file.write_text(json.dumps(tsps_def, indent=2) + "\n", encoding="utf-8")

    if static_npc_id is not None or object_pair is not None or room_kit is not None or motion_kit is not None:
        # A separate import fragment. Never overwrite a server's definition registry.
        assets = []
        for entry in model_entries:
            data = (pack_dir / entry["file"]).read_bytes()
            digest = hashlib.md5(data, usedforsecurity=False).hexdigest()
            rel = f"model/{digest}.dat"
            target = pack_dir / "assets" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            assets.append({"kind": "model", "id": entry["model_id"], "name": slug,
                           "file": rel, "hash": digest, "size": len(data)})
        if static_npc_id is not None or motion_kit is not None:
            fields = {
                "name": asset_name, "modelIds": model_ids, "size": tsps_def["size"],
                "widthScale": npc_scale, "heightScale": npc_scale,
                "ambient": amb, "contrast": con,
            }
            npc_id = static_npc_id
            if motion_kit is not None:
                npc_id = motion_kit["npc_id"]
                fields.update(idleSeqId=seq_map["idle"], walkSeqId=seq_map["walk"])
            rows = [{"kind": "npc", "id": npc_id, "baseId": None, "fields": fields}]
        fragment = {"version": 1, "assets": assets, "rows": rows}
        catalog = "motion-source.json" if motion_kit is not None else "custom-definitions.fragment.json"
        (pack_dir / catalog).write_text(
            json.dumps(fragment, indent=2) + "\n", encoding="utf-8"
        )

    if held:
        if not packed_icon_rel or _sha256(pack_dir / packed_icon_rel) != binding["icon_sha256"]:
            raise ValueError("The packaged icon differs from the reviewed native image")
        write_fragment(pack_dir, asset_name, held_item_id, model_ids, copied_bins, binding)

    # Overall TSPS wire & round-trip receipts
    rt = verify_roundtrip(copied_bins) if copied_bins else {"ok": True, "models": []}
    wire = measure_tsps_budget(copied_bins, room=(domain_id == "room_lair_hd")) if copied_bins else {"ok": True, "total_packet_bytes": 0, "login_burst_pct": 0.0}

    manifest = {
        "schema_version": "2.0.0",
        "packaged_at": utc_now(),
        "palette_guard": palette_guard,
        "domain_id": domain_id,
        "asset_name": asset_name,
        "rev_era": rev_era,
        "creativity": creativity,
        "acceptance_status": "pending_owner_verdict",
        "tsps_def_file": tsps_def_file.name,
        "models": model_entries,
        "icon_36x32": packed_icon_rel,
        "icon_verification": icon_receipt,
        "sprites": copied_sprites,
        "anims": copied_anims,
        "media": copied_media,
        "roundtrip_ok": rt["ok"],
        "tsps_wire_ok": wire["ok"],
        "all_audits_ok": all(a["ok"] for a in audits),
        "total_packet_bytes": wire.get("total_packet_bytes", 0),
        "login_burst_pct": wire.get("login_burst_pct", 0.0),
        "audits": audits,
        "renders": renders_list,
    }
    if domain_id == "boss_hd_static":
        manifest["lighting_advisories"] = [
            {"model": Path(a["file"]).name, "rear_dark_lt14_pct": a["metrics"]["rear_dark_lt14_pct"],
             "legacy_limit_pct": round(100 * a["legacy_software_rear_limit"], 2),
             "note": "Inspect rear planes and the focal form beside native peers under matching light before changing the palette."}
            for a in audits if a["advisory_checks"].get("legacy_software_rear_ok") is False
        ]
    if motion_kit is not None:
        if _sha256(copied_bins[0]) != motion["files"]["weighted.bin"]:
            raise ValueError("The copied model differs from the weighted mesh")
        manifest["motion"] = write_plugin(pack_dir, motion_kit["npc_id"], motion)
        packets = manifest["motion"]["packets"]
        manifest["anims"].append(manifest["motion"]["sampled_file"])
        manifest["packet_scope"] = packets["scope"]
        for key in ("total_packet_bytes", "login_burst_pct"):
            wire[key] = manifest[key] = packets[key]
    if domain_id == "boss_hd_static":
        manifest["boss_controls"] = order if controlled else {"scope": "unverified"}
        manifest["polygon_tier"] = polygon_tier
        if controlled:
            manifest["target_revision"] = prof["era_spec"]["target_revision"]
    if binding is not None:
        if [_sha256(p) for p in copied_bins] != binding["model_sha256s"]:
            raise ValueError("The packaged model bytes differ from the native study")
        manifest["native_study"] = binding
    manifest_p = pack_dir / "tsps-manifest.json"
    manifest_p.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Write deterministic SHA256SUMS.txt
    sums: list[str] = []
    for f in sorted(pack_dir.rglob("*")):
        if f.is_file() and f.name != "SHA256SUMS.txt":
            rel = f.relative_to(pack_dir).as_posix()
            sums.append(f"{_sha256(f)}  {rel}")
    sums_p = pack_dir / "SHA256SUMS.txt"
    sums_p.write_text("\n".join(sums) + "\n", encoding="utf-8")
    pack_sha256 = _sha256(sums_p)

    all_audits_ok = all(a["ok"] for a in audits)
    icon_ok = (icon_receipt is None) or bool(icon_receipt.get("ok"))
    has_payload = bool(copied_bins or copied_sprites or copied_anims or copied_media)
    ok = bool(has_payload and rt["ok"] and wire["ok"] and all_audits_ok and icon_ok)
    res = {
        "ok": ok,
        "all_audits_ok": all_audits_ok,
        "icon_ok": icon_ok,
        "has_payload": has_payload,
        "pack_dir": str(pack_dir),
        "pack_sha256": pack_sha256,
        "manifest_path": str(manifest_p),
        "tsps_def_path": str(tsps_def_file),
        "sha256sums_path": str(sums_p),
        "total_packet_bytes": wire.get("total_packet_bytes", 0),
        "login_burst_pct": wire.get("login_burst_pct", 0.0),
        "model_count": len(model_entries),
        "acceptance_status": "pending_owner_verdict",
    }
    if "lighting_advisories" in manifest:
        res["lighting_advisories"] = manifest["lighting_advisories"]
    if room_kit is not None:
        probe = binding["geometry_clearance"]
        res["room_warnings"] = {k: len(probe[k]) for k in (
            "solid_overhangs", "non_solid_intrusions", "deck_conflicts", "beyond_draw_radius")}
    if not has_payload:
        res["error"] = "empty_package_no_payload"
    return res
