"""every answer of the evening in one table -> judges.csv"""
import csv,json,re,glob,os; from pathlib import Path
SP=Path(os.environ['SP']); K={}
for c,k in json.load(open('ask/keys.json')).items(): K['u',c]=(k['kind'],' | '.join(k['places']))
for u in ('u3','u4'):
    for c,b in json.load(open(SP/f'{u}-key/believed.json')).items(): K[u,c]=('six, final' if u=='u3' else 'six, a real troll in his place',' | '.join('Gravel' if p=='ours: lair' else p.replace('instead: ','').replace(' in lair',' in his place') for p in b['places']))
for c,k in json.load(open('ask/told.json')).items(): K['u5',c]=('rather' if k['kind']=='rather' else 'remembered',' | '.join('Gravel' if p=='our-gravel' else p for p in k['places']))
for u,r in (('u2','u2'),('u6','u7'),('u8','u7')):
    for b in csv.DictReader(open(SP/f'{u}-key/book.csv',encoding='utf8')): K[r,b['code']]=('line-up, '+b['asked']+(', a real troll in his place' if 'kr' in Path(b['sheet']).name or 'kwr' in Path(b['sheet']).name else ''),f"{Path(b['sheet']).stem}: his place {b['ours']}")
R=[]
for t in glob.glob('C:/Users/USER/.claude/projects/D--work-Shared-Modeling/79c6c730-7cc3-4f56-9aad-e1f1cef5fa3c/subagents/**/agent-*.jsonl',recursive=True):
    raw=open(t,encoding='utf8').read(); m=next((q for q in re.finditer(r'scratchpad/(u\d?)/([a-z]{5})\.(?:png|txt)',raw[:6000]) if (q[1],q[2]) in K),None)
    if not m: continue
    L=[json.loads(l) for l in raw.splitlines() if l.strip()]; txt=[b['text'] for l in L if l.get('type')=='assistant' for b in l['message']['content'] if b.get('type')=='text']
    if txt: R.append([next(l['timestamp'] for l in L if l.get('timestamp')),K[m[1],m[2]][0],m[2],next(l['message'].get('model','') for l in L if l.get('type')=='assistant'),K[m[1],m[2]][1],' / '.join(x.strip() for x in txt[-1].splitlines() if x.strip())])
R.sort(); w=csv.writer(open('judges.csv','w',newline='',encoding='utf8')); w.writerow('time question sheet model who_stood_where answer'.split()); w.writerows(R); import collections; print(len(R),collections.Counter(r[1] for r in R))
