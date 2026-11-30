from sections import *
from PIL import ImageFont
def atlas(name):
    m=np.load(D/(name+'.npz'));v,f=m['v'],m['f'];c=v[f].mean(1);tri=v[f];normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normal/=np.maximum(1e-12,np.linalg.norm(normal,axis=1)[:,None])
    ids=m['ids'];im=Image.new('RGB',(1260,460),'#1a2633');draw=ImageDraw.Draw(im);font=ImageFont.truetype('segoeui.ttf',13)
    for col,(a,b,depth,order) in enumerate([(0,2,1,-1),(1,2,0,1),(0,1,2,1)]):
        scale=350;ox=col*420+210;oy=210
        xy=np.stack([ox+scale*v[:,a],oy-scale*v[:,b]],axis=1).astype(int);polys=xy[f];color=np.clip(.45+.42*abs(normal[:,depth])+.12*normal[:,2],.24,1)
        for i in np.argsort(order*c[:,depth]):
            rgb=np.array([176,187,196]) if ids[f[i,0]]==0 else np.array([223,158,73]);draw.polygon([tuple(x) for x in polys[i]],fill=tuple((rgb*color[i]).astype(int)))
        for t in [-.4,-.2,0,.2,.4]:
            draw.text((ox+scale*t-8,403),str(t),font=font);draw.text((col*420+1,oy-scale*t-8),str(t),font=font)
        draw.text((col*420+120,432),['Front     X / Z','Side     Y / Z','Top     X / Y'][col],font=font)
    im.save(D/(name+'-atlas.png'))
if __name__=='__main__':
    for n in ['valkyrion','ignithrax','charybdon']:atlas(n)

