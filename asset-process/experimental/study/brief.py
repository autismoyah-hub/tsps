"""Make private review boards and the independent maker packet."""
import csv
from io import StringIO
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from osrskit import sheet

from .drawing import board
from .files import fresh, packet, save_board
from .source import reference

FRONT = ((0, 0), (90, 0), (180, 0), (35, 0))
HIGH = ((35, 40), (145, 30))
HEADINGS = ('landmark', 'x', 'up', 'back', 'source or decision')


def sheet_only_template(height, size):
    """Portable form of the short maker brief."""
    return f"""# One standing creature

Work in this folder alone. In `sheet.png` you have front, side, back and
three-quarter views of a finished painted design. In `above.png` you have
the same pose from above. Make this body as it stands, so that an Old School
player could take it for one of the game's own. Leave motion and effects for later.
Do not look up the subject or open other makers' folders.

Use the read-only kit. In PowerShell set `$P` to your kit Python executable and
`$K` to the full path of `kit/osrs.py`. Read `craft/sheet.md` first, then
`craft/creature.md` on trunk, limbs, head and paint. Keep the two inputs intact.
Use new output names even where a kit example suggests `above.png` or `sheet.png`.

    & $P $K sheet read sheet.png read --as 0,90,180,35 --high {height:g}
    & $P $K calls skin

Measure (x, up, back) before building. Start a fresh Skin. Keep the stance,
markings and expression. Aim for {height:g} units high, 1,300 to 2,000 solid
triangles, smooth game HSL paints throughout, no flat faces or textures.
Write `build.py` to make `model.bin` and `asset.json` with kind `creature`,
size {size}, ambient 20, contrast 20, models ["model.bin"] and clips {{}}. Keep it unrigged.

    & $P $K run build.py
    & $P $K sheet make model.bin turn.png
    & $P $K sheet make model.bin high.png --tilt 40
    & $P $K sheet make model.bin low.png --tilt -40
    & $P $K sheet beside model.bin sheet.png fit.png --high {height:g} --as 0,90,180,35

Check the major parts beside the sheet as you work. Look again at play size
and mend what you see. Leave ten lines of decisions and weaknesses in `notes.md`.
For a timed replication allow at most 45 minutes, one drawing command at a time.
Report the face count, minutes spent and weakest part.
"""


def template(height, size):
    return sheet_only_template(height, size) + """
## Measurement exercise

Fill in landmarks.csv before building. Add rows for the actual anatomy.
Use the front for x, the profile for depth and both for height. Check the
three-quarter view and use above.png for overlaps. Note where you inferred
a hidden join. The level views share one scale. The elevated views fit
individually. See views.json for the angles and level spacing.
"""


