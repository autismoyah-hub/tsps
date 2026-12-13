"""Inventory, approach and geometry regressions for generated room actions."""

import json
import shutil
import subprocess
import unittest

from asset_forge.room_compose import _layout
from asset_forge.room_journey import journey, effects
from asset_forge.room_package import _interaction


def recipe():
    return dict(take=dict(id=700, name="Old sheet"), give=dict(id=701, name="New sheet"))


def workshop():
    names = ["sort", "press"]
    rule = dict(steps=names, repeat=True, exchange=recipe())
    pieces = {k: dict(size=[1,1], at=[[i,1,0]]) for i,k in enumerate(names)}
    services = {k: dict(placement=0, adjacent=True, verb="Use", stop=[i,0])
                for i,k in enumerate(names)}
    nav = dict(walkable_rects=[[0,0,1,1]], solid=names)
    return dict(journey=rule), services, pieces, nav


class Conversion(unittest.TestCase):
    def test_contract(self):
        row = journey(*workshop())["journey"]
        actions = ["sort", "press", "exit"]
        checked = effects(actions, row)
        self.assertEqual(checked["feedback_only"], ["exit"])
        self.assertEqual(checked["final_exchange"], recipe())
        self.assertFalse(checked["travel"] or checked["live_verified"])
        self.assertEqual(effects(actions, None)["feedback_only"], sorted(actions))
        self.assertEqual(effects(actions, None)["inventory"], "unchanged")
        self.assertIsNone(effects(actions, None)["final_exchange"])

    def test_malformed(self):
        broken = [None, {}, "reward", dict(recipe(), extra=2), dict(recipe(), take={})]
        for key, values in {"name":["", " null", "null", "a\nb", "<col>", 1, "x"*61],
                            "id":[True, 0, -1, 701, 65535, 3.5, "700"], "amount":[2]}.items():
            for value in values:
                item = recipe()
                item["take"][key] = value
                broken.append(item)
        for spec in broken:
            scene, *args = workshop()
            scene["journey"]["exchange"] = spec
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                journey(scene, *args)

    @unittest.skipUnless(shutil.which("node"), "Requires Node to run the emitted plugin")
    def test_real_callbacks(self):
        scene, services, pieces, nav = workshop()
        plan = journey(scene, services, pieces, nav)
        binding = dict(origin=[450,312], loc_start=50001, pieces=pieces, vacant_region=111,
                       actions={k:dict(verb="Use", message=k) for k in services}, **plan)
        _, body = _interaction(binding)
        script = body.decode() + """
const assert = require("node:assert/strict");
class Item {
  constructor(id, n=1, meta=null){Object.assign(this,{id,n,meta});}
  getId(){return this.id;}
  getAmount(){return this.n;}
  getMeta(){return this.meta;}
}
const defs = [{name:"Old sheet"}, {name:"New sheet"}];
const ItemDefinition = {forId(id){
  const r = defs[id-700];
  return {getId:()=>r.id??id, getName:()=>r.name, isStackable:()=>!!r.stack, isNoted:()=>!!r.note};
}};
const hooks = {};
module.exports.register({core:{Item, ItemDefinition}, onObjectClick(id,opt,f){hooks[id]=f;}});
const loc=(x,y)=>({getX:()=>x,getY:()=>y,getZ:()=>0});
const fresh = () => {
  const pack = Array.from({length:28},()=>new Item(600));
  const inv = {writes:0, sent:0, getItems:()=>pack,
    setItem(slot,item){this.writes++;pack[slot]=item;return this;},
    refreshItems(){this.sent++;if(this.fail)throw Error("delivery failed");}};
  return {pack,inv,getInventory:()=>inv,sendMessage(m){this.msg=m;},getPrivateArea:()=>null};
};
const [a,b,c] = [fresh(),fresh(),fresh()];
const visit=(p,i,ok,dx=0)=>{
  const id=50001+i;
  const object={getId:()=>id,getType:()=>10,getFace:()=>0,getLocation:()=>loc(450+i,313),
                getPrivateArea:()=>null};
  p.getLocation=()=>loc(450+i+dx,312);
  const before=JSON.stringify(p.pack);
  assert.equal(hooks[id]({player:p,object}),ok,p.msg);
  if (!ok || i===0) assert.equal(JSON.stringify(p.pack),before);
};
visit(a,0,false);
a.pack[0] = new Item(700,1,{signed:true});
a.pack[1] = new Item(700,2);
visit(a,0,false);
a.pack[2] = new Item(700);
visit(a,1,false);
visit(a,0,false,1);
visit(a,0,true);
visit(a,0,false);
visit(a,1,false,-1);
b.pack[2] = new Item(700);
visit(b,1,false);
visit(b,0,true);
a.pack[2] = new Item(600);
visit(a,1,false);
a.pack[27] = new Item(700);
for (const def of defs) {
  for(const patch of [{id:800},{name:"wrong"},{stack:true},{note:true}]) {
    const before={...def};
    Object.assign(def, patch);
    visit(a,1,false);
    for(const k in patch)delete def[k];
    Object.assign(def,before);
  }
}
assert.equal(a.inv.writes,0);
visit(b,1,true);
visit(a,1,true);
assert.deepEqual(a.pack.map(i=>i.id),[700,700,...Array(25).fill(600),701]);
assert.equal(b.pack[2].id,701);
assert.equal(a.inv.writes,1);
assert.equal(a.inv.sent,1);
a.pack[3]=new Item(700);
visit(a,1,false);
visit(a,0,true);
visit(a,1,true);
assert.equal(a.pack[3].id,701);
assert.equal(a.inv.sent,2);
// An exception while sending the update cannot reopen a spent collection.
c.pack[4]=new Item(700);
c.pack[6]=new Item(700);
visit(c,0,true);
c.inv.fail=true;
assert.throws(()=>visit(c,1,true),/delivery failed/);
visit(c,1,false);
assert.equal(c.inv.writes,1);
assert.equal(c.pack[6].id,700);
"""
        subprocess.run(["node", "-"], input=script, text=True, check=True, timeout=15)


