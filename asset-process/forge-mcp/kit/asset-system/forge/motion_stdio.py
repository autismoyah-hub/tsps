"""Launch the local creature-performance tools in strict isolation."""
import importlib.util
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
os.environ["OSRS_FORGE_STRICT_ISOLATION"]="1"
os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("forge_motion_stdio",ROOT/"mcp/server.py")
server=importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)
from asset_forge import paths
from asset_forge.registry import verify_domain_lock

VERSION="0.6.0"
listed=("find_motion_references","render_native_motion","build_cad_asset","fit_native_rig",
        "score_native_motion","compile_native_motion","audit_native_motion","check_motion_promises",
        "stage_native_motion","package_for_tsps","audit_mesh_portable","render_osrs_model","check_motion_visibility",
        "recover_motion_marker","review_motion_playback","review_motion_beats","inspect_motion_trace")
registry={row["name"]:row for row in server.TOOLS}
guide={"name":"start_motion","description":"Get the creature authoring card, available facilities, and the next call for a short brief. Use detail for the full guide.",
       "inputSchema":{"type":"object","properties":{"brief":{"type":"string"},"out_dir":{"type":"string"},
                       "size_tiles":{"type":"integer"},"detail":{"type":"boolean"}},"additionalProperties":False}}
server.TOOLS=[guide]+[registry[name] for name in listed]
dispatch=server.dispatch_tool


def route(name,args):
    if name=="start_motion":
        raw=(ROOT/"playbooks/boss_animation_a22.md").read_text(encoding="utf8")
        text=raw if args.get("detail") else raw.split("## Fit hinges")[0].strip()
        ready=dict(cache=bool(paths.get_rev239_cache_dir()),arena=bool(paths.get_arena_view_exe()),
                   reader=(ROOT.parent/"builds/research-animation/animlib.py").is_file(),
                   writer=(ROOT.parent/"builds/research-effects2/fxpack.py").is_file(),
                   node=bool(paths.get_node_exe()),verified_registry=verify_domain_lock()["ok"])
        missing=[k for k,v in ready.items() if not v]
        return dict(version=VERSION,card=text,missing=missing,
                    offline="Can fit, score, compile and inspect existing local designs without a game cache.",
                    external="Provide an original concept, authorized local game data and a disposable host separately.",
                    next=dict(name="find_motion_references",arguments=dict(
                        brief=args.get("brief","A wary long-legged wader looks both ways before it scoops."),
                        out_dir=args.get("out_dir","movement-peers"),size_tiles=args.get("size_tiles",3))))
    if name not in listed:
        raise KeyError("Use tools/list for available creature tools")
    if name in ("build_cad_asset","package_for_tsps"):
        model=name=="build_cad_asset"
        domain="boss_hd_static" if model else "boss_animation_a22"
        allowed={"domain_id","scale_tiles","creativity","rev_era","palette_guard","polygon_tier"}
        allowed.update(("boss_spec out_bin" if model else
                        "asset_name out_dir model_bins npc_scale ambient contrast_stored base_model_id motion_kit").split())
        if (args.keys()-allowed or args.get("domain_id")!=domain or
                args.get("rev_era","rev239_osrs")!="rev239_osrs" or
                not args.get("boss_spec" if model else "motion_kit")):
            raise ValueError("Use a revision 239 boss surface or one compiled creature motion")
    return dispatch(name,args)


server.dispatch_tool=route
server.MCP_BUILD=VERSION
if __name__=="__main__":
    raise SystemExit(server.main())
