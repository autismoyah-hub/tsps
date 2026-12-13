"""Locked Adjustable Multi-Era OSRS Prompt & Concept Spec Engine (Forge v4.0).

Integrates the full `profiles.py` knob matrix (`rev_era`, `creativity 1..10`, `polygon_tier`,
`scale_tiles`, `palette_guard`) with owner-validated verbatim v2/v3/v4 prompt anchors:
- Objects / Weapons / Relics: 2007-era untextured low-poly in-game 3D models (`500-1500` tris).
- Bosses / NPCs / Armour / High-Rev: tall `6-7`-head angular OSRS client character anatomy
  (`2200-4500+` untextured flat/Gouraud triangles) paired with real OSRS cache style references.
- Single pinned concept generator: `image_generator_subagent` (`image-generator`, `$0.00`).
"""
from __future__ import annotations

import hashlib
import re
from typing import Any

from .profiles import resolve_profile

PROMPT_ENGINE_VERSION = "4.0.0"

# Verbatim owner-validated prompt anchors (regression-tested in tests/test_forge.py)
VERBATIM_V2_STYLE_STRICT = (
    "Style, strict: very low-poly chunky faceted geometry (about 600-1400 triangles), "
    "flat untextured vertex-coloured polygons with soft simple shading, muted earthy palette"
)
VERBATIM_V3_NPC_PROPORTIONS = (
    "Proportions, strict: tall, lean-to-athletic authentic OSRS character/boss anatomy (6 to 7 heads tall), "
    "long tapered polygonal thighs and shins, narrow articulated waist and elbows/knees, sharp angular triangular "
    "armor plates and crisp geometric crests; strictly NO chibi proportions, NO squat/stumpy legs, NO boxy Minecraft/Roblox blocks."
)

BANNED_SLOP_BOOSTERS = (
    "8k",
    "4k ultra",
    "ultra-detailed",
    "hyperrealistic",
    "photorealistic",
    "masterpiece",
    "best quality",
    "sharp focus",
    "flawless",
    "stunning",
    "epic",
    "cinematic fog",
    "unreal engine",
    "osrs hd",
    "pbr texture",
    "raytraced",
)

RGB_ONLY_MODELS = {
    "nano-banana",
    "nano-banana-2.1",
    "nano-banana-pro",
    "gemini-image",
    "image-generator",
    "image_generator_subagent",
    "included_image_gen",
    "local_included",
}

NPC_BOSS_DOMAINS = {"boss_hd_static", "boss_animation_a22", "armour_tweak", "highrev_port"}

STRICT_OSRS_BANS = (
    "No textures, no painted brushwork, no black ink outlines, no metallic PBR reflections, "
    "no glow, no bloom, no particles, no lens flare, no fog, no UI text or watermarks."
)

NPC_PROPORTION_LOCK = VERBATIM_V3_NPC_PROPORTIONS


