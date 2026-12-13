"""Open an existing walk-1 order and carry its exact bytes into a matched study."""
import hashlib
import json
import math
from pathlib import Path

from .room_journey import journey, effects
from .room_study import _label, _tile, render_room_study, VIEWS
from .object_study import _integer
from .room_package import _services, _service_actions


def prepare_room_study(order, centre, actor, walk, stop=0, plane=0, capture=None, proof=False, cache_revision=239):
    folder=Path(order).resolve(strict=True)
    files={name:folder/name for name in ("kit/build.json","kit.json","routes.json","reference.png")}
    source=json.loads(files["kit/build.json"].read_bytes())
    nav=json.loads(files["routes.json"].read_bytes())
    def sha(file):
        return hashlib.sha256(file.read_bytes()).hexdigest()
    if sha(files["kit.json"])!=source["spec_sha256"] or sha(files["reference.png"])!=source["reference_sha256"]:
        raise ValueError("Changed kit or reference. Rebuild from scene.json")
    if source.get("route_sha256") and source["route_sha256"]!=sha(files["routes.json"]):
        raise ValueError("Changed routes. Rebuild from scene.json")
    if source.get("scene_sha256") and source["scene_sha256"]!=sha(folder/"scene.json"):
        raise ValueError("Changed scene. Rebuild before staging")
    if type(proof) is not bool:
        raise ValueError("Use a boolean proof flag")
    if "service_points" in source:
        services = _services(json.loads((folder/"scene.json").read_bytes()), nav)
        if services != source["service_points"]:
            raise ValueError("Changed service points. Rebuild from scene.json")
        plan = journey(json.loads((folder/"scene.json").read_bytes()), services, source["pieces"], nav)
        if source.get("journey") != plan.get("journey"):
            raise ValueError("Rebuild the changed journey")
        if proof:
            actions = _service_actions(services)
    _label(walk)
    path=nav["walks"][walk]["path"]
    if not path:
        raise ValueError("Repair the unreachable segment in routes.json before staging")
    tx,ty=path[_integer(stop,-len(path),len(path)-1)]
    x,y=_tile(centre)
    _integer(plane,0,3)
    if proof and plane:
        raise ValueError("Package proof requires plane zero")
    loaded=[]
    for key,row in source["pieces"].items():
        model=folder/"kit"/(_label(key)+".bin")
        if sha(model)!=row["sha256"]:
            raise ValueError(f"Changed model {key}. Rebuild from scene.json")
        loaded.append(dict(key=key,model=str(model),**{k:row[k] for k in
                             ("size","at","shape","scale","recolor","ambient","contrast")}))
    if not isinstance(actor,dict) or ("id" in actor) == ("model" in actor):
        raise ValueError("Give an actor with size and exactly one id or model")
    npc=dict(actor)
    _integer(npc.get("angle",0),0,2047)
    common={"size","angle"}
    if "id" in npc:
        _integer(npc["id"],0,65534)
        allowed=common|{"id"}
    else:
        allowed=common|{"model","scale","ambient","contrast"}
        if not Path(npc["model"]).is_file():
            raise ValueError("Provide a readable local actor model")
        _integer(npc.get("scale",128),1,512)
        for field in ("ambient","contrast"):
            _integer(npc.get(field,0),-128,127)
    if set(npc)-allowed-{"tile"}:
        raise ValueError("Unexpected actor fields")
    if "tile" in npc:
        raise ValueError("The actor tile comes from centre and size")
    side=_integer(npc["size"],1,16)
    npc["tile"]=[x-side//2,y-side//2]
    study=dict(player=[x+tx,y+ty],plane=plane,boss=npc,cache_revision=cache_revision,kits={"scene":loaded})
    from .room_study import _cameras
    views=list(VIEWS) if proof else ["behind","diag","opposite"]
    cameras,_ = _cameras(study,views)
    from .room_sightlines import _scene, _trace
    geometry,_ = _scene(folder/"kit",source["pieces"],nav["solid"])
    diagnostics = {}
    for view, camera in cameras.items():
        a = camera["yaw"]*math.tau/16384
        eye = [round(128*(camera["tx"]-study["player"][0])+camera["horiz"]*math.sin(a)),
               round(128*(camera["ty"]-study["player"][1])-camera["horiz"]*math.cos(a)),
               round(camera["up"]+camera["vert"])]
        hit = _trace(geometry,(tx,ty),eye)
        if hit["blockers"]:
            parts = [{"piece":b["piece"],"at":b["at"],"parts":b["parts"][:6],
                      "rays":b["rays"]} for b in hit["blockers"][:4]]
            diagnostics[view] = dict(eye=eye,blocked=hit["blocked"],blockers=parts,
              experiment=("Recess the blocking mass or move the stop and its linked return. Check the old tile and preserve an alternate route."
                          if sum(hit["blocked"][1:])>=5 else
                          "Check the paired room and empty frames before editing. A low rail may cover feet harmlessly."))
    modes=["play","room","empty"] if proof else ["room","empty"]
    result=dict(ok=True, effects=effects(source.get("service_points", {}), source.get("journey")), player=study["player"],stop=[tx,ty],length=len(path)-1,
                kit=sha(files["kit/build.json"]),views=views,modes=modes,
                camera_contacts=diagnostics,
                method="Static foot, torso and head samples at this study camera. Confirm in native frames and at live zoom.",
                route_bound=bool(source.get("route_sha256")),model_count=len(loaded),models=[v["model"] for v in loaded])
    if "service_points" in source:
        result["service_points"] = services
        result.update(plan)
        if plan:
            # The scripted actor cameras can all miss the foreground at a service.
            # Sample both axes at ordinary and flatter pitch on the decoded kit.
            checks = {}
            for step in plan["journey"]["steps"]:
                stop_views = {}
                for direction, (u,v) in dict(east=(1,0),north=(0,1),west=(-1,0),south=(0,-1)).items():
                    for z in (1200,900):
                        eye = [1180*u,1180*v,z]
                        hit = _trace(geometry,step["stop"],eye)
                        stop_views[direction+str(z)] = dict(eye=eye, blocked=hit["blocked"],
                            blockers=[dict(piece=b["piece"],at=b["at"],parts=b["parts"][:6])
                                      for b in hit["blockers"][:4]])
                checks[step["action"]] = stop_views
            result["journey_views"] = checks
    if not capture:
        return dict(result,next="Give a fresh capture directory for a native study. Dry runs only check inputs.")
    frames=render_room_study(study,capture,views=views,modes=modes)
    if not frames.get("ok"):
        return frames
    index=Path(capture).resolve()/"study.json"
    result.update(study=str(index),player_pixels={view:frames["frames"]["scene-room-"+view]["player_outline"]["changed_pixels"] for view in views})
    result["layout_support"] = {v:frames["frames"]["scene-room-"+v]["layout_support"] for v in views}
    result["comparison"] = "Fraction of the stable changed player pixels retained after placing this layout. Inspect extra pixels, disagreement, original scenery and the paired frames. No stable control yields null. Not a perception score."
    if proof:
        result["room_kit"]=dict(study=str(index),key="scene",solid=nav["solid"],walkable_rects=nav["walkable_rects"])
        if "service_points" in source:
            result["room_kit"]["actions"] = actions
            result["room_kit"].update(plan)
        result["next"]="Verify vacancy and ids. Add loc_start and vacant_region to room_kit for package_for_tsps. Verify interaction separately."
    else:
        result["next"]="Compare opposite with behind and repeat near the weakest stop. Use proof=true for the separate five-view export study."
    return result
