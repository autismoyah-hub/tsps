"""Original painted GLB fixtures. Used only on the selector's side."""
from pathlib import Path

import numpy as np
import trimesh as tr


INK = (30, 41, 60)
SEA = (22, 105, 122)
JADE = (39, 157, 148)
CREAM = (246, 221, 173)
SALT = (255, 243, 204)
GOLD = (247, 166, 45)
RUST = (174, 65, 41)


def design(file, long_bill):
    parts = []

    def oval(center, radii, paint, *, slope=0, taper=0, lean=0, detail=2):
        m = tr.creation.icosphere(subdivisions=detail)
        unit = m.vertices.copy()
        x, y, z = unit.T
        points = unit * radii
        points[:, 0] *= 1 + taper*z
        points[:, 1] += slope*z
        points[:, 2] += lean*y
        # Draw in x, up, back. In the GLB the painted face looks toward +Z.
        m.vertices = (points + center)*[-1, 1, -1]
        if callable(paint):
            m.visual.vertex_colors = np.array([(*paint(*point), 255) for point in unit], dtype='u1')
        else:
            m.visual.vertex_colors = np.tile([*paint, 255], (len(unit), 1)).astype('u1')
        parts.append(m)

    oval((0, 91, 9), (53, 67, 68),
         lambda x, y, z: CREAM if z < -.44 and y < .4 else SEA, slope=6, taper=-.16, detail=3)
    oval((0, 128, -22), (43, 34, 41), CREAM, slope=-8)
    oval((0, 169, -36), (48, 44, 47),
         lambda x, y, z: INK if y > -.24 or z > .3 else SALT, slope=4, detail=3)
    length = 51 if long_bill else 26
    oval((0, 158, -61-length), (20, 13, length),
         lambda x, y, z: RUST if y < -.2 else GOLD, slope=6, taper=.8)
    # A single swept pennant, deliberately off centre.
    oval((14, 209, -11), (10, 21, 13), GOLD, lean=32 if long_bill else -21)
    for side in (-1, 1):
        step = 16*side
        oval((side*22, 31, step), (10, 24, 11), RUST, detail=1)
        oval((side*22, 9, step-10), (17, 9, 31), GOLD, taper=-.25)
        eye = side*34
        oval((eye, 175, -65), (12, 13, 11), SALT)
        oval((eye+4*side, 176, -71), (8, 9, 7), INK, detail=1)
        oval((eye+5*side, 180, -76), (3, 3, 3), SALT, detail=1)
        oval((side*44, 92, 28), (16, 37, 65),
             lambda x, y, z: GOLD if -.08 < z < .15 else (JADE if z < -.08 else INK),
             slope=-24 if long_bill else 20, taper=-.4)
        oval((side*15, 89, 87), (18, 12, 48), INK, slope=22 if long_bill else 6)
    scene = tr.Scene(tr.util.concatenate(parts))
    Path(file).write_bytes(scene.export(file_type="glb"))
