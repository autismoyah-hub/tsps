"""p1_boards.py -- compose board-01 (Fortis ablation) and board-02 (seam & surface proof) from native client tiles.
Game panels are native pixel crops (no scaling).  Pitch A and raw-TRELLIS panels are references, scaled to fit.
Wireframe / normal panels in board-02 come from the diagnostic rasteriser (NOT the game client) and are labelled so."""
import sys, json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent; B = HERE.parent
sys.path[:0] = [str(B / 'research-npc-n5-ai3d-to-osrs'), str(B / 'research-bosses'), str(B.parent / 'tools')]
import n5lib as lib, bonecodec as codec, osrscache as OC
R = B.parent / 'render' / 'research-p1-crisp-ai3d-paint'; T = R / 'tiles'
BG = '#171c1f'; INK = '#f3ebe0'; ACC = '#e8c08b'; DIM = '#a9a297'
def font(s, b=False): return ImageFont.truetype('segoeuib.ttf' if b else 'segoeui.ttf', s)
CONCEPT = Image.open(B.parent / 'render' / 'w3-boss-pitches' / 'pitch-a-valkyrion.jpg').convert('RGB')


def concept(view, w, h):
    boxes = {'front34': (20, 20, 620, 740), 'rear34': (800, 20, 1360, 740), 'helm600': (250, 40, 520, 330),
             'gameplay1x': (20, 20, 620, 740), 'profile': None}
    b = boxes[view]
    tile = Image.new('RGB', (w, h), '#2a2f33')
    if b is None:
        ImageDraw.Draw(tile).text((20, h // 2 - 20), 'concept has no profile view', font=font(22), fill=DIM); return tile
    im = CONCEPT.crop(b); k = min(w / im.width, h / im.height); im = im.resize((int(im.width * k), int(im.height * k)), Image.Resampling.LANCZOS)
    tile.paste(im, ((w - im.width) // 2, (h - im.height) // 2)); return tile


COLS = ['Pitch A', 'N7 baseline', 'N9', 'P1-B', 'P1-C', 'P1-D', 'Sol Heredit', 'Yama', 'Tekton']
SUB = {'Pitch A': 'owner-approved concept (scaled ref)', 'N7 baseline': 'owner: best geo, paint unusable', 'N9': 'zero-voxel scripted (lost to N7)',
       'P1-B': 'crisp seam-lock + tone paint ~4.0k', 'P1-C': 'crisp seam-lock + TRELLIS tex ~4.0k', 'P1-D': 'P1-B method at ~5.8k',
       'Sol Heredit': 'real · 12821', 'Yama': 'real · 14176', 'Tekton': 'real · 7541'}
ROWS = [('front34', 'Front three-quarter · native 550 px figure', 620, 620), ('rear34', 'Rear three-quarter · native 550 px', 620, 620),
        ('profile', 'Profile · native 550 px', 620, 620), ('helm600', 'Greathelm & cuirass · native 600 px close-up', 600, 600),
        ('gameplay1x', 'Fortis gameplay · native 1×', 389, 314)]


def board1():
    cw = 630; head = 150; gap = 64
    H = head + sum(h + gap for _, _, _, h in ROWS) + 40
    page = Image.new('RGB', (40 + cw * len(COLS), H), BG); dr = ImageDraw.Draw(page)
    dr.text((24, 14), 'Valkyrion · Track P1 · crisp seam-locked AI-3D retopo + Jagex HSL paint (static Stage 3)', font=font(44, True), fill=INK)
    dr.text((24, 72), 'All game panels: rev-239 classic client, Fortis Colosseum, native pixels (no upscaling). Same N7 pose, mounts, skeleton and stand frame for N7 / P1-B / P1-C / P1-D. Owner judgment of the render is the only acceptance.', font=font(22), fill=DIM)
    for j, c in enumerate(COLS):
        x = 20 + j * cw; dr.text((x, 108), c, font=font(28, True), fill=ACC)
    y = head
    for view, title, w, h in ROWS:
        dr.text((20, y), title, font=font(26, True), fill=INK); y += 38
        for j, c in enumerate(COLS):
            x = 20 + j * cw + (cw - 10 - w) // 2
            if c == 'Pitch A': tile = concept(view, w, h)
            else:
                p = T / c.replace(' ', '_') / f'{view}.png'
                tile = Image.open(p) if p.exists() else Image.new('RGB', (w, h), '#333')
            page.paste(tile, (x, y))
        y += h + gap - 38
    for j, c in enumerate(COLS):
        dr.text((20 + j * cw, H - 36), SUB[c], font=font(19), fill=DIM)
    page.save(R / 'board-01-p1-valkyrion-ablation-fortis.png'); print('board1', page.size)


# ------------------------------------------------------------------ board 2
def load_bin(path):
    m = codec.decode_model(Path(path).read_bytes())
    v = np.array(m['vertices'], float); V = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)   # back to x, y(back), z(up)
    return V, np.array(m['faces']), np.array(m['colors'])


def rgb(c):
    return np.array([OC.hsl_to_rgb(int(x)) for x in c])


def diag(V, F, col, box, yaw=-28, pitch=6, size=560, wire=None, mode='colour'):
    c, n, a = lib.face_geom(V, F)
    sel = (c[:, 2] > box[0]) & (c[:, 2] < box[1]) & (np.abs(c[:, 0]) < box[2])
    if mode == 'normal':          # unlit grey from face normal only: shows plate planarity / crumple
        R = lib.view_matrix(yaw, pitch); nv = n @ R.T
        L = np.array([-0.45, 0.55, -0.70]); L /= np.linalg.norm(L)          # key light from upper-left-front, view space
        k = np.clip(0.12 + 0.88 * np.clip(nv @ L, 0, 1), 0, 1)
        col = np.repeat(k[:, None], 3, 1)
        return lib.raster(V, F[sel], col[sel], yaw=yaw, pitch=pitch, size=size, wire=wire, shade=False, bg=(36, 40, 44))
    return lib.raster(V, F[sel], col[sel], yaw=yaw, pitch=pitch, size=size, wire=wire, shade=True, bg=(36, 40, 44))


def board2(metrics):
    ent = [('N7 baseline', B / 'w3-boss-valkyrion-ai-n7' / 'valkyrion.bin'), ('P1-B', HERE / 'P1-B' / 'valkyrion.bin'),
           ('P1-C', HERE / 'P1-C' / 'valkyrion.bin'), ('P1-D', HERE / 'P1-D' / 'valkyrion.bin'), ('N9', B / 'w3-boss-valkyrion-n9-hybrid' / 'valkyrion.bin')]
    S = 560; cw = S + 16
    rows = ['Native client · greathelm & cuirass 600 px (crop of the 600 px tile, no scaling)',
            'Diagnostic rasteriser (NOT the game client) · per-face HSL colour + wireframe: colour seams vs edges',
            'Diagnostic rasteriser · normal-only grey (no paint): plate planarity — crumpled foil vs clean planes',
            'Diagnostic rasteriser · rear cape + pauldrons, colour + wireframe']
    page = Image.new('RGB', (40 + cw * 6, 150 + len(rows) * (S + 70) + 330), BG); dr = ImageDraw.Draw(page)
    dr.text((24, 14), 'Valkyrion · P1 seam & surface proof', font=font(44, True), fill=INK)
    dr.text((24, 72), 'Columns: N7 baseline · P1-B · P1-C · P1-D · N9 · raw TRELLIS.2 reference (Blender Workbench, textured, never for acceptance).', font=font(22), fill=DIM)
    for j, (c, _) in enumerate(ent + [('Raw TRELLIS.2 (reference)', None)]):
        dr.text((20 + j * cw, 108), c, font=font(26, True), fill=ACC)
    y = 150
    meshes = {c: load_bin(p) for c, p in ent if p.exists()}
    raw = {'helm': R / 'raw-trellis' / 'apose-body-helm.png', 'rear': R / 'raw-trellis' / 'apose-body-rear34.png'}
    for r, title in enumerate(rows):
        dr.text((20, y), title, font=font(24, True), fill=INK); y += 36
        for j, (c, p) in enumerate(ent):
            x = 20 + j * cw
            if c not in meshes: continue
            V, F, col = meshes[c]; zt = V[:, 2].max()
            if r == 0:
                t = Image.open(T / c.replace(' ', '_') / 'helm600.png').crop((20, 0, 20 + S, S))
            elif r == 1:
                t = diag(V, F, rgb(col), (zt * .64, zt + 1, 100), wire=(10, 10, 10), size=S)
            elif r == 2:
                t = diag(V, F, None, (zt * .64, zt + 1, 100), mode='normal', wire=None, size=S)
            else:
                t = diag(V, F, rgb(col), (zt * .1, zt * .85, 220), yaw=152, pitch=8, wire=(10, 10, 10), size=S)
            page.paste(t, (x, y))
        x = 20 + 5 * cw
        refp = raw['helm'] if r < 3 else raw['rear']
        if refp.exists():
            im = Image.open(refp).convert('RGB'); im.thumbnail((S, S)); page.paste(im, (x, y))
        y += S + 34
    dr.text((20, y), 'Measured (see REPORT.md for definitions and what these do NOT prove)', font=font(24, True), fill=INK); y += 36
    for line in metrics:
        dr.text((20, y), line, font=font(20), fill=DIM); y += 28
    page = page.crop((0, 0, page.width, y + 20))
    page.save(R / 'board-02-p1-seam-and-surface-proof.png'); print('board2', page.size)


if __name__ == '__main__':
    m = json.loads((HERE / 'metrics.json').read_text()) if (HERE / 'metrics.json').exists() else {}
    if '2' not in sys.argv: board1()
    if '1' not in sys.argv: board2(m.get('board_lines', []))
