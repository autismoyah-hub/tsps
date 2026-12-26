"""The pet: the fish as it was. The boss's own body and stand, a fifth of the size; it gets along on its breast fins, one before the other, with the tail swinging (36 cycles). The thing in the pack is all of him."""
import sys, os, runpy, shutil, math, numpy as np
sys.path.insert(0, '../boss'); from osrskit import pets; from osrskit.model import Model
G = runpy.run_path('../boss/build.py', init_globals={'BIG': False}); s, R = G['s'], G['R']; import clips
clips.animate(R, s, write=False, dip=0); IDLE = dict(R.clips['idle']); R.clips.clear(); R.clips['idle'] = IDLE; A = clips.animate; sin, tau = math.sin, math.tau; L = 36
def walk(t):
    a = tau*t/L; D = A.start.copy(); D[:,0] += np.array([26,20,12,4,-4,-7,-6,-3,5])*sin(a); D[4:8,1] += 3*sin(2*a+1); f = {}
    for S, ph in (('L',0),('R',math.pi)): u = a+ph; f[S] = clips.FOOT[S]+np.array((0, 40*max(0,sin(u)), -58*math.cos(u)*-1))
    return A.body(D, root=(9*sin(a), 0, 0), jaw=5+5*sin(2*a), gill=6+6*sin(2*a), foot=f, tail=14*sin(a-1), dors=5*sin(2*a), line=(14*sin(2*a),0,10*sin(a)), fade=(0,)*5)
R.sampled('walk', walk, L, 2); R.write('clips'); shutil.copy('../boss/model.bin', 'model.bin'); m = Model.load('model.bin'); V = m.V.astype(float); c = (V.min(0)+V.max(0))/2; m.d['vertices'] = [[int(k) for k in v] for v in np.rint((V-c)*.6)]; m.d['alpha'] = None; m.d['face_skins'] = None; m.save('item.bin')
