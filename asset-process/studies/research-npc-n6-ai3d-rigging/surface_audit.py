from pathlib import Path
import sys,json
D=Path(__file__).parent.resolve();sys.path.insert(0,str(D.parent/'research-npc-n4-surface-finish'))
import npc_surface_audit as N
N.N.M.WORK=D/'n4-work'
N.N.M.WORK.mkdir(exist_ok=True)
(D/'valkyrion.def').write_text(f'name=Valkyrion N6\nmodels={D/"valkyrion.bin"}\nsize=3\nambient=25\ncontrast=20\nzbuffer=1\n')
sys.argv=['npc_surface_audit','def:'+str(D/'valkyrion.def'),'--json',str(D/'n4.json')];N.main()

