"""Public fixtures use only an original story, solid swatch and a fake packet sink."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from PIL import Image

from asset_forge.interface_ledger import project, project_visit
from asset_forge.interface_pack import compile_interface
from asset_forge.interface_revision import revise_interface


class LedgerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="test ui ")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "spec.json"
        self.pack = self.root / "pack"
        guide = Path(__file__).resolve().parents[1] / "playbooks/ui_interface.md"
        blocks = guide.read_text("utf8").split("```json")
        self.spec = json.loads(blocks[1].split("```")[0])
        for state in self.spec["story"].values():
            state.pop("save", None)
        self.spec["nodes"].append(dict(kind="text", key="level", box=[38, 10, 70, 24], text="-"))
        self.ledger = self.spec["ledger"] = json.loads(blocks[-1].split("```")[0])
        Image.new("RGB", (24, 24), "#695033").save(self.root / "concept.png")

    def build(self):
        self.source.write_text(json.dumps(self.spec))
        compile_interface(self.source, self.pack)
        self.host = self.pack / "plugins/interface"
        self.raw = (self.host / "beacon.widgets.json").read_bytes()
        return json.loads(self.raw)

    def test_limits_and_typed_guards(self):
        d = self.build()
        project(d, "dark", {"oil": 0, "ready": True})
        self.assertEqual(d["controls"]["toggle"]["dark"]["show"], [])
        self.assertTrue(d["controls"]["close"]["dark"]["action"])
        self.assertEqual(d["nodes"][d["components"]["level"]]["text"], "Oil 0")
        for snap in [{"oil": True, "ready": True}, {"oil": 1000, "ready": True},
                     {"oil": 1, "ready": 1}, {"oil": 1}]:
            with self.assertRaises(ValueError):
                project(json.loads(self.raw), "dark", snap)

    def test_reserve_guard(self):
        self.ledger["rules"]["toggle"]["when"].append([["oil", "-", 1], ">=", 2])
        self.build()
        for oil in (0,1,2,3,999):
            view = json.loads(self.raw)
            project(view, "dark", dict(oil=oil, ready=True))
            self.assertEqual("action" in view["controls"]["toggle"]["dark"], oil >= 3)

    def test_guard_types(self):
        self.ledger["rules"]["toggle"]["when"] = [["ready", "==", 1]]
        with self.assertRaises(ValueError):
            self.build()

    def test_no_exit_guard(self):
        self.ledger["rules"]["close"] = {"when": [], "set": {}}
        with self.assertRaises(ValueError):
            self.build()

    def test_fail_mixed_save(self):
        self.spec["story"]["lit"]["save"] = True
        with self.assertRaises(ValueError):
            self.build()

    def test_no_markup(self):
        self.ledger["labels"]["level"] = "<col=ff0000>{oil}"
        with self.assertRaises(ValueError):
            self.build()

    def test_invalid_arithmetic(self):
        self.ledger["rules"]["toggle"]["set"]["oil"] = ["ready", "-", 1]
        with self.assertRaises(ValueError):
            self.build()

    def test_project_rejects_replayed_visit(self):
        d = self.build()
        ids = [[(d["group"] << 16) | d["components"][v["dark"]["action"]], k]
               for k, v in d["controls"].items() if "action" in v["dark"]]
        seen = set()
        snap = dict(actions=ids, values=dict(oil=4, ready=True))
        project_visit(d, "dark", snap, seen)
        with self.assertRaises(ValueError):
            project_visit(json.loads(self.raw), "dark", snap, seen)
        snap["values"]["ready"] = False
        with self.assertRaises(ValueError):
            project_visit(json.loads(self.raw), "dark", snap, set())

    def test_reserve_operation(self):
        from asset_forge.interface_revision import _reserve
        cfg = self.ledger
        cfg["fields"]["held"] = dict(cfg["fields"]["oil"])
        cfg["fields"]["amount"] = dict(cfg["fields"]["oil"], scope="draft", min=1)
        cfg["rules"].update(
            more=dict(when=[], set={"amount": ["amount", "+", 1]}),
            check=dict(when=[], set={}),
            move=dict(when=[], set={"oil": ["oil", "-", "amount"], "held": ["held", "+", "amount"]}))
        edit = dict(source="oil", destination="held", amount="amount", increase="more",
                    review="check", commit="move", value=2)
        changes = _reserve(self.spec, edit)
        self.assertEqual(changes[0]["value"]["when"][0], [["oil", "-", "amount"], ">", 2])
        self.assertEqual(changes[2]["value"]["when"][1], [["held", "+", "amount"], "<=", 999])
        with self.assertRaises(ValueError):
            _reserve(self.spec, dict(edit, value=True))
        cfg["rules"]["move"]["set"]["held"] = 0
        with self.assertRaises(ValueError):
            _reserve(self.spec, edit)

    def test_edit_roundtrip(self):
        self.build()
        f = self.root / "change.json"
        edit = dict(kind="labels", key="level", before="Oil {oil}", value="Left {oil}")
        f.write_text(json.dumps(dict(edits=[edit])))
        change = revise_interface(self.source, f, self.root / "change")
        with self.assertRaises(ValueError):
            revise_interface(change["spec_file"], f, self.root / "stale")
        undo = revise_interface(change["spec_file"], change["undo"], self.root / "undo")
        self.assertEqual((Path(undo["spec_file"]).parent / "pack/plugins/interface/beacon.widgets.json").read_bytes(), self.raw)

    @unittest.skipUnless(shutil.which("node"), "Node required for registered callback test")
    def test_registered_host(self):
        self.ledger["rules"]["toggle"]["when"].append([["oil", "-", 1], ">=", 2])
        self.build()
        (self.host / "widgetGroup.js").write_text("exports.createWidgetGroup=()=>({widgets:{},add(){}})")
        script = r"""
