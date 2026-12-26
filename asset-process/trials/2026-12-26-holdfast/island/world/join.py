"""join.py OUT.mp4 PREFIX [EVERY_s]: the parts a walk was filmed in as one film, and a sheet of it"""
import sys, subprocess
from pathlib import Path
from PIL import Image
import os
S = Path('E:/osrs-gallery/shots' if os.environ.get('GAL') else 'E:/unified-scratch/area/holdfast/w/shots'); out, pre = sys.argv[1:3]; ev = float(sys.argv[3]) if len(sys.argv) > 3 else 10; L = []; T = 0; pics = []; nxt = 0
for d in sorted(p for p in S.glob(pre + '*') if p.is_dir()):
    f = sorted(d.glob('*.jpg'), key=lambda p: int(p.stem)); t = [int(p.stem) for p in f]
    for p, a, b in zip(f, t, [*t[1:], t[-1] + 90]):
        q = min(1.5, (b - a) / 1000); L.append(f"file '{p.as_posix()}'\nduration {q:.3f}")
        if T >= nxt: pics.append(p); nxt += ev
        T += q
c = S / 'list.txt'; c.write_text('ffconcat version 1.0\n' + '\n'.join(L))
subprocess.run(['D:/work/teacher-fable/.venv-3d/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(c), '-vf', 'fps=12,crop=1252:800:0:0,scale=1000:-2', '-c:v', 'libx264', '-crf', '25', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
I = [Image.open(p).convert('RGB').crop((0, 0, 1252, 800)).resize((470, 300)) for p in pics]; k = 5; s = Image.new('RGB', (k * 474, -(-len(I) // k) * 304))
for i, q in enumerate(I): s.paste(q, (i % k * 474, i // k * 304))
s.save(str(S / (pre + '-sheet.png'))); print(len(L), 'pictures', round(T), 's', round(Path(out).stat().st_size / 1e6, 1), 'MB', len(I))
