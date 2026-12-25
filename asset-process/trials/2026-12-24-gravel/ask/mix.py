"""our bodies in real places, real bodies in ours, and new real bosses in their own"""
import sys,json; sys.path.insert(0,'ask'); from reals import R; import ours; from osrskit import kinds; from pathlib import Path; from PIL import Image
S=ours.S; G=ours.G; B={n:str(S/t.name/'boss') if isinstance(b,str) else str(b) for n,(t,_,b,*_x) in ours.O.items()}
NEW={'kephri':(3551,5408,0,11719),'baba':(3808,5408,0,11778),'vardorvis':(1129,3419,0,12223),'yama':(1503,10075,0,14176),'bluemoon':(1440,9680,0,13013),'eclipse':(1488,9632,0,13012),'muspah':(2846,4255,0,12077),'nex':(2925,5203,0,11278)}
OB={'brock':'chronozon','ferryman':'penance','crossing':'dad','unshorn':'bouncer','toothwalker':'thermy','fish':'scorpia'}          # our body, their place
RP={'brock':4987,'crossing':5775,'unshorn':499,'leaven':911,'toothwalker':2054,'fish':3962}          # their body, our place
what=sys.argv[1]; n=sys.argv[2]
def out(a,f): w,h=a[0].size; c=Image.new('RGB',(w,2*h+4)); c.paste(a[0],(0,0)); c.paste(a[1],(0,h+4)); c.save(f'ask/pic/{f}.png'); print(f,'ok',flush=True)
if what=='new': out(kinds.fight(list(NEW[n])),n)
if what=='ob': out(kinds.fight(list(R[OB[n]][:3])+[B[n]]),'mixo-'+n)
if what=='rp':
    D=ours.make(n); e=json.load(open(D/'ensemble.json')); i=RP[n]; from osrskit.asset import game; q=game().npc(i); e['actors']=[dict(use=i,at=e['actors'][0]['at'],angle=0,clip=q['animations'][0])]; E=Path(str(D)+'-rp'); E.mkdir(exist_ok=True); json.dump(e,open(E/'ensemble.json','w')); out(kinds.fight(str(E)),'mixr-'+n)
