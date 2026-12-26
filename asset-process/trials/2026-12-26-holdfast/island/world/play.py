"""play.py ACTION ..   the game by mouse and keys only. Each call prints the path of a picture; look at it.
  look [SECONDS]      a sheet of nine moments of the next seconds (3 if none is said), left to right, row by row
  click X Y           left click at that point of the screen (the picture is 1280 x 800), then nine moments of the next 3 seconds
  click X Y SECONDS   the same, more seconds
  hover X Y           what the mouse says there (upper left corner)
  turn left|right     turns the view a quarter of a right angle
  zoom in|out
  key Space|1|2|3     in a conversation: Space goes on, a number takes that answer; then a picture"""
import sys; sys.argv, A = ['x'], sys.argv[1:]
from h import *
from PIL import Image
D = pathlib.Path('E:/osrs-gallery/shots' if GAL else 'E:/unified-scratch/area/holdfast/w/shots'); O_ = D / 'player'; O_.mkdir(exist_ok=True); N = len(list(O_.glob('*.png')))
def sheet(sec, then=()):
    run({'film': {'name': 'player-film', 'ms': int(sec * 1000), 'then': list(then)}}); F = sorted((D / 'player-film').glob('*.jpg')); T0 = [int(f.stem) for f in F]; W = Image.new('RGB', (3 * 640, 3 * 400))
    for i in range(9): f = F[min(range(len(F)), key=lambda k: abs(T0[k] - T0[-1] * i / 8))]; W.paste(Image.open(f).convert('RGB').resize((638, 398)), (i % 3 * 640, i // 3 * 400))
    p = O_ / f'{N:03d}.png'; W.save(p); print(p, f'nine moments, {sec / 8:.1f} s apart')
a = A[0] if A else 'look'
if a == 'look': sheet(float(A[1]) if len(A) > 1 else 3)
elif a == 'click': sheet(float(A[3]) if len(A) > 3 else 3, [{'tap': [int(A[1]), int(A[2])]}])
elif a == 'hover': run({'move': [int(A[1]), int(A[2])]}); p = O_ / f'{N:03d}.png'; run({'shot': f'player/{N:03d}'}); print(p)
elif a == 'turn': run({'hold': ['ArrowLeft' if A[1] == 'left' else 'ArrowRight', 350]}); p = O_ / f'{N:03d}.png'; run({'shot': f'player/{N:03d}'}); print(p)
elif a == 'zoom': run({'wheel': -3 if A[1] == 'in' else 3}); time.sleep(.4); run({'shot': f'player/{N:03d}'}); print(O_ / f'{N:03d}.png')
elif a == 'key': run({'key': A[1]}); time.sleep(.9); run({'shot': f'player/{N:03d}'}); print(O_ / f'{N:03d}.png')