def threshold(stop):
    return dict(ground=[[-3,-3,3,3]], modules=dict(desk=dict(solid=True,size=[2,1],parts=[])),
                groups=dict(counter=[dict(piece="desk",at=[0,0,1])]),
                palette=dict(ink=[],oak=[],ash=[]), actions=dict(desk=dict(walk="approach")),
                walks=dict(approach=dict(to=stop,touch=["desk",0])),
                mats=dict(desk=dict(bed=3,cloth="oak",trim="ink",mark="ash")))


class Threshold(unittest.TestCase):
    def test_all_approaches(self):
        for turn, stop in enumerate(([0,-1],[-1,1],[0,2],[1,0])):
            scene = threshold(stop)
            frozen = json.dumps(scene)
            _, solid, groups, parts = _layout(scene)
            self.assertEqual(json.dumps(scene),frozen)
            self.assertEqual(solid, ["desk"])
            self.assertEqual(parts[-1]["at"], [[*stop,turn]])
            self.assertEqual(groups["mat_desk",0],"counter")
            mat=parts[-1]["parts"][0]
            self.assertEqual(max(y for x,y,z in mat["points"]),64)
            self.assertEqual(len(mat["paint"]),len(mat["facets"]))
            area=0
            for a,b,c in mat["facets"]:
                (x,y,_),(u,v,_),(s,t,_) = [mat["points"][i] for i in (a,b,c)]
                cross = (u-x)*(t-y)-(v-y)*(s-x)
                self.assertGreater(cross,0)
                area += cross
            self.assertGreater(area,0)

    def test_refuse_unbound_or_hidden_marks(self):
        for stop in ([-1,-1],[0,0],[0,1],[1,2],[2,0]):
            with self.assertRaises(ValueError):
                _layout(threshold(stop))
        for patch in (dict(width=87), dict(point=25), dict(bed=17), dict(mark="unbound")):
            scene = threshold([0,-1])
            scene["mats"]["desk"].update(patch)
            with self.assertRaises(ValueError):
                _layout(scene)
        scene = threshold([0,-1])
        scene["groups"]["counter"].append(dict(piece="desk",at=[-1,-1,0]))
        with self.assertRaises(ValueError):
            _layout(scene)
