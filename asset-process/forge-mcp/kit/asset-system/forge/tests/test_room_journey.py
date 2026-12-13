"""Synthetic room regressions. Node exercises the actual emitted plugin when available."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from asset_forge.room_compose import _layout
from asset_forge.room_finish import _intervals
from asset_forge.room_journey import journey
from asset_forge.room_package import _interaction


def pavement():
    rows = [dict(name=n,width=64,count=5,tones=[n],rim=n) for n in ("edge","inside")]
    return dict(solid=False, size=[3,1], courses=dict(along="x",bed=1,rise=1,inset=8,rows=rows))


class Border(unittest.TestCase):
    def test_all_intervals(self):
        for length in range(1,9):
            for count in (length,length+1,32):
                for mask in range(1<<length):
                    tiles = {i for i in range(length) if mask & (1<<i)}
                    cuts, indices = _intervals(length,count,tiles)
                    self.assertEqual(len(cuts),count+1)
                    self.assertEqual(cuts,sorted(set(cuts)))
                    self.assertEqual({x for i in indices for x in range(cuts[i],cuts[i+1])},
                                     {128*i+x for i in tiles for x in range(128)})

    def test_narrow_rotation_and_cap(self):
        for along in "xy":
            for r in range(4):
                for reverse in (False,True):
                    left,right = pavement(),pavement()
                    if along == "y":
                        for m in (left,right):
                            m["size"]=[1,3]
                            m["courses"]["along"]="y"
                    left["join"]=dict(edge="edge",like="inside",to="path",fit="exact")
                    if reverse:
                        left["courses"]["rows"].reverse()
                    # Independent world-space adjacency, with two blocked ends.
                    horizontal = (along=="x") != bool(r%2)
                    sign = (1 if reverse else -1) * (1 if r in ((0,1) if along=="x" else (0,3)) else -1)
                    u,v = (0,sign) if horizontal else (sign,0)
                    a,b = (1,0) if horizontal else (0,1)
                    scene=dict(ground=[[-4,-4,4,4]],voids=[[u,v,u,v]],
                               modules=dict(land=left,path=right,post=dict(solid=True,parts=[])),
                               groups=dict(area=[dict(piece="land",at=[0,0,r]),dict(piece="path",at=[u,v,r]),
                                   dict(piece="post",at=[2*a,2*b,0])]), walks={})
                    records=[]
                    *_,pieces=_layout(scene,records)
                    self.assertEqual(records[0]["tiles"],[(u+a,v+b)])
                    intervals=records[0]["local_spans"]
                    self.assertEqual([intervals[0][0],intervals[-1][1]],[128,256])
                    edges=[p for p in pieces[0]["parts"] if p["name"].startswith("edge")]
                    for p in edges:
                        points=p["points"]
                        axis=int(along=="y")
                        start,end=points[0][axis]+192,points[2][axis]+192
                        self.assertEqual(p["paint"][0]=="inside",128<=start<end<=256)
                        self.assertEqual(len(p["paint"]),len(p["facets"]))

    def test_short_end_bevel(self):
        a,b=_intervals(3,4,{1})
        self.assertEqual((a,b),([0,128,192,256,384],(1,2)))


class Sequence(unittest.TestCase):
    def setUp(self):
        self.names = ["first","middle","last"]
        self.services = {n:dict(placement=0,adjacent=True,verb="Read",stop=[x,0])
                         for x,n in enumerate(self.names)}
        self.pieces = {n:dict(size=[1,1],at=[[x,1,1]]) for x,n in enumerate(self.names)}
        self.nav = dict(walkable_rects=[[0,0,2,1]],solid=self.names)

    def plan(self, **kw):
        return journey(dict(journey=dict(steps=self.names,repeat=False) | kw),
                       self.services,self.pieces,self.nav)

    def test_invalid(self):
        for bad in (dict(steps=[]),dict(steps=["last"]),dict(steps=["last","last"]),
                    dict(steps=["middle",0]),dict(repeat=1),dict(steps=["first","missing"])):
            with self.assertRaises(ValueError):
                self.plan(**bad)
        self.nav["walkable_rects"]=[[0,0,0,0],[1,0,1,0],[2,0,2,0]]
        self.plan()
        self.pieces["last"]["at"]=[[4,1,0]]
        self.services["last"]["stop"]=[4,0]
        self.nav["walkable_rects"].append([4,0,4,0])
        with self.assertRaisesRegex(ValueError,"Join"):
            self.plan()
        self.services["last"]["stop"]=[0,0]
        with self.assertRaisesRegex(ValueError,"cardinal"):
            self.plan()

    @unittest.skipUnless(shutil.which("node"),"Requires Node")
    def test_server(self):
        self.pieces["plain"]={}
        binding=dict(origin=[0,0],loc_start=50,pieces=self.pieces,vacant_region=1,
                     actions={k:dict(message="read "+k,verb="Read") for k in self.pieces})
        for repeat in (False,True):
            _,body=_interaction(dict(binding,**self.plan(repeat=repeat)))
            script=body.decode()+"""
const assert = require('node:assert/strict');
const hooks = {};
module.exports.register({onObjectClick(id,opt,cb){assert.equal(opt,1);hooks[id]=cb;}});
const loc=(x,y,z=0)=>({getX:()=>x,getY:()=>y,getZ:()=>z});
const entity={getPrivateArea:()=>null};
const make=()=>({...entity,sendMessage(m){this.msg=m;}});
const a=make(), b=make();
function test(player,i,ok,hint,x=i,y=0,z=0,patch={}){
  player.getLocation=()=>loc(x,y,z);
  player.msg=null;
  const object={...entity,getFace:()=>1,getType:()=>10,getId:()=>50+i,getLocation:()=>loc(i,1),...patch};
  assert.equal(hooks[50+i]({player,object}),ok);
  assert.ok(player.msg.includes(hint),player.msg);
}
test(a,2,false,"Out of order");
test(a,0,false,"side",1,1);
test(a,0,false,"level",0,0,1);
for (const patch of [{getFace:()=>2},{getId:()=>51},{getType:()=>0},{getPrivateArea:()=>({})},
                     {getLocation:()=>loc(1,1)},{getLocation:()=>loc(0,1,1)}])
  test(a,0,false,"Wrong",0,0,0,patch);
test(a,0,true,"[1/3]");
test(a,0,false,"Already checked");
test(b,1,false,"Out of order");
test(a,2,false,"middle");
test(a,3,true,"read plain");
test(a,1,true,"[2/3]");
test(b,0,true,"[1/3]");
test(a,2,true,"[3/3]");
test(a,2,false,"Already finished");
test(a,0,plan.repeat,plan.repeat?"[1/3]":"Already finished");
test(b,1,true,"[2/3]");
"""
            subprocess.run(["node","-"],input=script,text=True,check=True,timeout=20)
