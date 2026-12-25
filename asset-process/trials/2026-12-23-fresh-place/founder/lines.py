"""The founder's lines, each in the game's own chat box with his head in the mood it is said in."""
from pathlib import Path
from PIL import Image
from osrskit import talk
here = Path(__file__).resolve().parent
LINES = [('neutral', "Mind the shards. She has been cooling nine days, and she's ready to come out."),
         ('neutral', "Strike where the clay has cracked. Strike where it's sound and you'll crack her instead."),
         ('happy', "Hear that? Clean as a thrush. Now that's a bell."),
         ('sad', "Flat. Back in the pot she goes."),
         ('happy', "Twenty true bells. Here, take the little one; I cast her from what was left over.")]
m, name = talk.head(str(here)); ims = []
for mood, text in LINES:
    S = talk.steps(talk.MOODS.get(mood)); k = S[len(S) // 3]
    D = talk.draw([(m, [k[2]])], 2)
    im = D[0][0] if isinstance(D[0], (list, tuple)) else D[0]
    ims.append(talk.box(im, name, text, 2))
W = max(i.width for i in ims); out = Image.new('RGB', (W, sum(i.height for i in ims) + 6 * len(ims)), (20, 20, 20)); y = 0
for i in ims: out.paste(i, (0, y)); y += i.height + 6
out.save(here / 'lines.png'); print(out.size)
