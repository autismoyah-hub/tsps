"""Validate original inputs independently of installed game models."""
import json
import math
from pathlib import Path

import numpy as np
from osrskit import sheet
from osrskit.asset import stale_build
from osrskit.model import Model

from .materials import glb_picture


def original(source):
    path = Path(source)
    if path.is_dir():
        path = path / 'asset.json'
    if path.name != 'asset.json' or not path.is_file():
        raise ValueError(f'Expected a local asset.json at {path}')
    if stale_build(path.parent):
        raise ValueError(f'Rebuild {path.parent} first. The kit marked the last build as failed.')
    data = json.loads(path.read_text(encoding='utf8'))
    models = data.get('models') if isinstance(data, dict) else None
    if (not isinstance(models, list) or not models or
            not all(isinstance(m, str) and m.strip() and not m.strip().isdigit() for m in models)):
        raise ValueError('Use an original builder output. Use sheet refs for game IDs.')
    for model in models:
        target = (path.parent / model).resolve()
        if (Path(model).is_absolute() or not target.is_relative_to(path.parent.resolve())
                or target.suffix.lower() != '.bin' or not target.is_file()):
            raise ValueError(f'Expected a local .bin inside the study folder for {model}')
    scale = data.get('scale', [128, 128])
    if isinstance(scale, (int, float)):
        scale = [scale, scale]
    if (not isinstance(scale, list) or len(scale) != 2 or
            any(type(s) is not int or s < 1 or s > 65535 for s in scale)):
        raise ValueError('Scale must contain positive integers, normally [128, 128]')
    if not isinstance(data.get('clips', {}), dict):
        raise ValueError('Set clips to an empty object for the standing study')
    data['scale'] = scale
    return data


def load_body(source, manifest=None):
    # Read only model bytes. Loading a manifest never executes its build command.
    folder = source if source.is_dir() else source.parent
    if stale_build(folder):
        raise ValueError(f'Rebuild {folder} after the last failed build')
    try:
        if manifest is None:
            parts = [Model.decode(source.read_bytes())]
            m = parts[0]
        else:
            parts = [Model.decode((folder / name).read_bytes()) for name in manifest['models']]
            m = Model.combine(parts).recolour(manifest.get('recolor'))
        if not len(m.V) or not len(m.F) or np.any(m.F < 0) or np.max(m.F) >= len(m.V):
            raise ValueError('missing or invalid triangle indices')
        if not m.solid().any():
            raise ValueError('no solid faces in this model')
        return m, any(bool(p.d.get('bone_weights')) for p in parts)
    except OSError:
        raise
    except (ValueError, IndexError, KeyError, TypeError, AssertionError, OverflowError) as exc:
        raise ValueError(f'Check the game model and paints at {source} ({exc})') from exc


def reference(source, height=None, turn=0):
    if str(source).isdigit():
        raise ValueError('Give the path to an original study. Use sheet make for a peer ID.')
    source = Path(source)
    if not source.exists():
        raise ValueError(f'No source design at {source}')
    manifest = None
    if source.is_dir() or source.name == 'asset.json':
        manifest = original(source)
    elif source.suffix.lower() not in ('.bin', '.glb'):
        raise ValueError('Use a .bin, .glb, asset.json or a folder containing asset.json')
    is_glb = source.suffix.lower() == '.glb'
    if is_glb and height is None:
        raise ValueError('Set the game height of the GLB with --high')
    if not math.isfinite(turn):
        raise ValueError('Expected a finite angle')
    if is_glb:
        v, f, c = glb_picture(source)
    else:
        m, _ = load_body(source, manifest)
        if max(m.d.get('face_textures') or [-1]) >= 0:
            raise ValueError('Use HSL-only game models or bake the texture into a painted GLB')
        sx, sy = manifest['scale'] if manifest else (128, 128)
        v = m.V * [sx, -sy, sx] / 128
        f, c = m.F[m.solid()], m.C[m.solid()]
    if not len(f):
        raise ValueError('No visible faces in this reference')
    v = sheet.turned(v, turn)
    foot, crown = np.min(v[f, 1]), np.max(v[f, 1])
    actual = float(crown - foot)
    if actual <= 0 or not np.isfinite(v).all():
        raise ValueError('Check the reference dimensions')
    if height is None:
        height = actual
    if not math.isfinite(height) or height <= 0:
        raise ValueError('Expected a positive height in game units')
    v[:, 1] -= foot
    return (v * (height / actual), f, c), height


def inspect(folder, *, height=None, size=None):
    """Read the static brief's technical constraints from the saved model."""
    manifest = original(folder)
    m, weighted = load_body(Path(folder), manifest)
    scale = manifest['scale']
    points = m.V[np.unique(m.F[m.solid()])]
    if not len(points):
        raise ValueError('No solid faces in the standing model')
    actual = float(np.ptp(points[:, 1])) * scale[1] / 128
    visible = m.solid()
    textures = m.d.get('face_textures')
    data = {
        'triangles': int(visible.sum()),
        'flat': int(m.flat().sum()),
        'textured': 0 if textures is None else int((np.asarray(textures) >= 0).sum()),
        'ambient': manifest.get('ambient'),
        'contrast': manifest.get('contrast'),
        'clips': list(manifest.get('clips', {})),
        'kind': manifest.get('kind'),
        'vertex_groups': len(set(m.d.get('vertex_skins') or [])),
        'weighted': weighted,
        'height': actual,
        'size': manifest.get('size'),
        'scale': scale,
        'ground': -float(points[:, 1].max()) * scale[1] / 128
    }
    issues = []
    if manifest.get('models') != ['model.bin']:
        issues.append('the standing packet needs one original model.bin')
    if not 1300 <= data['triangles'] <= 2000:
        issues.append('visible triangle count outside 1,300 to 2,000')
    if data['flat'] or data['textured']:
        issues.append('use smooth HSL faces throughout')
    if (data['ambient'], data['contrast']) != (20, 20):
        issues.append('use ambient 20 and contrast 20')
    if (manifest.get('kind') != 'creature' or manifest.get('clips') != {}
            or 'skeleton_of' in manifest or data['weighted']):
        issues.append('save a standing creature before animation')
    if type(data['size']) is not int or data['size'] <= 0:
        issues.append('specify a positive integer footprint in size')
    elif size is not None and data['size'] != size:
        issues.append(f'footprint differs from the requested size {size}')
    if actual <= 0 or (height is not None and abs(actual - height) > 1):
        issues.append('check the standing height after scaling (tolerance 1 unit)')
    if abs(data['ground']) > 1:
        issues.append('place the lowest solid point on ground zero (tolerance 1 unit)')
    return dict(data, issues=issues)
