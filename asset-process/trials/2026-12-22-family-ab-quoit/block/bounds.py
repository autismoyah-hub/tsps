from osrskit.model import Model
import numpy as np
for v in "YGO":
    m=Model.load("b%s/model.bin"%v); V=np.array(m.V if hasattr(m,"V") else m.d["verts"]); print(v,V.min(0),V.max(0))
