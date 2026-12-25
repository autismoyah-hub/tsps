"""dealt.py KIND FILE:model ..  : copies judge/KIND/FILE.png to judge/ask/CODE.png and notes who gets it"""
import sys; sys.argv=[sys.argv[0]]+sys.argv[1:]; from deal import *
kind=sys.argv[1]
for q in sys.argv[2:]:
    f,m=q.split(':'); piece,seed=f.rsplit('-',1); print(put(J/kind/f'{f}.png',m,kind,piece,'dev' if len(seed)<2 else 'final',seed),m,f)