const assert=require("node:assert/strict"), host=require("./beacon.plugin.js");
const d=require("./beacon.widgets.json");
let open, click, group=-1;
const showing=new Set(), labels=new Map();
const player={getInterfaceId:()=>group,setInterfaceId:g=>group=g,getPacketSender:()=>({
 sendSubInterface(){},closeInterface(){group=-1},sendString:(v,k)=>labels.set(k,v),
 sendInterfaceDisplayState:(k,h)=>h?showing.delete(k):showing.add(k)})};
host.register({registerCustomInterface(){},registerCommand(_,f){open=f},
 onInterfaceActionButton(_,f){click=f},core:{PlayerRights:{}}});
const fire=buttonId=>click({player,buttonId});
const action=()=>[...showing].find(id=>d.nodes[id&65535].actions&&d.nodes[id&65535].text==="Light");
open({player});
const first=action(), before=host.snapshot(player);
assert(first);
assert(!host.replace(player,before.version,{oil:true,ready:true}));
assert(host.replace(player,before.version,{oil:6,ready:false}));
assert(!host.replace(player,before.version,before.values));
assert(!action());
fire(first);
assert.equal(host.snapshot(player).values.oil,6);
assert(host.replace(player,host.snapshot(player).version,{oil:6,ready:true}));
const second=action();
assert(second&&first!==second);
fire(first);
assert.equal(host.snapshot(player).values.oil,6);
fire(second); fire(second);
assert.equal(host.snapshot(player).values.oil,5);
open({player});
fire(second);
assert.equal(host.snapshot(player).values.oil,5);
assert(host.replace(player,host.snapshot(player).version,{oil:2,ready:true}));
assert(!action());
"""
        subprocess.run(["node", "-e", script], cwd=self.host, check=True, timeout=10)


    def test_scope_is_explicit(self):
        for bad in (1, "true", {}, None):
            self.ledger["shared"] = bad
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "boolean"):
                self.build()

    @unittest.skipUnless(shutil.which("node"), "Node required for registered callbacks")
    def test_shared_resource_keeps_private_drafts_and_invalidates_old_offers(self):
        self.ledger["shared"] = True
        self.ledger["fields"]["choice"] = dict(scope="draft", type="bool", initial=False)
        self.ledger["labels"]["level"] = "{oil} {choice}"
        self.ledger["rules"]["select"] = dict(when=[], set={"choice": True})
        self.spec["nodes"].append(dict(key="select", kind="control", box=[10, 10, 24, 24],
                                       faces={"dark": dict(text="A", op="Pick"), "lit": None}))
        self.spec["story"]["dark"]["on"]["select"] = "dark"
        self.build()
        (self.host / "widgetGroup.js").write_text("exports.createWidgetGroup=()=>({widgets:{},add(){}})")
        script = r"""
const assert=require("node:assert/strict"), host=require("./beacon.plugin.js");
const d=require("./beacon.widgets.json");
let open, click;
host.register({registerCustomInterface(){},registerCommand(_,fn){open=fn},
 onInterfaceActionButton(_,fn){click=fn},core:{PlayerRights:{}}});
