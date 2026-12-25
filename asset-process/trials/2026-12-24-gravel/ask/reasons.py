"""every reason given for or against, by who it was said of; the key words counted -> ask/reasons.md"""
import csv,json,re
from collections import defaultdict
from pathlib import Path
import os
key=json.load(open('ask/keys.json')); D=defaultdict(list)
for r in csv.DictReader(open('ask/six.csv',encoding='utf8')):
    if r['question'].startswith('six'):
        P=key[r['sheet']]['places']
        for n,name,s,why in re.findall(r'(\d)\**:\**\s*([^|]*?)\s*\|\s*(\d+)\s*\|\s*(.*?)(?= / \d\**:|$)',r['answer']): D[P[int(n)-1]].append((int(s),name,why))
for u in ('u3','u4'):
    B=json.load(open(Path(os.environ['SP'])/f'{u}-key/believed.json'))
    for b in B.values():
        for i,name,s,why in b['answer']: D[{'ours: lair':'our-gravel'}.get(b['places'][i-1],b['places'][i-1])].append((s,name or 'no',why))
K={'theme or joke':r'theme|joke|bakery|pretzel|sign|kitchen|tavern|teapot|tea ','set round him, staged':r'staged|arrang|around (the |an |a )?(empty|him|entr)|ring|circle|placed|dropped|dressing|assembled|purpose|props|symmet|mirrored','too fine, smooth, new':r'smooth|finer|modell?ed|over-?detail|clean|sharper|ornate|new shapes|elaborate','two things in one':r'hybrid|mix|cross|-like body|clash|unlike|unrelated|mismatch|sits oddly','too large':r'oversiz|giant|huge|enlarged|big','bare or even':r'bare|empty|even|repeat|uniform|scatter','plain, simple, old':r'plain|simple|old|low-poly|classic|ordinary|crude|modest|sparse|unshowy|small'}
ours=[k for k in D if k.startswith('our-') and k!='our-gravel']; real=[k for k in D if not k.startswith(('our','mixo','mixr','h-','instead','ge-','gh-','ga-'))]
def row(names,low=True):
    L=[a for n in names for a in D[n] if a[1].lower().strip('* ') in ('no','')]; return len(L),{k:sum(bool(re.search(p,a[2],re.I)) for a in L) for k,p in K.items()}
A={'our eight':row(ours),'Gravel':row(['our-gravel']),'real, unnamed':row(real)}
print('| Said (word found in the reason) | '+' | '.join(f'{n} ({c})' for n,(c,_) in A.items())+' |'); print('| --- |'+' --- |'*len(A))
for k in K: print(f'| {k} | '+' | '.join(f'{100*v[k]/c:.0f}%' for c,v in A.values())+' |')
for n in ours: print(n,row([n]))
print()
def nums(names):
    L=[a for n in names for a in D[n]]; u=[a[0] for a in L if a[1].lower().strip('* ') in ('no','')]; m=[a[0] for a in L if a[1].lower().strip('* ') not in ('no','')]; return f"{len(L)} judged, {len(m)} named at {sum(m)/max(1,len(m)):.0f}, not named {sum(u)/max(1,len(u)):.0f} ({len(u)}), 50 or more {sum(x>=50 for x in u)}"
NEWR=('vardorvis','muspah','baba','kephri','yama','nex','bluemoon','eclipse','Vardorvis','Phantom Muspah','Ba-Ba','Kephri','Yama')
print('our eight',nums(ours)); print('gravel',nums(['our-gravel'])); print('real, old or little known',nums([n for n in real if n not in NEWR])); print('real, last years',nums([n for n in real if n in NEWR])); print('real troll in his place',nums([n for n in D if n.startswith(('h-','instead'))]))
print('our body, real place',nums([n for n in D if n.startswith('mixo')])); print('real body, our place',nums([n for n in D if n.startswith('mixr')]))
for n in sorted(D): print(n,nums([n]))
