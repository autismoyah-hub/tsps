"""Read baked paint from a self-contained GLB for a reference drawing only."""
from bisect import bisect_right
from io import BytesIO
import json
import struct

import numpy as np

class PaintedSurface:
    """Per-corner pigment and optional UV paint for reference drawings."""

    def __init__(self, corners, uv=None, texture=None, cutoff=None):
        self.corners = np.asarray(corners, dtype=np.float32)
        self.uv, self.texture, self.cutoff = uv, texture, cutoff
        # Estimate exposure once for the whole body, including its underside.
        samples = ((1/3,)*3, (4/6, 1/6, 1/6), (1/6, 4/6, 1/6), (1/6, 1/6, 4/6))
        colour = self.corners[:, :, :3].mean(axis=1)
        if texture is not None:
            texels = sum(self.texel(np.einsum('k,fkd->fd', w, uv)) for w in samples)
            colour *= texels[:, :3] / (4 * 255)
        self.brightness = colour.max(axis=1)
        self.set_exposure(float(np.median(self.brightness)))

    def set_exposure(self, value):
        self.gain = min(1.8, max(1., 115 / max(1., value)))
        # The selection board lifted darker candidates more than the maker's
        # drawings. Both views on that board must have exactly the same paint.
        self.selection_gain = min(2.2, max(1., 115 / max(20., value)))

    def texel(self, uv):
        h, w = self.texture.shape[:2]
        x = np.floor((uv[:, 0] % 1) * w).astype(np.intp) % w
        y = np.floor(((-uv[:, 1]) % 1) * h).astype(np.intp) % h
        return self.texture[y, x].astype(np.float32)

    def __call__(self, i, u, v, light):
        # Interpolation happens at the pixel. A stripe inside a triangle
        # must survive even when all three corners have the same colour.
        def mix(row):
            return row[0] + (row[1]-row[0])*u[:, None] + (row[2]-row[0])*v[:, None]
        colour = mix(self.corners[i])
        if self.texture is not None:
            colour *= self.texel(mix(self.uv[i])) / 255
        rgb = np.clip(colour[:, :3] * (.7 + .5*light) * self.gain, 0, 255).astype(np.uint8)
        if self.cutoff is not None:
            return rgb, colour[:, 3] >= self.cutoff
        return rgb


def _rgba(values):
    """Return byte-scale RGBA for byte, word or normalised colour attributes."""
    arr = np.asarray(values)
    if not arr.ndim or arr.shape[-1] not in (3,4) or not np.isfinite(arr).all():
        raise ValueError('Invalid GLB colour attribute')
    out = arr.astype(np.float32)
    if np.issubdtype(arr.dtype, np.floating) and out.max() <= 1:
        out *= 255
    elif arr.dtype == np.uint16:
        out /= 257
    if out.min() < 0 or out.max() > 255:
        raise ValueError('GLB colour out of range')
    if out.shape[-1] == 3:
        out = np.concatenate([out, np.full((*out.shape[:-1],1),255,np.float32)], axis=-1)
    return out


def _primitive(m, transform):
    vertices = np.asarray(m.vertices, dtype=float) @ transform[:3, :3].T
    vertices = (vertices + transform[:3, 3]) * [-1, 1, -1]
    if not len(m.faces) or not np.isfinite(vertices).all():
        raise ValueError('Expected finite vertices and at least one triangle')
    # GLB faces wind in the opposite direction to game faces.
    faces = np.asarray(m.faces, dtype=int)
    if np.linalg.det(transform[:3, :3]) > 0:
        faces = faces[:, ::-1]
    a, b, c = vertices[faces].transpose(1, 0, 2)
    keep = np.linalg.norm(np.cross(b-a, c-a), axis=1) > 0
    uv = texture = cutoff = None
    if m.visual.kind in ('face', 'vertex'):
        rgba = _rgba(m.visual.vertex_colors)[faces] if m.visual.kind == 'vertex' else np.repeat(
            _rgba(m.visual.face_colors)[:, None], 3, axis=1)
        cutoff = 100
    elif m.visual.kind == 'texture':
        material = m.visual.material
        tex = getattr(material, 'baseColorTexture', None)
        if tex is None:
            tex = getattr(material, 'image', None)
        tint = getattr(material, 'baseColorFactor', None)
        colour = m.visual.vertex_attributes.get('color')
        if tex is None and tint is None and colour is None:
            raise ValueError('Expected a base colour, painted vertices or embedded texture')
        rgba = np.full((*faces.shape,4),255,np.float32)
        if tint is not None:
            rgba *= _rgba(tint) / 255
        if colour is not None:
            rgba *= _rgba(colour)[faces] / 255
        if getattr(material, 'alphaMode', None) in ('MASK', 'BLEND'):
            fraction = getattr(material, 'alphaCutoff', None)
            cutoff = 255 * (.5 if fraction is None else fraction)
        if tex is not None:
            if m.visual.uv is None or not np.isfinite(m.visual.uv).all():
                raise ValueError('Unusable texture coordinates')
            uv = np.asarray(m.visual.uv)[faces]
            pixels = tex.convert('RGBA' if cutoff is not None else 'RGB')
            pixels.thumbnail((256,256))
            texture = np.asarray(pixels)
    else:
        raise ValueError('A coloured sculpt is needed to read the markings')
    if cutoff is not None:
        opacity = rgba[:,:,3].max(axis=1)
        if texture is not None:
            opacity *= texture[:,:,3].max() / 255
        keep &= opacity >= cutoff
    if not keep.any():
        return None
    pigments = rgba[keep, :, :3 if cutoff is None else 4]
    uv = None if uv is None else uv[keep]
    faces = faces[keep]
    if m.visual.kind == "texture" and getattr(material, "doubleSided", False):
        faces = np.concatenate([faces, faces[:, ::-1]])
        pigments = np.concatenate([pigments, pigments[:, ::-1]])
        if uv is not None:
            uv = np.concatenate([uv, uv[:, ::-1]])
    return vertices, faces, PaintedSurface(pigments, uv, texture, cutoff)


