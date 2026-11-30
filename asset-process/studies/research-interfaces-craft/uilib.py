"""uilib.py: shared plumbing for the interfaces craft track (research-interfaces-craft).

Imports the existing, exact harness from studies/research-interfaces READ-ONLY (iface.py renderer, ifref scenes,
ifkit recipes, ifpalette, ifcache, to_tsps). Nothing in that folder is modified.

- render(comps, pane) -> RGB uint8 array of the pane, drawn by iface.py exactly as the gate draws (cache 242, TSPS
  blend), with item icons composited by the CLIENT'S OWN icon function (research_items.exe icons, item_icon.rs) and
  stack numbers drawn as item_icon.rs draws them (p11, ffff00, shadow, at (0, baseline 9)).
- real(group) -> the real panel's Scene (TSPS-exact state) ; real_rgb(group).
- board(...) -> labelled side-by-side boards at 1x and 3x.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
HARNESS = HERE.parent / 'research-interfaces'
sys.path.insert(0, str(HARNESS))
import ifcache as C          # noqa: E402
import iface                 # noqa: E402
import ifref as R            # noqa: E402  (sets iface.TSPS_BLEND = True)
import ifpalette as PAL      # noqa: E402
import ifkit                 # noqa: E402
import to_tsps               # noqa: E402

iface.TSPS_BLEND = True
PROOF = HERE.parent.parent / 'render' / 'research-interfaces-craft-proof'
ICON_EXE = Path(_AP.fix(r'<CLIENT_BIN>\research_items.exe'))
ICON_CACHE = _AP.fix(r'<OSRS_CACHE_239>')
FONT_IDS = {494: 'p11_full', 495: 'p12_full', 496: 'b12_full', 497: 'q8_full'}


def load(path):
    comps, meta = R.load_components(path)
    return R.normalize(comps), meta


def scene(comps, pane='modal'):
    return R.rebuild_scene(R.normalize(comps), pane)


# ------------------------------------------------------------------ item icons (client's own icon function)
_icon_cache = {}


def item_icons(ids):
    """{id: RGBA 36x32 array} drawn by research_items.exe icons (outline 1, shadow 302020, quantity 1)."""
    need = [i for i in dict.fromkeys(ids) if i not in _icon_cache]
    if need:
        with tempfile.TemporaryDirectory() as t:
            outs = []
            for bg in ('ff00ff', '00ff00'):
                p = Path(t) / f'{bg}.bmp'
                subprocess.run([str(ICON_EXE), ICON_CACHE, 'icons', str(p), 'outline=1', 'shadow=302020', f'bg={bg}']
                               + [f'item:{i}' for i in need], check=True, capture_output=True)
                outs.append(np.asarray(Image.open(p).convert('RGB')).astype(np.int16))
            a, b = outs
            same = (a == b).all(-1)
            for k, i in enumerate(need):
                sl = slice(k * 36, k * 36 + 36)
                rgba = np.zeros((32, 36, 4), np.uint8)
                rgba[..., :3] = a[:, sl]
                rgba[..., 3] = np.where(same[:, sl], 255, 0)
                _icon_cache[i] = rgba
    return {i: _icon_cache[i] for i in ids}


def quantity_text(q):
    if q < 100000:
        return f'<col=ffff00>{q}</col>'
    if q < 10000000:
        return f'<col=ffffff>{q // 1000}K</col>'
    return f'<col=00ff80>{q // 1000000}M</col>'


def composite_items(rgb, items, scene_):
    """items: [{"file": f, "item": id, "qty": n, "stackable": bool}] placed at the slot component's laid-out
    position (a 36x32 layer made by osrs_ui.ItemGrid). Clipped to the slot's clip rectangle."""
    if not items:
        return rgb
    icons = item_icons([it['item'] for it in items])
    cache = R.cache()
    fnt = C.font(cache, 494)
    ras = iface.Raster(rgb.shape[1], rgb.shape[0])
    px = rgb.astype(np.int64)
    ras.px = (0xff000000 | (px[..., 0] << 16) | (px[..., 1] << 8) | px[..., 2]).astype(np.int64)
    grp = next(iter(scene_.byid.values()))['group']
    for it in items:
        cid = (grp << 16) | it['file']
        lay = scene_.lay[cid]
        if lay['hidden']:
            continue
        x, y = lay['abs']
        cl = lay['clip']
        ic = icons[it['item']]
        for yy in range(32):
            for xx in range(36):
                X, Y = x + xx, y + yy
                if ic[yy, xx, 3] and cl[0] <= X < cl[2] and cl[1] <= Y < cl[3]:
                    r_, g_, b_ = (int(v) for v in ic[yy, xx, :3])
                    ras.px[Y, X] = 0xff000000 | (r_ << 16) | (g_ << 8) | b_
        if it.get('stackable') or it.get('qty', 1) != 1:
            # item_icon.rs: font.draw(raster, quantity_text, 0, 9, {color ffff00, shadow 1}) on the icon
            ras.set_clip(*cl)
            st = dict(color=0xffff00, shadow=1, alpha=256)
            iface.draw_styled(ras, fnt, quantity_text(it.get('qty', 1)), x, y + 9, st, [], iface.Paint(st))
    return ras.rgb().astype(np.uint8)


