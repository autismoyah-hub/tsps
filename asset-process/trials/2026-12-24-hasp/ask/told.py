"""fights told in like words, each with his picture: pairs (rather) and eights (remembered). python ask/told.py -> $SP/u5"""
import os,json,random,textwrap; from pathlib import Path; from PIL import Image,ImageDraw,ImageFont
SP=Path(os.environ['SP'])/'v8'; pic=lambda n: Image.open(f'ask/pic/{n}.png'); f=ImageFont.truetype('arial.ttf',19); fb=ImageFont.truetype('arialbd.ttf',26)
T={'hasp-him':"A big plain thing, stretched out over the floor of a cave, holds two great doors shut with its feet. It fights you with the one hand it can spare, while something beats on the doors behind it. Beaten, it sits down against them, and they stay shut.",
'dad':"A giant troll with the trunk of a tree, in a fenced yard on a mountain. He swings the trunk, and now and then a blow throws you back across the yard. When he is all but beaten he begs for his life: spare him or kill him.",
'chronozon':"A red demon in a cave below a sewer, raised by a banker's son. He claws, and weapons alone will not finish him: he has to be struck once by each of four spells, of air, water, earth and fire, and only then can he die.",
'agrith':"A demon called up by a circle of sorcerers. He claws whoever stands near him and throws fire at whoever keeps away. Any weapon wears him down, but only one old sword, made against demons, can strike the last blow.",
'penance':"The queen of a nest, fought by five players together. She claws whoever is near and spits at whoever is far. Weapons hardly hurt her: eggs of the right colour are carried up and shot at her out of launchers.",
'deranged':"A mad scholar among giant plants on an island of old bones. He throws books at you, one after another. Now and then he shouts and throws a whole load of them, which burst where they come down, and you run out from under them.",
'thermy':"A devil made of smoke, many times as large as others of its kind, in a dark cave. Without a mask its smoke all but cripples you. It strikes from afar, quickly, always in the same way, until one of you is dead.",
'chaosele':"A purple cloud in the open waste, where other players may attack you too. It throws three kinds of magic: one hurts, one puts you a few steps away from it, one takes off what you are wearing.",
'bouncer':"The hound of a general who makes his prisoners fight for sport. He is let into the yard last, after an ogre and a scorpion. He bites, hard and often, and does nothing else. The general himself may be left alone afterwards."}
R=[n for n in T if n!='hasp-him']; r=random.Random(9); key={}
def card(n,w):
    q=pic(n); q=q.crop((0,0,q.size[0],(q.size[1]-4)//2)); h=round(w/q.size[0]*q.size[1]); L=[]; line=''
    for x in T[n].split():
        if f.getlength(line+' '+x)>w-10: L.append(line); line=x
        else: line=(line+' '+x).strip()
    L.append(line); c=Image.new('RGB',(w,h+170),(24,25,29)); c.paste(q.resize((w,h),Image.LANCZOS),(0,0)); d=ImageDraw.Draw(c); [d.text((4,h+8+i*25),l,font=f,fill=(235,235,225)) for i,l in enumerate(L)]; return c
def code():
    while True:
        c=''.join(r.choice('bcdfghjklmnpqrstvwxyz') for _ in range(5))
        if c not in key: return c
print({n:len(t.split()) for n,t in T.items()})
for i,n in enumerate(r.sample(R,8)):
    a=['hasp-him',n]; a=a[::-1] if i%2 else a; C=[card(x,640) for x in a]; w,h=C[0].size; im=Image.new('RGB',(2*w+20,h+40),(24,25,29)); d=ImageDraw.Draw(im)
    for k,x in enumerate(C): im.paste(x,(k*(w+20),40)); d.text((k*(w+20)+w/2,6),'AB'[k],font=fb,fill=(255,255,255))
    c=code(); im.save(SP/f'{c}.png'); key[c]=dict(kind='rather',model='opus' if i//2%2==0 else 'fable',places=a); print(c,key[c]['model'],a)
for i in range(8):
    a=['hasp-him']+r.sample(R,7); r.shuffle(a); C=[card(x,440) for x in a]; w,h=C[0].size; h=max(x.size[1] for x in C)+30; im=Image.new('RGB',(4*w+45,2*(h+34)),(24,25,29)); d=ImageDraw.Draw(im)
    for k,x in enumerate(C): im.paste(x,(k%4*(w+15),k//4*(h+34)+34)); d.text((k%4*(w+15)+w/2,k//4*(h+34)+3),str(k+1),font=fb,fill=(255,255,255))
    c=code(); im.save(SP/f'{c}.png'); key[c]=dict(kind='told',model='opus' if i<4 else 'fable',places=a); print(c,key[c]['model'],a.index('hasp-him')+1)
Path('ask/told.json').write_text(json.dumps(key,indent=1))
(SP/'two.txt').write_text("""The picture shows two bosses of an old online game, A and B, each in his place, and under each what his fight is.

Which of the two would you rather fight? Judge the fight, the place and him together, as somebody who has played such games for years and has an evening free. Not which is stronger or pays better.

Answer in exactly this form and nothing else:
PICK: <A or B>
SURE: <50 to 100>
WHY: <one sentence>
Look at the one picture as often as you like; apart from this text and the picture open no file, use no other tool, search nothing.""")
(SP/'eight.txt').write_text("""The picture shows eight bosses of an old online game, numbered 1 to 8, each in his place, and under each what his fight is. Read all eight.

Which two of them would you still tell a friend about next week? Tell each in at most six words, as you would tell the friend.

Answer in exactly this form and nothing else:
FIRST: <number> | <your words>
SECOND: <number> | <your words>
LEAST: <the number of the one you will have forgotten first>
Look at the one picture as often as you like; apart from this text and the picture open no file, use no other tool, search nothing.""")
