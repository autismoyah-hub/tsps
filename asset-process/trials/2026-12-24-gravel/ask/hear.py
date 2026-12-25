"""the judges' own records -> a file for `judge believed ROOM --hear`: python ask/hear.py u3 | u4 ..  Also adds them to judges.csv"""
import json,re,glob,sys,os; from pathlib import Path
SP=os.environ['SP']
for room in sys.argv[1:]:
    out=[]
    for t in glob.glob('C:/Users/USER/.claude/projects/D--work-Shared-Modeling/79c6c730-7cc3-4f56-9aad-e1f1cef5fa3c/subagents/**/agent-*.jsonl',recursive=True):
        raw=open(t,encoding='utf8').read(); m=re.search(r'scratchpad/'+room+r'/([a-z]{5})\.png',raw)
        if not m: continue
        L=[json.loads(l) for l in raw.splitlines() if l.strip()]; txt=[b['text'] for l in L if l.get('type')=='assistant' for b in l['message']['content'] if b.get('type')=='text']
        if txt: out.append(f'{m[1]}\n{txt[-1]}\n')
    Path(f'ask/{room}.txt').write_text('\n'.join(out),encoding='utf8'); print(room,len(out))
