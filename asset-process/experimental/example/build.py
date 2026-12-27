"""Example maker output. Run in a copy with kit/osrs.py run build.py."""
import json
from pathlib import Path

from osrskit.colour import hsl
from osrskit.sculpt import Skin


def build(folder):
    s = Skin()
    ink, sea, jade, cream, salt, gold, rust = [
        hsl(*p) for p in ((39, 3, 17), (34, 5, 34), (30, 5, 47),
                          (6, 4, 101), (6, 3, 112), (6, 7, 62), (2, 5, 46))]

    def form(part, n, rows, colours, axis='up'):
        # Each section gives the centre and two radii, in the maker's units.
        s.part(part)
        rings = [s.ring(row[:3], *row[3:], n, axis, turn=90 if axis == 'up' else -90) for row in rows]
        if part == 'bill':
            s.fan(rings[0], (0, 152, -163), colours[0] + colours[0][::-1])
        else:
            s.cap(rings[0], colours[0] if isinstance(colours[0], int) else colours[0][0])
        # Each half-palette starts at the chest or underside and mirrors around the ring.
        for a, b, colour in zip(rings[:-1], rings[1:], colours, strict=True):
            s.between(a, b, colour, both=True)
        s.cap(rings[-1], colours[-1] if isinstance(colours[-1], int) else colours[-1][0])

    bib = [cream]*3 + [sea]*5
    form('body', 16, [
        (0, 24, 4, 6, 8), (0, 32, 2, 26, 32), (0, 55, 4, 45, 55),
        (0, 76, 5, 52, 65), (0, 95, 9, 53, 68), (0, 112, 12, 51, 65),
        (0, 135, 14, 39, 51), (0, 149, 15, 25, 32), (0, 158, 15, 6, 7)
    ], [sea, [cream]*2 + [sea]*6, bib, bib, bib, bib, sea, sea])
    form('collar', 12, [
        (0, 98, -11, 19, 21), (0, 121, -19, 42, 40),
        (0, 141, -25, 40, 39), (0, 157, -29, 23, 21)
    ], [cream, cream, cream])
    cheek = [salt]*5 + [ink]*3
    form('head', 16, [
        (0, 126, -39, 12, 12), (0, 134, -39, 30, 29),
        (0, 149, -38, 43, 42), (0, 158, -37, 47, 46),
        (0, 176, -35, 48, 46), (0, 193, -34, 39, 39),
        (0, 207, -33, 24, 24), (0, 213, -32, 8, 8)
    ], [cheek, cheek, cheek, ink, ink, ink, ink])
    form('bill', 10, [
        (0, 152, -160, 4, 5), (0, 154, -141, 9, 10),
        (0, 158, -112, 19, 13), (0, 161, -89, 24, 12), (0, 163, -65, 15, 6)
    ], [[rust, rust, gold, gold, gold]]*4, 'back')
    form('crest', 8, [
        (14, 192, -37, 6, 7), (14, 210, -9, 10, 13), (14, 225, 13, 7, 9),
        (14, 230, 22, 2, 3)
    ], [gold, gold, gold])
    for side in (-1, 1):
        x = 22*side
        z = 16*side
        form('shank', 8, [
            (x, 10, z, 7, 8), (x, 27, z, 10, 11), (x, 49, z, 7, 7)
        ], [rust, rust])
        form('foot', 10, [
            (x, 0, z-10, 8, 20), (x, 4, z-10, 15, 28),
            (x, 10, z-11, 18, 31), (x, 17, z-9, 10, 17)
        ], [gold, gold, gold])
        x = 34*side
        form('eye', 8, [
            (x, 162, -65, 4, 4), (x, 167, -65, 10, 9), (x, 175, -65, 12, 11),
            (x, 183, -65, 10, 9), (x, 188, -65, 4, 4)
        ], [salt]*4)
        form('pupil', 8, [
            (38*side, 167, -71, 3, 3), (38*side, 171, -71, 7, 6),
            (38*side, 176, -71, 8, 7), (38*side, 181, -71, 7, 6), (38*side, 185, -71, 3, 3)
        ], [ink]*4)
        form('glint', 5, [(40*side, 178, -77, 3, 3), (40*side, 182, -77, 2, 2)], [salt])
        x = 44*side
        form('wing', 12, [
            (x, 116, -36, 4, 6), (x, 106, -12, 15, 29), (x, 95, 20, 17, 37),
            (x, 89, 38, 15, 37), (x, 81, 58, 12, 32),
            (x, 73, 80, 7, 22), (x, 68, 93, 2, 5)
        ], [jade, jade, gold, ink, ink, ink], 'back')
        x = 15*side
        form('tail', 8, [
            (x, 71, 50, 12, 8), (x, 87, 83, 18, 12),
            (x, 101, 111, 15, 10), (x, 111, 135, 3, 3)
        ], [ink]*3, 'back')

    if s.faults():
        raise ValueError(f'Check the example geometry: {s.faults()}')
    model = s.finish(quiet=True)
    model.save(folder / 'model.bin')
    asset = dict(name='Painted diver', kind='creature', size=2, scale=[128, 128],
                 ambient=20, contrast=20, models=['model.bin'], build='build.py', clips={})
    (folder / 'asset.json').write_text(json.dumps(asset, indent=2) + '\n', encoding='utf8', newline='\n')


if __name__ == '__main__':
    build(Path(__file__).resolve().parent)
