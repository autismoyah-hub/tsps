"""how often is a REAL one called by somebody else's name? All sheets of both evenings"""
import json,re,glob,os,collections; from pathlib import Path
SP=Path(os.environ['SP']); K={}
for f in ('../quiet/ask/keys.json','ask/keys.json'):
    for c,k in json.load(open(f)).items(): K[c]=k['places'] if k['kind']!='old' else None
for u in ('u3','u4','v4','v5'):
    p=SP/f'{u}-key/believed.json'
    if p.exists():
        for c,b in json.load(open(p)).items(): K[u+c]=b['places']
A={'chronozon':'chronozon','Chronozon':'chronozon','agrith':'agrith','Agrith-Naar':'agrith','bouncer':'bouncer','Bouncer':'bouncer','deranged':'archaeologist','Deranged archaeologist':'archaeologist','thermy':'smoke','Thermonuclear smoke devil':'smoke','penance':'penance','Penance Queen':'penance','chaosele':'chaos','Chaos Elemental':'chaos','vardorvis':'vardorvis','Vardorvis':'vardorvis','muspah':'muspah','Phantom Muspah':'muspah','baba':'ba-ba','Ba-Ba':'ba-ba','kephri':'kephri','Kephri':'kephri','yama':'yama','Yama':'yama','k-slagilith':'slagilith','k-tolna':'tolna','k-confusion':'confusion','k-reaper':'reaper','k-everlasting':'everlasting','k-headless':'headless','k-inadequacy':'inadequacy','k-untouchable':'untouchable','k-shaikahan':'shaikahan'}
R=collections.defaultdict(list); O=collections.defaultdict(list)
for t in glob.glob('C:/Users/USER/.claude/projects/D--work-Shared-Modeling/79c6c730-7cc3-4f56-9aad-e1f1cef5fa3c/subagents/**/agent-*.jsonl',recursive=True):
    raw=open(t,encoding='utf8').read(); m=re.search(r'scratchpad/(u|v|u3|u4|v4|v5)/([a-z]{5})\.png',raw)
    if not m: continue
    P=K.get(m[2]) if m[1] in 'uv' else K.get(m[1]+m[2])
    if not P: continue
    L=[json.loads(l) for l in raw.splitlines() if l.strip()]; mod='opus' if 'opus' in next(l['message']['model'] for l in L if l.get('type')=='assistant') else 'fable'; txt=[b['text'] for l in L if l.get('type')=='assistant' for b in l['message']['content'] if b.get('type')=='text'][-1]
    for n,name,s,why in re.findall(r'^\s*\**(\d)\**:\**\s*(.*?)\s*\|\s*(\d+)\s*\|\s*(.*)$',txt,re.M):
        p=P[int(n)-1]; nm=name.lower().strip('*" '); 
        kind='no' if nm=='no' else 'right' if p in A and A[p] in nm.replace('derangedarch','') else 'wrong'
        (R if p in A else O)[(A.get(p,p),mod)].append((kind,int(s),name,why))
def line(T,n,m): 
    q=T[n,m]; c=collections.Counter(k for k,*_ in q); w=[s for k,s,*_ in q if k=='wrong']; return f"{len(q):3} asked, right {c['right']:2}, WRONG {c['wrong']:2}"+(f" (at {sum(w)/len(w):.0f}: {', '.join(sorted({x[2] for x in q if x[0]=='wrong'}))[:90]})" if w else '')
for T,h in ((R,'REAL'),(O,'OTHERS')):
    print(h)
    for n in sorted({a for a,_ in T}): print(f'  {n:16} opus {line(T,n,"opus"):60} | fable {line(T,n,"fable")}')
    for m in ('opus','fable'): q=[x for (a,b),v in T.items() if b==m for x in v]; print('  ALL',m,len(q),collections.Counter(k for k,*_ in q))
