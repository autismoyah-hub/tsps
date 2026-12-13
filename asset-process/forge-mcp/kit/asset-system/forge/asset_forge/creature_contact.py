"""Matched controls for actors sharing the same tile. No runtime modification or live verdict."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np

from . import native_renderer as native, paths
from .creature_export import EXPORT_TOOL, verify_creature_export
from .npc_fit import _measure


CONTACT_TOOL = {
    "name": "inspect_creature_contact",
    "description": ("Check that the NPC and player both contribute pixels on entry into a footprint. "
                    "Provide export inputs as for verify_creature_export or one cached peer ID. "
                    "Three native rev-239 angles, with a west control for a nested silhouette. No live or collision verdict."),
    "inputSchema": {
        "type": "object", "additionalProperties": False, "required": ["out_dir"],
        "properties": {
            "export": EXPORT_TOOL["inputSchema"],
            "peer_npc_id": {"type": "integer", "minimum": 0, "maximum": 65534},
            "out_dir": {"type": "string", "minLength": 1},
        },
    },
}


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _side(empty, player, npc, both):
    """Test both directions, retaining areas outside the other actor's solo silhouette."""
    counts = _measure(empty, player, npc, both)
    bg, p, n, b = map(np.asarray, (empty, player, npc, both))
    pm = np.any(p != bg, axis=2)
    nm = np.any(n != bg, axis=2)
    solo_p, solo_n = pm & ~nm, nm & ~pm
    dp, dn = np.any(b != p, axis=2), np.any(b != n, axis=2)
    stray = int((dp & ~pm & ~nm).sum())
    keep_p = int((solo_p & ~dp).sum())
    keep_n = int((solo_n & ~dn).sum())
    lost_p = int(solo_p.sum()) - keep_p
    lost_n = int(solo_n.sum()) - keep_n
    if stray or counts["npc_edges"] or pm[[0,-1],:].any() or pm[:,[0,-1]].any():
        state = "check_scene"
    elif not dp.any() and solo_n.any():
        state = "no_npc_difference"
    elif not dn.any() and solo_p.any():
        state = "no_player_difference"
    elif not keep_p or not keep_n or lost_p or lost_n:
        state = "unresolved"
    else:
        state = "both_contribute"
    return dict(state=state, player_alone=int(solo_p.sum()), npc_alone=int(solo_n.sum()),
                retained_player=keep_p, retained_npc=keep_n, stray=stray,
                npc_edges=counts["npc_edges"], difference_from_player=int(dp.sum()),
                difference_from_npc=int(dn.sum()), player_total=counts["player_px"],
                confirmed_player_cover=counts["hidden_px"], disputed=counts["ambiguous_px"])


def _nested(row):
    """Try a second control only for containment. Never discard lost pixels or scene changes."""
    return (row["state"] == "unresolved"
            and (not row["npc_alone"] or not row["player_alone"])
            and row["retained_npc"] == row["npc_alone"]
            and row["retained_player"] == row["player_alone"])


def compare_layers(empty, npc, near, near_both, shared, shared_both, *, west=None, west_both=None):
    adjacent = _side(empty, near, npc, near_both)
    contact = _side(empty, shared, npc, shared_both)
    state = contact["state"] if adjacent["state"] == "both_contribute" else "control_failed"
    result = dict(state=state, adjacent=adjacent, contact=contact)
    if west is not None or west_both is not None:
        if west is None or west_both is None or not _nested(adjacent):
            raise ValueError("West pair requires a contained south control")
        check = _side(empty, west, npc, west_both)
        result.update(west=check, west_tile=[1821, 3109], control="failed")
        if check["state"] == "both_contribute":
            result.update(state=contact["state"], control="west")
    return result


def _summary(views):
    if set(views) != {"2", "512", "1024"}:
        return "review_views", "Missing camera controls. Capture all three angles."
    states = {r["state"] for r in views.values()}
    if states == {"no_npc_difference"}:
        return "npc_missing_at_contact", (
            "Player-only frames match even beyond the player silhouette. Check the live centred-tile "
            "drawing rule, spawn, movement and menu before editing anatomy. Keep the intended footprint.")
    if states == {"no_player_difference"}:
        return "player_missing_at_contact", (
            "Only the NPC contributes. Inspect actor priority and restore player legibility in a live encounter.")
    if states == {"both_contribute"}:
        return "both_contribute", (
            "Inspect covered player pixels and the retained silhouettes. Walk onto and back off the footprint in play.")
    return "review_views", (
        "Check each view separately for missing actors, clipping, alignment and paint ties. Keep inconclusive controls.")


