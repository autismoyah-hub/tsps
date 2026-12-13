"""Offline regression through stdio, no cache or render executable required."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))


def replay():
    from PIL import Image
    from asset_forge.registry import verify_domain_lock
    import numpy
    print(sys.version,numpy.__version__,Image.__version__)
    assert verify_domain_lock()["ok"]
    with tempfile.TemporaryDirectory(prefix="Motion replay ") as temp:
        base = Path(temp)
        def write(name,data):
            (base/name).write_text(json.dumps(data),encoding="utf8")
            return str(base/name)
        # Synthetic gauge only. Never use this fixture as concept art.
        Image.new("RGB",(8,8),(96,91,84)).save(base/"fixture.png")
        def part(name,x):
            return dict(name=name,paint="silver",sides=6,axis=[0,1,0],
                        sweep=[[x+i,0,75,12,10] for i in (0,25,50,75,100)])
        surface = write("fixture.json",dict(reference_png="fixture.png",
                       palette=dict(silver=[7,1,90]),parts=[part("gauge",-50)]))
        score = {}
        for role,angle in zip(("idle","walk","attack","death"),(8,16,-31,34)):
            n=19 if role in ("attack","death") else 18
            score[role]=dict(cycles=n,turn=dict(tip=[[0,0,0,0],[9,0,angle,0],[18,0,0,0]]))
        sc = write("score.json",score)
        plan = write("plan.json",dict(joints=dict(root=dict(parent=None,parts=["gauge"],ring=["gauge",0]),
                     tip=dict(parent="root",parts=[],ring=["gauge",2])),
                     flex=dict(gauge=dict(child="tip",axis=[1,0,0],radius=38))))
        env={k:v for k,v in os.environ.items() if not k.startswith(("PYTHON","OSRS_"))}
        env["OSRS_FORGE_STRICT_ISOLATION"]="1"
        def session(calls):
            req=[dict(jsonrpc="2.0",id=1,method="initialize",params=dict(protocolVersion="2024-11-05",capabilities={},clientInfo=dict(name="replay",version="1"))),
                 dict(jsonrpc="2.0",method="notifications/initialized"),dict(jsonrpc="2.0",method="tools/list",id=2)]
            req.extend(dict(jsonrpc="2.0",method="tools/call",id=i+3,params=dict(name=name,arguments=arguments)) for i,(name,arguments) in enumerate(calls))
            proc=subprocess.run([sys.executable,"-I","-B",str(ROOT/"motion_stdio.py")],env=env,cwd=base,
                input="".join(json.dumps(row)+"\n" for row in req),text=True,capture_output=True,timeout=360,check=True)
            out=[json.loads(line)["result"] for line in proc.stdout.splitlines()]
            names={row["name"] for row in out[1]["tools"]}
            assert len(out)==len(calls)+2 and {k for k,_ in calls}<=names
            assert {"start_motion","fit_native_rig","stage_native_motion","find_motion_references",
                    "check_motion_visibility","recover_motion_marker","review_motion_beats"}<=names
            card=json.loads((ROOT/"quickstarts/boss_animation_a22.json").read_bytes())
            assert {step["tool"] for step in card["steps"]}<=names
            assert "build_a22_showcase" not in names
            for (name,_),row in zip(calls,out[2:]):
                data=json.loads(row["content"][0]["text"])
                if row.get("isError") or data.get("ok") is False:
                    raise ValueError((name,str(data)[:350]))
                if name=="start_motion":
                    assert set(data["missing"])-{"node"}=={"cache","arena"}, data["missing"]
                    assert data["next"]["name"] in names and len(data["card"].split())<=350
                if name=="check_motion_promises":
                    assert data["broken"]==data["uncertain"]==0
                print(name,"verified")
                if name=="review_motion_beats":
                    assert data["moved"]==[6] and len(data["sheets"])==4
        # Generated colour chips exercise both routing and the original-resolution grid.
        # These are synthetic fixtures, never evidence of native rendering.
        views=[]
        offsets=sorted({round(18*i/8) for i in range(9)} | {12})
        for yaw in (0,1024):
            folder=base/str(yaw)
            folder.mkdir()
            views.append(str(folder))
            frames={}
            for t in offsets:
                p=folder/f"attack-{t:03d}.png"
                Image.new("RGB",(4,4),(t,yaw//8,50)).save(p)
                frames[str(t)]=dict(role="attack",cycle=t,file=p.name,
                                    sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            write(f"{yaw}/study.json",dict(renderer="native_rev239_arena_view",width=4,height=4,
                  yaw=yaw,clips={"attack":[41,20]},frames=frames,
                  scene=["camera 1 2 0 1 1 250",f"npc 1 1 1 {yaw} seq=41@0",
                         "render "+",".join(map(str,offsets))+" frame"]))
        session([("review_motion_beats",dict(study=views[0],opposite=views[1],
                 role="attack",keep=[12],out_dir=str(base/"panels")))])
        model=str(base/"gauge.bin")
        session([("start_motion",dict(brief="A cautious creature hesitates before a hop.")),
                 ("build_cad_asset",dict(domain_id="boss_hd_static",boss_spec=surface,out_bin=model,scale_tiles="3x3",polygon_tier="balanced",creativity=6)),
                 ("fit_native_rig",dict(model_bin=model,plan_file=plan,spec_file=surface,out_dir=str(base/"hinges")))])
        rig = str(base/"hinges/rig.json")
        assert json.loads(Path(rig).read_bytes())["joints"]["tip"]["origin"]==[0,0,75]
        # A second independent gauge tests phase alignment in the isolated launcher.
        probe = json.loads(Path(rig).read_bytes())
        probe["joints"]["indicator"] = dict(parent="root", origin=[0,1,75])
        recipe = dict(role="attack", keep=[0,18], beats=[
            dict(window=[0,2,16,18], turn=dict(indicator=[0,12,0]),
                 drive=dict(joint="tip", axis="y", rest=0, full=-31,
                            lag=0, smooth=6, alignment="centered"))])
        session([("score_native_motion",dict(rig_file=write("probe.json",probe), score_file=sc,
                                             out_dir=str(base/"signal"), accent=recipe))])
        pulse = json.loads((base/"signal/receipt.json").read_bytes())["responses"][0]
        assert pulse["shift_cycles"] == 0 and pulse["response"]["draw"] == 8
        assert (base/"signal/source-score.json").read_bytes() == Path(sc).read_bytes()
        markers=[[[i,j,3] for j in range(6)] for i in range(14)]
        for frame in markers[4:8]:
            frame[1]=None
        manual=write("markers.json",dict(track=markers,window=[4,8],marker=1))
        session([("score_native_motion",dict(rig_file=rig,score_file=sc,out_dir=str(base/"poses"))),
                 ("recover_motion_marker",dict(input_file=manual,out_file=str(base/"restored.json")))])
        assert json.loads((base/"restored.json").read_bytes())["track"][6][1]==[6,1,3]
        # A new server sees only the saved inputs and manifest.
        contract=write("checks.json",[dict(kind="seam",probe="hinge",window=[0,36],tolerance=.02)])
        session([("compile_native_motion",dict(model_bin=model,rig_file=rig,poses_file=str(base/"poses/poses.json"),
                out_dir=str(base/"take"),base_id=7,first_group=100,model_id=1000111,first_sequence=50111)),
                ("audit_native_motion",dict(motion=str(base/"take/motion.json"),rig_file=rig,
                                            probes=dict(hinge=0),out_file=str(base/"check.json"))),
                ("check_motion_promises",dict(track_file=str(base/"check.json"),promise_file=contract,
                                              role="idle",stream="native",out_file=str(base/"result.json")))])
        assert (base/"take/weighted.bin").read_bytes()==(base/"hinges/rest.bin").read_bytes()
        assert json.loads((base/"check.json").read_bytes())["cuts"]["attack->idle"]["last"]==0
        print(hashlib.sha256((base/"take/sampled.json").read_bytes()).hexdigest())
    assert not base.exists()


if __name__=="__main__":
    replay()