def lint_prompt(
    prompt: str,
    *,
    target_model: str = "image_generator_subagent",
    ref_count: int = 0,
    is_trellis_apose: bool = False,
) -> dict[str, Any]:
    """Deterministically lint an image generation prompt against Genvas + strict OSRS fidelity rules."""
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    low = prompt.lower()

    if len(prompt.strip()) < 25:
        errors.append({"rule": "empty-or-tiny-prompt", "message": "Prompt is too short (< 25 chars)."})

    for booster in BANNED_SLOP_BOOSTERS:
        if re.search(rf"\b{re.escape(booster)}\b", low):
            if f"no {booster}" not in low and f"not {booster}" not in low and f"avoid {booster}" not in low:
                warnings.append(
                    {
                        "rule": "banned-slop-booster",
                        "message": f"Remove '{booster}'; it drifts away from authentic untextured low-poly OSRS 3D models.",
                    }
                )

    if target_model.lower() in RGB_ONLY_MODELS and "transparent background" in low:
        errors.append(
            {
                "rule": "rgb-transparent-prompt-trap",
                "message": "Never write 'transparent background' on an RGB-only image model (it paints a fake checkerboard). Use plain dark charcoal or flat #FFFFFF and cut alpha locally.",
            }
        )

    if ref_count > 0 and "image 1" not in low:
        warnings.append(
            {
                "rule": "unassigned-reference-roles",
                "message": f"{ref_count} reference image(s) attached without explicit role indexing ('Image 1: ...').",
            }
        )

    if "untextured" not in low and "vertex-col" not in low and "flat" not in low:
        warnings.append(
            {
                "rule": "missing-osrs-untextured-lock",
                "message": "Specify 'flat untextured vertex-coloured polygons with soft simple shading' so the model looks like a real OSRS 3D model, not painted fantasy art.",
            }
        )

    if is_trellis_apose:
        if "#ffffff" not in low and "white" not in low:
            errors.append({"rule": "apose-missing-white-bg", "message": "TRELLIS.2 A-pose prompt must specify plain flat #FFFFFF background."})
        if "empty" not in low and "no weapon" not in low and "without weapon" not in low:
            warnings.append({"rule": "apose-empty-hands", "message": "TRELLIS.2 A-pose prompt should explicitly require empty open hands (weapons are built in Blender CAD)."})

    return {
        "ok": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def _shape_direction(focus: str, band: str) -> str:
    """Vary the design of a named feature without varying the mesh budget."""
    if not isinstance(focus, str) or not focus.strip() or len(focus) > 180:
        raise ValueError("creativity_focus needs a short feature description (1 to 180 characters)")
    instructions = {
        "stock_variant": (
            "Keep this feature anatomically familiar. Express the setting in a subtle contour "
            "change along its edge. Preserve its ordinary function and natural outline."
        ),
        "regional_redesign": (
            "Give this feature a distinctive local adaptation. Echo one form from the setting "
            "in its outer contour, keeping its natural anatomy and function clear."
        ),
        "heroic_original": (
            "Transform this feature into the signature of the encounter. Shape a large opening "
            "or a striking projecting profile that shows how its attack works, even at a distance."
        ),
        "flagship_beyond_jagex": (
            "Invent a surprising second function for this feature using the theme. Fuse both "
            "functions into the anatomy. Make the attack legible through an unmistakable outer "
            "silhouette and an open space through the form. Continue that shape around the back."
        ),
    }
    return (f"Concentrate the invention on {focus.strip()}. {instructions[band]} "
            "Keep the prescribed stance, size, palette and finish. Keep other anatomy quiet.")


def build_prompt(
    domain_id: str,
    asset_name: str,
    *,
    mode: str = "hero_concept",
    target_model: str = "image_generator_subagent",
    rev_era: str = "rev239_osrs",
    creativity: int = 8,
    polygon_tier: str = "balanced",
    scale_tiles: str | None = None,
    palette_guard: str = "strict_anti_crush",
    theme_world: str = "classic_osrs",
    palette_hex: list[str] | None = None,
    materials_desc: str = "",
    silhouette_desc: str = "",
    reference_roles: list[str] | None = None,
    sheet_items: list[str] | None = None,
    sheet_grid: str = "2x2",
    ground_patch: str | None = None,
    cell_numbers: list[int] | None = None,
    edit_change: str | None = None,
    edit_preserve: list[str] | None = None,
    bg_hex: str = "#302B25",
    body_plan: str | None = None,
    creativity_focus: str | None = None,
    creature_role: str | None = None,
) -> dict[str, Any]:
    """Generate a knob-calibrated strict-OSRS in-game 3D model prompt spec and auto-lint it."""
    prof = resolve_profile(
        domain_id,
        rev_era=rev_era,
        creativity=creativity,
        polygon_tier=polygon_tier,
        scale_tiles=scale_tiles,
        palette_guard=palette_guard,
        concept_engine=target_model,
    )
    era = prof["era_spec"]
    cb = prof["creativity"]
    is_npc = domain_id in NPC_BOSS_DOMAINS
    target_tris = prof["computed_budgets"]["target_tris_per_part"]
    tri_spec = f"about {max(300, int(target_tris * 0.65))}-{target_tris} triangles"
    hexes = palette_hex or ["#5A554E", "#8A6D3B", "#2F7A73"]
    hex_str = ", ".join(hexes)
    mats = materials_desc or f"muted earthy palette for stone, wood and metal ({hex_str}), with one saturated flat accent colour"

    era_phrase = era["npc_prompt_anchor"] if is_npc else era["object_prompt_anchor"]
    proportions = NPC_PROPORTION_LOCK
    if creativity_focus is not None:
        if domain_id != "boss_hd_static" or mode not in ("hero_concept", "concept_grid_2x2"):
            raise ValueError("Use creativity_focus for a static boss hero or concept grid")
        direction = _shape_direction(creativity_focus, cb["tier"])
    else:
        direction = ""
    if body_plan is not None:
        if (domain_id != "boss_hd_static" or mode not in ("hero_concept", "concept_grid_2x2")
                or not isinstance(body_plan, str) or not body_plan.strip()):
            raise ValueError("Use body_plan for a static boss hero or concept grid")
        proportions = "Anatomy must follow the specified body plan. " + body_plan.strip()
    if domain_id == "boss_hd_static" and mode in ("hero_concept", "concept_grid_2x2"):
        if rev_era == "2007_classic":
            # The generic NPC anchor embeds a second, conflicting triangle range.
            # Keep the resolved cap and use form to convey the era at any tier.
            era_phrase = (
                "classic 2007 Old School RuneScape, as an untextured in-game model. "
                "Use a few broad silhouettes, blunt joint transitions and simple inset features. "
                "Let the major surfaces meet directly, with sparing trim and generous solid colour fields"
            )
        detail = {
            "classic_low": "Define the main volumes in broad planes. Use a single clean edge on each contour.",
            "balanced": "Add shaped joints, folded rims and separable secondary planes around the focal feature.",
            "flagship_max": "Carve the rims into layered bevels, interlocking joints and stepped relief that remains visible in play.",
        }[polygon_tier]
        if rev_era == "2007_classic" and polygon_tier == "balanced":
            detail = "Spend the detail on the gesture, the profile and the outline of the face."
        treatment = {
            "classic_earthy": "Use restrained earth tones and a single clear accent.",
            "high_contrast_dark": "Frame the focal accent with dark planes. Preserve the shadow boundaries.",
            "strict_anti_crush": "Separate shaded planes with distinct local values, including from the rear.",
        }[palette_guard]
        proportions += f" Fit the creature in a {prof['scale']['name']} tile footprint. {detail} {treatment}"
    style_phrase = (
        f"Style, strict: {era['shading_note']} ({tri_spec}), {proportions} {mats}. "
        f"Creativity tier C{cb['level']} ({cb['tier']}): {cb['prompt_directive']}"
        if is_npc
        else f"Style, strict: very low-poly chunky faceted geometry ({tri_spec}), {era['shading_note']}, {mats}. "
        f"Creativity tier C{cb['level']} ({cb['tier']}): {cb['prompt_directive']}"
    )
    if creature_role is not None:
        if (domain_id != "boss_hd_static" or mode not in ("hero_concept", "concept_grid_2x2")
                or creature_role not in ("ambient", "elite", "raid") or not body_plan):
            raise ValueError("Use ambient, elite or raid with a static creature body_plan")
        era_phrase = ("classic 2007 Old School RuneScape" if rev_era == "2007_classic"
                      else "Old School RuneScape") + " in-game creature"
        purpose = {
            "ambient": "A low-threat local animal. Make the gesture clear with one simple contour break. Leave quiet flanks.",
            "elite": "A distinct local threat. Give the working limbs a readable reach and a clear resting pose.",
            "raid": "A monumental raid creature. Keep the face and the space for adjacent players clear from above.",
        }[creature_role]
        style_phrase = (f"Style, strict: untextured welded planes with smooth native shading. {purpose} "
                        f"{proportions} {mats.rstrip('.')}. Keep the main gesture legible at player scale. "
                        f"Design a deliberate reverse silhouette. Preserve the attached design where specified.")
    if direction:
        style_phrase += " " + direction
    ref_line = (" ".join(reference_roles) + " ") if reference_roles else ""

    if mode == "targeted_edit":
        preserve = edit_preserve or [
            "angular faceted OSRS 3D silhouette and proportions",
            "camera angle",
            "flat untextured vertex-coloured shading",
            "background and framing",
        ]
        prompt = (
            f"Change: {edit_change or 'Adjust only the targeted material value contrast while keeping the faceted 3D geometry identical.'}\n"
            f"Preserve: {', '.join(preserve)}.\n"
            f"Style, strict: flat untextured vertex-coloured polygons ({hex_str}), soft simple Gouraud shading. {STRICT_OSRS_BANS}"
        )

    elif mode == "concept_grid_2x2":
        items = sheet_items or [f"{asset_name} design {i}" for i in range(1, 5)]
        nums = cell_numbers or list(range(1, len(items) + 1))
        num_str = ", ".join(str(n) for n in nums)
        inv = "\n".join(f"{nums[i]}. {item}" for i, item in enumerate(items))
        ground_clause = f" standing on a small flat low-poly patch of {ground_patch}," if ground_patch else ""
        prompt = (
            f"A concept sheet of {len(items)} different {asset_name} designs ({theme_world}) for {era_phrase}. {ref_line}"
            f"Layout: a clean {sheet_grid} grid of {len(items)} equal cells, "
            f"one model per cell, each model centred, whole model visible,{ground_clause} plain dark charcoal ({bg_hex}) background behind. "
            f"Camera: the game's high three-quarter view from above. Small yellow pixel number in the top-left corner of each cell: {num_str}. No other text.\n"
            f"Concepts:\n{inv}\n"
            f"{style_phrase} {STRICT_OSRS_BANS}"
        )

    elif mode == "trellis2_apose":
        prompt = (
            f"A single front-facing symmetrical A-pose 3D character model of {asset_name} ({theme_world}) for {era_phrase}, ready for 3D reconstruction. {ref_line}"
            f"{silhouette_desc or 'Tall athletic angular OSRS boss silhouette with sharp faceted armor plates and clear limb separation.'} "
            f"Pose: standing completely upright on flat planted feet shoulder-width apart, both arms extended cleanly outward at 35 to 40 degrees away from the torso "
            f"with completely empty open hands and wide clear gaps between arms, torso, and legs. "
            f"Background: plain flat #FFFFFF pure white background, centred with generous white margin on all four sides, zero ground tile or shadow. "
            f"{style_phrase} Even soft flat shading with zero cast shadows ({hex_str}). Empty hands with zero held weapons, zero pedestal, zero floating rings. {STRICT_OSRS_BANS}"
        )

    elif mode == "object_sheet":
        items = sheet_items or [f"{asset_name} variant {i}" for i in range(1, 5)]
        inv = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(items))
        bg_clause = (
            "Plain flat #FFFFFF white background with wide empty white gutters around every object, zero ground shadow."
            if target_model.lower() in RGB_ONLY_MODELS
            else "Each object completely isolated with wide empty space around it, zero touching edges."
        )
        prompt = (
            f"A clean {sheet_grid} sheet of {len(items)} separate game objects ({theme_world}) for {era_phrase}. {ref_line}"
            f"Layout: {sheet_grid} grid of equal cells, one object per cell, centred, whole object visible, same scale and angle. {bg_clause}\n"
            f"Camera: the game's high three-quarter view from above.\n"
            f"Exact inventory, in reading order:\n{inv}\n"
            f"{style_phrase} ({hex_str}). Zero labels, zero numbers, zero grid lines, zero frames. {STRICT_OSRS_BANS}"
        )

    elif domain_id == "room_lair_hd":
        prompt = (
            f"An isometric top-down three-quarter view of an Old School RuneScape boss arena lair: {asset_name} ({theme_world}) for {era_phrase}. {ref_line}"
            f"{silhouette_desc or 'Monumental stepped central combat floor (>= 15x15 tiles) framed by corner pillars, recessed hazards, and a low open south camera rim (<= 96u) with zero ceiling or roof occlusion.'} "
            f"Composition: full arena visible from high south three-quarter camera, clear playable combat floor in center, plain dark charcoal ({bg_hex}) outside the walls. "
            f"{style_phrase} ({hex_str}). Zero roof, zero foreground pillars blocking center, zero ceiling beams. {STRICT_OSRS_BANS}"
        )

    elif domain_id == "vfx_spotanim":
        prompt = (
            f"A single 3D volumetric spell effect (SpotAnim) model of {asset_name} ({theme_world}) for {era_phrase}. {ref_line}"
            f"{silhouette_desc or 'Low-poly swept helical energy ribbons and faceted opaque inner crystal core wrapped in translucent geometric outer aura shells (zero 2D particles, zero bloom).'} "
            f"Composition: centred, whole 3D spell mesh visible, plain dark charcoal ({bg_hex}) background behind. "
            f"Camera: the game's high three-quarter view from above. "
            f"{style_phrase} ({hex_str}). Pure faceted 3D geometry only. {STRICT_OSRS_BANS}"
        )

    elif domain_id == "armour_tweak":
        prompt = (
            f"A single wearable Old School RuneScape player armour piece: {asset_name} ({theme_world}) for {era_phrase}. {ref_line}"
            f"{silhouette_desc or 'Authentic wearable OSRS endgame armour silhouette matching Jagex proportions with clean semantic plate bands, crisp trim, and iconic visor/emblem clarity.'} "
            f"Composition: centred, whole armour piece visible on mannequin/character torso or head, plain dark charcoal ({bg_hex}) background behind. "
            f"Camera: the game's high three-quarter view from above. "
            f"{style_phrase} ({hex_str}). {STRICT_OSRS_BANS}"
        )

    else:
        ground_clause = f" standing on a small flat low-poly patch of {ground_patch}," if ground_patch else ""
        prompt = (
            f"A single {asset_name} ({theme_world}) for {era_phrase}. {ref_line}"
            f"{silhouette_desc or 'Unmistakable angular OSRS 3D silhouette with sharp welded planes readable at gameplay distance.'} "
            f"Composition: centred, whole model visible with generous margins,{ground_clause} plain flat {bg_hex} background behind. "
            f"Camera: the game's high three-quarter view from above. "
            f"{style_phrase} ({hex_str}). {STRICT_OSRS_BANS}"
        )

    lint = lint_prompt(
        prompt,
        target_model=target_model,
        ref_count=len(reference_roles or []),
        is_trellis_apose=(mode == "trellis2_apose"),
    )
    result = {
        "prompt_engine_version": PROMPT_ENGINE_VERSION,
        "domain_id": domain_id,
        "asset_name": asset_name,
        "mode": mode,
        "target_model": target_model,
        "rev_era": rev_era,
        "creativity": creativity,
        "polygon_tier": polygon_tier,
        "scale_tiles": prof["scale"]["name"],
        "prompt": prompt,
        "lint": lint,
    }
    if domain_id == "boss_hd_static" and mode == "hero_concept":
        # Carry the exact prompt inputs into the local spec. The package keeps
        # only digests and controls, never the private reference descriptions.
        result["boss_plan"] = {
            "inputs": dict(domain_id=domain_id, asset_name=asset_name, mode=mode, target_model=target_model,
                           rev_era=rev_era, creativity=creativity, polygon_tier=polygon_tier,
                           scale_tiles=prof["scale"]["name"], palette_guard=palette_guard,
                           theme_world=theme_world, materials_desc=materials_desc, palette_hex=palette_hex,
                           silhouette_desc=silhouette_desc, reference_roles=reference_roles,
                           ground_patch=ground_patch, bg_hex=bg_hex, body_plan=body_plan),
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        }
        # Keep the existing plan and prompt hash identical for older recipes.
        if creativity_focus is not None:
            result["boss_plan"]["inputs"]["creativity_focus"] = creativity_focus
        if creature_role is not None:
            result["boss_plan"]["inputs"]["creature_role"] = creature_role
    return result
