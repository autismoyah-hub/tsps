"""Blender: run a research-rig3 script UNMODIFIED without writing bytecode next to it.
    blender -b [FILE.blend] --python-exit-code 1 -P bl_run.py -- SCRIPT.py [its args ...]"""
import sys, runpy, pathlib
sys.dont_write_bytecode = True
a = sys.argv[sys.argv.index('--') + 1:]
script = pathlib.Path(a[0]).resolve(); sys.path.insert(0, str(script.parent))
sys.argv = [str(script), '--'] + a[1:]
runpy.run_path(str(script), run_name='__main__')