function viewer(){
  let group=-1;
  const visible=new Set();
  const p={getInterfaceId:()=>group,setInterfaceId:g=>group=g,getPacketSender:()=>({
    sendSubInterface(){},closeInterface(){group=-1},sendString:v=>p.label=v,
    sendInterfaceDisplayState:(k,h)=>h?visible.delete(k):visible.add(k)})};
  p.id=text=>[...visible].find(k=>d.nodes[k&65535].actions&&d.nodes[k&65535].text===text);
  p.hit=id=>{assert(Number.isInteger(id));click({player:p,buttonId:id})};
  open({player:p});
  return p;
}
const a=viewer(), b=viewer(), gone=viewer(), failing=viewer();
gone.hit(gone.id("X"));
a.hit(a.id("A"));
assert.equal(a.label,"8 true");
assert.equal(b.label,"8 false");
assert.equal(host.snapshot(b).version,0);
const stale=b.id("Light");
assert(stale);
assert(host.replace(a,0,{oil:0,ready:true}));
assert.equal(a.label,"0 false");
assert(!b.id("Light"));
assert(!host.replace(b,0,{oil:20,ready:true}));
assert(host.replace(b,1,{oil:2,ready:true}));
const first=a.id("Light"), second=b.id("Light");
assert.notEqual(second,stale);
b.hit(stale);
assert.equal(host.snapshot(b).values.oil,2);
failing.getPacketSender=()=>{throw Error("gone")};
a.hit(first);
assert.equal(b.label,"1 false");
b.hit(second);
assert.equal(host.snapshot(a).version,3);
assert.equal(host.snapshot(b).values.oil,1);
assert.deepEqual(host.snapshot(viewer()),host.snapshot(a));
assert.equal(gone.label,"8 false");
assert.equal(gone.getInterfaceId(),-1);
"""
        result = subprocess.run(["node", "-e", script], cwd=self.host, check=True, timeout=10,
                                capture_output=True, text=True)
        self.assertEqual(result.stderr.strip(), "FORGE_UI_REFRESH_FAILED 30891")

    def configure_scarcity(self):
        self.ledger.update(tickets=1, shared=True,
                           scarcity=dict(reviews={"lit": "toggle"}, spent="No passes", blocked="On hold"),
                           balances={"supply": [{"oil": 1, "used": 1}, "==", 8]})
        self.ledger["fields"]["used"] = dict(type="int", scope="resource", min=0, max=8, initial=0)
        self.ledger["rules"]["toggle"]["set"]["used"] = ["used", "+", 1]
        self.spec["nodes"][2]["faces"]["dark"] = None
        self.spec["nodes"].extend([
            dict(kind="control", key=k, box=box, faces={"*": None, mode: dict(text=k, op=k)})
            for k, mode, box in (("pick", "dark", [5, 7, 30, 26]), ("back", "lit", [85, 8, 35, 24]))
        ])
        self.spec["story"]["dark"]["on"] = dict(pick="lit", close="@close")
        self.spec["story"]["lit"]["on"]["back"] = "dark"

    def test_balances_initial_and_types(self):
        self.configure_scarcity()
        for name, rule in (("supply", [{"oil": 1}, "==", 7]),
                           ("ready", [{"ready": 1}, "==", 1]),
                           ("fake", [{"oil": True}, ">=", 1])):
            self.ledger["balances"] = {name: rule}
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.build()

    def test_no_automatic_review(self):
        self.configure_scarcity()
        self.ledger["changed"] = "lit"
        with self.assertRaisesRegex(ValueError, "explicit review"):
            self.build()

    def test_bad_back_and_bad_width(self):
        self.configure_scarcity()
        self.ledger["rules"]["back"] = dict(when=[["oil", ">", 0]], set={})
        with self.assertRaisesRegex(ValueError, "free back"):
            self.build()
        del self.ledger["rules"]["back"]
        (self.root / "metrics").write_bytes(bytes([4])*257)
        self.spec["font_metrics"] = {"496": "metrics"}
        with self.assertRaisesRegex(ValueError, "pick/spent"):
            self.build()

    def test_spent_preview_and_forged_counts(self):
        self.configure_scarcity()
        data = self.build()
        label = next(iter(data["tickets"]))
        values = dict(oil=8, ready=True, used=0)
        for bad in ({}, {label: -1}, {label: True}, {label: 2}):
            with self.assertRaises(ValueError):
                project(json.loads(self.raw), "dark", dict(values=values, remaining=bad))
        with self.assertRaisesRegex(ValueError, "supply"):
            project(json.loads(self.raw), "dark", dict(values, used=1))
        project(data, "dark", dict(values=values, remaining={label: 0}))
        face = data["controls"]["pick"]["dark"]
        self.assertNotIn("action", face)
        self.assertEqual(data["nodes"][data["components"][face["show"][0]]]["text"], "No passes")

    @unittest.skipUnless(shutil.which("node"), "Node required for registered callbacks")
    def test_last_review_and_commit_validation(self):
        self.configure_scarcity()
        self.build()
        (self.host / "widgetGroup.js").write_text("exports.createWidgetGroup=()=>({widgets:{},add(){}})")
        script = r"""