def reference_grid(ids):
    """Render local NPCs for a private reference board. The order is deliberate."""
    from PIL import ImageFont
    from osrskit.asset import game
    from osrskit.colour import rgb

    if not 1 <= len(ids) <= 72 or not all(str(i).isdigit() for i in ids):
        raise ValueError('Supply one to 72 NPC numbers, in display order')
    try:
        font = ImageFont.truetype('arial.ttf', 14)
    except OSError:
        font = sheet.font(14)
    cols = min(9, len(ids))
    result = Image.new('RGB', (cols*201, math.ceil(len(ids)/cols)*223))
    for i, npc in enumerate(ids):
        ident = int(npc)
        info = game().npc(ident)
        if not info or not info.get('models'):
            raise ValueError(f'No standing model for NPC {ident}')
        v, f, c = sheet.body_of(str(ident))
        # The research viewer lit RGB values after expanding game HSL.
        # Using the normal HSL lightness adjustment alters dark paints.
        lookup = {k: rgb(int(k)) for k in np.unique(c)}
        paint = np.array([lookup[k] for k in c], dtype=np.float32)

        def pigment(face, u, v, light):
            lit = (paint[face] * (.7 + .5*light)).astype(np.float32)
            return np.clip(lit, 0, 255).astype(np.uint8)

        cell = board((v, f, pigment), ((35, 0),), 198, 200, (96, 100, 108), independent=True)
        tile = Image.new('RGB', (200, 222))
        tile.paste(cell, (1, 21))
        label = f"{ident} {(info.get('name') or '')[:18]} {len(f)}"
        ImageDraw.Draw(tile).text((2, 2), label, fill='white', font=font)
        result.paste(tile, (i % cols*201, i // cols*223))
    return result


def refs(ids, destination):
    target = fresh(destination)
    result = reference_grid(ids)
    save_board(target, result)
    print(f'{target}  {len(ids)} private reference views, each fitted separately. Check actual sizes in the client.')


def candidates(sources, destination, turn=0):
    """Shortlist for the concept artist. Keep names out of the maker packet."""
    if not 1 <= len(sources) <= 72:
        raise ValueError('Supply one to 72 original source designs per board')
    if not math.isfinite(turn):
        raise ValueError('Expected a finite angle')
    target = fresh(destination)
    cols = min(len(sources), 4)
    result = Image.new('RGB', (cols*464, math.ceil(len(sources)/cols)*254), (30,30,34))
    pen = ImageDraw.Draw(result)
    for i, source in enumerate(sources):
        glb = Path(source).suffix.lower() == '.glb'
        body, _ = reference(source, 300 if glb else None, turn)
        if hasattr(body[2], "selection_gain"):
            body[2].gain = body[2].selection_gain
        cell = board(body, ((35,0),(90,0)), 228, 228, (96,100,108), independent=True)
        x, y = (i % cols)*464, (i // cols)*254
        result.paste(cell, (x, y+22))
        pen.text((x+6, y+4), f'{i+1:02}     {len(body[1]):,} faces', fill=(246,221,159))
        print(f'{i+1:02}  {source}')
        del body
    save_board(target, result)


def brief(source, destination, height=None, size=2, turn=0, *, sheet_only=True):
    """Produce just the reference packet. Never replace a maker's work."""
    if type(size) is not int or size < 1 or not math.isfinite(turn):
        raise ValueError('Expected a positive tile size and finite angle')
    dest = fresh(destination)
    body, height = reference(source, height, turn)
    v, f, _ = body
    points = v[np.unique(f)]
    width = max(np.ptp(sheet.turned(points, yaw)[:, 0]) for yaw, _ in FRONT) * 1.06 * 1.04
    scale = 760 * .92 / max(height, width)
    cell = int(width * scale) + 30
    ground = (96, 100, 108)
    level = board(body, FRONT, cell, 760, ground, scale=scale)
    pair = board(body, HIGH, 740, 690, ground, independent=True)
    high = Image.new('RGB', (1500, 700), ground)
    for i in range(2):
        high.paste(pair.crop((740*i, 0, 740*(i+1), 690)), (755*i, 5))
    # Identical foreground and background can leave an empty-looking panel.
    for image, count in ((level, 4), (pair, 2)):
        for panel in np.hsplit(np.asarray(image), count):
            foreground = np.max(np.abs(panel.astype(np.int16)-ground), axis=2) > 8
            if not foreground.any():
                raise ValueError('No readable silhouette. Check the background and the source paint.')
    landmarks = StringIO()
    table = csv.writer(landmarks, lineterminator='\n')
    table.writerow(HEADINGS)
    for landmark in ('support', 'hip', 'chest', 'shoulder', 'chin', 'eye', 'crown'):
        table.writerow((landmark, '', '', '', ''))
    views = {'height': height, 'size': size, 'turn': turn,
             'sheet.png': FRONT, 'above.png': HIGH,
             'cell_width': cell, 'pixels_per_unit': float(scale),
             'ground': ground, 'gain': getattr(body[2], 'gain', 1.0)}
    with packet(dest) as work:
        for name, image in [('sheet.png', level), ('above.png', high)]:
            with (work / name).open('xb') as writer:
                image.save(writer, format='PNG')
        if sheet_only:
            files = [('BRIEF.md', sheet_only_template(height, size))]
        else:
            files = [('landmarks.csv', landmarks.getvalue()), ('BRIEF.md', template(height, size)),
                     ('views.json', json.dumps(views, indent=2) + '\n')]
        for name, text in files:
            with (work / name).open('x', encoding='utf8', newline='\n') as writer:
                writer.write(text)
    tip = 'Measure landmarks before building.' if sheet_only else 'Measure landmarks.csv before building.'
    print(f'{dest}  standing study, {height:g} units, {size} by {size}. {tip}')
