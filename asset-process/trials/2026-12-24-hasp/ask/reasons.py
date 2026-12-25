"""python ask/reasons.py : from judges.csv, by who it was said of: numbers and counted words"""
import csv,re; from collections import defaultdict
K={'set round him, staged':r'staged|arrang|around (the |an |a )?(empty|him|entr)|ring|circle|placed|dropped|dressing|assembled|purpose|props|symmet|mirrored','too large':r'oversiz|giant|huge|enlarged|big','too fine, smooth, new':r'smooth|finer|modell?ed|over-?detail|clean|sharper|ornate|new shapes|elaborate','two things in one':r'hybrid|mix|cross|-like body|clash|unlike|unrelated|mismatch|sits oddly','bare or even':r'bare|empty|even|repeat|uniform|scatter','stands in it, clips':r'clip|overlap|jammed|inside|cutting through|crammed|awkward','plain, simple, old':r'plain|simple|old|low-poly|classic|ordinary|crude|modest|sparse|unshowy|small'}
D=defaultdict(list); NEW='vardorvis muspah baba kephri yama Vardorvis Phantom_Muspah Ba-Ba Kephri Yama'.split()
NONE={'k-confusion','k-reaper','k-tolna','k-everlasting','k-headless','k-inadequacy','k-slagilith','k-untouchable','k-shaikahan','chaosele','penance','thermy','Chaos Elemental','Penance Queen','Thermonuclear smoke devil'}
for r in csv.DictReader(open('judges.csv',encoding='utf8')):
    if not r['question'].startswith('believed'): continue
    P=r['who_stood_where'].split(' | ')
    for n,name,s,why in re.findall(r'(\d)\**:\**\s*([^|]*?)\s*\|\s*(\d+)\s*\|\s*(.*?)(?= / \d\**:|$)',r['answer']):
        p=P[int(n)-1]; g=('Hasp, '+r['question'][10:] if p=='Hasp' else r['question'] if p=='Hasp, second form' else p if p.startswith(('burier','door')) else 'real, last years' if p.replace(' ','_') in NEW else 'real, no known kind' if p in NONE else 'real, a known kind'); a=(int(s),name.lower().strip('* "') not in('no',''),why); D[g].append(a)
        if g in('Hasp, head larger','Hasp, final body'): D['HASP 24'].append(a)
        if 'grey' in g: D['HASP grey, all'].append(a)
        if 'grey' in r['question'] and p!='Hasp' and g!='real, last years': D['real old, on the grey sheets'].append(a)
        if g.startswith('real, no') or g.startswith('real, a'): D['real old, all'].append(a)
for g,L in sorted(D.items()):
    u=[a for a in L if not a[1]]; print(f"{g}: {len(L)} judged, {len(L)-len(u)} named, unnamed {sum(a[0] for a in u)/max(1,len(u)):.0f}, 50+ {sum(a[0]>=50 for a in u)} of {len(u)} |",', '.join(f"{k} {100*sum(bool(re.search(p,a[2],re.I)) for a in u)/max(1,len(u)):.0f}%" for k,p in K.items()))
