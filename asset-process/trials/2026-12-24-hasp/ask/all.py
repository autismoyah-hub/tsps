"""every answer of the evening in one table -> judges.csv"""
import csv,json,re,glob,os,collections; from pathlib import Path
SP=Path(os.environ['SP']); K={}; H='Hasp'
STEP={'s1':'burier, plain','s2':'burier, a little strange','s3':'burier, strange','d1':'door-holder, plain','d2':'door-holder, a little strange','d3':'door-holder, strange','hasp':'door-holder, first blockout','low1':'Hasp, second form'}
for c,k in json.load(open('ask/keys.json')).items(): K['v',c]=({'low':'believed, second form upright','low2':'believed, second form spread over the doors'}.get(k['kind'],'believed, blockouts: '+k['kind']),' | '.join(STEP.get(p,p) for p in k['places']))
WHAT={'v3':'believed, one hand on the door','v4':'believed, one hand on the door','v5':'believed, stretched out from the doors','v6':'believed, head larger','v7':'believed, final body','v9':'believed, grey 1: a foot on each leaf','v11':'believed, grey 2: pale feet','v12':'believed, grey 3: aslant, lit as he lies'}
for u,w in WHAT.items():
    for c,b in json.load(open(SP/f'{u}-key/believed.json')).items(): K[u,c]=(w,' | '.join(H if p.startswith('ours') else p for p in b['places']))
for c,k in json.load(open('ask/told.json')).items(): K['v8',c]=('rather' if k['kind']=='rather' else 'remembered',' | '.join(H if p.startswith('hasp') else p for p in k['places']))
for f,w in (('mock','does it mock anybody: eyes in a slit'),('mock2','does it mock anybody: as he now is')):
    for c,_ in json.load(open(f'ask/{f}.json')): K['v10',c]=(w,'Hasp, all forms and the pet')
R=[]; lost=collections.Counter()
for t in glob.glob('C:/Users/USER/.claude/projects/D--work-Shared-Modeling/79c6c730-7cc3-4f56-9aad-e1f1cef5fa3c/subagents/**/agent-*.jsonl',recursive=True):
    raw=open(t,encoding='utf8').read(); m=re.search(r'scratchpad/(v\d*\w*)/([a-z]{5})\.png',raw[:6000])
    if not m: continue
    if (m[1],m[2]) not in K: lost[m[1],m[2]]+=1; continue
    L=[json.loads(l) for l in raw.splitlines() if l.strip()]; txt=[b['text'] for l in L if l.get('type')=='assistant' for b in l['message']['content'] if b.get('type')=='text']
    if txt: R.append([next(l['timestamp'] for l in L if l.get('timestamp')),K[m[1],m[2]][0],m[2],next(l['message'].get('model','') for l in L if l.get('type')=='assistant'),K[m[1],m[2]][1],' / '.join(x.strip() for x in txt[-1].splitlines() if x.strip())])
R.sort(); w=csv.writer(open('judges.csv','w',newline='',encoding='utf8')); w.writerow('time question sheet model who_stood_where answer'.split()); w.writerows(R); print(len(R),collections.Counter(r[1] for r in R),'without a key:',dict(lost))