const assert=require("node:assert/strict"), h=require("./beacon.plugin.js");
const d=require("./beacon.widgets.json");
let open, click;
h.register({registerCustomInterface(){},registerCommand(_,f){open=f},
 onInterfaceActionButton(_,f){click=f},core:{PlayerRights:{}}});
function viewer(){
 let group=-1;
 const p={getInterfaceId:()=>group,setInterfaceId:g=>group=g,getPacketSender:()=>({
  sendSubInterface(){},closeInterface(){group=-1},sendString(){},sendInterfaceDisplayState(){}})};
 p.id=k=>h.visit(p).actions.find(([,a])=>a===k)?.[0];
 p.hit=id=>{assert(Number.isInteger(id));click({player:p,buttonId:id})};
 open({player:p});return p;
}
const a=viewer(), b=viewer();
a.hit(a.id("pick"));b.hit(b.id("pick"));
const stale=a.id("toggle"),last=b.id("toggle");
a.hit(a.id("back"));assert(!a.id("pick"));open({player:a});assert(!a.id("pick"));
assert(!h.replace(b,0,{oil:1,ready:true,used:0}));
assert.match(h.diagnose(b,0,{oil:1,ready:true,used:0}),/supply/);
const effects=d.ledger.rules.toggle.set;
effects.used=0; b.hit(last);assert.equal(h.snapshot(a).version,0);
effects.used=["used","+",1];b.hit(last);a.hit(stale);b.hit(last);
assert.deepEqual(h.snapshot(a),{version:1,values:{oil:7,used:1,ready:true}});
assert(!a.id("pick"));assert(!b.id("pick"));
"""
        subprocess.run(["node", "-e", script], cwd=self.host, check=True, timeout=10)

    def direct_return(self):
        self.configure_scarcity()
        self.spec["width"] = 244
        self.spec["nodes"].extend([
            dict(kind="control", key="prompt", box=[156, 8, 86, 24],
                 faces={"*": None, "lit": {"text": "Use oil?"}}),
            dict(kind="control", key="refill", box=[156, 44, 86, 32],
                 faces={"*": None, "dark": dict(text="Refill", op="Oil")}),
        ])
        self.ledger["rules"]["refill"] = dict(when=[["used", ">", 0]],
            set={"used": ["used", "-", 1], "oil": ["oil", "+", 1]})
        self.spec["story"]["dark"]["on"]["refill"] = "dark"
        return {"refill": dict(like="lit", mode="returning", entry="Review",
                               commit="Refill", op="Refill", labels={"prompt": "Refill?"})}

    def test_confirmation_edit_and_undo(self):
        from hashlib import sha256
        plan = self.direct_return()
        self.source.write_text(json.dumps(self.spec))
        old = compile_interface(self.source, self.pack)
        self.assertEqual(old["automatic_writes"], {"dark": ["refill"]})
        request, out = self.root / "edit.json", self.root / "edited"
        step = dict(kind="confirm", before=None, value=plan)
        change = dict(edits=[step])
        request.write_text(json.dumps(change))
        with self.assertRaisesRegex(ValueError, "sha256"):
            revise_interface(self.source, request, out)
        change["sha256"] = sha256(self.source.read_bytes()).hexdigest()
        for prior, replacement in [({}, plan), (None, None), (None, {})]:
            step.update(before=prior, value=replacement)
            request.write_text(json.dumps(change))
            with self.assertRaises(ValueError):
                revise_interface(self.source, request, out)
            self.assertFalse(out.exists())
        step.update(value=plan)
        request.write_text(json.dumps(change))
        report = revise_interface(self.source, request, out)
        self.assertEqual(report["automatic_writes"], {})
        self.assertEqual(report["confirmations"]["refill"]["writer"], "returning_ok")
        restored = self.root / "restored"
        undo = revise_interface(out/"spec.json", out/"undo.json", restored)
        self.assertEqual(undo["automatic_writes"], old["automatic_writes"])

        def payload(path):
            return {p.relative_to(path): p.read_bytes() for p in path.rglob("*")
                    if p.is_file() and p.name != "interface.json"}
        self.assertEqual(payload(self.pack), payload(restored/"pack"))

    def test_confirmation_rejects_ambiguous_edits(self):
        plan = self.direct_return()
        self.ledger["confirm"] = plan
        prototype = json.dumps(self.spec)
        for attempt in [
            lambda: self.ledger.update(scarcity=None),
            lambda: self.ledger["confirm"]["refill"].update(mode="dark"),
            lambda: self.ledger["confirm"]["refill"].update(like="dark"),
            lambda: self.ledger["confirm"]["refill"].update(labels={"back": "Refill?"}),
            lambda: self.ledger["confirm"]["refill"].update(labels={"prompt": None}),
            lambda: self.spec["nodes"][-1].update(box=[14, 44, 96, 32]),
            lambda: self.spec["nodes"][-1]["faces"].update(dark=None),
            lambda: self.spec["nodes"][-1]["faces"].update(returning=None),
            lambda: self.spec["story"]["lit"].update(after=[200, "dark"]),
            lambda: self.spec["story"]["dark"]["on"].update(refill="lit"),
            lambda: self.ledger["rules"]["refill"].update(set={}),
            lambda: self.ledger["rules"].update(returning_ok={"when": [], "set": {}}),
        ]:
            self.spec = json.loads(prototype)
            self.ledger = self.spec["ledger"]
            attempt()
            with self.subTest(line=attempt.__code__.co_firstlineno), self.assertRaises(ValueError):
                self.build()
            self.assertFalse(self.pack.exists())

    def test_automatic_writes_follow_timers(self):
        self.direct_return()
        self.spec["story"] = {"start": dict(on={"close": "@close"}, after=[500, "dark"]),
                              **self.spec["story"]}
        self.spec["nodes"][0]["faces"]["start"] = None
        self.spec["nodes"][2]["faces"]["start"] = None
        self.ledger["changed"] = "start"
        self.source.write_text(json.dumps(self.spec))
        report = compile_interface(self.source, self.pack)
        self.assertEqual(report["automatic_writes"], {"dark": ["refill"]})

    def test_confirmation_keeps_original_guard_and_prompt(self):
        plan = self.direct_return()
        self.ledger["confirm"] = plan
        data = self.build()
        self.assertEqual(data["ledger"]["rules"]["returning_ok"]["set"],
                         self.ledger["rules"]["refill"]["set"])
        self.assertEqual(data["ledger"]["rules"]["refill"]["set"], {})
        for mode, text in [("lit", "Use oil?"), ("returning", "Refill?")]:
            label, = data["controls"]["prompt"][mode]["show"]
            self.assertEqual(data["nodes"][data["components"][label]]["text"], text)
        project(data, "dark", None)
        self.assertEqual(data["controls"]["refill"]["dark"], {"show": []})

    @unittest.skipUnless(shutil.which("node"), "Node required for registered callbacks")
    def test_peer_refresh_does_not_exhaust_idle_player(self):
        plan = self.direct_return()
        self.ledger["confirm"] = plan
        self.build()
        (self.host / "widgetGroup.js").write_text("exports.createWidgetGroup=()=>({widgets:{},add(){}})")
        script = r"""
