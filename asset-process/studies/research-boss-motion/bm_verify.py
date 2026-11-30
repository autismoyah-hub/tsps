"""Check this folder's posing and silhouettes against the client itself.

usage: bm_verify.py [KEY ...]      -> data/verify.json, prints one line per checked frame
1. POSE: asset_npc.exe draw prints the posed, scaled model's bounding box for every row (seq:ID:FRAME); the box of
   this folder's port (bmlib.track) must match it (classic: exact integer port; weighted: float64 port).
2. SILHOUETTE: quality_npc.exe (the faithful 1x review camera, NPC_REVIEW_FOCAL=256) draws the same frames; the
   non-background pixels must match bmlib.masks (IoU after the best shift of at most 2 px).
"""
import sys, re, pathlib, tempfile
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bmlib as M

BOX = re.compile(r'row seq:(\d+):(\d+): .*?box min \[(-?\d+), (-?\d+), (-?\d+)\] max \[(-?\d+), (-?\d+), (-?\d+)\]')


def client_boxes(key, sid, frames, exe=M.NPC_EXE, yaw=192, extra_env=None, cell=(700, 600), zoom=M.DISTANCE, pitch=M.PITCH, aim=M.AIM):
    s = M.SUBJECTS[key]
    with tempfile.TemporaryDirectory(dir=M.WORK) as td:
        bmp = pathlib.Path(td) / 'c.bmp'
        rows = ','.join(f'seq:{sid}:{f}' for f in frames)
        out = M.run([exe, s['cache'], 'draw', bmp, f'rows={rows}', f'zoom={zoom}', f'pitch={pitch}', f'yaw={yaw}', f'cell={cell[0]}x{cell[1]}', f'aim={aim}',
                     f"npc:{s['npc']}"], env=extra_env)
        im = np.asarray(Image.open(bmp).convert('RGB'))
    boxes = {}
    for mt in BOX.finditer(out):
        boxes[int(mt.group(2))] = [int(x) for x in mt.groups()[2:]]
    cells = [im[k * cell[1]:(k + 1) * cell[1]] for k in range(len(frames))]
    return boxes, cells, out


def main(keys):
    rep = []
    for key in keys:
        s = M.SUBJECTS[key]
        for q in s['seqs'][:3] + [x for x in s['seqs'] if x['role'] == 'death'][:1]:
            sid = q['sid']; r = M.track(key, sid)
            n = len(r['order'])
            frames = sorted(set([0, n // 3, (2 * n) // 3, n - 1]))
            boxes, _, _ = client_boxes(key, sid, frames)
            # silhouettes, faithful camera
            cell = (700, 600)
            _, cells, _ = client_boxes(key, sid, frames, exe=M.QNPC_EXE, extra_env={'NPC_REVIEW_FOCAL': str(M.FOCAL1)}, cell=cell)
            for j, f in enumerate(frames):
                k = r['order'][f]
                st = r['stored'][k].astype(float)
                sc = M.load(key)['scale']
                st2 = st.copy(); st2[:, 0] = np.trunc(st[:, 0] * sc[0] / 128); st2[:, 2] = np.trunc(st[:, 2] * sc[0] / 128); st2[:, 1] = np.trunc(st[:, 1] * sc[1] / 128)
                mine = np.concatenate([st2.min(0), st2.max(0)])
                cb = np.array(boxes.get(f, [np.nan] * 6), float)
                dbox = float(np.nanmax(np.abs(mine - cb)))
                # silhouette
                cm = (cells[j] != np.array(M.BG, np.uint8)).any(2)
                mk, lo = M.masks(key, r, ground=False)
                mm = mk[k]
                canvas = np.zeros(cm.shape, bool)
                ox = int(round(cell[0] / 2 + lo[0])); oy = int(round(cell[1] / 2 + lo[1]))
                best = (0, 0, 0)
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        canvas[:] = False
                        y0, x0 = oy + dy, ox + dx
                        ys, xs = slice(max(y0, 0), min(y0 + mm.shape[0], cm.shape[0])), slice(max(x0, 0), min(x0 + mm.shape[1], cm.shape[1]))
                        canvas[ys, xs] = mm[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
                        v = M.iou(canvas, cm)
                        if v > best[0]: best = (v, dx, dy)
                rec = dict(key=key, sid=sid, frame=f, box_client=cb.tolist(), box_mine=mine.tolist(), box_maxdiff=dbox,
                           sil_iou=round(best[0], 4), shift=best[1:], client_px=int(cm.sum()), mine_px=int(mm.sum()))
                rep.append(rec)
                print(f"{key:10s} seq {sid} frame {f:3d}: box diff {dbox:5.1f} units; silhouette IoU {best[0]:.3f} (shift {best[1]},{best[2]}; client {cm.sum()} px, mine {mm.sum()} px)", flush=True)
    M.jdump(M.DATA / ('verify.json' if len(keys) > 1 else f'verify-{keys[0]}.json'), rep)


if __name__ == '__main__':
    main(sys.argv[1:] or list(M.SUBJECTS))
