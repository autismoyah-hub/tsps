import os, numpy as np
from osrskit.model import Model
os.chdir('../vigil')
m = Model.load('body-i.bin'); print({k: (getattr(v,'shape',None), type(v).__name__) for k, v in m.d.items()})