class Materials:
    """Keep UVs local to each primitive, with a single exposure per design."""

    def __init__(self, paints):
        self.paints = paints
        self.ends = np.cumsum([len(p.corners) for p in paints])
        value = float(np.median(np.concatenate([p.brightness for p in paints])))
        for paint in paints:
            paint.set_exposure(value)
        self.gain = paints[0].gain
        self.selection_gain = paints[0].selection_gain

    def __call__(self, index, u, v, light):
        n = bisect_right(self.ends, index)
        paint = self.paints[n]
        paint.gain = self.gain
        return paint(index - (self.ends[n-1] if n else 0), u, v, light)


def _embedded_glb(source):
    data = source.read_bytes()
    if len(data) < 20 or data[:4] != b'glTF' or data[16:20] != b'JSON':
        raise ValueError('Expected a binary glTF 2.0 file')
    version, total, length = struct.unpack_from('<III', data, 4)
    if version != 2 or total != len(data) or 20+length > total:
        raise ValueError('Truncated or unsupported GLB. Export binary glTF 2.0.')
    doc = json.loads(data[20:20+length])
    for key in ('buffers', 'images'):
        for resource in doc.get(key, []):
            if 'uri' in resource and not resource['uri'].startswith('data:'):
                raise ValueError('Embed all buffers and textures in one GLB')
    primitives = [p for mesh in doc.get('meshes', []) for p in mesh.get('primitives', [])]
    if doc.get('skins') or doc.get('animations') or any(p.get('targets') for p in primitives):
        raise ValueError('Bake the intended pose into a static GLB without animation or skinning')
    if set(doc.get('extensionsRequired', [])) - {'EXT_texture_webp', 'KHR_materials_unlit'}:
        raise ValueError('Bake materials and export ordinary uncompressed GLB')
    if 'EXT_texture_webp' in doc.get('extensionsRequired', []):
        from PIL import features
        if not features.check('webp'):
            raise ValueError('The embedded WebP paint needs a Pillow build with WebP support')
    for sampler in doc.get('samplers', []):
        if any(sampler.get(k, 10497) != 10497 for k in ('wrapS', 'wrapT')):
            raise ValueError('Bake UV seams before export. Only REPEAT texture wrapping is supported.')
    for material in doc.get('materials', []):
        image = material.get('pbrMetallicRoughness', {}).get('baseColorTexture', {})
        if image.get('texCoord', 0) or 'KHR_texture_transform' in image.get('extensions', {}):
            raise ValueError('Bake the base paint into UV set 0 before making drawings')
    textured = any('baseColorTexture' in m.get('pbrMetallicRoughness', {})
                   for m in doc.get('materials', []))
    return BytesIO(data), textured


def glb_picture(source):
    try:
        import trimesh
    except ImportError as exc:
        raise ValueError('GLB drawings need trimesh. Install kit/requirements.txt.') from exc
    try:
        stream, textured = _embedded_glb(source)
        scene = trimesh.load_scene(stream, file_type='glb', process=False)
    except (ValueError, OSError):
        raise
    except Exception as exc:
        raise ValueError(f'Cannot load GLB. Check the file and embedded paint ({exc}).') from exc
    vertices, faces, pigments = [], [], []
    offset = 0
    for node in scene.graph.nodes_geometry:
        transform, name = scene.graph[node]
        mesh = scene.geometry[name]
        if not isinstance(mesh, trimesh.Trimesh):
            raise ValueError('Export a triangle mesh without points or lines')
        part = _primitive(mesh, np.asarray(transform))
        if part is None:
            continue
        v, f, paint = part
        vertices.append(v)
        faces.append(f + offset)
        pigments.append(paint)
        offset += len(v)
    if not faces:
        raise ValueError('The GLB has no visible triangles')
    if textured and not any(p.texture is not None for p in pigments):
        raise ValueError('Embedded paint failed to load. Check Pillow support and bake the base colour.')
    return np.concatenate(vertices), np.concatenate(faces), Materials(pigments)
