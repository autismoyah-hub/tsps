"""Blender: the exported bone order (index: name) of the scene's rig -> JSON.   -P bone_names.py -- OUT.json"""
import sys, json, pathlib
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'research-rig3'))
import rig_blender as RB
rig = RB.find_rig(); base, sk, A, names, verb = RB.export_base(rig)
out = sys.argv[sys.argv.index('--') + 1]
pathlib.Path(out).write_text(json.dumps({'names': list(names), 'parent': [int(p) for p in sk.parent]}, indent=1)); print('bones', len(names), names)
