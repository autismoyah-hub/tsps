import json,sys; from osrskit import fightfilm as F
f,room,at=F.load('export'); r=F.record(f,sys.argv[1]); R=r['rows']
for q in R:
    if q['do'] in ('box','over','attack','form','hit','end') or q['do']=='anim' and q['who']!='p': print(q['c'],{k:v for k,v in q.items() if k!='c'})
