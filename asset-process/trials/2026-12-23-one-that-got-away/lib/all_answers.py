"""every judge's answer, from their own records -> judges.csv; and the counts"""
import json,re,glob,csv,collections; from pathlib import Path
J=Path('judge'); K=json.loads((J/'keys.json').read_text()); R=[]
for t in glob.glob('C:/Users/USER/.claude/projects/D--work-Shared-Modeling/79c6c730-7cc3-4f56-9aad-e1f1cef5fa3c/subagents/**/agent-*.jsonl',recursive=True):
    raw=open(t,encoding='utf8').read()
    if 'whole7/judge' not in raw: continue
    L=[json.loads(l) for l in raw.splitlines() if l.strip()]; txt=[b['text'] for l in L if l.get('type')=='assistant' for b in l['message']['content'] if b.get('type')=='text']; mod=next((l['message'].get('model','') for l in L if l.get('type')=='assistant'),''); c=re.search(r'whole7/judge/ask/([a-z]{6})\.png',raw); q=re.search(r'judge/q/(\w+)\.txt',raw); c=c[1] if c else ''; k=K.get(c,{}); first=min((l.get('timestamp','') for l in L if l.get('timestamp')),default='')
    cast=k.get('cast') or []; a=' / '.join(x.strip() for x in (txt[-1] if txt else '').splitlines() if x.strip()); R.append([first,q[1] if q else 'idea',k.get('tag','').split('|')[0],c,mod,k.get('place',''),' | '.join(map(str,cast)),a])
R.sort(); w=csv.writer(open('judges.csv','w',newline='',encoding='utf8')); w.writerow('time question sheet code model place_of_ours who_stood_there answer'.split()); w.writerows(R); print(len(R),collections.Counter(r[1] for r in R))
if __name__=='__main__':
    for r in R:
        if r[1] in ('pair',): m=re.search(r'RATHER: \**([AB]).*?REMEMBER: \**([AB]).*?ALWAYS: \**([AB])',r[7]); o='AB'[int(r[5])-1]; print(r[2],r[4][:12],'rather',m[1]==o,'remember',m[2]==o,'always',m[3]==o, r[6])
        if r[1]=='arena': m=re.search(r'ARENA: \**([AB]).*?ORDINARY: \**(\w+).*?RATHER: \**([AB])',r[7]); o='AB'[int(r[5])-1]; print(r[2],r[4][:12],'arena',m[1]==o,'ordinary',m[2],'ours',o,'rather',m[3]==o,r[6])
