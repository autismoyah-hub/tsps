"""every judge's answer, from their own records -> judges.csv; for the sheets of six the table"""
import json,re,glob,csv,collections,sys; from pathlib import Path; from statistics import mean
key=json.loads(Path('ask/keys.json').read_text()); R={}
for t in glob.glob('C:/Users/USER/.claude/projects/D--work-Shared-Modeling/79c6c730-7cc3-4f56-9aad-e1f1cef5fa3c/subagents/**/agent-*.jsonl',recursive=True):
    raw=open(t,encoding='utf8').read(); m=re.search(r'do what it says for this picture: (\S+?scratchpad/u/(\w+)\.png)',raw)
    if not m or m[2] not in key: continue
    L=[json.loads(l) for l in raw.splitlines() if l.strip()]; txt=[b['text'] for l in L if l.get('type')=='assistant' for b in l['message']['content'] if b.get('type')=='text']; R[m[2]]=(next((l.get('timestamp','') for l in L if l.get('timestamp')),''),next((l['message'].get('model','') for l in L if l.get('type')=='assistant'),''),txt[-1] if txt else '')
rows=[]; w=csv.writer(open('ask/six.csv','w',newline='',encoding='utf8')); w.writerow('time question sheet model who_stood_where answer'.split())
for c,(tm,mod,a) in sorted(R.items(),key=lambda q:q[1][0]):
    k=key[c]; w.writerow([tm,k['kind'],c,mod,' | '.join(k['places']),' / '.join(x.strip() for x in a.splitlines() if x.strip())])
    if k['kind'].startswith('six'):
        for n,name,s,why in re.findall(r'^\s*\**(\d)\**:\**\s*(.*?)\s*\|\s*(\d+)\s*\|\s*(.*)$',a,re.M): rows.append((k['kind'],k['places'][int(n)-1],'' if name.lower().strip('*" ')=='no' else name,int(s),why.strip(),'opus' if 'opus' in mod else 'fable',c))
print(len(R),'answers of',len(key)); kinds=sys.argv[1:] or sorted({r[0] for r in rows})
D=collections.defaultdict(list)
for r in rows:
    if r[0] in kinds: D[r[1]].append(r)
f=lambda L: f'{mean(L):.0f}' if L else '-'
print('who'.ljust(16),'asked named  all unnamed opus fable over50(unnamed)')
for n,L in sorted(D.items(),key=lambda q:-mean([r[3] for r in q[1] if not r[2]] or [101])):
    u=[r for r in L if not r[2]]; print(n.ljust(16),str(len(L)).rjust(3),str(len(L)-len(u)).rjust(4),f([r[3] for r in L]).rjust(6),f([r[3] for r in u]).rjust(6),f([r[3] for r in u if r[5]=='opus']).rjust(6),f([r[3] for r in u if r[5]=='fable']).rjust(5),f"  {sum(r[3]>=50 for r in u)} of {len(u)}")
for t,g in (('ours',lambda n:n.startswith('our-') or n.startswith('new')),('real',lambda n:not (n.startswith('our-') or n.startswith('new')))):
    u=[r for n,L in D.items() if g(n) for r in L if not r[2]]; a=[r for n,L in D.items() if g(n) for r in L]
    if a: print(t,len(a),'asked, unnamed',len(u),'mean',f([r[3] for r in u]),'opus',f([r[3] for r in u if r[5]=='opus']),'fable',f([r[3] for r in u if r[5]=='fable']),'50 or more',sum(r[3]>=50 for r in u),'| named',len(a)-len(u),'mean',f([r[3] for r in a if r[2]]))
if '-w' in sys.argv or True:
    for n,L in sorted(D.items()): print('\n'+n); [print('   ',r[5][0],r[3],r[2] and f'({r[2]})',r[4]) for r in L]
