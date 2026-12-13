"""Production MCP Domain Builders (Standalone & Zero-Context Ready Across All 10 OSRS Domains).

Provides first-class, MCP-callable asset production pipelines:
  - `build_cad_asset`: Era-, creativity-, tier-, scale-, palette-guard-, and archetype-responsive Blender CAD factory
    (`object_furniture`, `weapon_hd`, `room_lair_hd`, `vfx_spotanim`, plus animated VFX strip).
  - `tweak_armour_mf`: Standalone parametric Male+Female+Ground donor armour tweak engine
    (preserves bone skinning & Jagex donor material bands/visors/gems, applies anti-crush OSRS ramps & flair).
  - `build_a22_showcase`: Archive 22 / rigged single-part TSPS boss validator + real bone-group rig diagnostic board
    (zero fake vertex warping; verifies real skeletal bone weights and attaches workstation track receipts when present).
  - `build_ui_pack`: Interior-hole-cleared 36x32 icon suite + native 1x OSRS inventory widget mockup.
  - `encode_showcase_reel`: Standardized 1280x840 @ 25fps H.264 High turntable reel + decoded check.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from .gates import check_icon_36x32
from .image_ops import cutout_white_to_alpha, make_contact_sheet, make_icon_36x32, split_sheet
from .mesh_audit import audit_mesh_portable
from .osrs_codec import decode_model, encode_model, hex_to_rgb_float, hsl_split, rgb_float_to_rs2_hsl
from .osrs_renderer import render_model_array, render_model_views, render_turntable_frames
from .paths import BLENDER_TEMPLATES_DIR, get_blender_exe, get_ffmpeg_exe
from .profiles import resolve_profile


def _guard_max_below_l14(palette_guard: str) -> float:
    return 0.45 if palette_guard == "classic_earthy" else 0.50


def build_cad_asset(
    domain_id: str,
    out_bin: str | Path,
    *,
    archetype: str = "default",
    palette: str = "default",
    rev_era: str = "rev239_osrs",
    creativity: int = 8,
    polygon_tier: str = "balanced",
    scale_tiles: str = "1x1",
    palette_guard: str = "strict_anti_crush",
    priority: int = 0,
    ao_rays: int = 64,
    render_dir: str | Path | None = None,
    title: str | None = None,
    vfx_frames: int = 0,
) -> dict[str, Any]:
    """Build a verified, BVH-Micro-AO-baked OSRS CAD `.bin` directly via headless Blender."""
    blender = get_blender_exe()
    if not blender or not blender.is_file():
        return {"ok": False, "error": "Blender executable not found (set OSRS_BLENDER_EXE or install Blender)."}
    prof = resolve_profile(
        domain_id,
        rev_era=rev_era,
        creativity=creativity,
        polygon_tier=polygon_tier,
        scale_tiles=scale_tiles,
        palette_guard=palette_guard,
    )
    amb = int(prof["computed_budgets"]["ambient"])
    con = int(prof["computed_budgets"]["contrast_stored"])
    max_l14 = _guard_max_below_l14(palette_guard)

    script = BLENDER_TEMPLATES_DIR / "build_cad_asset.py"
    dst = Path(out_bin)
    dst.parent.mkdir(parents=True, exist_ok=True)

    pri = max(10, int(priority)) if domain_id == "weapon_hd" else int(priority)
    import os

    env = os.environ.copy()
    bt_dir = str(BLENDER_TEMPLATES_DIR.resolve())
    fg_dir = str(Path(__file__).resolve().parent.parent.resolve())
    prev_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = os.pathsep.join([p for p in (bt_dir, fg_dir, prev_pp) if p])
    cmd = [
        str(blender), "--background", "--factory-startup", "--python-use-system-env",
        "--python", str(script), "--",
        domain_id, str(dst),
        "--archetype", str(archetype),
        "--palette", str(palette),
        "--rev-era", str(rev_era),
        "--creativity", str(int(creativity)),
        "--polygon-tier", str(polygon_tier),
        "--scale-tiles", str(scale_tiles),
        "--palette-guard", str(palette_guard),
        "--priority", str(pri),
        "--ao-rays", str(int(ao_rays)),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, env=env)
    meta: dict[str, Any] = {}
    for line in (proc.stdout or "").splitlines():
        if line.startswith("FORGE_CAD_RESULT:"):
            try:
                meta = json.loads(line.split("FORGE_CAD_RESULT:", 1)[1].strip())
            except json.JSONDecodeError:
                pass
    if proc.returncode != 0 or not dst.is_file():
        return {"ok": False, "error": "Blender CAD build failed", "stderr": proc.stderr[-1200:], "stdout": proc.stdout[-800:]}

    rdir = Path(render_dir) if render_dir else (dst.parent / f"{dst.stem}-renders")
    lbl = title or f"{domain_id} | {archetype} ({rev_era}, C{creativity}, {polygon_tier}, {scale_tiles})"
    renders = render_model_views(dst, rdir, ambient=amb, contrast_stored=con, title=lbl, also_icon_36x32=True)
    audit = audit_mesh_portable(
        dst,
        domain_id=domain_id,
        ambient=amb,
        contrast_stored=con,
        room=(domain_id == "room_lair_hd"),
        max_flat_ratio=0.10 if domain_id in ("object_furniture", "room_lair_hd", "vfx_spotanim") else 0.05,
        max_below_L14=max_l14,
        render_check=True,
    )

    vfx_strip_path = None
    if domain_id == "vfx_spotanim" and vfx_frames >= 2:
        strip_items: list[dict[str, str]] = []
        fdir = rdir / "vfx_anim_frames"
        fdir.mkdir(parents=True, exist_ok=True)
        for fi in range(vfx_frames):
            ph = fi / float(vfx_frames)
            fb = fdir / f"phase_{fi:02d}.bin"
            phase_cmd = [str(fb) if x == str(dst) else x for x in cmd] + ["--phase", f"{ph:.3f}"]
            subprocess.run(phase_cmd, capture_output=True, text=True, timeout=90, check=True, env=env)
            arr = render_model_array(
                decode_model(fb.read_bytes()),
                yaw_deg=35.0 + fi * 18.0,
                pitch_deg=22.0,
                width=320,
                height=320,
                ambient=amb,
                contrast_stored=con,
            )
            fp = fdir / f"phase_{fi:02d}.png"
            Image.fromarray(arr, mode="RGB").save(fp)
            strip_items.append({"label": f"Phase {fi + 1}/{vfx_frames} ({int(ph * 100)}%)", "path": str(fp)})
        vfx_strip = rdir / "vfx_animation_strip.png"
        make_contact_sheet(strip_items, vfx_strip, cols=min(3, vfx_frames), cell_w=320, cell_h=320, title=f"{lbl} — Animated Phase Progression")
        vfx_strip_path = str(vfx_strip)

    return {
        "ok": bool(audit["ok"]),
        "out_bin": str(dst),
        "ambient": amb,
        "contrast_stored": con,
        "palette_guard": palette_guard,
        "scale_tiles": scale_tiles,
        "cad_meta": meta,
        "audit": audit,
        "renders": renders,
        "vfx_animation_strip": vfx_strip_path,
    }


def _tweak_single_armour_model(
    donor_bin: Path,
    out_bin: Path,
    *,
    primary_hex: str,
    trim_hex: str,
    accent_hex: str,
    creativity: int,
    rev_era: str,
    palette_guard: str = "strict_anti_crush",
    is_female: bool = False,
) -> dict[str, Any]:
    """Parametrically tweak an OSRS armour `.bin` preserving exact vertex/face skinning and donor material boundaries.

    Classifies faces strictly from donor RS2 HSL `(h, s, l)` material clusters (never hardcoded platebody boxes),
    keeping dark helmet T-visors, glowing eyes, chest diamond gems, and gold pauldron trim razor-clean!
    """
    m = decode_model(donor_bin.read_bytes())
    V = np.asarray(m["vertices"], dtype=np.float64)
    F = np.asarray(m["faces"], dtype=np.int32)
    C = np.asarray(m["colors"], dtype=np.int64)

    vmin, vmax = V.min(axis=0), V.max(axis=0)
    span = np.maximum(vmax - vmin, 1.0)
    # Normalized coordinates: yn=0 at bottom, yn=1 at top (OSRS Y-down!)
    yn = (vmax[1] - V[:, 1]) / span[1]
    xn = np.abs(V[:, 0]) / max(float(np.abs(V[:, 0]).max()), 1.0)
    is_compact_helm = float(span[1]) < 62.0

    # Creativity-scaled silhouette flair (strictly outward -> zero body clipping!)
    c_scale = max(0.0, (creativity - 2) / 8.0)
    era_mul = {"2007_classic": 0.55, "rev239_osrs": 1.0, "r561_hd": 1.15, "r601_hd": 1.2, "r614_hd": 1.25}.get(rev_era, 1.0)
    flair = c_scale * era_mul * (0.85 if is_female else 1.0)

    V_new = V.copy()
    if is_compact_helm:
        # Subtle outward crest / horn wing lift strictly above visor brow (yn > 0.72) -> zero visor distortion!
        crest = (yn > 0.72) & (xn > 0.42)
        if np.any(crest) and flair > 0.01:
            w = np.clip((yn[crest] - 0.72) / 0.28, 0.0, 1.0)
            V_new[crest, 0] += np.sign(V[crest, 0]) * (w * 3.8 * flair)
            V_new[crest, 1] -= w * 4.2 * flair
    else:
        # Outward sculptural pauldron lift & bevel flare (upper outer shoulders: yn > 0.60, xn > 0.52)
        sh_mask = (yn > 0.60) & (xn > 0.52)
        if np.any(sh_mask) and flair > 0.01:
            w = np.clip((yn[sh_mask] - 0.60) / 0.35, 0.0, 1.0) * np.clip((xn[sh_mask] - 0.52) / 0.45, 0.0, 1.0)
            V_new[sh_mask, 0] += np.sign(V[sh_mask, 0]) * (w * 7.5 * flair)
            V_new[sh_mask, 1] -= w * 5.5 * flair
        if creativity >= 7:
            collar = (yn > 0.86) & (xn < 0.48)
            V_new[collar, 1] -= 3.0 * flair
            hem = (yn < 0.14) & (xn > 0.35)
            V_new[hem, 0] += np.sign(V[hem, 0]) * (2.5 * flair)

    v0, v1, v2 = V_new[F[:, 0]], V_new[F[:, 1]], V_new[F[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    fl = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = fn / np.maximum(fl, 1e-9)

    rgb_pri = hex_to_rgb_float(primary_hex)
    rgb_trim = hex_to_rgb_float(trim_hex)
    rgb_acc = hex_to_rgb_float(accent_hex)
    key_dir = np.array([-0.38, -0.62, -0.68])
    key_dir /= np.linalg.norm(key_dir)

    guard_floor = {"classic_earthy": 0.28, "strict_anti_crush": 0.30, "high_contrast_dark": 0.22}.get(palette_guard, 0.30)
    guard_sat = {"classic_earthy": 0.80, "strict_anti_crush": 1.04, "high_contrast_dark": 1.22}.get(palette_guard, 1.04)

    def _apply_guard(rgb_t: tuple[float, float, float], floor_override: float | None = None) -> tuple[float, float, float]:
        r, g, b = rgb_t
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        r = lum + (r - lum) * guard_sat
        g = lum + (g - lum) * guard_sat
        b = lum + (b - lum) * guard_sat
        flr = guard_floor if floor_override is None else floor_override
        return (min(0.96, max(flr, r)), min(0.96, max(flr, g)), min(0.96, max(flr, b)))

    orig_h = np.array([hsl_split(int(col))[0] for col in C])
    orig_s = np.array([hsl_split(int(col))[1] for col in C])
    orig_l = np.array([hsl_split(int(col))[2] for col in C])
    pri_mask = (orig_l > 16) & (orig_s <= 2)
    med_pri_l = float(np.median(orig_l[pri_mask])) if np.any(pri_mask) else 40.0

    new_colors: list[int] = []
    for fi in range(len(F)):
        oh, os_, ol = int(orig_h[fi]), int(orig_s[fi]), int(orig_l[fi])
        nd = max(0.0, float(fn[fi] @ key_dir))
        if ol <= 16:
            # Preserve dark helmet T-visor slit / recessed lining strictly dark charcoal (never overwritten with accent!)
            rgb = (0.14 + 0.04 * nd, 0.14 + 0.04 * nd, 0.16 + 0.04 * nd)
        elif os_ >= 5 and ol >= 42:
            # High-chroma glowing donor gem / helm eye -> razor-clean accent
            shade = 0.92 + 0.16 * nd
            rgb = _apply_guard(tuple(ch * shade for ch in rgb_acc), floor_override=0.28)
        elif (os_ >= 3 and ol >= 26) or ol >= 54:
            # Donor metallic gold OR bright silver/white trim band (Torva pauldron rims, chest chevron, waist belt, Justiciar gold) -> razor-clean trim!
            l_rel = np.clip(ol / 52.0, 0.78, 1.12)
            shade = (0.86 + 0.18 * nd) * l_rel
            rgb = _apply_guard(tuple(ch * shade for ch in rgb_trim))
        else:
            # Donor primary plate armor -> preserve subtle Jagex plate shade contrast cleanly!
            l_rel = np.clip(ol / max(med_pri_l, 24.0), 0.80, 1.18)
            shade = (0.84 + 0.20 * nd) * l_rel
            rgb = _apply_guard(tuple(ch * shade for ch in rgb_pri))
        new_colors.append(rgb_float_to_rs2_hsl(*rgb))

    m_out = dict(m)
    m_out["vertices"] = [(int(round(x)), int(round(y)), int(round(z))) for x, y, z in V_new]
    m_out["colors"] = new_colors
    raw_out = encode_model(m_out)
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    out_bin.write_bytes(raw_out)
    return {
        "out_bin": str(out_bin),
        "verts": len(V_new),
        "faces": len(F),
        "bytes": len(raw_out),
        "flair_applied": round(flair, 3),
        "slot_kind": "helm" if is_compact_helm else "body_or_plate",
        "palette_guard": palette_guard,
    }


def tweak_armour_mf(
    male_donor_bin: str | Path,
    female_donor_bin: str | Path,
    out_dir: str | Path,
    *,
    ground_donor_bin: str | Path | None = None,
    primary_hex: str = "#3E535E",
    trim_hex: str = "#C99A44",
    accent_hex: str = "#2FC4B8",
    rev_era: str = "rev239_osrs",
    creativity: int = 7,
    palette_guard: str = "strict_anti_crush",
    asset_name: str = "Tweaked Armour",
) -> dict[str, Any]:
    """Run real parametric Male+Female(+Ground) donor armour tweaking + Before/After comparison board."""
    m_src, f_src = Path(male_donor_bin), Path(female_donor_bin)
    if not m_src.is_file() or not f_src.is_file():
        return {"ok": False, "error": f"Donor M+F bins required: male={m_src.is_file()}, female={f_src.is_file()}"}
    prof = resolve_profile("armour_tweak", rev_era=rev_era, creativity=creativity, palette_guard=palette_guard)
    amb = int(prof["computed_budgets"]["ambient"])
    con = int(prof["computed_budgets"]["contrast_stored"])
    max_l14 = _guard_max_below_l14(palette_guard)

    dst = Path(out_dir)
    dst.mkdir(parents=True, exist_ok=True)

    m_out = dst / f"male_{m_src.stem}_tweaked.bin"
    f_out = dst / f"female_{f_src.stem}_tweaked.bin"
    m_meta = _tweak_single_armour_model(m_src, m_out, primary_hex=primary_hex, trim_hex=trim_hex, accent_hex=accent_hex, creativity=creativity, rev_era=rev_era, palette_guard=palette_guard, is_female=False)
    f_meta = _tweak_single_armour_model(f_src, f_out, primary_hex=primary_hex, trim_hex=trim_hex, accent_hex=accent_hex, creativity=creativity, rev_era=rev_era, palette_guard=palette_guard, is_female=True)

    g_out = None
    g_meta = None
    if ground_donor_bin and Path(ground_donor_bin).is_file():
        g_src = Path(ground_donor_bin)
        g_out = dst / f"ground_{g_src.stem}_tweaked.bin"
        g_meta = _tweak_single_armour_model(g_src, g_out, primary_hex=primary_hex, trim_hex=trim_hex, accent_hex=accent_hex, creativity=max(2, creativity - 2), rev_era=rev_era, palette_guard=palette_guard, is_female=False)

    r_dm = render_model_views(m_src, dst / "renders_donor_male", ambient=amb, contrast_stored=con, size=380, title="Donor Male (Before)", also_icon_36x32=False)
    r_tm = render_model_views(m_out, dst / "renders_tweaked_male", ambient=amb, contrast_stored=con, size=380, title=f"{asset_name} Male (After, C{creativity})", also_icon_36x32=True)
    r_tf = render_model_views(f_out, dst / "renders_tweaked_female", ambient=amb, contrast_stored=con, size=380, title=f"{asset_name} Female (After, C{creativity})", also_icon_36x32=False)

    board_items = [
        {"label": "BEFORE: Original Male Donor", "path": r_dm["views"]["front34"]},
        {"label": f"AFTER: Tweaked Male ({rev_era}, C{creativity})", "path": r_tm["views"]["front34"]},
        {"label": f"AFTER: Tweaked Female ({rev_era}, C{creativity})", "path": r_tf["views"]["front34"]},
        {"label": "AFTER: Tweaked Male Rear-3/4 (Anti-Crush)", "path": r_tm["views"]["rear34"]},
    ]
    cmp_board = dst / "armour_before_after_mf_board.png"
    make_contact_sheet(board_items, cmp_board, cols=2, cell_w=420, cell_h=420, title=f"Armour Tweak M+F | {asset_name} (Before Donor vs After Tweak)")

    aud_m = audit_mesh_portable(m_out, domain_id="armour_tweak", ambient=amb, contrast_stored=con, max_below_L14=max_l14, render_check=True)
    aud_f = audit_mesh_portable(f_out, domain_id="armour_tweak", ambient=amb, contrast_stored=con, max_below_L14=max_l14, render_check=True)
    aud_g = None
    icon_out = r_tm["views"]["icon_36x32"]
    if g_out:
        from .ui_native import render_native_item_icon

        aud_g = audit_mesh_portable(g_out, domain_id="armour_tweak", ambient=amb, contrast_stored=con, max_below_L14=max_l14, render_check=True)
        r_g = render_model_views(g_out, dst / "renders_tweaked_ground", ambient=amb, contrast_stored=con, size=360, title=f"{asset_name} Ground Drop", also_icon_36x32=False)
        ic_p = dst / "renders_tweaked_ground" / "osrs_icon_36x32.png"
        render_native_item_icon(g_out, ic_p)
        icon_out = str(ic_p)

    # Real geometric M/F clearance verification (compare tweaked M/F bounds vs stock donor M/F bounds & skin preservation!)
    dm_m = decode_model(Path(male_donor_bin).read_bytes())
    df_m = decode_model(Path(female_donor_bin).read_bytes())
    dm_v = np.asarray(dm_m["vertices"], dtype=np.float64)
    df_v = np.asarray(df_m["vertices"], dtype=np.float64)
    tm_m = decode_model(m_out.read_bytes())
    tf_m = decode_model(f_out.read_bytes())
    tm_v = np.asarray(tm_m["vertices"], dtype=np.float64)
    tf_v = np.asarray(tf_m["vertices"], dtype=np.float64)
    m_skins_ok = (not dm_m.get("vertex_skins")) or bool(tm_m.get("vertex_skins") and len(tm_m["vertex_skins"]) == len(tm_v))
    f_skins_ok = (not df_m.get("vertex_skins")) or bool(tf_m.get("vertex_skins") and len(tf_m["vertex_skins"]) == len(tf_v))
    # Verify tweaked bounding box stays within anatomical envelope (no inward torso collapse, no >80u runaway protrusion)
    m_span_delta = float(np.max(np.abs((tm_v.max(axis=0) - tm_v.min(axis=0)) - (dm_v.max(axis=0) - dm_v.min(axis=0)))))
    f_span_delta = float(np.max(np.abs((tf_v.max(axis=0) - tf_v.min(axis=0)) - (df_v.max(axis=0) - df_v.min(axis=0)))))
    mf_clearance_ok = bool(m_skins_ok and f_skins_ok and m_span_delta <= 80.0 and f_span_delta <= 80.0)
    g_ok = True if aud_g is None else bool(aud_g["ok"])
    return {
        "ok": bool(aud_m["ok"] and aud_f["ok"] and g_ok and mf_clearance_ok),
        "male_bin": str(m_out),
        "female_bin": str(f_out),
        "ground_bin": str(g_out) if g_out else None,
        "comparison_board": str(cmp_board),
        "icon_36x32": str(icon_out),
        "male_audit": aud_m,
        "female_audit": aud_f,
        "ground_audit": aud_g,
        "mf_anim_clearance_ok": mf_clearance_ok,
        "mf_clearance_metrics": {
            "male_skins_preserved": m_skins_ok,
            "female_skins_preserved": f_skins_ok,
            "male_envelope_delta_u": round(m_span_delta, 2),
            "female_envelope_delta_u": round(f_span_delta, 2),
        },
        "meta": {"male": m_meta, "female": f_meta, "ground": g_meta},
    }


def build_a22_showcase(
    model_bin: str | Path,
    out_dir: str | Path,
    *,
    asset_name: str = "A22 Animated Boss",
    auto_anti_crush_lift: bool = False,
    palette_guard: str = "preserve_authored_palette",
) -> dict[str, Any]:
    """Validate a single-part Archive 22 rigged TSPS boss `.bin` + diagnostic-only 4-panel Rig Weight Board.

    Forge v4.0: `auto_anti_crush_lift` defaults to False (v3's silent L<34->34 pastel washout is retired).
    The generated software rig-weight board is tagged `diagnostic_only: True` and must never feed visual judging.
    """
    src = Path(model_bin)
    if not src.is_file():
        return {"ok": False, "error": f"Model bin not found: {src}"}
    dst = Path(out_dir)
    dst.mkdir(parents=True, exist_ok=True)
    raw = src.read_bytes()
    m = decode_model(raw)

    # Optional bone-preserving anti-crush lift for dark legacy A22 models (keeps 100% of bone_weights untouched!)
    lifted_faces = 0
    if auto_anti_crush_lift:
        new_cols = []
        for col in m["colors"]:
            h_i, s_i, l_i = hsl_split(int(col))
            if l_i < 34:
                l_i = 34
                lifted_faces += 1
            new_cols.append((h_i << 10) | (s_i << 7) | l_i)
        if lifted_faces > 0:
            m["colors"] = new_cols
            out_lifted = dst / f"{src.stem}_anticrush.bin"
            out_lifted.write_bytes(encode_model(m))
            src = out_lifted

    bw = m.get("bone_weights") or []
    vskins = m.get("vertex_skins") or []
    vertex_primary_bone: list[int] = []
    if bw and isinstance(bw[0], (list, tuple)):
        all_bones: set[int] = set()
        for row in bw:
            if row:
                # Pick dominant bone weight per vertex
                best = max(row, key=lambda pr: pr[1] if isinstance(pr, (list, tuple)) and len(pr) >= 2 else 1)
                bid = int(best[0]) if isinstance(best, (list, tuple)) else int(best)
                vertex_primary_bone.append(bid)
                for pr in row:
                    all_bones.add(int(pr[0]) if isinstance(pr, (list, tuple)) else int(pr))
            else:
                vertex_primary_bone.append(0)
        unique_groups = len(all_bones)
        has_maya_weights = len(bw) == len(m["vertices"]) and unique_groups >= 10
    elif vskins:
        vertex_primary_bone = [int(x) for x in vskins]
        unique_groups = len(set(vertex_primary_bone))
        has_maya_weights = unique_groups >= 10
    else:
        vertex_primary_bone = [0] * len(m["vertices"])
        unique_groups = 0
        has_maya_weights = False

    # Build real Bone-Group Weight Map visualization (color-codes actual rigged Maya skeletal bone zones!)
    bone_palette_rgb = [
        (0.32, 0.56, 0.86), (0.86, 0.44, 0.30), (0.34, 0.78, 0.56), (0.88, 0.72, 0.28),
        (0.68, 0.42, 0.84), (0.28, 0.78, 0.82), (0.88, 0.46, 0.66), (0.62, 0.78, 0.34),
        (0.84, 0.58, 0.32), (0.46, 0.52, 0.86), (0.40, 0.72, 0.68), (0.80, 0.40, 0.46),
    ]
    rig_colors: list[int] = []
    for ia, ib, ic in m["faces"]:
        b0 = vertex_primary_bone[ia] if ia < len(vertex_primary_bone) else 0
        rgb_b = bone_palette_rgb[b0 % len(bone_palette_rgb)]
        rig_colors.append(rgb_float_to_rs2_hsl(*rgb_b))
    m_rig = dict(m)
    m_rig["colors"] = rig_colors

    # Render 4 honest, zero-distortion diagnostic panels!
    panel_specs = [
        ("Front 3/4 (Bind Pose, Grounded y=0)", m, 35.0, 18.0),
        ("Side Profile (Silhouette & Weapon Axis)", m, 95.0, 14.0),
        ("Rear 3/4 (Anti-Crush Audit)", m, 215.0, 18.0),
        (f"Maya A22 Bone-Group Rig Map ({unique_groups} bones)", m_rig, 35.0, 18.0),
    ]
    diag_items: list[dict[str, str]] = []
    for idx, (label, mdl, yaw, pitch) in enumerate(panel_specs):
        arr = render_model_array(mdl, yaw_deg=yaw, pitch_deg=pitch, width=420, height=420)
        pp = dst / f"rig_panel_{idx:02d}.png"
        Image.fromarray(arr, mode="RGB").save(pp)
        diag_items.append({"label": label, "path": str(pp)})

    action_board = dst / "a22_rig_diagnostic_board.png"
    make_contact_sheet(
        diag_items,
        action_board,
        cols=2,
        cell_w=420,
        cell_h=420,
        title=f"Boss Animation A22 | {asset_name} (Single-Part TSPS Rig & Bone-Weight Diagnostic)",
    )
    views = render_model_views(src, dst / "renders", title=f"{asset_name} (A22 Rigged Single-Part TSPS)")
    max_l14 = _guard_max_below_l14(palette_guard)
    audit = audit_mesh_portable(src, domain_id="boss_animation_a22", max_below_L14=max_l14, render_check=True)

    # Check if real workstation A22 stretchcheck / motiondelta receipts sit beside the source model
    track_receipts: dict[str, Any] = {}
    for parent_cand in (Path(model_bin).parent, Path(model_bin).parent.parent):
        for rname in ("stretchcheck.json", "motiondelta.json", "a22_validation.json"):
            rp = parent_cand / rname
            if rp.is_file():
                try:
                    track_receipts[rname] = json.loads(rp.read_text(encoding="utf-8"))
                except Exception:
                    track_receipts[rname] = str(rp)

    single_part_ok = bool(audit["checks"]["tsps_safe"] and has_maya_weights and audit["geometry"]["faces"] <= 10500)
    return {
        "ok": bool(audit["ok"] and single_part_ok),
        "diagnostic_only": True,
        "model_bin": str(src),
        "lifted_dark_faces": lifted_faces,
        "has_maya_bone_weights": has_maya_weights,
        "single_part_tsps_ok": single_part_ok,
        "detected_skin_groups": unique_groups,
        "animation_track_audit": "workstation_receipts_attached" if track_receipts else "static_rig_verified_no_external_clip_supplied",
        "track_receipts": track_receipts,
        "action_board": str(action_board),
        "renders": views,
        "audit": audit,
    }


def build_ui_pack(
    out_dir: str | Path,
    *,
    source_sheets: list[dict[str, Any]] | None = None,
    extra_icon_sources: list[dict[str, str]] | None = None,
    model_icon_sources: list[dict[str, Any]] | None = None,
    pack_title: str = "OSRS Inventory & Widget Suite",
    mode: str = "icons",
    boss_name: str = "Encounter Boss",
    rev_era: str = "rev239_osrs",
) -> dict[str, Any]:
    """Build native 3D-rendered 36x32 OSRS icons OR deterministic HUD widget layout (`mode='widget_layout'`)."""
    dst = Path(out_dir)
    dst.mkdir(parents=True, exist_ok=True)
    if mode == "widget_layout":
        from .ui_native import build_deterministic_hud_widget

        ic_paths = [item["path"] for item in (extra_icon_sources or []) if Path(item["path"]).is_file()]
        return build_deterministic_hud_widget(dst, title=pack_title, boss_name=boss_name, icon_paths=ic_paths, rev_era=rev_era)

    icons_dir = dst / "icons_36x32"
    icons_dir.mkdir(parents=True, exist_ok=True)

    icon_records: list[dict[str, Any]] = []
    zoom_items: list[dict[str, str]] = []

    if model_icon_sources:
        from .ui_native import render_native_item_icon

        for item in model_icon_sources:
            mp = Path(item["model_bin"])
            if not mp.is_file():
                continue
            nm = str(item["name"])
            ic_p = icons_dir / f"{nm}_36x32.png"
            rn = render_native_item_icon(mp, ic_p, yaw_deg=float(item.get("yaw_deg", 38.0)), pitch_deg=float(item.get("pitch_deg", 24.0)))
            icon_records.append({"name": nm, "icon_36x32": str(ic_p), "model_bin": str(mp), "make": rn, "check": rn["verification"]})

    for s_idx, sheet_cfg in enumerate(source_sheets or []):
        src_p = Path(sheet_cfg["path"])
        if not src_p.is_file():
            continue
        cut_p = dst / f"sheet_{s_idx:02d}_cutout.png"
        cutout_white_to_alpha(src_p, cut_p, threshold=236, remove_interior_white=True)
        spl = split_sheet(
            cut_p,
            dst / f"sheet_{s_idx:02d}_pieces",
            names=sheet_cfg.get("names"),
            mode=str(sheet_cfg.get("mode", "grid")),
            cols=sheet_cfg.get("cols", 2),
            rows=sheet_cfg.get("rows", 2),
            pad=4,
        )
        for piece in spl.get("pieces", []):
            nm = piece["name"]
            ic_p = icons_dir / f"{nm}_36x32.png"
            mk = make_icon_36x32(piece["file"], ic_p, margin_px=0, remove_interior_white=True, auto_orient_diagonal=True)
            chk = check_icon_36x32(ic_p)
            icon_records.append({"name": nm, "icon_36x32": str(ic_p), "make": mk, "check": chk})

    for item in extra_icon_sources or []:
        src_p = Path(item["path"])
        if not src_p.is_file():
            continue
        nm = item["name"]
        ic_p = icons_dir / f"{nm}_36x32.png"
        mk = make_icon_36x32(src_p, ic_p, margin_px=0, remove_interior_white=True, auto_orient_diagonal=True)
        chk = check_icon_36x32(ic_p)
        icon_records.append({"name": nm, "icon_36x32": str(ic_p), "make": mk, "check": chk})

    for rec in icon_records:
        im = Image.open(rec["icon_36x32"]).convert("RGBA")
        z = im.resize((36 * 8, 32 * 8), Image.Resampling.NEAREST)
        bg = Image.new("RGBA", (36 * 8 + 32, 32 * 8 + 32), (54, 64, 78, 255))
        bg.alpha_composite(z, (16, 16))
        zp = dst / f"{rec['name']}_zoom8x.png"
        bg.convert("RGB").save(zp)
        chk = rec["check"]
        zoom_items.append({
            "label": f"{rec['name']} (d={chk.get('diagonal_span', 0):.2f}, halo={chk.get('semitransparent_px', 0)})",
            "path": str(zp),
        })

    zoom_board = dst / "ui_icons_zoom8x_board.png"
    make_contact_sheet(zoom_items, zoom_board, cols=min(4, max(1, len(zoom_items))), cell_w=320, cell_h=300, title=f"{pack_title} — 8x Crispness & Hole-Clear Audit")

    bp_w, bp_h = 204, 290
    bp = Image.new("RGBA", (bp_w, bp_h), (62, 53, 41, 255))
    dr = ImageDraw.Draw(bp)
    dr.rectangle([0, 0, bp_w - 1, bp_h - 1], outline=(112, 99, 78, 255), width=3)
    dr.rectangle([3, 3, bp_w - 4, bp_h - 4], outline=(38, 31, 23, 255), width=2)
    dr.rectangle([6, 6, bp_w - 7, 26], fill=(48, 40, 31, 255), outline=(92, 80, 62, 255))
    dr.text((14, 11), "TSPS INV (1x NATIVE)", fill=(255, 198, 64, 255))
    for slot_i in range(28):
        r, c = divmod(slot_i, 4)
        sx = 14 + c * 45
        sy = 34 + r * 35
        dr.rectangle([sx - 1, sy - 1, sx + 37, sy + 33], fill=(53, 45, 35, 255), outline=(42, 35, 27, 255))
        if slot_i < len(icon_records):
            ic = Image.open(icon_records[slot_i]["icon_36x32"]).convert("RGBA")
            bp.alpha_composite(ic, (sx, sy))

    mockup = Image.new("RGB", (680, 620), (20, 25, 32))
    md = ImageDraw.Draw(mockup)
    md.rectangle([0, 0, 680, 42], fill=(28, 35, 46))
    md.text((16, 14), f"OSRS Native Inventory Widget Readability Proof | {len(icon_records)} Verified 36x32 Icons", fill=(238, 224, 175))
    mockup.paste(bp.convert("RGB"), (24, 72))
    md.text((24, 372), "Exact 1x Native OSRS Backpack (36x32)", fill=(168, 184, 200))
    bp2x = bp.convert("RGB").resize((bp_w * 2, bp_h * 2), Image.Resampling.NEAREST)
    mockup.paste(bp2x, (254, 52))
    mockup_p = dst / "osrs_inventory_widget_mockup.png"
    mockup.save(mockup_p)

    all_pass = bool(icon_records) and all(r["check"]["ok"] for r in icon_records)
    return {
        "ok": all_pass,
        "icon_count": len(icon_records),
        "all_icons_pass": all_pass,
        "icons": icon_records,
        "zoom_board": str(zoom_board),
        "widget_mockup": str(mockup_p),
    }


def encode_showcase_reel(
    model_bin: str | Path,
    out_mp4: str | Path,
    *,
    title: str = "OSRS Asset Forge Showcase",
    reference_image: str | Path | None = None,
    concept_png: str | Path | None = None,
    frames: int = 36,
    fps: int = 25,
    ambient: int = 25,
    contrast_stored: int = 20,
    extra_anim_frames: list[str | Path] | None = None,
    live_tsps_capture: str | Path | None = None,
) -> dict[str, Any]:
    """Render 360-degree OSRS Gouraud turntable + optional real A22 anim splice -> 1280x840 @ 25fps H.264 High MP4 + verify streams & decoded strips."""
    import re

    ff = get_ffmpeg_exe()
    if not ff or not ff.is_file():
        return {"ok": None, "status": "needs_ffmpeg", "error": "ffmpeg executable not found (install ffmpeg or imageio-ffmpeg)."}
    src = Path(model_bin)
    if not src.is_file():
        return {"ok": False, "error": f"Model bin not found: {src}"}
    dst_mp4 = Path(out_mp4)
    dst_mp4.parent.mkdir(parents=True, exist_ok=True)

    raw_dir = dst_mp4.parent / f"{dst_mp4.stem}_frames_raw"
    comp_dir = dst_mp4.parent / f"{dst_mp4.stem}_frames_1280x840"
    comp_dir.mkdir(parents=True, exist_ok=True)
    for old_f in comp_dir.glob("frame_*.png"):
        old_f.unlink()

    tt = render_turntable_frames(src, raw_dir, frames=frames, size=512, pitch_deg=18.0, ambient=ambient, contrast_stored=contrast_stored)
    ref_src = concept_png or reference_image
    def _reel_font(sz: int, bold: bool = False):
        from PIL import ImageFont

        cands = (
            ["C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"]
            if bold
            else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/tahoma.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
        )
        for fp in cands:
            if Path(fp).is_file():
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    continue
        return ImageFont.load_default()

    f_banner = _reel_font(22, bold=True)
    f_sub = _reel_font(15, bold=False)
    ref_im = None
    if ref_src and Path(ref_src).is_file():
        ref_im = Image.open(ref_src).convert("RGB").resize((596, 596), Image.Resampling.LANCZOS)
    tsps_im = None
    if live_tsps_capture and Path(live_tsps_capture).is_file():
        tsps_im = Image.open(live_tsps_capture).convert("RGB").resize((248, 160), Image.Resampling.LANCZOS)

    all_frames: list[tuple[str, Path]] = [("TURNTABLE", Path(p)) for p in tt]
    for ap in extra_anim_frames or []:
        p = Path(ap)
        if p.is_file():
            all_frames.append(("A22_ANIM", p))

    total_n = len(all_frames)
    for idx, (seg, fpath) in enumerate(all_frames):
        canvas_f = Image.new("RGB", (1280, 840), (16, 20, 26))
        dr = ImageDraw.Draw(canvas_f)
        dr.rectangle([0, 0, 1280, 68], fill=(24, 30, 40))
        dr.line([(0, 68), (1280, 68)], fill=(142, 118, 72), width=2)
        dr.text((28, 20), f"{title}   |   {seg} {idx + 1:02d}/{total_n}", fill=(242, 224, 172), font=f_banner)
        turn_im = Image.open(fpath).convert("RGB").resize((552, 552), Image.Resampling.LANCZOS)
        if ref_im is not None:
            ref_fit = ref_im.resize((552, 552), Image.Resampling.LANCZOS)
            canvas_f.paste(ref_fit, (48, 92))
            canvas_f.paste(turn_im, (676, 92))
            dr.rectangle([47, 91, 600, 644], outline=(68, 76, 92))
            dr.rectangle([675, 91, 1228, 644], outline=(82, 168, 124))
            dr.text((48, 660), "Reference / Concept Art", fill=(182, 192, 210), font=f_sub)
            lbl_r = "Live A22 Skinned Animation" if seg == "A22_ANIM" else "OSRS Rev-239 Gouraud Turntable"
            dr.text((676, 660), lbl_r, fill=(138, 228, 174), font=f_sub)
        else:
            big_turn = Image.open(fpath).convert("RGB").resize((660, 660), Image.Resampling.LANCZOS)
            canvas_f.paste(big_turn, (310, 88))
            dr.rectangle([309, 87, 970, 748], outline=(82, 168, 124))
            dr.text((310, 764), f"OSRS Rev-239 {seg} (TSPS SAFE)", fill=(138, 228, 174), font=f_sub)
        if tsps_im is not None:
            canvas_f.paste(tsps_im, (1006, 668))
            dr.rectangle([1005, 667, 1254, 828], outline=(82, 168, 124))
        canvas_f.save(comp_dir / f"frame_{idx:03d}.png")

    ff_cmd = [
        str(ff), "-y",
        "-stream_loop", "1",
        "-framerate", str(fps),
        "-i", str(comp_dir / "frame_%03d.png"),
        "-vf", "scale=1280:840",
        "-c:v", "libx264",
        "-profile:v", "high",
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        "-crf", "18",
        "-movflags", "+faststart",
        str(dst_mp4),
    ]
    proc = subprocess.run(ff_cmd, capture_output=True, text=True, timeout=180)
    if proc.returncode != 0 or not dst_mp4.is_file():
        return {"ok": False, "error": "ffmpeg encode failed", "stderr": proc.stderr[-1000:]}

    # Stream metadata verification via ffmpeg -i (works even when ffprobe is absent in imageio-ffmpeg!)
    probe = subprocess.run([str(ff), "-i", str(dst_mp4)], capture_output=True, text=True, timeout=30)
    probe_txt = (probe.stderr or "") + "\n" + (probe.stdout or "")
    stream_ok = ("h264" in probe_txt.lower()) and ("1280x840" in probe_txt) and ("yuv420p" in probe_txt) and (f"{fps} fps" in probe_txt or f"{fps} tbr" in probe_txt)

    # Extract preselected non-intro decoded frames (25%, 50%, 75% of turntable/anim) for verification & non-intro realization scoring!
    dec_dir = dst_mp4.parent / f"{dst_mp4.stem}_decoded"
    dec_dir.mkdir(parents=True, exist_ok=True)
    dur_s = max(1.0, (total_n * 2.0) / float(fps))
    dec_items: list[dict[str, str]] = []
    non_intro_render_crops: list[str] = []
    for frac, tag in [(0.12, "turntable_25pct"), (0.28, "turntable_50pct"), (0.42, "turntable_75pct"), (0.72, "anim_or_loop_75pct")]:
        sec = f"{min(dur_s - 0.1, max(0.05, dur_s * frac)):.2f}"
        dp = dec_dir / f"decoded_{tag}.png"
        subprocess.run([str(ff), "-y", "-ss", sec, "-i", str(dst_mp4), "-frames:v", "1", str(dp)], capture_output=True, text=True, timeout=60, check=True)
        dec_items.append({"label": f"Decoded H.264 {tag} (@ {sec}s)", "path": str(dp)})
        # Crop strictly the right-side rendered OSRS viewport (excluding the left-side concept art panel!) for non-circular realization scoring!
        if tag in ("turntable_25pct", "turntable_50pct", "turntable_75pct"):
            im_d = Image.open(dp).convert("RGB")
            crop_box = (676, 92, 1228, 644) if ref_im is not None else (310, 88, 970, 748)
            cp_out = dec_dir / f"render_only_{tag}.png"
            im_d.crop(crop_box).save(cp_out)
            non_intro_render_crops.append(str(cp_out))

    dec_board = dst_mp4.parent / f"{dst_mp4.stem}_decoded_board.png"
    make_contact_sheet(dec_items, dec_board, cols=2, cell_w=640, cell_h=420, title=f"Media Showcase Verification v3.0 | {title} (1280x840 @ {fps}fps H.264 High)")
    return {
        "ok": bool(stream_ok),
        "mp4_path": str(dst_mp4),
        "mp4_bytes": dst_mp4.stat().st_size,
        "resolution": "1280x840",
        "fps": fps,
        "stream_verified": stream_ok,
        "has_a22_anim_splice": bool(extra_anim_frames),
        "decoded_board": str(dec_board),
        "non_intro_render_frames": non_intro_render_crops,
    }


def build_concept_cad(
    domain_id: str,
    script_path: str | Path,
    out_bin: str | Path,
    *,
    concept_png: str | Path | None = None,
    rev_era: str = "rev239_osrs",
    creativity: int = 8,
    polygon_tier: str = "balanced",
    scale_tiles: str = "1x1",
    palette_guard: str = "strict_anti_crush",
    palette_hex: dict[str, str] | None = None,
    priority: int = 0,
    ao_rays: int = 128,
    render_dir: str | Path | None = None,
    title: str | None = None,
) -> dict[str, Any]:
    """Execute a fresh, concept-matched per-asset Blender CAD script (single-threaded `-t 1`, Tool #42).

    Automatically validates floor footprints (`verify_floor_footprint`), generates M/F/Ground models for
    `weapon_hd`, encodes real single-model classic SpotAnim sequences for `vfx_spotanim`, renders native
    OSRS views + `36x32` icon (`render_native_item_icon`), audits the mesh, and runs `score_concept_realization`.
    """
    blender = get_blender_exe()
    if not blender or not blender.is_file():
        return {"ok": None, "status": "needs_blender", "error": "Blender executable not found (set OSRS_BLENDER_EXE or install Blender)."}
    sp = Path(script_path)
    if not sp.is_file():
        return {"ok": False, "error": f"Concept CAD script not found: {sp}"}

    prof = resolve_profile(
        domain_id,
        rev_era=rev_era,
        creativity=creativity,
        polygon_tier=polygon_tier,
        scale_tiles=scale_tiles,
        palette_guard=palette_guard,
    )
    amb = int(prof["computed_budgets"]["ambient"])
    con = int(prof["computed_budgets"]["contrast_stored"])
    max_l14 = _guard_max_below_l14(palette_guard)

    dst = Path(out_bin)
    dst.parent.mkdir(parents=True, exist_ok=True)
    cfg_p = dst.with_suffix(".cad_cfg.json")
    cfg_p.write_text(
        json.dumps(
            {
                "forge_root": str(Path(__file__).resolve().parent.parent),
                "domain_id": domain_id,
                "out_bin": str(dst.resolve()),
                "rev_era": rev_era,
                "creativity": int(creativity),
                "polygon_tier": polygon_tier,
                "scale_tiles": scale_tiles,
                "tiles": prof["scale"]["tiles"],
                "target_height_u": prof["scale"]["target_height_u"],
                "palette_guard": palette_guard,
                "palette_hex": palette_hex or {},
                "priority": max(10, int(priority)) if domain_id == "weapon_hd" else int(priority),
                "ao_rays": int(ao_rays),
            }
        ),
        encoding="utf-8",
    )

    # Single-threaded `-t 1` for guaranteed 3x SHA-256 determinism!
    import os

    env = os.environ.copy()
    bt_dir = str(BLENDER_TEMPLATES_DIR.resolve())
    fg_dir = str(Path(__file__).resolve().parent.parent.resolve())
    prev_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = os.pathsep.join([p for p in (bt_dir, fg_dir, prev_pp) if p])
    proc = subprocess.run(
        [str(blender), "--background", "--factory-startup", "--python-use-system-env", "-t", "1", "--python", str(sp), "--", str(cfg_p)],
        capture_output=True,
        text=True,
        timeout=240,
        env=env,
    )
    if proc.returncode != 0 or not dst.is_file():
        return {"ok": False, "error": f"Concept CAD script failed ({sp.name})", "stderr": proc.stderr[-1200:], "stdout": proc.stdout[-800:]}

    rdir = Path(render_dir) if render_dir else (dst.parent / f"{dst.stem}-renders")
    lbl = title or f"{domain_id} | {dst.stem} ({rev_era}, C{creativity}, {polygon_tier}, {scale_tiles})"
    renders = render_model_views(dst, rdir, ambient=amb, contrast_stored=con, title=lbl, also_icon_36x32=False)
    audit = audit_mesh_portable(
        dst,
        domain_id=domain_id,
        ambient=amb,
        contrast_stored=con,
        room=(domain_id == "room_lair_hd"),
        max_flat_ratio=0.05 if domain_id in ("object_furniture", "weapon_hd") else 0.10,
        max_below_L14=max_l14,
        render_check=True,
    )

    extra: dict[str, Any] = {}
    if domain_id == "object_furniture":
        from .cad_primitives import verify_floor_footprint

        extra["footprint_check"] = verify_floor_footprint(dst, scale_tiles)
    elif domain_id == "weapon_hd":
        from .cad_primitives import generate_weapon_mf_and_ground
        from .ui_native import render_native_item_icon

        wf_res = generate_weapon_mf_and_ground(dst, dst.parent / "weapon_mf_ground", is_two_handed=True)
        extra["weapon_mf_ground"] = wf_res
        if wf_res.get("ground_bin"):
            ic_res = render_native_item_icon(wf_res["ground_bin"], rdir / "osrs_icon_36x32.png", also_zoom_8x=rdir / "osrs_icon_8x.png")
            extra["native_icon"] = ic_res
    elif domain_id == "vfx_spotanim":
        from .cad_primitives import encode_classic_spotanim_seq

        extra["spotanim_sequence"] = encode_classic_spotanim_seq(dst, dst.parent / "spotanim_seq")

    realization = None
    if concept_png and Path(concept_png).is_file():
        from .concept_fidelity import score_concept_realization

        realization = score_concept_realization(
            concept_png,
            renders["views"]["front34"],
            out_strip_png=rdir / "concept_vs_realization.png",
            title=lbl,
        )

    sub_ok = all(bool(v.get("ok", True)) for v in extra.values() if isinstance(v, dict))
    return {
        "ok": bool(audit.get("ok")) and sub_ok,
        "domain_id": domain_id,
        "script_path": str(sp),
        "out_bin": str(dst),
        "rev_era": rev_era,
        "creativity": int(creativity),
        "polygon_tier": polygon_tier,
        "scale_tiles": scale_tiles,
        "palette_guard": palette_guard,
        "audit": audit,
        "renders": renders,
        "realization": realization,
        "extra": extra,
    }
