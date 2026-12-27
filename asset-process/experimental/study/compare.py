"""Compare two static creature studies in the local game client without identifying them.

Use one light, footprint and framing within each pair. Keep the unscaled client pixels.
The normalised views reproduce the study camera. The play views restore actual size.
"""
import json
from .files import fresh, packet, native_scratch
from pathlib import Path

import numpy as np
from PIL import Image


def measure(model):
    faces = model.F[model.solid()]
    if not len(faces):
        raise ValueError('nothing visible in this body')
    extent = np.ptp(model.V[np.unique(faces)], axis=0)
    x, h, z = map(int, extent)
    if not h:
        raise ValueError('a standing body needs a height')
    scale = round(128 * 230 / max(h, .62 * max(x, z)))
    if not 1 <= scale <= 65535:
        raise ValueError('Model dimensions are outside the native camera range')
    return (x, h, z), scale


def strip(rows, background, pad=11):
    """Crop every panel to the same union, with neither rescaling nor recentering."""
    from osrskit.stage import subject_box, union
    if len(rows) != 2 or not background or any(len(r) != len(background) for r in rows):
        raise ValueError('a pair needs two rows of the same views as the background')
    size = background[0].size
    boxes = []
    for row in rows:
        for im, blank in zip(row, background):
            if im.size != size or blank.size != size:
                raise ValueError('camera canvas changed inside a comparison')
            box = subject_box(im, blank)
            if not box:
                raise ValueError('body missing in a camera view')
            if min(box[:2]) < 1 or any(bound >= n for bound, n in zip(box[2:], size)):
                raise ValueError('body clipped by camera, inspect scale and stance')
            boxes.append(box)
    region = union(boxes, pad, size)
    w, h = region[2] - region[0], region[3] - region[1]
    gap = 4
    def draw(order):
        result = Image.new('RGB', ((w + gap)*len(background) - gap, h*2 + gap), (24, 23, 20))
        for j, row in enumerate(order):
            for i, im in enumerate(row):
                result.paste(im.crop(region), ((w+gap)*i, (h+gap)*j))
        return result
    return draw(rows), draw(rows[::-1]), boxes


def compare(dest, folders):
    from osrskit.asset import Asset
    from .source import inspect
    paths = [Path(f).resolve() for f in folders]
    locations = [p.parent if p.name == "asset.json" and p.is_file() else p for p in paths]
    if len(set(locations)) != 2 or len(folders) != 2:
        raise ValueError('give two different standing study folders')
    dest = fresh(dest)
    meta, actors = [], []
    for folder in folders:
        data = inspect(folder)
        if data['issues']:
            raise ValueError(f"{folder}: " + ', '.join(data['issues']))
        actor = Asset(folder)
        extent, scale = measure(actor.body())
        data.update(folder=actor.dir.name, dimensions=extent, size=actor.d['size'],
                    scale=actor.d['scale'], comparison_scale=scale)
        meta.append(data)
        actors.append(actor)
    size = actors[0].d['size']
    if size != actors[1].d['size'] or meta[0]['scale'] != meta[1]['scale']:
        raise ValueError('restore the same footprint and scale on both standing assets')
    with native_scratch():
        results, evidence = render(actors, meta, size)
    with packet(dest) as work:
        for key, image in results.items():
            image.save(work / (key + '.png'))
        (work / 'comparison.json').write_text(json.dumps(evidence, indent=2) + '\n',
                                               encoding='utf8', newline='\n')
    print(f'{dest}  three camera sets and both play orders. Keep comparison.json apart until review.')
    return 0


def render(actors, meta, size):
    from osrskit.overlay import Overlay
    from osrskit.stage import Scene
    overlay = Overlay()
    ids = {'play': [], 'native': []}
    for a, data in zip(actors, meta):
        ids['play'].append(a.place(overlay)[0])
        a.d = dict(a.d, size=1, scale=[data['comparison_scale']]*2)
        ids['native'].append(a.place(overlay)[0])
    scene = Scene(overlay.build(), 'arena')
    handles = {key: [scene.npc(i, 1 if key == 'native' else size) for i in items]
               for key, items in ids.items()}
    # The historical close camera uses a normalised copy at a one-tile origin.
    cameras = [('play', 'play', size, 1, ('play', 'side', 'rear34b'), (512, 334)),
               ('high', 'play', size, 1, ('top', (768, 360), (1536, 320)), (512, 334)),
               ('native', 'native', 1, 3.2, ('front34', 'side', 'rear34b'), (620, 460))]
    for key, which, tiles, zoom, angles, canvas in cameras:
        for i, angle in enumerate(angles):
            for j, who in enumerate([None] + handles[which]):
                scene.shoot((key, i, j), angle, [0], tiles, zoom, only=[] if who is None else [who], canvas=canvas)
    frames = scene.run()
    evidence = {'rows': meta, 'cameras': {}, 'reverse': 'bottom row first, same pixels as play'}
    results = {}
    for key, which, tiles, zoom, angles, canvas in cameras:
        blank, first, second = [[frames[key, i, j][0] for i in range(len(angles))] for j in range(3)]
        forward, reverse, boxes = strip([first, second], blank)
        results[key] = forward
        if key == 'play':
            results['reverse'] = reverse
        evidence['cameras'][key] = dict(footprint=tiles, zoom=zoom, views=angles, canvas=canvas, bounds=boxes)
    return results, evidence
