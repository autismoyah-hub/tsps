"""Orthographic sheets. Delegate plain game paints to the installed kit.

The kit's stock drawing path takes one HSL per face. A textured design needs
perspective-free per-pixel paint and masked depth, including inside a triangle.
"""
import numpy as np
from PIL import Image
from osrskit import sheet


def draw(vertices, faces, paint, yaw, box, scale, tilt=0., ground=sheet.GROUNDS[0]):
    if not callable(paint):
        return sheet.draw(vertices, faces, paint, yaw, box, scale, tilt, ground)
    points = sheet.turned(vertices, yaw, tilt)
    left, low, right, high = box
    width, height = round((right-left)*scale), round((high-low)*scale)
    screen = np.stack(((points[:, 0]-left)*scale-.5, (high-points[:, 1])*scale-.5,
                       points[:, 2]), axis=1)
    a, b, c = points[faces].transpose(1, 0, 2)
    normals = np.cross(c-a, b-a)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True) + 1e-9
    lighting = np.maximum(0, normals @ (np.array([-.4, .75, -.55]) / 1.013))
    depth = np.full((height, width), np.inf)
    image = np.full((height, width, 3), ground, np.uint8)
    for i in np.flatnonzero(normals[:, 2] < -1e-4):
        triangle = screen[faces[i]]
        x0, y0 = np.maximum(0, np.ceil(triangle[:, :2].min(axis=0))).astype(int)
        x1, y1 = np.minimum([width-1, height-1], np.floor(triangle[:, :2].max(axis=0))).astype(int)
        if x1 < x0 or y1 < y0:
            continue
        origin, end1, end2 = triangle
        du, dv = end1-origin, end2-origin
        determinant = du[0]*dv[1]-du[1]*dv[0]
        if abs(determinant) < 1e-9:
            continue
        # Limit temporary arrays even for a single face the size of the canvas.
        for row in range(y0, y1+1, 128):
            stop = min(row+128, y1+1)
            area = np.s_[row:stop, x0:x1+1]
            y, x = np.ogrid[area]
            x, y = x-origin[0], y-origin[1]
            u = (x*dv[1]-y*dv[0])/determinant
            v = (y*du[0]-x*du[1])/determinant
            z = origin[2] + u*du[2] + v*dv[2]
            visible = (u >= -1e-6) & (v >= -1e-6) & (u+v <= 1+1e-6) & (z < depth[area])
            if not visible.any():
                continue
            shade = paint(i, u[visible], v[visible], lighting[i])
            if isinstance(shade, tuple):
                colour, solid = shade
                visible[visible] = solid
                shade = colour[solid]
            depth[area][visible] = z[visible]
            image[area][visible] = shade
    return Image.fromarray(image), np.isfinite(depth)


def board(body, angles, width, height, ground=None, *, scale=None, independent=False):
    """Fit a whole row under one orthographic scale. No hidden crop."""
    v, f, c = body
    if ground is None:
        ground = sheet.GROUNDS[0]
    points = v[np.unique(f)]
    boxes = []
    for yaw, tilt in angles:
        xy = sheet.turned(points, yaw, tilt)[:, :2]
        boxes.append((xy.min(axis=0), xy.max(axis=0)))
    fits = [min(width / max(1e-9, hi[0]-lo[0]), height / max(1e-9, hi[1]-lo[1])) for lo, hi in boxes]
    base = scale or .92 * min(fits)
    image = Image.new('RGB', (len(angles)*width, height), ground)
    for i, ((yaw, tilt), (lo, hi)) in enumerate(zip(angles, boxes)):
        scale = fits[i] / 1.06 if independent else base
        half = np.array((width, height)) / (2*scale)
        center = (hi + lo) / 2
        box = (*list(center - half), *list(center + half))
        drawn, visible = draw(v, f, c, yaw, box, 2*scale, tilt, ground)
        if not visible.any():
            raise ValueError(f'Nothing visible at yaw {yaw:g}, tilt {tilt:g}. Check facing and paint.')
        image.paste(drawn.resize((width, height), Image.Resampling.LANCZOS), (i*width, 0))
    return image