def inspect_creature_contact(out_dir, *, export=None, peer_npc_id=None):
    if (export is None) == (peer_npc_id is None):
        raise ValueError("Supply one controlled export or one cached peer")
    if export is not None:
        if not isinstance(export,dict) or set(export) != set(EXPORT_TOOL["inputSchema"]["required"]):
            raise ValueError("Supply the same export inputs as verify_creature_export")
    elif type(peer_npc_id) is not int or not 0 <= peer_npc_id < 65535:
        raise ValueError("Invalid peer ID")
    dest = Path(out_dir).resolve()
    if dest.exists():
        raise ValueError("Choose a new output directory")
    arena, cache = paths.get_arena_view_exe(), paths.get_rev239_cache_dir()
    pack = paths.get_fxpack_py() if export is not None else None
    missing = [k for k,v in (("OSRS_ARENA_VIEW",arena), ("OSRS_CACHE_239",cache),
                             ("OSRS_FXPACK_PY",pack or export is None)) if not v]
    if missing:
        return dict(status="unavailable",missing=missing,client_verified=False)
    with tempfile.TemporaryDirectory(prefix="forge_contact_") as folder:
        tmp = Path(folder)
        if export is not None:
            receipt = verify_creature_export(**export)
            source = Path(export["model_bin"])
            raw = source.read_bytes()
            if _sha(raw) != receipt["model_sha256"]:
                raise ValueError("Model changed after export check")
            study = Path(export["native_study"]).read_bytes()
            if _sha(study) != receipt["study_sha256"]:
                raise ValueError("Study changed after export check")
            settings = json.loads(study)
            size,scale = settings["size_tiles"],settings["npc_scale"]
            model = tmp/"actor.bin"
            model.write_bytes(raw)
            cache,npc = native._pack_temp_npc_cache(
                [model],src_cache=cache,fxpack_py=pack,tmp_root=tmp,size_tiles=size,
                scale=(scale,scale),ambient=settings["ambient"],contrast=settings["contrast"])
            identity = dict(npc_id=receipt["npc_id"],pack_sha256=receipt["pack_sha256"],
                            model_sha256=receipt["model_sha256"],size_tiles=size,npc_scale=scale)
        else:
            from .npc_corpus import read_catalog
            rows,_,_ = read_catalog(cache)
            row = rows.get(peer_npc_id)
            if not row or not row["models"] or row["transforms"]:
                raise ValueError("Choose a non-transforming cached body")
            size,npc = row["size"],peer_npc_id
            identity = dict(peer_npc_id=npc,definition_sha256=row["digest"],size_tiles=size)
        dest.mkdir(parents=True,exist_ok=False)
        anchor = [1822,3109]
        near = [1822,3108]
        n = f"npc {npc} 1822 3109 0"
        p = "player 1822 3109 0 1024 -"
        a = "player 1822 3108 0 1024 -"
        shots = {"empty":[], "npc":[n], "near":[a], "near_both":[a,n], "shared":[p], "shared_both":[p,n]}

        def capture(yaw):
            cam = ["size 1256 708","focal 1085",f"camera 1822.5 3109.5 {(-8*yaw)%16384} 1210 1206 50","pin"]
            images, hashes = {}, {}
            def layer(name, actors):
                image = native._arena_shot(arena,cache,cam+actors,tmp,tick=1)
                file = dest/f"{yaw}-{name}.png"
                image.save(file)
                images[name] = image
                hashes[file.name] = _sha(file.read_bytes())
            for name, actors in shots.items():
                layer(name, actors)
            metrics = compare_layers(**images)
            if _nested(metrics["adjacent"]):
                west = "player 1821 3109 0 1024 -"
                layer("west", [west])
                layer("west_both", [west, n])
                metrics = compare_layers(**images)
            return str(yaw),dict(**metrics,frames=hashes)

        with ThreadPoolExecutor(max_workers=2) as workers:
            views = dict(workers.map(capture,(2,512,1024)))
    status, action = _summary(views)
    doc = dict(status=status,identity=identity,views=views,client_verified=False,
               renderer_mode="native_rev239_arena_view",tick=1,anchor=anchor,shared=anchor,adjacent=near,
               scope="Southwest tile, not the centre of a multi-tile footprint. Solo counts exclude the "
                     "other actor's mask. Includes shadows. No movement, HUD, collision, live or aesthetic verdict.",
               next=action)
    receipt = dest/"contact.json"
    receipt.write_text(json.dumps(doc,indent=2),encoding="utf-8")
    return dict(doc,receipt=str(receipt))
