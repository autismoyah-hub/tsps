"""What each way of working the bell brings, reckoned from the stages' own numbers with a visitor of 0.8 to 1.3 s (a quarter of a second to the server); 20,000 bells each."""
import json, math, random, sys
w=json.load(open(sys.argv[1])); S=w['stages']; random.seed(3); B=['crown','waist','lip']; roll=lambda v: random.randint(*v) if isinstance(v,list) else v
def bell(policy):
    s,t=w['begins'],3; blows=0          # three ticks to click the mould and see the window
    while True:
        st=S[s]
        if 'counts' in st: return st['counts'],t+st['lasts']+3
        if s=='flat': return 0,t+st['lasts']+3
        L=roll(st['lasts']); hit=[b for b in B if isinstance(st['acts'].get('strike_'+b),dict)]
        go=hit and (policy=='first' or policy=='two' and (len(hit)>1 or 'lip' in hit) or policy=='all' and 'lip' in hit)
        if go:
            c=math.ceil((random.uniform(.8,1.3)+.25)/.6)
            if c<=L: s=st['acts']['strike_'+(hit[0] if policy=='first' else hit[-1])]['goes']; t+=c+3; continue
        t+=L; s=st['then']
for p in ('first','two','all'):
    R=[bell(p) for _ in range(20000)]; print(f"{p:6s} counts {sum(r[0] for r in R)/len(R):.2f} a bell, spoilt {sum(r[0]==0 for r in R)/len(R):.0%}, {sum(r[1] for r in R)/len(R)*.6:.0f} s a bell, {60*sum(r[0] for r in R)/sum(r[1] for r in R)/.6:.1f} a minute")
