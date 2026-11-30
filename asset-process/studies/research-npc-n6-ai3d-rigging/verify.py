import sys,json
from pathlib import Path
import numpy as np
D=Path(__file__).parent.resolve()
sys.path[:0]=[str(D.parent/n) for n in ('research-bosses','research-animation','research-clean','research-jagex-craft')]
import bonecodec,animlib as A,cleancheck as C
m=bonecodec.decode_model((D/'valkyrion.bin').read_bytes());V=m['vertices'];F=m['faces'];L=m['vertex_skins']
base=A.decode_base((D/'skeleton/base_2903.dat').read_bytes());data={'rest':np.array([V])}
for role in ['stand','cleave','death']:
    p=D/('seq_'+role);seq=A.decode_sequence((p/'seq.dat').read_bytes());frames=[]
    for k in seq['frames']:
        frame=A.decode_frame((p/f'frame_{k>>16}_{k&65535}.dat').read_bytes(),base)
        frames.append(A.apply_frame([list(p) for p in V],L,frame,base))
    data[role]=np.array(frames)
np.savez_compressed(D/'posed.npz',**data)
for k in ['alpha','priorities','depth','render_types','face_skins']:m[k]=m.get(k) or [0]*len(F)
stats,off=C.measure(C.cl.from_mesh(m,'N6'));bad,lines=C.report('N6',stats,C.bands(),quiet=True)
(D/'clean.log').write_text('\n'.join(lines));(D/'clean.json').write_text(json.dumps(dict(outside=bad,metrics=C.jsonable(stats))))
print([(r,a[:,: ,1].max(1).tolist()) for r,a in data.items()])