const assert=require("node:assert/strict"), h=require("./beacon.plugin.js");
let open, click;
h.register({registerCustomInterface(){},registerCommand(_,f){open=f},
 onInterfaceActionButton(_,f){click=f},core:{PlayerRights:{}}});
function viewer(){
 let group=-1;
 const p={getInterfaceId:()=>group,setInterfaceId:g=>group=g,getPacketSender:()=>( {
  sendSubInterface(){},closeInterface(){group=-1},sendString(){},sendInterfaceDisplayState(){}})};
 p.id=k=>h.visit(p).actions.find(([,a])=>a===k)?.[0];
 p.hit=id=>{assert(Number.isInteger(id));click({player:p,buttonId:id})};
 open({player:p});return p;
}
const a=viewer(),b=viewer(),fresh=h.visit(a).remaining;
assert(!a.id("refill"));
for(let i=0;i<25;i++){
 const used=1+i%2;
 assert(h.replace(b,i,{oil:8-used,used,ready:true}));
 open({player:a});
 assert.deepEqual(h.visit(a).remaining,fresh);
}
a.hit(a.id("refill"));const stale=a.id("returning_ok");
assert.equal(h.snapshot(b).version,25);
assert(h.replace(b,25,{oil:6,used:2,ready:true}));
a.hit(stale);assert(!a.id("refill"));assert(a.id("pick"));
b.hit(b.id("refill"));const last=b.id("returning_ok");
b.hit(last);b.hit(last);
assert.deepEqual(h.snapshot(a),{version:27,values:{oil:7,used:1,ready:true}});
assert(!b.id("refill"));assert(b.id("pick"));
"""
        subprocess.run(["node", "-e", script], cwd=self.host, check=True, timeout=10)
