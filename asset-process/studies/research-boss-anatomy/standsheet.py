"""The bosses as the game draws them in their own stand pose (frame 0 of the stand sequence), through the client's
harness (asset_bone grid: classic and keyframe sequences alike), at four yaws, close and at game size.
usage: standsheet.py [KEY..]   -> render/.../work/stand-KEY.png  and  board-01-stand-lineup.png (all)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from common import *
import bonelib

YAWS = [0, 256, 512, 1024 + 256 + 256 - 512]   # 0 = facing the camera ... (client yaw units, 2048 a turn)
YAWS = [0, 256, 512, 1536]

def stand_entry(key):
    if key in BOSSES:
        d = boss_def(key); return f"npc:{BOSSES[key]['npc']}", d['stand']
    return entry_of(key), None

def scale_of(key):
    if key in BOSSES: return boss_def(key)['scale']
    return json.loads(pathlib.Path(OURS[key]['path']).read_text()).get('scale', [128, 128])

def draw(key, yaw, cell=420, pitch=0, zoom=None, frame=0, seq=None):
    e, st = stand_entry(key)
    seq = seq if seq is not None else st
    o = dict(cols=1, yaw=yaw, pitch=pitch, cell=f'{cell}x{cell}')
    if seq and seq > 0: o.update(seq=seq, frames=str(frame), count=frame + 1)
    if zoom is None:
        m = load(key); drawn, tr, sp = classes(m); ok = drawn & (m['A'] == 0)
        V = m['V'][np.unique(m['F'][ok])]; sc = scale_of(key)
        ext = (V.max(0) - V.min(0)) * np.array([sc[0], sc[1], sc[0]]) / 128
        D = float(max(ext[1], np.hypot(ext[0], ext[2]) * 0.8)); zoom = int(512 * D * 1.25 / cell); o['aim'] = int(ext[1] * 0.5)
    o['zoom'] = zoom
    a, h, t = bonelib.grid(e, **o)
    return a

if __name__ == '__main__':
    keys = sys.argv[1:] or list(BOSSES)
    for k in keys:
        row = [draw(k, y) for y in YAWS]
        Image.fromarray(np.concatenate(row, 1)).save(RENDER / 'work' / f'stand-{k}.png')
        print(k)
