"""Half health: the same fish, as he now says it was. Longer in the jaw, more teeth, more hooks; four tenths larger (the size is in the definition). The same rig and the same clips."""
import os, sys, runpy; from pathlib import Path
D = Path(__file__).resolve().parent; os.environ['BIG'] = '1'; os.chdir(D); sys.path.insert(0, str(D.parent)); runpy.run_path(str(D.parent/'build.py'), run_name='__main__')
