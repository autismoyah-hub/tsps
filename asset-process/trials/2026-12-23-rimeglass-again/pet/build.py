"""Rimeglass's pet: his own model at a quarter, as half of the real ones are made. The stand is his, and once in it the light comes on in him, a row after the other, and goes out again; the walk is his in six tenths of the time.
The item is all of him with the light on: a head alone could be any tortoise's."""
import importlib.util, os, shutil, sys
from pathlib import Path
from osrskit.model import Model
from osrskit.pets import cut, quicker
D = Path(__file__).resolve().parent; NAME = '2026-12-23-rimeglass-again/rt'; BOSS = next(q for p in D.parents for q in (p / 'rt', p / 'trials' / NAME, p / NAME) if (q / 'model.bin').exists()); m = Model.load(BOSS / 'model.bin'); m.save(D / 'model.bin'); print(len(m.F), 'faces')
# his own stand with the four lights in it, written by his own maker: PET=<folder> makes clips.py write one clip more
os.environ['PET'] = str(D); here = os.getcwd(); W = D / 'made'; shutil.rmtree(W, ignore_errors=True); W.mkdir(); [shutil.copy(f, W) for f in BOSS.glob('*.py')]; os.chdir(W); sys.path.insert(0, str(W)); exec(compile((W / 'build.py').read_text(encoding='utf8'), str(W / 'build.py'), 'exec'), {'__name__': 'made', '__file__': str(W / 'build.py')}); os.chdir(here)
for c in ('idle', 'walk'): shutil.rmtree(D / 'clips' / c, ignore_errors=True)
(D / 'clips').mkdir(exist_ok=True); shutil.copytree(W / 'clips/petidle', D / 'clips/idle'); print('walk', quicker(BOSS / 'clips/walk', D / 'clips/walk', .6)); shutil.rmtree(W)
# the item: the panes painted in the colours of their light
q = m.copy(); q.d['alpha'] = [0 if v == 250 else v for v in q.d['alpha']]; print('light sheets shown in the item', sum(v == 250 for v in m.d['alpha'])); i = cut(q, sorted(set(m.L.tolist())), .3); i.save(D / 'item.bin'); print('item', len(i.F))