def render(comps, pane='modal', items=None, bg=0x29251f):
    """The pane as the gate draws it, plus item icons. Returns (rgb uint8, scene)."""
    S = scene(comps, pane)
    a, _ = S.draw(bg)
    rgb = a.astype(np.uint8)
    rgb = composite_items(rgb, items or [], S)
    return rgb, S


def real_rgb(group, bg=0x29251f):
    S = R.real_scene(group)
    a, _ = S.draw(bg)
    return a.astype(np.uint8), S


def crop(rgb, rect, pad=4):
    x, y, w, h = rect
    H, W = rgb.shape[:2]
    x0, y0 = max(x - pad, 0), max(y - pad, 0)
    x1, y1 = min(x + w + pad, W), min(y + h + pad, H)
    return rgb[y0:y1, x0:x1]


# ------------------------------------------------------------------ boards
def _font(sz):
    for f in (_AP.fix('<FONT_DIR>/consola.ttf'), _AP.fix('<FONT_DIR>/arial.ttf')):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def board(cells, path, scale=1, title=None, notes=None, cols=None, gap=16, bg=(24, 22, 20)):
    """cells: [(label, rgb array)] laid out left to right (wrapping at cols), each scaled by `scale` (nearest)."""
    cols = cols or len(cells)
    ims = [(lab, Image.fromarray(a).resize((a.shape[1] * scale, a.shape[0] * scale), Image.NEAREST)) for lab, a in cells]
    rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]
    f, fb = _font(14), _font(18)
    lab_h = 40
    head = 34 if title else 0
    note_lines = notes or []
    foot = 18 * len(note_lines) + (10 if note_lines else 0)
    widths = [sum(im.width for _, im in r) + gap * (len(r) + 1) for r in rows]
    heights = [max(im.height for _, im in r) + lab_h + gap for r in rows]
    W, H = max(widths), head + sum(heights) + gap + foot
    out = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(out)
    if title:
        d.text((gap, 8), title, fill=(235, 220, 190), font=fb)
    y = head + gap
    for r, h in zip(rows, heights):
        x = gap
        for lab, im in r:
            for k, line in enumerate(lab.split('\n')[:2]):
                d.text((x, y + k * 17), line, fill=(220, 210, 190) if k == 0 else (170, 165, 150), font=f)
            out.paste(im, (x, y + lab_h))
            x += im.width + gap
        y += h
    for k, line in enumerate(note_lines):
        d.text((gap, y + 4 + 18 * k), line, fill=(190, 185, 170), font=f)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out.save(path)
    return path


def tsps_convert(path, out):
    """Convert a component JSON to the TSPS widget list (to_tsps.convert). Returns number of widgets."""
    spec = json.loads(Path(path).read_text())
    comps = R.normalize(spec['components'])
    grp = spec.get('group', comps[0]['group'])
    wl = to_tsps.convert(comps, grp)
    Path(out).write_text(json.dumps(dict(groupId=grp, widgets=wl, overlay=bool(spec.get('overlay'))), indent=0))
    return len(wl)
