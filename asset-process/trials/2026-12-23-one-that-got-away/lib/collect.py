"""reads the judges' own records: answers into judge/answers.csv, counts"""
import json,re,glob,csv,sys,collections; from pathlib import Path
J=Path('E:/unified-scratch/night/whole7/judge'); K=json.loads((J/'keys.json').read_text()); A={}
for t in glob.glob('C:/Users/USER/.claude/projects/D--work-Shared-Modeling/79c6c730-7cc3-4f56-9aad-e1f1cef5fa3c/subagents/**/agent-*.jsonl',recursive=True):
    raw=open(t,encoding='utf8').read(); c=re.search(r'whole7/judge/ask/([a-z]{6})\.png',raw)
    if not c or c[1] not in K: continue
    R=[json.loads(l) for l in raw.splitlines() if l.strip()]; T='\n'.join(b['text'] for l in R if l.get('type')=='assistant' for b in l['message']['content'] if b.get('type')=='text'); mod=sorted({l['message'].get('model') for l in R if l.get('type')=='assistant'})
    g=lambda k,p=r'(.+)':(m[-1].strip() if (m:=re.findall(rf'^\W*{k}\W*:\W*?{p}',T,re.M)) else '')
    if not g('PICK',r'\D*(\d)'): print('no answer',c[1],T[-100:]); continue
    A[c[1]]=dict(pick=int(g('PICK',r'\D*(\d)')),sure=int((re.search(r'\d+',g('SURE')) or [0])[0]),why=g('WHY'),part=g('PART'),model=','.join(map(str,mod)))
W=csv.writer(open(J/'answers.csv','w',newline='',encoding='utf8')); W.writerow('code kind piece way seed model place pick picked sure part why cast'.split())
S=collections.defaultdict(list)
for c,a in A.items():
    k=K[c]; hit=a['pick']==k['place']; W.writerow([c,k['kind'],k['piece'],k['way'],k['seed'],k['model'],k['place'],a['pick'],hit,a['sure'],a['part'],a['why'],' | '.join(k['cast'])]); S[k['kind'],k['piece'],k['way'],k['model']].append(hit)
for q in sorted(S): print(*q,f'{sum(S[q])}/{len(S[q])}')
if len(sys.argv)>1:
    for c,a in A.items():
        k=K[c]
        if k['kind']==sys.argv[1]: print(f"{k['kind']} {k['piece']} {k['way']} {k['model']} {'HIT' if a['pick']==k['place'] else 'miss:'+k['cast'][a['pick']-1]} {a['sure']} | {a['part']} | {a['why'][:330]}")
print(len(A),'answers of',len(K))
