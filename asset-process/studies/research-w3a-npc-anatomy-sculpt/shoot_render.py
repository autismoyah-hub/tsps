"""shoot_render.py: client-painter renders of the paradigm builds and real crops (static def, native pixels) at three
views -> work/shoot/<name>-{hero,side,front}.png and approx 1x -> <name>-1x.png"""
import sys, glob
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import w3lib as W
PD = HERE / 'work/paradigms'; O = HERE / 'work/shoot'; O.mkdir(exist_ok=True)
names = sys.argv[1:] or sorted(Path(f).stem for f in glob.glob(str(PD / '*.def')))
for n in names:
    e = ('def:' + (PD / f'{n}.def').as_posix(), 'bind')
    for tag, yaw, pitch in (('hero', 1850, 110), ('side', 1536, 40), ('front', 0, 60)):
        im, z = W.draw_fit(n, yaw, pitch, 480, 560, entry_override=e); im.save(O / f'{n}-{tag}.png')
    im, z = W.draw_fit(n, 1850, 110, 70, 120, entry_override=e); im.save(O / f'{n}-1x.png')
    print(n)
