"""Offline route fixture. Run with python -I -B room_replay.py using NumPy and Pillow."""
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import os
import hashlib

from PIL import Image

ROOT = Path(__file__).resolve().parent


def run():
    # Python -I omits the script directory. Allow only the kit beside this file.
    sys.path.insert(0, str(ROOT))
    try:
        from asset_forge.room_walk import _opposing
    finally:
        sys.path.pop(0)
    lane=[(x,0) for x in range(7)]
    stops=[lane[0],lane[-1]]
    assert _opposing(set(lane),lane,stops)["status"].startswith("No schedule")
    assert _opposing(set(lane)-{lane[2]},lane,stops)["status"].startswith("Stationary")
    result=_opposing(set(lane)|{(4,1)},lane,stops)
    assert result["status"]=="scheduled" and (4,1) in result["path"]
    assert all(q!=v for q,v in zip(lane,result["path"]))
    with tempfile.TemporaryDirectory(prefix="route check ") as tmp:
        work = Path(tmp)
        # Geometric fixture only. No game data in the installation.
        Image.new("RGB",(10,10),"grey").save(work/"test.png")
        src = dict(format="walk-1",reference_png="test.png",palette=dict(wood=[5,4,43]),
                   ground=[[-3,0,3,0],[-2,1,2,2]],voids=[[-1,1,1,2]],
                   modules=dict(post=dict(solid=True,parts=[
                       dict(form="timber",name="leg",paint="wood",rows=[[0,0,0,70,70],[0,0,200,52,52]])])),
                   groups=dict(bench=[dict(piece="post",at=[0,0,0])],
                               rim=[dict(piece="post",at=[-2,2,0],step=[4,0],count=2)]),
                   eyes=dict(left=[-1110,0,1240]),
                   walks={"cross":{"from":[-3,0],"to":[3,0]}})
        (work/"demo.json").write_text(json.dumps(src))
        proc=subprocess.Popen([sys.executable,"-I","-B",str(ROOT/"mcp/server.py")],cwd=work,
                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,
                   env=dict(os.environ,OSRS_FORGE_STRICT_ISOLATION="1"))
        try:
            def invoke(source,out_dir,expect=True,**args):
                cmd=dict(jsonrpc="2.0",id=2,method="tools/call",params=dict(name="compose_room",
                         arguments=dict(source=source,out_dir=out_dir,**args)))
                proc.stdin.write(json.dumps(cmd)+"\n")
                proc.stdin.flush()
                reply=json.loads(proc.stdout.readline())
                ok="result" in reply and not reply["result"].get("isError")
                if ok!=expect:
                    raise RuntimeError(str(reply)[:500])
                if ok:return json.loads(reply["result"]["content"][0]["text"])
            a=invoke("demo.json","broken",explore="bench")
            assert any(x["moves"]=={"bench":[0,1]} for x in a["options"]["options"])
            assert any(x["moves"]=={"bench":[1,0]} for x in a["options"]["rejected"])
            invoke("demo.json","locked-choice",False,explore="bench",locked=["bench"])
            assert not (work/"locked-choice").exists()
            assert a["walks"]["cross"]["steps"] is None
            invoke("broken/scene.json","locked",False,moves={"bench":[0,1]},locked=["bench"])
            assert not (work/"locked").exists()
            b=invoke("broken/scene.json","fixed",moves={"bench":[0,1]},locked=["rim"])
            assert b["walks"]["cross"]["steps"]==6
            c=invoke("fixed/scene.json","undone",moves={"bench":[0,-1]})
            assert c["walks"]==a["walks"]
            invoke("demo.json","broken",False)
            d=invoke("fixed/scene.json","paint",tones={"wood":[7,3,58]})
            assert d["walks"]==b["walks"]
            assert (work/"broken/scene.json").read_bytes()==(work/"undone/scene.json").read_bytes()
            digest=lambda k:hashlib.sha256((work/k/"kit/post.bin").read_bytes()).hexdigest()
            assert digest("fixed")==digest("broken")!=digest("paint")
            repair=json.loads((work/"broken/routes.json").read_bytes())["walks"]["cross"]["repair"]
            assert repair["placements"][0]["group"]=="bench"
            # A clean install must support the dry run without any cache.
            data=dict(order="fixed",walk="cross",centre=[5000,5000],actor=dict(size=1,id=1),stop=-1)
            def stage():
                cmd=dict(jsonrpc="2.0",id=3,method="tools/call",params=dict(name="stage_room",arguments=data))
                proc.stdin.write(json.dumps(cmd)+"\n")
                proc.stdin.flush()
                return json.loads(proc.stdout.readline())["result"]
            preview=json.loads(stage()["content"][0]["text"])
            data["cache_revision"]=242
            assert stage()["isError"]
            data.pop("cache_revision")
            assert preview["player"]==[5003,5000] and preview["route_bound"]
            for bad in [{"size":1,"id":-1},{"size":1,"id":True},{"size":1,"model":"missing.bin"},
                        {"size":1,"id":2,"tile":[1,2]},{"size":1,"id":2,"model":"x"}]:
                data["actor"]=bad
                assert stage()["isError"]
            data["actor"]=dict(size=1,id=1)
            (work/"fixed/routes.json").write_text("{}")
            assert stage()["isError"]
            test = dict(src, ground=[[-3,-3,4,2]], voids=[],
                palette=dict(wood=[5,4,43], ink=[2,1,20], jade=[29,4,52]),
                modules=dict(pump=src["modules"]["post"], spring=src["modules"]["post"]),
                groups=dict(bay=[dict(piece="pump",at=[0,1,0]),dict(piece="spring",at=[3,1,0])]),
                walks={"inward":{"from":[0,-3],"to":[0,0],"touch":["pump",0]},
                       "across":{"from":[0,0],"to":[3,0],"touch":["spring",0]}},
                actions=dict(pump=dict(walk="inward",verb="Prime",message="Keep your bucket."),
                             spring=dict(walk="across",verb="Fill",message="Cold water fills your bucket.")),
                journey=dict(steps=["pump","spring"],repeat=True,
                             exchange=dict(take=dict(id=1925,name="Bucket"),give=dict(id=1929,name="Bucket of water"))),
                mats=dict(spring=dict(bed=2,cloth="wood",trim="ink",mark="jade",width=104,point=20)))
            (work/"pump.json").write_text(json.dumps(test))
            checked=invoke("pump.json","workshop")
            assert checked["effects"]["final_exchange"]==test["journey"]["exchange"]
            assert checked["effects"]["ordered"]==["pump","spring"]
            assert checked["journey"]["steps"][-1]["side"]=="south"
            assert not checked["floor_contacts"] and not checked["edge_contacts"]
            del test["journey"]
            (work/"speech.json").write_text(json.dumps(test))
            speech=invoke("speech.json","speech")
            assert speech["effects"]["feedback_only"]==["pump","spring"]
            assert speech["effects"]["inventory"]=="unchanged"
            # Resize the actual section, keep routing fixed and retain prior bytes for rollback.
            src["modules"]["post"]["fit"] = dict(percent=[70,100,90],pivot=[10,0,0])
            (work/"fit.json").write_text(json.dumps(src))
            fitted=invoke("fit.json","fit")
            assert fitted["walks"]==a["walks"] and digest("fit")!=digest("broken")
            src["modules"]["post"]["fit"]["keep"]=["leg"]
            (work/"pinned.json").write_text(json.dumps(src))
            invoke("pinned.json","pinned")
            assert digest("pinned")==digest("broken")
            src["modules"]["post"]["fit"]["keep"]=["typo"]
            (work/"bad-fit.json").write_text(json.dumps(src))
            invoke("bad-fit.json","bad-fit",False)
            del src["modules"]["post"]["fit"]
            # Adjacent chunks must agree at every world-space edge.
            src["fields"]={"dirt":dict(rects=[[-10,-5,10,6]],holes=[[-3,0,3,2]],
                                      paint="wood",height=-2,landscape=dict(seed=28,scale=3,range=18))}
            (work/"field.json").write_text(json.dumps(src))
            first=invoke("field.json","field")
            assert first["walks"]==a["walks"] and digest("field")==digest("broken")
            zmap={}
            shared=0
            for obj in json.loads((work/"field/kit.json").read_bytes())["pieces"]:
                if obj["key"]=="post":
                    continue
                w,h=obj["size"]
                for u,v,_ in obj["at"]:
                    for x,y,z in obj["parts"][0]["points"]:
                        key=(128*u+64*w+x,128*v+64*h+y)
                        shared+=int(key in zmap)
                        assert zmap.setdefault(key,z)==z and -20<=z<=16
            assert shared>10 and len(set(zmap.values()))>3
            assert all(zmap[(128*x,128*y)]==-2 for x in range(-3,5) for y in (0,3))
            src["fields"]["dirt"]["landscape"]["range"]=26
            (work/"high.json").write_text(json.dumps(src))
            invoke("high.json","too-high",False)
            assert not (work/"too-high").exists()
            src["fields"]={"water":{"rects":[[-2,-2,2,2]],"except":["post"],"height":-1,"paint":"wood"}}
            src["modules"]["post"]["parts"]=[dict(name="rim",form="frame",base=[0,0,0],
                  span=[100,180],gauge=12,paint="wood",brace="wood")]
            (work/"forms.json").write_text(json.dumps(src))
            invoke("forms.json","framed")
            kit=json.loads((work/"framed/kit.json").read_bytes())
            assert len(kit["pieces"][0]["parts"])==6
            assert sum(len(obj["parts"][0]["facets"])*len(obj["at"]) for obj in kit["pieces"][1:])==44
            src["modules"]["post"]["parts"]=[dict(name="lip",form="terrace",sides=16,
                  rows=[[40,32,0,2],[68,52,12,2],[105,88,6,0]],paint=["wood","wood"])]
            (work/"rim.json").write_text(json.dumps(src))
            invoke("rim.json","rim")
            parts=json.loads((work/"rim/kit.json").read_bytes())["pieces"][0]["parts"]
            assert len(parts[0]["facets"])==64 and len(parts[0]["paint"])==64
            src["modules"]["post"]["parts"][0]["rows"][1]=[35,48,8,2]
            (work/"folded.json").write_text(json.dumps(src))
            invoke("folded.json","rejected",False)
            assert not (work/"rejected").exists()
            src["modules"]["post"]["parts"]=[dict(name="post",form="timber",rows=[[0,0,0,50,50],[0,0,128,50,50]],paint="wood")]
            src.pop("fields")
            src["walks"] = {"serve":{"from":[-3,0],"to":[-1,0],"touch":["post",0],"bind":{"to":"bench"}},
                            "return":{"from":[-1,0],"to":[-3,0],"bind":{"from":"bench"}}}
            (work/"move.json").write_text(json.dumps(src))
            moved=invoke("move.json","moved",moves={"bench":[1,0]},locked=["rim"])
            assert moved["walks"]["serve"]["adjacent"] and moved["walks"]["return"]["steps"]==3
            invoke("moved/scene.json","restored",moves={"bench":[-1,0]})
            new=json.loads((work/"restored/scene.json").read_bytes())
            assert new["walks"]==src["walks"] and new["groups"]==src["groups"]
            src["walks"]["serve"]["bind"]={"from":"misspelt"}
            (work/"unknown.json").write_text(json.dumps(src))
            invoke("unknown.json","bad-bind",False)
            assert not (work/"bad-bind").exists()
            bridge=dict(format="walk-1",reference_png=src["reference_png"],palette=src["palette"],
                        ground=[[-2,-3,0,-2],[-1,-1,1,0],[0,1,2,2]],
                        modules={"deck":{"size":[5,6],"solid":False,"parts":[dict(
                          form="boardwalk",name="walk",paint="wood",offsets=[-1,-1,0,0,1,1],
                          width=3,post="wood",rail="wood",flat=False)]}},
                        groups={"deck":[{"piece":"deck","at":[-2,-3,0]}]},
                        eyes={"turn":[0,1200,1220]},walks={"step":{"from":[-1,-3],"to":[1,2]}})
            (work/"span.json").write_text(json.dumps(bridge))
            span=invoke("span.json","span")
            assert span["floor_contacts"]==0 and span["walks"]["step"]["steps"]==7
            bridge["modules"]["deck"]["parts"][0]["offsets"]=[-1,-1,1,1,1,1]
            (work/"steep.json").write_text(json.dumps(bridge))
            invoke("steep.json","steep",False)
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        if proc.wait(timeout=30)!=0:raise RuntimeError("Server exit")
        print("Offline stdio replay verified. Blocked route, position lock, fresh output, six steps, undo, colour, directional mat and exchange declarations.")


if __name__=="__main__":
    run()
